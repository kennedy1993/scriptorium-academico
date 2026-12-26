from dataclasses import dataclass

from app.document_processing.extractors.base import ExtractedPage
from app.utils.text import count_words


@dataclass(slots=True)
class ChunkDraft:
    chunk_index: int
    page_number: int | None
    char_start: int
    char_end: int
    content: str
    token_count: int


def chunk_extracted_pages(
    pages: list[ExtractedPage],
    *,
    max_chars: int = 1200,
    overlap_chars: int = 180,
) -> list[ChunkDraft]:
    """Divide o texto em chunks preservando numero de pagina e posicoes exatas."""
    chunks: list[ChunkDraft] = []
    chunk_idx = 0

    for page in pages:
        text = page.text.strip()
        if not text:
            continue

        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + max_chars, text_len)
            if end < text_len:
                # Tenta cortar em fim de paragrafo ou sentenca para nao quebrar palavras
                split_candidate = max(
                    text.rfind("\n\n", start + max_chars // 2, end),
                    text.rfind(". ", start + max_chars // 2, end),
                    text.rfind(" ", start + max_chars // 2, end),
                )
                if split_candidate > start:
                    end = split_candidate + 1

            piece = text[start:end].strip()
            if piece:
                # Estimativa conservadora (~1.3 tokens por palavra em PT/EN)
                tokens = max(1, int(round(count_words(piece) * 1.3)))
                chunks.append(
                    ChunkDraft(
                        chunk_index=chunk_idx,
                        page_number=page.page_number,
                        char_start=start,
                        char_end=end,
                        content=piece,
                        token_count=tokens,
                    )
                )
                chunk_idx += 1

            if end >= text_len:
                break
            start = max(end - overlap_chars, start + 1)

    return chunks
