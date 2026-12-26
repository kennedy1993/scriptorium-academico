import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class LiteratureNote(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Fichamento academico estruturado com os 14 campos obrigatorios."""

    __tablename__ = "literature_notes"
    __table_args__ = (
        Index("ix_literature_notes_project_status", "project_id", "approval_status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reference_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_references.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    bibliographic_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    study_objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    research_problem: Mapped[str | None] = mapped_column(Text, nullable=True)
    theoretical_framework: Mapped[str | None] = mapped_column(Text, nullable=True)
    methodology: Mapped[str | None] = mapped_column(Text, nullable=True)
    main_results: Mapped[str | None] = mapped_column(Text, nullable=True)
    contributions: Mapped[str | None] = mapped_column(Text, nullable=True)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_concepts: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    direct_quotes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    indirect_quotes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    source_pages: Mapped[str | None] = mapped_column(String(120), nullable=True)
    researcher_observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    ai_assisted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    approval_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="DRAFT",
        server_default="DRAFT",
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LiteratureReview(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Sintese comparativa de revisao de literatura (convergencias, divergencias e lacunas)."""

    __tablename__ = "literature_reviews"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    topic_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    convergences: Mapped[str | None] = mapped_column(Text, nullable=True)
    divergences: Mapped[str | None] = mapped_column(Text, nullable=True)
    identified_gaps: Mapped[str | None] = mapped_column(Text, nullable=True)
    synthesis: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference_ids: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
