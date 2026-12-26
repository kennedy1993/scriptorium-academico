"""Exported documents table for DOCX and PDF generation history

Revision ID: 20261226_0005
Revises: 20261226_0004
Create Date: 2026-12-26 15:25:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261226_0005"
down_revision: str | None = "20261226_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "exported_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("export_format", sa.String(length=16), nullable=False),
        sa.Column("citation_style", sa.String(length=32), nullable=False),
        sa.Column(
            "template_snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(length=24), server_default="COMPLETED", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name=op.f("fk_exported_documents_created_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["academic_projects.id"],
            name=op.f("fk_exported_documents_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exported_documents")),
    )
    op.create_index(op.f("ix_exported_documents_project_id"), "exported_documents", ["project_id"])
    op.create_index(op.f("ix_exported_documents_created_at"), "exported_documents", ["created_at"])


def downgrade() -> None:
    op.drop_table("exported_documents")
