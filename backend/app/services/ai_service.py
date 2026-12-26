import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.base import ChatMessage, LLMProvider
from app.ai.factory import build_llm_provider
from app.ai.prompts.modes import (
    LITERATURE_NOTE_EXTRACTION_PROMPT,
    build_system_prompt,
)
from app.ai.rag.context_builder import build_project_context
from app.ai.rag.retriever import HybridRAGRetriever
from app.ai.schemas import _extract_json_block, parse_structured_ai_response
from app.core.encryption import SecretCipher
from app.core.exceptions import BadRequestError, NotFoundError
from app.models.ai import AIConversation, AIInteractionLog, AIMessage, AIProvider
from app.models.document import AcademicDocument, DocumentChunk
from app.models.literature import LiteratureNote
from app.models.project import AcademicProject
from app.models.section import SectionVersion
from app.repositories.ai_repository import (
    AIConversationRepository,
    AIInteractionLogRepository,
    AIMessageRepository,
    AIProviderRepository,
)
from app.repositories.document_repository import DocumentRepository
from app.repositories.literature_repository import LiteratureNoteRepository
from app.repositories.reference_repository import ReferenceRepository
from app.repositories.research_repository import MethodologyRepository, ObjectiveRepository
from app.repositories.section_repository import SectionRepository
from app.schemas.ai import (
    AIConversationCreate,
    AIInteractionDecisionRequest,
    AIMessageCreate,
    AIMessageResponse,
    AIProviderCreate,
    AIProviderResponse,
    AIProviderTestResponse,
    AIProviderUpdate,
    AssistLiteratureNoteRequest,
    IndexDocumentsRequest,
    IndexDocumentsResponse,
)
from app.services.audit_service import AuditService
from app.utils.text import count_words, extract_text_from_tiptap


def _text_to_tiptap_paragraphs(text: str) -> list[dict[str, Any]]:
    paragraphs = [p.strip() for p in text.strip().split("\n\n") if p.strip()]
    if not paragraphs:
        return [{"type": "paragraph"}]
    return [
        {"type": "paragraph", "content": [{"type": "text", "text": para}]}
        for para in paragraphs
    ]


class AIProviderService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.repo = AIProviderRepository(session)
        self.audit = AuditService(session)
        self.cipher = SecretCipher()

    def _to_response(self, provider: AIProvider) -> AIProviderResponse:
        masked: str | None = None
        if provider.api_key_encrypted:
            try:
                plain = self.cipher.decrypt(provider.api_key_encrypted)
                masked = SecretCipher.mask_secret(plain)
            except ValueError:
                masked = "****"
        return AIProviderResponse(
            id=provider.id,
            name=provider.name,
            provider_type=provider.provider_type,
            model_name=provider.model_name,
            embedding_model_name=provider.embedding_model_name,
            base_url=provider.base_url,
            has_api_key=bool(provider.api_key_encrypted),
            api_key_masked=masked,
            default_params=provider.default_params,
            is_active=provider.is_active,
            is_default=provider.is_default,
            created_at=provider.created_at,
            updated_at=provider.updated_at,
        )

    async def list_providers(self, user_id: uuid.UUID) -> list[AIProviderResponse]:
        items = await self.repo.list_by_user(user_id)
        return [self._to_response(item) for item in items]

    async def create_provider(
        self, *, user_id: uuid.UUID, payload: AIProviderCreate
    ) -> AIProviderResponse:
        existing = await self.repo.list_by_user(user_id)
        should_be_default = payload.is_default or len(existing) == 0
        if should_be_default:
            await self.repo.clear_default_for_user(user_id)

        encrypted_key = (
            self.cipher.encrypt(payload.api_key.strip())
            if payload.api_key and payload.api_key.strip()
            else None
        )
        provider = AIProvider(
            user_id=user_id,
            name=payload.name.strip(),
            provider_type=payload.provider_type,
            model_name=payload.model_name.strip(),
            embedding_model_name=(
                payload.embedding_model_name.strip() if payload.embedding_model_name else None
            ),
            base_url=payload.base_url.strip() if payload.base_url else None,
            api_key_encrypted=encrypted_key,
            default_params=payload.default_params,
            is_active=payload.is_active,
            is_default=should_be_default,
        )
        self.repo.add(provider)
        await self.db.flush()
        self.audit.record(
            entity_type="AIProvider",
            entity_id=provider.id,
            user_id=user_id,
            action="AI_PROVIDER_CREATED",
            new_values={"provider_type": provider.provider_type, "model_name": provider.model_name},
        )
        await self.db.commit()
        await self.db.refresh(provider)
        return self._to_response(provider)

    async def update_provider(
        self,
        *,
        user_id: uuid.UUID,
        provider_id: uuid.UUID,
        payload: AIProviderUpdate,
    ) -> AIProviderResponse:
        provider = await self.repo.get_owned(provider_id, user_id)
        if provider is None:
            raise NotFoundError("Provedor de IA nao encontrado.")

        update_data = payload.model_dump(exclude_unset=True)
        if update_data.get("is_default") is True:
            await self.repo.clear_default_for_user(user_id)

        for field_name, field_value in update_data.items():
            if field_name == "api_key":
                if isinstance(field_value, str) and field_value.strip():
                    provider.api_key_encrypted = self.cipher.encrypt(field_value.strip())
            elif isinstance(field_value, str):
                cleaned = field_value.strip()
                setattr(
                    provider,
                    field_name,
                    cleaned if cleaned or field_name in {"name", "model_name"} else None,
                )
            else:
                setattr(provider, field_name, field_value)

        await self.db.commit()
        await self.db.refresh(provider)
        return self._to_response(provider)

    async def delete_provider(
        self, *, user_id: uuid.UUID, provider_id: uuid.UUID
    ) -> None:
        provider = await self.repo.get_owned(provider_id, user_id)
        if provider is None:
            raise NotFoundError("Provedor de IA nao encontrado.")
        await self.db.delete(provider)
        await self.db.commit()

    async def test_provider(
        self, *, user_id: uuid.UUID, provider_id: uuid.UUID
    ) -> AIProviderTestResponse:
        provider = await self.repo.get_owned(provider_id, user_id)
        if provider is None:
            raise NotFoundError("Provedor de IA nao encontrado.")
        client = build_llm_provider(provider)
        ok, message = await client.health_check()
        return AIProviderTestResponse(ok=ok, message=message)


