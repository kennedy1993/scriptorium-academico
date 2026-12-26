import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import AcademicProject


class ResearchMethodology(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "research_methodologies"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    general_overview: Mapped[str | None] = mapped_column(Text, nullable=True)
    epistemological_orientation: Mapped[str | None] = mapped_column(String(180), nullable=True)
    research_approach: Mapped[str | None] = mapped_column(String(120), nullable=True)
    research_strategy: Mapped[str | None] = mapped_column(String(180), nullable=True)
    empirical_context: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_collection_techniques: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_data_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_analysis_procedures: Mapped[str | None] = mapped_column(Text, nullable=True)
    methodological_decisions: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    ethical_considerations: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["AcademicProject"] = relationship(back_populates="methodology")


class ResearchObjective(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "research_objectives"
    __table_args__ = (
        CheckConstraint("order_index >= 0", name="order_index_non_negative"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    objective_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="SPECIFIC",
        server_default="SPECIFIC",
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )

    project: Mapped["AcademicProject"] = relationship(back_populates="objectives")


class ResearchTask(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "research_tasks"
    __table_args__ = (
        Index("ix_research_tasks_project_status_due", "project_id", "status", "due_date"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_sections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="MEDIUM",
        server_default="MEDIUM",
    )
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="TODO",
        server_default="TODO",
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["AcademicProject"] = relationship(back_populates="tasks")


class ResearchNote(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "research_notes"
    __table_args__ = (
        Index("ix_research_notes_project_section", "project_id", "section_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_sections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    note_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="IDEA",
        server_default="IDEA",
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )

    project: Mapped["AcademicProject"] = relationship(back_populates="notes")
