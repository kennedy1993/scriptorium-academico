import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.section_templates import get_default_guidelines
from app.models.section import ProjectSection, SectionVersion
from app.repositories.section_repository import SectionRepository
from app.schemas.section import (
    SectionCreate,
    SectionReorderRequest,
    SectionUpdate,
    SectionVersionDiffLine,
    SectionVersionDiffResponse,
)
from app.services.audit_service import AuditService
from app.utils.text import compute_line_diff, count_words, extract_text_from_tiptap


class SectionService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.repo = SectionRepository(session)
        self.audit = AuditService(session)

    async def list_sections(self, project_id: uuid.UUID) -> list[ProjectSection]:
        return await self.repo.list_by_project(project_id)

    async def get_section(
        self, project_id: uuid.UUID, section_id: uuid.UUID
    ) -> ProjectSection:
        section = await self.repo.get_in_project(section_id, project_id)
        if section is None:
            raise NotFoundError("Secao nao encontrada neste projeto.")
        return section

    async def create_section(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: SectionCreate,
    ) -> ProjectSection:
        if payload.parent_section_id is not None:
            parent = await self.repo.get_in_project(payload.parent_section_id, project_id)
            if parent is None:
                raise BadRequestError("Secao pai nao encontrada neste projeto.")

        order_idx = (
            payload.order_index
            if payload.order_index is not None
            else await self.repo.next_order_index(project_id, payload.parent_section_id)
        )
        empty_doc = {"type": "doc", "content": [{"type": "paragraph"}]}

        section = ProjectSection(
            project_id=project_id,
            parent_section_id=payload.parent_section_id,
            section_type=payload.section_type,
            title=payload.title.strip(),
            order_index=order_idx,
            status=payload.status,
            content_json=empty_doc,
            content_text="",
            word_count=0,
            current_version_number=1,
            guidance_checklist=get_default_guidelines(payload.section_type),
        )
        self.repo.add(section)
        await self.db.flush()

        self.repo.add_version(
            SectionVersion(
                section_id=section.id,
                created_by=user_id,
                version_number=1,
                content_json=empty_doc,
                content_text="",
                word_count=0,
                change_source="INITIAL",
                change_summary="Criacao da secao",
            )
        )
        self.audit.record(
            entity_type="ProjectSection",
            entity_id=section.id,
            user_id=user_id,
            project_id=project_id,
            action="SECTION_CREATED",
            new_values={"title": section.title, "section_type": section.section_type},
        )
        await self.db.commit()
        await self.db.refresh(section)
        return section

    async def update_section(
        self,
        *,
        project_id: uuid.UUID,
        section_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: SectionUpdate,
    ) -> ProjectSection:
        section = await self.get_section(project_id, section_id)
        update_data = payload.model_dump(exclude_unset=True)

        if "parent_section_id" in update_data:
            new_parent_id = update_data["parent_section_id"]
            if new_parent_id == section.id:
                raise BadRequestError("Uma secao nao pode ser pai de si mesma.")
            if new_parent_id is not None:
                parent = await self.repo.get_in_project(new_parent_id, project_id)
                if parent is None:
                    raise BadRequestError("Secao pai nao encontrada neste projeto.")
                # Verifica ciclo na hierarquia
                cursor = parent
                while cursor.parent_section_id is not None:
                    if cursor.parent_section_id == section.id:
                        raise BadRequestError("Hierarquia ciclica nao permitida.")
                    next_parent = await self.repo.get_in_project(
                        cursor.parent_section_id, project_id
                    )
                    if next_parent is None:
                        break
                    cursor = next_parent
            section.parent_section_id = new_parent_id

        if "title" in update_data and update_data["title"] is not None:
            section.title = update_data["title"].strip()
        if "section_type" in update_data and update_data["section_type"] is not None:
            section.section_type = update_data["section_type"]
        if "status" in update_data and update_data["status"] is not None:
            section.status = update_data["status"]
        if "guidance_checklist" in update_data and payload.guidance_checklist is not None:
            section.guidance_checklist = [item.model_dump() for item in payload.guidance_checklist]

        content_changed = False
        if "content_json" in update_data and payload.content_json is not None:
            new_text = extract_text_from_tiptap(payload.content_json)
            new_words = count_words(new_text)
            if new_text != section.content_text or payload.content_json != section.content_json:
                content_changed = True
            section.content_json = payload.content_json
            section.content_text = new_text
            section.word_count = new_words

        if payload.create_version or (content_changed and payload.change_summary):
            next_version = section.current_version_number + 1
            section.current_version_number = next_version
            self.repo.add_version(
                SectionVersion(
                    section_id=section.id,
                    created_by=user_id,
                    version_number=next_version,
                    content_json=section.content_json,
                    content_text=section.content_text,
                    word_count=section.word_count,
                    change_source="MANUAL",
                    change_summary=(
                        payload.change_summary.strip()
                        if payload.change_summary
                        else f"Versao {next_version} salva manualmente"
                    ),
                )
            )
            self.audit.record(
                entity_type="SectionVersion",
                entity_id=section.id,
                user_id=user_id,
                project_id=project_id,
                action="SECTION_VERSION_SAVED",
                new_values={
                    "title": section.title,
                    "version_number": next_version,
                    "word_count": section.word_count,
                },
            )

        await self.db.commit()
        await self.db.refresh(section)
        return section

    async def reorder_sections(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: SectionReorderRequest,
    ) -> list[ProjectSection]:
        sections = await self.repo.list_by_project(project_id)
        by_id = {sec.id: sec for sec in sections}

        for item in payload.items:
            if item.id not in by_id:
                raise BadRequestError("Uma ou mais secoes nao pertencem a este projeto.")
            if item.parent_section_id is not None and item.parent_section_id not in by_id:
                raise BadRequestError("Secao pai invalida na reordenacao.")
            if item.parent_section_id == item.id:
                raise BadRequestError("Uma secao nao pode ser pai de si mesma.")

        for item in payload.items:
            target = by_id[item.id]
            target.parent_section_id = item.parent_section_id
            target.order_index = item.order_index

        self.audit.record(
            entity_type="ProjectSection",
            user_id=user_id,
            project_id=project_id,
            action="SECTIONS_REORDERED",
            new_values={"count": len(payload.items)},
        )
        await self.db.commit()
        return await self.repo.list_by_project(project_id)

    async def delete_section(
        self, *, project_id: uuid.UUID, section_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        section = await self.get_section(project_id, section_id)
        # Promove eventuais subsecoes filhas para evitar orfaos ocultos
        all_sections = await self.repo.list_by_project(project_id)
        for child in all_sections:
            if child.parent_section_id == section.id:
                child.parent_section_id = section.parent_section_id

        section.soft_delete()
        self.audit.record(
            entity_type="ProjectSection",
            entity_id=section.id,
            user_id=user_id,
            project_id=project_id,
            action="SECTION_DELETED",
            old_values={"title": section.title},
        )
        await self.db.commit()

    async def list_versions(
        self, project_id: uuid.UUID, section_id: uuid.UUID
    ) -> list[SectionVersion]:
        await self.get_section(project_id, section_id)
        return await self.repo.list_versions(section_id)

    async def diff_versions(
        self,
        *,
        project_id: uuid.UUID,
        section_id: uuid.UUID,
        from_version: int,
        to_version: int,
    ) -> SectionVersionDiffResponse:
        await self.get_section(project_id, section_id)
        v_from = await self.repo.get_version_by_number(section_id, from_version)
        v_to = await self.repo.get_version_by_number(section_id, to_version)
        if v_from is None or v_to is None:
            raise NotFoundError("Uma das versoes informadas nao foi encontrada.")

        diff_lines = compute_line_diff(
            v_from.content_text,
            v_to.content_text,
            from_label=f"v{from_version}",
            to_label=f"v{to_version}",
        )
        return SectionVersionDiffResponse(
            from_version=from_version,
            to_version=to_version,
            lines=[
                SectionVersionDiffLine(type=line["type"], content=line["content"])  # type: ignore[arg-type]
                for line in diff_lines
            ],
        )

    async def restore_version(
        self,
        *,
        project_id: uuid.UUID,
        section_id: uuid.UUID,
        version_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ProjectSection:
        section = await self.get_section(project_id, section_id)
        target_version = await self.repo.get_version(version_id, section_id)
        if target_version is None:
            raise NotFoundError("Versao nao encontrada para esta secao.")

        next_version_number = section.current_version_number + 1
        section.content_json = target_version.content_json
        section.content_text = target_version.content_text
        section.word_count = target_version.word_count
        section.current_version_number = next_version_number

        self.repo.add_version(
            SectionVersion(
                section_id=section.id,
                created_by=user_id,
                version_number=next_version_number,
                content_json=target_version.content_json,
                content_text=target_version.content_text,
                word_count=target_version.word_count,
                change_source="RESTORE",
                change_summary=f"Restauracao a partir da versao v{target_version.version_number}",
            )
        )
        self.audit.record(
            entity_type="SectionVersion",
            entity_id=section.id,
            user_id=user_id,
            project_id=project_id,
            action="SECTION_VERSION_RESTORED",
            new_values={
                "restored_from": target_version.version_number,
                "new_version": next_version_number,
            },
        )
        await self.db.commit()
        await self.db.refresh(section)
        return section
