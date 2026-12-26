"""Academic management: projects, settings, sections, versions, methodology, objectives, tasks and notes

Revision ID: 20261226_0002
Revises: 20261226_0001
Create Date: 2026-12-26 13:30:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261226_0002"
down_revision: str | None = "20261226_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "academic_projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("theme", sa.String(length=255), nullable=True),
        sa.Column("knowledge_area", sa.String(length=180), nullable=True),
        sa.Column(
            "work_type",
            sa.String(length=40),
            server_default="SCIENTIFIC_ARTICLE",
            nullable=False,
        ),
        sa.Column("institution", sa.String(length=255), nullable=True),
        sa.Column("course", sa.String(length=255), nullable=True),
        sa.Column("advisor_name", sa.String(length=180), nullable=True),
        sa.Column("research_problem", sa.Text(), nullable=True),
        sa.Column("research_question", sa.Text(), nullable=True),
        sa.Column("general_objective", sa.Text(), nullable=True),
        sa.Column("justification", sa.Text(), nullable=True),
        sa.Column("methodology_summary", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("deadline_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="PLANNING", nullable=False),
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
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_academic_projects_owner_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_academic_projects")),
    )
    op.create_index(op.f("ix_academic_projects_owner_id"), "academic_projects", ["owner_id"])
    op.create_index(op.f("ix_academic_projects_deleted_at"), "academic_projects", ["deleted_at"])
    op.create_index(
        "ix_academic_projects_owner_status",
        "academic_projects",
        ["owner_id", "status"],
    )
    op.create_index(
        "ix_academic_projects_owner_deleted",
        "academic_projects",
        ["owner_id", "deleted_at"],
    )

    op.create_foreign_key(
        op.f("fk_audit_logs_project_id_academic_projects"),
        "audit_logs",
        "academic_projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "project_settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("citation_style", sa.String(length=32), server_default="ABNT", nullable=False),
        sa.Column(
            "citation_style_overrides",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "section_guidelines_config",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "export_template_config",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("target_word_count", sa.Integer(), nullable=True),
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
            name=op.f("fk_project_settings_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project_settings")),
    )
    op.create_index(
        op.f("ix_project_settings_project_id"),
        "project_settings",
        ["project_id"],
        unique=True,
    )

    op.create_table(
        "project_sections",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("parent_section_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("section_type", sa.String(length=40), server_default="CUSTOM", nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("order_index", sa.Integer(), server_default="0", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="IDEATION", nullable=False),
        sa.Column(
            "content_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("content_text", sa.Text(), server_default="", nullable=False),
        sa.Column("word_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("current_version_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "guidance_checklist",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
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
        sa.CheckConstraint("order_index >= 0", name=op.f("ck_project_sections_order_index_non_negative")),
        sa.CheckConstraint("word_count >= 0", name=op.f("ck_project_sections_word_count_non_negative")),
        sa.ForeignKeyConstraint(
            ["parent_section_id"],
            ["project_sections.id"],
            name=op.f("fk_project_sections_parent_section_id_project_sections"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["academic_projects.id"],
            name=op.f("fk_project_sections_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project_sections")),
    )
    op.create_index(op.f("ix_project_sections_project_id"), "project_sections", ["project_id"])
    op.create_index(
        op.f("ix_project_sections_parent_section_id"),
        "project_sections",
        ["parent_section_id"],
    )
    op.create_index(op.f("ix_project_sections_deleted_at"), "project_sections", ["deleted_at"])
    op.create_index(
        "ix_project_sections_project_order",
        "project_sections",
        ["project_id", "parent_section_id", "order_index"],
    )

    op.create_table(
        "section_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("content_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("content_text", sa.Text(), server_default="", nullable=False),
        sa.Column("word_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("change_source", sa.String(length=32), server_default="MANUAL", nullable=False),
        sa.Column("change_summary", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("version_number >= 1", name=op.f("ck_section_versions_version_number_positive")),
        sa.CheckConstraint("word_count >= 0", name=op.f("ck_section_versions_word_count_non_negative")),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name=op.f("fk_section_versions_created_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["section_id"],
            ["project_sections.id"],
            name=op.f("fk_section_versions_section_id_project_sections"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_section_versions")),
        sa.UniqueConstraint("section_id", "version_number", name="uq_section_versions_number"),
    )
    op.create_index(op.f("ix_section_versions_section_id"), "section_versions", ["section_id"])
    op.create_index(op.f("ix_section_versions_created_at"), "section_versions", ["created_at"])

    op.create_table(
        "research_methodologies",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("general_overview", sa.Text(), nullable=True),
        sa.Column("epistemological_orientation", sa.String(length=180), nullable=True),
        sa.Column("research_approach", sa.String(length=120), nullable=True),
        sa.Column("research_strategy", sa.String(length=180), nullable=True),
        sa.Column("empirical_context", sa.Text(), nullable=True),
        sa.Column("data_collection_techniques", sa.Text(), nullable=True),
        sa.Column("generated_data_description", sa.Text(), nullable=True),
        sa.Column("data_analysis_procedures", sa.Text(), nullable=True),
        sa.Column(
            "methodological_decisions",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("ethical_considerations", sa.Text(), nullable=True),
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
            name=op.f("fk_research_methodologies_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_research_methodologies")),
    )
    op.create_index(
        op.f("ix_research_methodologies_project_id"),
        "research_methodologies",
        ["project_id"],
        unique=True,
    )

    op.create_table(
        "research_objectives",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_type", sa.String(length=20), server_default="SPECIFIC", nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), server_default="0", nullable=False),
        sa.Column("status", sa.String(length=24), server_default="PENDING", nullable=False),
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
        sa.CheckConstraint("order_index >= 0", name=op.f("ck_research_objectives_order_index_non_negative")),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["academic_projects.id"],
            name=op.f("fk_research_objectives_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_research_objectives")),
    )
    op.create_index(op.f("ix_research_objectives_project_id"), "research_objectives", ["project_id"])

    op.create_table(
        "research_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=20), server_default="MEDIUM", nullable=False),
        sa.Column("status", sa.String(length=24), server_default="TODO", nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
            name=op.f("fk_research_tasks_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["section_id"],
            ["project_sections.id"],
            name=op.f("fk_research_tasks_section_id_project_sections"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_research_tasks")),
    )
    op.create_index(op.f("ix_research_tasks_project_id"), "research_tasks", ["project_id"])
    op.create_index(op.f("ix_research_tasks_section_id"), "research_tasks", ["section_id"])
    op.create_index(op.f("ix_research_tasks_due_date"), "research_tasks", ["due_date"])
    op.create_index(op.f("ix_research_tasks_deleted_at"), "research_tasks", ["deleted_at"])
    op.create_index(
        "ix_research_tasks_project_status_due",
        "research_tasks",
        ["project_id", "status", "due_date"],
    )

    op.create_table(
        "research_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("note_type", sa.String(length=32), server_default="IDEA", nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "tags",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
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
            ["author_id"],
            ["users.id"],
            name=op.f("fk_research_notes_author_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["academic_projects.id"],
            name=op.f("fk_research_notes_project_id_academic_projects"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["section_id"],
            ["project_sections.id"],
            name=op.f("fk_research_notes_section_id_project_sections"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_research_notes")),
    )
    op.create_index(op.f("ix_research_notes_project_id"), "research_notes", ["project_id"])
    op.create_index(op.f("ix_research_notes_section_id"), "research_notes", ["section_id"])
    op.create_index(op.f("ix_research_notes_author_id"), "research_notes", ["author_id"])
    op.create_index(op.f("ix_research_notes_deleted_at"), "research_notes", ["deleted_at"])
    op.create_index(
        "ix_research_notes_project_section",
        "research_notes",
        ["project_id", "section_id"],
    )


def downgrade() -> None:
    op.drop_table("research_notes")
    op.drop_table("research_tasks")
    op.drop_table("research_objectives")
    op.drop_table("research_methodologies")
    op.drop_table("section_versions")
    op.drop_table("project_sections")
    op.drop_table("project_settings")
    op.drop_constraint(
        op.f("fk_audit_logs_project_id_academic_projects"),
        "audit_logs",
        type_="foreignkey",
    )
    op.drop_table("academic_projects")
