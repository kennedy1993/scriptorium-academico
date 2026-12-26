"""Library documents, metadata, chunks (pgvector + tsvector), references, citations, literature notes and reviews

Revision ID: 20261226_0003
Revises: 20261226_0002
Create Date: 2026-12-26 14:15:00
"""

from collections.abc import Sequence

from alembic import op
from pgvector.sqlalchemy import Vector
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261226_0003"
down_revision: str | None = "20261226_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "academic_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=120), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("file_hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=True),
        sa.Column(
            "tags",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("extracted_text", sa.Text(), server_default="", nullable=False),
        sa.Column("processing_status", sa.String(length=32), server_default="PENDING", nullable=False),
        sa.Column("processing_error", sa.Text(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("file_size_bytes > 0", name=op.f("ck_academic_documents_file_size_positive")),
        sa.ForeignKeyConstraint(["project_id"], ["academic_projects.id"], name=op.f("fk_academic_documents_project_id_academic_projects"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], name=op.f("fk_academic_documents_uploaded_by_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_academic_documents")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_academic_documents_storage_key")),
    )
    op.create_index(op.f("ix_academic_documents_project_id"), "academic_documents", ["project_id"])
    op.create_index(op.f("ix_academic_documents_file_hash_sha256"), "academic_documents", ["file_hash_sha256"])
    op.create_index(op.f("ix_academic_documents_deleted_at"), "academic_documents", ["deleted_at"])
    op.create_index("ix_academic_documents_project_category", "academic_documents", ["project_id", "category"])
    op.create_index(
        "uq_academic_documents_project_hash_active",
        "academic_documents",
        ["project_id", "file_hash_sha256"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "document_metadata",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("extracted_title", sa.String(length=500), nullable=True),
        sa.Column("authors", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("publication_year", sa.Integer(), nullable=True),
        sa.Column("journal_or_publisher", sa.String(length=255), nullable=True),
        sa.Column("doi", sa.String(length=180), nullable=True),
        sa.Column("isbn", sa.String(length=64), nullable=True),
        sa.Column("language", sa.String(length=32), nullable=True),
        sa.Column("keywords", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("abstract", sa.Text(), nullable=True),
        sa.Column("validation_status", sa.String(length=32), server_default="UNVERIFIED", nullable=False),
        sa.Column("extraction_source", sa.String(length=32), server_default="FILE_EXTRACTION", nullable=False),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["academic_documents.id"], name=op.f("fk_document_metadata_document_id_academic_documents"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_metadata")),
    )
    op.create_index(op.f("ix_document_metadata_document_id"), "document_metadata", ["document_id"], unique=True)
    op.create_index(op.f("ix_document_metadata_doi"), "document_metadata", ["doi"])

    op.create_table(
        "document_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("char_start", sa.Integer(), nullable=True),
        sa.Column("char_end", sa.Integer(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("token_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("embedding", Vector(1536), nullable=True),
        sa.Column("embedding_model", sa.String(length=120), nullable=True),
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("chunk_index >= 0", name=op.f("ck_document_chunks_chunk_index_non_negative")),
        sa.ForeignKeyConstraint(["document_id"], ["academic_documents.id"], name=op.f("fk_document_chunks_document_id_academic_documents"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["academic_projects.id"], name=op.f("fk_document_chunks_project_id_academic_projects"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunks")),
    )
    op.create_index(op.f("ix_document_chunks_document_id"), "document_chunks", ["document_id"])
    op.create_index(op.f("ix_document_chunks_project_id"), "document_chunks", ["project_id"])
    op.create_index("ix_document_chunks_project_doc", "document_chunks", ["project_id", "document_id"])
    op.create_index(
        "ix_document_chunks_search_vector",
        "document_chunks",
        ["search_vector"],
        postgresql_using="gin",
    )

    op.create_table(
        "academic_references",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reference_type", sa.String(length=32), server_default="ARTICLE", nullable=False),
        sa.Column("citation_key", sa.String(length=80), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("authors", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("publisher", sa.String(length=255), nullable=True),
        sa.Column("journal", sa.String(length=255), nullable=True),
        sa.Column("volume", sa.String(length=40), nullable=True),
        sa.Column("issue", sa.String(length=40), nullable=True),
        sa.Column("pages", sa.String(length=60), nullable=True),
        sa.Column("edition", sa.String(length=40), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("doi", sa.String(length=180), nullable=True),
        sa.Column("isbn", sa.String(length=64), nullable=True),
        sa.Column("url", sa.String(length=1000), nullable=True),
        sa.Column("access_date", sa.Date(), nullable=True),
        sa.Column("extra_fields", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.Column("is_validated", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("validation_source", sa.String(length=32), server_default="NONE", nullable=False),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["academic_documents.id"], name=op.f("fk_academic_references_document_id_academic_documents"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["academic_projects.id"], name=op.f("fk_academic_references_project_id_academic_projects"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_academic_references")),
    )
    op.create_index(op.f("ix_academic_references_project_id"), "academic_references", ["project_id"])
    op.create_index(op.f("ix_academic_references_document_id"), "academic_references", ["document_id"])
    op.create_index(op.f("ix_academic_references_deleted_at"), "academic_references", ["deleted_at"])
    op.create_index("ix_academic_references_project_year", "academic_references", ["project_id", "year"])
    op.create_index("ix_academic_references_project_doi", "academic_references", ["project_id", "doi"])

    op.create_table(
        "citations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reference_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("citation_type", sa.String(length=24), server_default="INDIRECT", nullable=False),
        sa.Column("page_reference", sa.String(length=64), nullable=True),
        sa.Column("quoted_text", sa.Text(), nullable=True),
        sa.Column("context_snippet", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["academic_projects.id"], name=op.f("fk_citations_project_id_academic_projects"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reference_id"], ["academic_references.id"], name=op.f("fk_citations_reference_id_academic_references"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["section_id"], ["project_sections.id"], name=op.f("fk_citations_section_id_project_sections"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_citations")),
    )
    op.create_index(op.f("ix_citations_project_id"), "citations", ["project_id"])
    op.create_index(op.f("ix_citations_section_id"), "citations", ["section_id"])
    op.create_index(op.f("ix_citations_reference_id"), "citations", ["reference_id"])
    op.create_index("ix_citations_project_section", "citations", ["project_id", "section_id"])

    op.create_table(
        "literature_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reference_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("bibliographic_reference", sa.Text(), nullable=True),
        sa.Column("study_objective", sa.Text(), nullable=True),
        sa.Column("research_problem", sa.Text(), nullable=True),
        sa.Column("theoretical_framework", sa.Text(), nullable=True),
        sa.Column("methodology", sa.Text(), nullable=True),
        sa.Column("main_results", sa.Text(), nullable=True),
        sa.Column("contributions", sa.Text(), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("key_concepts", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("direct_quotes", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("indirect_quotes", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("source_pages", sa.String(length=120), nullable=True),
        sa.Column("researcher_observations", sa.Text(), nullable=True),
        sa.Column("keywords", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("ai_assisted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("approval_status", sa.String(length=24), server_default="DRAFT", nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name=op.f("fk_literature_notes_created_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["document_id"], ["academic_documents.id"], name=op.f("fk_literature_notes_document_id_academic_documents"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["academic_projects.id"], name=op.f("fk_literature_notes_project_id_academic_projects"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reference_id"], ["academic_references.id"], name=op.f("fk_literature_notes_reference_id_academic_references"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_literature_notes")),
    )
    op.create_index(op.f("ix_literature_notes_project_id"), "literature_notes", ["project_id"])
    op.create_index(op.f("ix_literature_notes_document_id"), "literature_notes", ["document_id"])
    op.create_index(op.f("ix_literature_notes_reference_id"), "literature_notes", ["reference_id"])
    op.create_index(op.f("ix_literature_notes_deleted_at"), "literature_notes", ["deleted_at"])
    op.create_index("ix_literature_notes_project_status", "literature_notes", ["project_id", "approval_status"])

    op.create_table(
        "literature_reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("topic_scope", sa.Text(), nullable=True),
        sa.Column("convergences", sa.Text(), nullable=True),
        sa.Column("divergences", sa.Text(), nullable=True),
        sa.Column("identified_gaps", sa.Text(), nullable=True),
        sa.Column("synthesis", sa.Text(), nullable=True),
        sa.Column("reference_ids", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name=op.f("fk_literature_reviews_created_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["academic_projects.id"], name=op.f("fk_literature_reviews_project_id_academic_projects"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_literature_reviews")),
    )
    op.create_index(op.f("ix_literature_reviews_project_id"), "literature_reviews", ["project_id"])
    op.create_index(op.f("ix_literature_reviews_deleted_at"), "literature_reviews", ["deleted_at"])


def downgrade() -> None:
    op.drop_table("literature_reviews")
    op.drop_table("literature_notes")
    op.drop_table("citations")
    op.drop_table("academic_references")
    op.drop_table("document_chunks")
    op.drop_table("document_metadata")
    op.drop_table("academic_documents")
