import uuid

from sqlalchemy import func, select

from app.models.section import ProjectSection, SectionVersion
from app.repositories.base import BaseRepository


class SectionRepository(BaseRepository[ProjectSection]):
    model = ProjectSection

    async def list_by_project(self, project_id: uuid.UUID) -> list[ProjectSection]:
        stmt = (
            select(ProjectSection)
            .where(
                ProjectSection.project_id == project_id,
                ProjectSection.deleted_at.is_(None),
            )
            .order_by(ProjectSection.order_index.asc(), ProjectSection.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, section_id: uuid.UUID, project_id: uuid.UUID
    ) -> ProjectSection | None:
        stmt = select(ProjectSection).where(
            ProjectSection.id == section_id,
            ProjectSection.project_id == project_id,
            ProjectSection.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def next_order_index(
        self, project_id: uuid.UUID, parent_section_id: uuid.UUID | None
    ) -> int:
        stmt = select(func.coalesce(func.max(ProjectSection.order_index), -1)).where(
            ProjectSection.project_id == project_id,
            ProjectSection.parent_section_id == parent_section_id,
            ProjectSection.deleted_at.is_(None),
        )
        max_idx = int((await self.session.execute(stmt)).scalar_one())
        return max_idx + 1

    async def list_versions(self, section_id: uuid.UUID) -> list[SectionVersion]:
        stmt = (
            select(SectionVersion)
            .where(SectionVersion.section_id == section_id)
            .order_by(SectionVersion.version_number.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_version(
        self, version_id: uuid.UUID, section_id: uuid.UUID
    ) -> SectionVersion | None:
        stmt = select(SectionVersion).where(
            SectionVersion.id == version_id,
            SectionVersion.section_id == section_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_version_by_number(
        self, section_id: uuid.UUID, version_number: int
    ) -> SectionVersion | None:
        stmt = select(SectionVersion).where(
            SectionVersion.section_id == section_id,
            SectionVersion.version_number == version_number,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    def add_version(self, version: SectionVersion) -> SectionVersion:
        self.session.add(version)
        return version

    async def aggregate_project_stats(
        self, project_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, dict[str, int]]:
        if not project_ids:
            return {}
        stmt = (
            select(
                ProjectSection.project_id,
                func.count(ProjectSection.id),
                func.coalesce(func.sum(ProjectSection.word_count), 0),
                func.count(ProjectSection.id).filter(
                    ProjectSection.status.in_(["REVISED", "FINAL"])
                ),
            )
            .where(
                ProjectSection.project_id.in_(project_ids),
                ProjectSection.deleted_at.is_(None),
            )
            .group_by(ProjectSection.project_id)
        )
        result = await self.session.execute(stmt)
        return {
            row[0]: {
                "sections_count": int(row[1]),
                "word_count": int(row[2]),
                "completed_sections": int(row[3]),
            }
            for row in result.all()
        }