class AIAssistantService:
    def __init__(
        self,
        session: AsyncSession,
        provider_override: LLMProvider | None = None,
    ) -> None:
        self.db = session
        self.provider_override = provider_override
        self.provider_repo = AIProviderRepository(session)
        self.conv_repo = AIConversationRepository(session)
        self.msg_repo = AIMessageRepository(session)
        self.log_repo = AIInteractionLogRepository(session)
        self.section_repo = SectionRepository(session)
        self.doc_repo = DocumentRepository(session)
        self.lit_repo = LiteratureNoteRepository(session)
        self.ref_repo = ReferenceRepository(session)
        self.meth_repo = MethodologyRepository(session)
        self.obj_repo = ObjectiveRepository(session)
        self.retriever = HybridRAGRetriever(session)
        self.audit = AuditService(session)

    async def _resolve_provider(
        self,
        *,
        user_id: uuid.UUID,
        project: AcademicProject,
        provider_id: uuid.UUID | None = None,
    ) -> tuple[AIProvider | None, LLMProvider]:
        config: AIProvider | None = None
        if provider_id is not None:
            config = await self.provider_repo.get_owned(provider_id, user_id)
            if config is None:
                raise NotFoundError("Provedor de IA selecionado nao encontrado.")
        elif project.settings and project.settings.default_ai_provider_id:
            config = await self.provider_repo.get_owned(
                project.settings.default_ai_provider_id, user_id
            )
        if config is None:
            config = await self.provider_repo.get_default_for_user(user_id)

        if self.provider_override is not None:
            return config, self.provider_override

        if config is None:
            raise BadRequestError(
                "Nenhum provedor de IA configurado. Cadastre OpenAI, Claude, Gemini, Ollama ou API compativel em Provedores de IA."
            )
        return config, build_llm_provider(config)

    async def list_conversations(self, project_id: uuid.UUID) -> list[AIConversation]:
        return await self.conv_repo.list_by_project(project_id)

    async def create_conversation(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: AIConversationCreate,
    ) -> AIConversation:
        if payload.section_id is not None:
            sec = await self.section_repo.get_in_project(payload.section_id, project.id)
            if sec is None:
                raise BadRequestError("Secao informada nao pertence a este projeto.")

        conv = AIConversation(
            project_id=project.id,
            section_id=payload.section_id,
            user_id=user_id,
            assistant_mode=payload.assistant_mode,
            title=payload.title.strip(),
        )
        self.conv_repo.add(conv)
        await self.db.commit()
        await self.db.refresh(conv)
        return conv

    async def delete_conversation(
        self, *, project_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> None:
        conv = await self.conv_repo.get_in_project(conversation_id, project_id)
        if conv is None:
            raise NotFoundError("Conversa nao encontrada.")
        conv.soft_delete()
        await self.db.commit()

    async def list_messages(
        self, *, project_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> list[AIMessage]:
        conv = await self.conv_repo.get_in_project(conversation_id, project_id)
        if conv is None:
            raise NotFoundError("Conversa nao encontrada.")
        return await self.msg_repo.list_by_conversation(conv.id)

    async def list_interactions(self, project_id: uuid.UUID) -> list[AIInteractionLog]:
        return await self.log_repo.list_by_project(project_id)

    async def index_project_documents(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: IndexDocumentsRequest,
    ) -> IndexDocumentsResponse:
        config, client = await self._resolve_provider(
            user_id=user_id, project=project, provider_id=payload.provider_id
        )
        stmt = (
            select(DocumentChunk)
            .join(AcademicDocument, AcademicDocument.id == DocumentChunk.document_id)
            .where(
                DocumentChunk.project_id == project.id,
                AcademicDocument.deleted_at.is_(None),
            )
            .order_by(DocumentChunk.chunk_index.asc())
        )
        if not payload.reindex_all:
            stmt = stmt.where(DocumentChunk.embedding.is_(None))
        chunks = list((await self.db.execute(stmt)).scalars().all())

        indexed = 0
        skipped = 0
        embed_model_name = (
            (config.embedding_model_name if config else None)
            or getattr(client, "embedding_model_name", None)
            or client.model_name
        )

        for chunk in chunks:
            vector = await client.embed(chunk.content)
            if vector is None:
                skipped += 1
                continue
            chunk.embedding = vector
            chunk.embedding_model = embed_model_name
            indexed += 1

        self.audit.record(
            entity_type="AcademicProject",
            entity_id=project.id,
            user_id=user_id,
            project_id=project.id,
            action="RAG_EMBEDDINGS_INDEXED",
            new_values={"indexed_chunks": indexed, "skipped_chunks": skipped},
        )
        await self.db.commit()

        if indexed == 0 and skipped > 0:
            msg = (
                "O provedor selecionado nao retornou embeddings vetoriais. "
                "A busca lexical (Full-Text Search) continua ativa para o RAG."
            )
        else:
            msg = f"{indexed} trecho(s) indexados no pgvector para recuperacao semantica."
        return IndexDocumentsResponse(
            indexed_chunks=indexed,
            skipped_chunks=skipped,
            embedding_model=embed_model_name if indexed > 0 else None,
            message=msg,
        )

    async def send_message(
        self,
        *,
        project: AcademicProject,
        conversation_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: AIMessageCreate,
    ) -> AIMessageResponse:
        conv = await self.conv_repo.get_in_project(conversation_id, project.id)
        if conv is None:
            raise NotFoundError("Conversa nao encontrada neste projeto.")

        target_section_id = payload.section_id or conv.section_id
        section = (
            await self.section_repo.get_in_project(target_section_id, project.id)
            if target_section_id
            else None
        )

        config, client = await self._resolve_provider(
            user_id=user_id, project=project, provider_id=payload.provider_id
        )

        # 1. Recuperacao RAG isolada por project_id
        retrieved_chunks = []
        if payload.use_rag:
            query_vector = await client.embed(payload.content)
            retrieved_chunks = await self.retriever.retrieve(
                project_id=project.id,
                query_text=payload.content,
                query_embedding=query_vector,
                top_k=payload.top_k,
            )

        # 2. Montagem de contexto academico completo do projeto
        methodology = await self.meth_repo.get_by_project(project.id)
        objectives = await self.obj_repo.list_by_project(project.id)
        lit_notes = await self.lit_repo.list_by_project(project.id)
        references = await self.ref_repo.list_by_project(project.id)
        context_block = build_project_context(
            project=project,
            section=section,
            methodology=methodology,
            objectives=objectives,
            literature_notes=lit_notes,
            references=references,
            retrieved_chunks=retrieved_chunks,
        )

        # 3. Persiste mensagem do pesquisador e recupera historico recente
        history_messages = await self.msg_repo.list_by_conversation(conv.id, limit=12)
        user_msg = AIMessage(
            conversation_id=conv.id,
            role="USER",
            content=payload.content.strip(),
            retrieved_sources=[],
        )
        self.msg_repo.add(user_msg)
        await self.db.flush()

        llm_messages: list[ChatMessage] = [
            ChatMessage(role="system", content=build_system_prompt(conv.assistant_mode)),
            ChatMessage(role="system", content=f"CONTEXTO DO PROJETO:\n\n{context_block}"),
        ]
        for past in history_messages[-8:]:
            llm_messages.append(
                ChatMessage(
                    role="assistant" if past.role == "ASSISTANT" else "user",
                    content=past.content[:2000],
                )
            )
        llm_messages.append(ChatMessage(role="user", content=payload.content.strip()))

        # 4. Chamada ao LLM via abstracao
        default_params = config.default_params if config else {}
        temperature = float(default_params.get("temperature", 0.2))
        max_tokens = int(default_params.get("max_tokens", 2048))
        llm_resp = await client.generate(
            llm_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        structured = parse_structured_ai_response(
            llm_resp.content,
            has_retrieved_sources=len(retrieved_chunks) > 0,
        )
        sources_payload = [ch.to_source_dict() for ch in retrieved_chunks]

        assistant_msg = AIMessage(
            conversation_id=conv.id,
            role="ASSISTANT",
            content=structured.summary or llm_resp.content,
            structured_response=structured.model_dump(),
            retrieved_sources=sources_payload,
            input_tokens=llm_resp.input_tokens,
            output_tokens=llm_resp.output_tokens,
            latency_ms=llm_resp.latency_ms,
        )
        self.msg_repo.add(assistant_msg)
        await self.db.flush()

        interaction = AIInteractionLog(
            user_id=user_id,
            project_id=project.id,
            section_id=section.id if section else None,
            message_id=assistant_msg.id,
            provider_id=config.id if config else None,
            provider_type=config.provider_type if config else client.provider_type,
            model_name=llm_resp.model_name,
            assistant_mode=conv.assistant_mode,
            approval_status="PENDING",
        )
        self.log_repo.add(interaction)
        await self.db.flush()

        self.audit.record(
            entity_type="AIInteractionLog",
            entity_id=interaction.id,
            user_id=user_id,
            project_id=project.id,
            action="AI_ASSISTANCE_GENERATED",
            new_values={
                "mode": conv.assistant_mode,
                "model": llm_resp.model_name,
                "sources_count": len(sources_payload),
            },
        )
        await self.db.commit()

        assistant_msg.interaction_log = interaction
        return AIMessageResponse.model_validate(assistant_msg)

    async def decide_interaction(
        self,
        *,
        project: AcademicProject,
        interaction_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: AIInteractionDecisionRequest,
    ) -> AIInteractionLog:
        interaction = await self.log_repo.get_in_project(interaction_id, project.id)
        if interaction is None:
            raise NotFoundError("Registro de interacao de IA nao encontrado.")

        interaction.approval_status = payload.decision
        interaction.researcher_feedback = payload.researcher_feedback
        interaction.decided_at = datetime.now(UTC)

        # Principio 5: somente apos aprovacao explicita o texto e incorporado ao Documento Mestre
        if payload.decision in {"APPROVED", "EDITED_AND_APPROVED"} and payload.approved_text:
            target_sec_id = payload.target_section_id or interaction.section_id
            if target_sec_id is None:
                raise BadRequestError(
                    "Informe a secao de destino do Documento Mestre para incorporar o texto aprovado."
                )
            section = await self.section_repo.get_in_project(target_sec_id, project.id)
            if section is None:
                raise NotFoundError("Secao de destino nao encontrada neste projeto.")

            new_blocks = _text_to_tiptap_paragraphs(payload.approved_text)
            if payload.insertion_mode == "REPLACE":
                updated_doc = {"type": "doc", "content": new_blocks}
            else:
                existing_content = list((section.content_json or {}).get("content") or [])
                # Remove paragrafo vazio solitario inicial se houver
                if (
                    len(existing_content) == 1
                    and existing_content[0].get("type") == "paragraph"
                    and not existing_content[0].get("content")
                ):
                    existing_content = []
                updated_doc = {"type": "doc", "content": existing_content + new_blocks}

            new_text = extract_text_from_tiptap(updated_doc)
            new_words = count_words(new_text)
            next_version_num = section.current_version_number + 1

            section.content_json = updated_doc
            section.content_text = new_text
            section.word_count = new_words
            section.current_version_number = next_version_num

            version = SectionVersion(
                section_id=section.id,
                created_by=user_id,
                version_number=next_version_num,
                content_json=updated_doc,
                content_text=new_text,
                word_count=new_words,
                change_source="AI_APPROVED",
                change_summary=(
                    f"Incorporacao revisada e aprovada pelo pesquisador ({interaction.assistant_mode} / {interaction.model_name})"
                ),
            )
            self.section_repo.add_version(version)
            await self.db.flush()
            interaction.applied_version_id = version.id
            interaction.section_id = section.id

        self.audit.record(
            entity_type="AIInteractionLog",
            entity_id=interaction.id,
            user_id=user_id,
            project_id=project.id,
            action=f"AI_SUGGESTION_{payload.decision}",
            new_values={
                "applied_version_id": (
                    str(interaction.applied_version_id)
                    if interaction.applied_version_id
                    else None
                )
            },
        )
        await self.db.commit()
        await self.db.refresh(interaction)
        return interaction

    async def assist_literature_note(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: AssistLiteratureNoteRequest,
    ) -> LiteratureNote:
        doc = await self.doc_repo.get_in_project(payload.document_id, project.id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")

        chunks = await self.doc_repo.list_chunks(doc.id)
        if not chunks:
            raise BadRequestError(
                "Este documento nao possui texto extraido suficiente para fichamento assistido."
            )

        _, client = await self._resolve_provider(
            user_id=user_id, project=project, provider_id=payload.provider_id
        )

        # Seleciona ate 12 chunks do documento preservando paginas exatas
        selected_chunks = chunks[:12]
        valid_pages = {ch.page_number for ch in selected_chunks if ch.page_number is not None}
        chunk_tags = "\n\n".join(
            f'<source_chunk page="{ch.page_number if ch.page_number is not None else "desconhecida"}">\n'
            f"{ch.content}\n</source_chunk>"
            for ch in selected_chunks
        )

        llm_resp = await client.generate(
            [
                ChatMessage(role="system", content=LITERATURE_NOTE_EXTRACTION_PROMPT),
                ChatMessage(
                    role="user",
                    content=(
                        f"Documento: {doc.original_filename}\n\n"
                        f"Trechos extraidos do documento:\n{chunk_tags}"
                    ),
                ),
            ],
            temperature=0.1,
            max_tokens=2048,
        )
        parsed = _extract_json_block(llm_resp.content) or {}

        # Sanitiza citacoes diretas garantindo que nenhuma pagina inventada seja gravada
        safe_direct_quotes: list[dict[str, Any]] = []
        for item in parsed.get("direct_quotes") or []:
            if isinstance(item, dict) and str(item.get("quote") or "").strip():
                raw_page = item.get("page_number")
                verified_page = (
                    int(raw_page)
                    if isinstance(raw_page, int) and raw_page in valid_pages
                    else None
                )
                safe_direct_quotes.append(
                    {"quote": str(item["quote"]).strip(), "page_number": verified_page}
                )

        safe_indirect_quotes: list[dict[str, Any]] = []
        for item in parsed.get("indirect_quotes") or []:
            if isinstance(item, dict) and str(item.get("paraphrase") or "").strip():
                raw_page = item.get("page_number")
                verified_page = (
                    int(raw_page)
                    if isinstance(raw_page, int) and raw_page in valid_pages
                    else None
                )
                safe_indirect_quotes.append(
                    {
                        "paraphrase": str(item["paraphrase"]).strip(),
                        "page_number": verified_page,
                    }
                )

        meta_title = (
            doc.doc_metadata.extracted_title
            if doc.doc_metadata and doc.doc_metadata.extracted_title
            else doc.original_filename
        )
        note = LiteratureNote(
            project_id=project.id,
            document_id=doc.id,
            created_by=user_id,
            title=(payload.title or f"Fichamento (rascunho IA) — {meta_title}")[:300],
            bibliographic_reference=meta_title,
            study_objective=parsed.get("study_objective"),
            research_problem=parsed.get("research_problem"),
            theoretical_framework=parsed.get("theoretical_framework"),
            methodology=parsed.get("methodology"),
            main_results=parsed.get("main_results"),
            contributions=parsed.get("contributions"),
            limitations=parsed.get("limitations"),
            key_concepts=[str(x).strip() for x in (parsed.get("key_concepts") or []) if str(x).strip()],
            direct_quotes=safe_direct_quotes,
            indirect_quotes=safe_indirect_quotes,
            source_pages=(
                f"p. {min(valid_pages)}-{max(valid_pages)}" if valid_pages else None
            ),
            researcher_observations=parsed.get("researcher_observations")
            or "Rascunho gerado com apoio de IA. Revise cada campo e valide contra o documento original antes de aprovar.",
            keywords=[str(x).strip() for x in (parsed.get("keywords") or []) if str(x).strip()],
            ai_assisted=True,
            approval_status="DRAFT_AI",
        )
        self.lit_repo.add(note)
        await self.db.flush()

        self.audit.record(
            entity_type="LiteratureNote",
            entity_id=note.id,
            user_id=user_id,
            project_id=project.id,
            action="LITERATURE_NOTE_AI_DRAFT_CREATED",
            new_values={"document_id": str(doc.id), "model": llm_resp.model_name},
        )
        await self.db.commit()
        await self.db.refresh(note)
        return note
