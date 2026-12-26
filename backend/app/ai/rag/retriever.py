import uuid
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import AcademicDocument, DocumentChunk


@dataclass(slots=True)
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    page_number: int | None
    content: str
    score: float

    def to_source_dict(self) -> dict[str, object]:
        return {
            "chunk_id": str(self.chunk_id),
            "document_id": str(self.document_id),
            "filename": self.filename,
            "page_number": self.page_number,
            "excerpt": self.content[:320],
            "score": round(self.score, 4),
        }


class HybridRAGRetriever:
    """Recuperacao hibrida (pgvector cosine + PostgreSQL FTS) isolada por project_id."""

    def __init__(self, session: AsyncSession) -> None:
        self.db = session

    async def retrieve(
        self,
        *,
        project_id: uuid.UUID,
        query_text: str,
        query_embedding: list[float] | None = None,
        top_k: int = 6,
    ) -> list[RetrievedChunk]:
        rrf_k = 60.0
        scores: dict[uuid.UUID, float] = {}
        chunk_records: dict[uuid.UUID, tuple[DocumentChunk, str]] = {}

        # 1. Busca Lexical (PostgreSQL FTS em portugues) sempre filtrada por project_id
        cleaned_query = query_text.strip()
        if cleaned_query:
            ts_query = func.websearch_to_tsquery("portuguese", cleaned_query)
            fts_rank = func.ts_rank_cd(DocumentChunk.search_vector, ts_query)
            fts_stmt = (
                select(DocumentChunk, AcademicDocument.original_filename, fts_rank.label("rank"))
                .join(AcademicDocument, AcademicDocument.id == DocumentChunk.document_id)
                .where(
                    DocumentChunk.project_id == project_id,
                    AcademicDocument.project_id == project_id,
                    AcademicDocument.deleted_at.is_(None),
                    DocumentChunk.search_vector.is_not(None),
                    DocumentChunk.search_vector.op("@@")(ts_query),
                )
                .order_by(fts_rank.desc())
                .limit(top_k * 2)
            )
            fts_rows = (await self.db.execute(fts_stmt)).all()
            for rank_idx, (chunk, filename, _) in enumerate(fts_rows, start=1):
                chunk_records[chunk.id] = (chunk, str(filename))
                scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (rrf_k + rank_idx)

        # 2. Busca Vetorial (pgvector cosine distance) quando ha embedding da consulta
        if query_embedding is not None:
            distance = DocumentChunk.embedding.cosine_distance(query_embedding)
            vec_stmt = (
                select(DocumentChunk, AcademicDocument.original_filename, distance.label("dist"))
                .join(AcademicDocument, AcademicDocument.id == DocumentChunk.document_id)
                .where(
                    DocumentChunk.project_id == project_id,
                    AcademicDocument.project_id == project_id,
                    AcademicDocument.deleted_at.is_(None),
                    DocumentChunk.embedding.is_not(None),
                )
                .order_by(distance.asc())
                .limit(top_k * 2)
            )
            vec_rows = (await self.db.execute(vec_stmt)).all()
            for rank_idx, (chunk, filename, _) in enumerate(vec_rows, start=1):
                chunk_records[chunk.id] = (chunk, str(filename))
                scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (rrf_k + rank_idx)

        # 3. Fallback lexical suave por palavras relevantes quando FTS e vetor nao retornam nada
        if not scores and cleaned_query:
            tokens = [tok for tok in cleaned_query.split() if len(tok) >= 4][:4]
            if tokens:
                ilike_stmt = (
                    select(DocumentChunk, AcademicDocument.original_filename)
                    .join(AcademicDocument, AcademicDocument.id == DocumentChunk.document_id)
                    .where(
                        DocumentChunk.project_id == project_id,
                        AcademicDocument.project_id == project_id,
                        AcademicDocument.deleted_at.is_(None),
                        DocumentChunk.content.ilike(f"%{tokens[0]}%"),
                    )
                    .limit(top_k)
                )
                fallback_rows = (await self.db.execute(ilike_stmt)).all()
                for rank_idx, (chunk, filename) in enumerate(fallback_rows, start=1):
                    chunk_records[chunk.id] = (chunk, str(filename))
                    scores[chunk.id] = 0.5 / (rrf_k + rank_idx)

        ranked_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)[:top_k]
        return [
            RetrievedChunk(
                chunk_id=cid,
                document_id=chunk_records[cid][0].document_id,
                filename=chunk_records[cid][1],
                page_number=chunk_records[cid][0].page_number,
                content=chunk_records[cid][0].content,
                score=scores[cid],
            )
            for cid in ranked_ids
        ]
