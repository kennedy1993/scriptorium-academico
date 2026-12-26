import uuid
from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.research import (
        ResearchMethodology,
        ResearchNote,
        ResearchObjective,
        ResearchTask,
    )
    from app.models.section import ProjectSection


class AcademicProject(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "academic_projects"
    __table_args__ = (
        Index("ix_academic_projects_owner_status", "owner_id", "status"),
        Index("ix_academic_projects_owner_deleted", "owner_id", "deleted_at"),
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    theme: Mapped[str | None] = mapped_column(String(255), nullable=True)
    knowledge_area: Mapped[str | None] = mapped_column(String(180), nullable=True)
    work_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="SCIENTIFIC_ARTICLE",
        server_default="SCIENTIFIC_ARTICLE",
    )
    institution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    course: Mapped[str | None] = mapped_column(String(255), nullable=True)
    advisor_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    research_problem: Mapped[str | None] = mapped_column(Text, nullable=True)
    research_question: Mapped[str | None] = mapped_column(Text, nullable=True)
    general_objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    methodology_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deadline_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="PLANNING",
        server_default="PLANNING",
    )

    settings: Mapped["ProjectSettings"] = relationship(
        back_populates="project",
        uselist=False,
        cascade="all, delete-orphan",
    )
    methodology: Mapped["ResearchMethodology | None"] = relationship(
        back_populates="project",
        uselist=False,
        cascade="all, delete-orphan",
    )
    objectives: Mapped[list["ResearchObjective"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ResearchObjective.order_index",
    )
    tasks: Mapped[list["ResearchTask"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    sections: Mapped[list["ProjectSection"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    notes: Mapped[list["ResearchNote"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )


class ProjectSettings(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "project_settings"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    citation_style: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="ABNT",
        server_default="ABNT",
    )
    citation_style_overrides: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    section_guidelines_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    export_template_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    default_ai_provider_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_providers.id", ondelete="SET NULL"),
        nullable=True,
    )
    target_word_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    project: Mapped["AcademicProject"] = relationship(back_populates="settings")
