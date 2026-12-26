import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import AcademicProject


class ProjectSection(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "project_sections"
    __table_args__ = (
        CheckConstraint("order_index >= 0", name="order_index_non_negative"),
        CheckConstraint("word_count >= 0", name="word_count_non_negative"),
        Index("ix_project_sections_project_order", "project_id", "parent_section_id", "order_index"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_sections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    section_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="CUSTOM",
        server_default="CUSTOM",
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="IDEATION",
        server_default="IDEATION",
    )
    content_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {"type": "doc", "content": [{"type": "paragraph"}]},
    )
    content_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    current_version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    guidance_checklist: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )

    project: Mapped["AcademicProject"] = relationship(back_populates="sections")
    versions: Mapped[list["SectionVersion"]] = relationship(
        back_populates="section",
        cascade="all, delete-orphan",
        order_by="SectionVersion.version_number.desc()",
    )


class SectionVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "section_versions"
    __table_args__ = (
        UniqueConstraint("section_id", "version_number", name="uq_section_versions_number"),
        CheckConstraint("version_number >= 1", name="version_number_positive"),
        CheckConstraint("word_count >= 0", name="word_count_non_negative"),
    )

    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    content_text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    change_source: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="MANUAL",
        server_default="MANUAL",
    )
    change_summary: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        index=True,
    )

    section: Mapped["ProjectSection"] = relationship(back_populates="versions")
