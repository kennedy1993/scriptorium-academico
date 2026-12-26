import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class AcademicReference(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "academic_references"
    __table_args__ = (
        Index("ix_academic_references_project_year", "project_id", "year"),
        Index("ix_academic_references_project_doi", "project_id", "doi"),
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
    reference_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="ARTICLE",
        server_default="ARTICLE",
    )
    citation_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    authors: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    journal: Mapped[str | None] = mapped_column(String(255), nullable=True)
    volume: Mapped[str | None] = mapped_column(String(40), nullable=True)
    issue: Mapped[str | None] = mapped_column(String(40), nullable=True)
    pages: Mapped[str | None] = mapped_column(String(60), nullable=True)
    edition: Mapped[str | None] = mapped_column(String(40), nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    doi: Mapped[str | None] = mapped_column(String(180), nullable=True)
    isbn: Mapped[str | None] = mapped_column(String(64), nullable=True)
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    access_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    extra_fields: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    is_validated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    validation_source: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="NONE",
        server_default="NONE",
    )
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    citations: Mapped[list["Citation"]] = relationship(
        back_populates="reference",
        cascade="all, delete-orphan",
    )


class Citation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "citations"
    __table_args__ = (
        Index("ix_citations_project_section", "project_id", "section_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reference_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_references.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    citation_type: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="INDIRECT",
        server_default="INDIRECT",
    )
    page_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    quoted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)

    reference: Mapped["AcademicReference"] = relationship(back_populates="citations")
