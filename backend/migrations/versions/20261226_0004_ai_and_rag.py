"""AI providers, conversations, messages, interaction logs and pgvector HNSW index

Revision ID: 20261226_0004
Revises: 20261226_0003
Create Date: 2026-12-26 15:15:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261226_0004"
down_revision: str | None = "20261226_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("provider_type", sa.String(length=32), nullable=False),
        sa.Column("model_name", sa.String(length=160), nullable=False),
        sa.Column("embedding_model_name", sa.String(length=160), nullable=True),
        sa.Column("base_url", sa.String(length=512), nullable=True),
        sa.Column("api_key_encrypted", sa.Text(), nullable=True),
        sa.Column(
            "default_params",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_ai_providers_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_providers")),
    )
    op.create_index(op.f("ix_ai_providers_user_id"), "ai_providers", ["user_id"])
    op.create_index("ix_ai_providers_user_default", "ai_providers", ["user_id", "is_default"])

    op.add_column(
        "project_settings",
        sa.Column("default_ai_provider_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_project_settings_default_ai_provider_id_ai_providers"),
        "project_settings",
        "ai_providers",
        ["default_ai_provider_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "ai_conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "assistant_mode",
            sa.String(length=40),
            server_default="RESEARCH_ADVISOR",
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["academic_projects.id"],
            name=op.f("fk_ai_conversations_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["section_id"],
            ["project_sections.id"],
            name=op.f("fk_ai_conversations_section_id_project_sections"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_ai_conversations_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_conversations")),
    )
    op.create_index(op.f("ix_ai_conversations_project_id"), "ai_conversations", ["project_id"])
    op.create_index(op.f("ix_ai_conversations_section_id"), "ai_conversations", ["section_id"])
    op.create_index(op.f("ix_ai_conversations_user_id"), "ai_conversations", ["user_id"])
    op.create_index(op.f("ix_ai_conversations_deleted_at"), "ai_conversations", ["deleted_at"])
    op.create_index(
        "ix_ai_conversations_project_mode",
        "ai_conversations",
        ["project_id", "assistant_mode"],
    )

    op.create_table(
        "ai_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("structured_response", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "retrieved_sources",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["ai_conversations.id"],
            name=op.f("fk_ai_messages_conversation_id_ai_conversations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_messages")),
    )
    op.create_index(op.f("ix_ai_messages_conversation_id"), "ai_messages", ["conversation_id"])
    op.create_index(op.f("ix_ai_messages_created_at"), "ai_messages", ["created_at"])

    op.create_table(
        "ai_interaction_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("message_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("applied_version_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("provider_type", sa.String(length=32), nullable=False),
        sa.Column("model_name", sa.String(length=160), nullable=False),
        sa.Column("assistant_mode", sa.String(length=40), nullable=False),
        sa.Column(
            "approval_status",
            sa.String(length=24),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("researcher_feedback", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["applied_version_id"],
            ["section_versions.id"],
            name=op.f("fk_ai_interaction_logs_applied_version_id_section_versions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["ai_messages.id"],
            name=op.f("fk_ai_interaction_logs_message_id_ai_messages"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["academic_projects.id"],
            name=op.f("fk_ai_interaction_logs_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["provider_id"],
            ["ai_providers.id"],
            name=op.f("fk_ai_interaction_logs_provider_id_ai_providers"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["section_id"],
            ["project_sections.id"],
            name=op.f("fk_ai_interaction_logs_section_id_project_sections"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_ai_interaction_logs_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_interaction_logs")),
    )
    op.create_index(op.f("ix_ai_interaction_logs_user_id"), "ai_interaction_logs", ["user_id"])
    op.create_index(op.f("ix_ai_interaction_logs_project_id"), "ai_interaction_logs", ["project_id"])
    op.create_index(
        op.f("ix_ai_interaction_logs_message_id"),
        "ai_interaction_logs",
        ["message_id"],
        unique=True,
    )
    op.create_index(op.f("ix_ai_interaction_logs_created_at"), "ai_interaction_logs", ["created_at"])
    op.create_index(
        "ix_ai_interaction_logs_project_status",
        "ai_interaction_logs",
        ["project_id", "approval_status"],
    )

    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_document_chunks_embedding_hnsw "
        "ON document_chunks USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw")
    op.drop_table("ai_interaction_logs")
    op.drop_table("ai_messages")
    op.drop_table("ai_conversations")
    op.drop_constraint(
        op.f("fk_project_settings_default_ai_provider_id_ai_providers"),
        "project_settings",
        type_="foreignkey",
    )
    op.drop_column("project_settings", "default_ai_provider_id")
    op.drop_table("ai_providers")
