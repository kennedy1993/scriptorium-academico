export type ValidationStatus = "UNVERIFIED" | "VERIFIED_USER" | "VERIFIED_EXTERNAL";
export type ReferenceType =
  | "ARTICLE"
  | "BOOK"
  | "BOOK_CHAPTER"
  | "THESIS"
  | "DISSERTATION"
  | "CONFERENCE"
  | "REPORT"
  | "WEBSITE"
  | "OTHER";

export const REFERENCE_TYPE_LABELS: Record<ReferenceType, string> = {
  ARTICLE: "Artigo científico",
  BOOK: "Livro",
  BOOK_CHAPTER: "Capítulo de livro",
  THESIS: "Tese",
  DISSERTATION: "Dissertação",
  CONFERENCE: "Evento / Anais",
  REPORT: "Relatório técnico",
  WEBSITE: "Site / Documento eletrônico",
  OTHER: "Outro",
};

export interface DocumentMetadata {
  id: string;
  document_id: string;
  extracted_title: string | null;
  authors: string[];
  publication_year: number | null;
  journal_or_publisher: string | null;
  doi: string | null;
  isbn: string | null;
  language: string | null;
  keywords: string[];
  abstract: string | null;
  validation_status: ValidationStatus;
  extraction_source: string;
  validated_at: string | null;
}

export interface AcademicDocument {
  id: string;
  project_id: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  file_hash_sha256: string;
  category: string | null;
  tags: string[];
  page_count: number | null;
  processing_status: string;
  processing_error: string | null;
  created_at: string;
  updated_at: string;
  doc_metadata: DocumentMetadata | null;
  chunks_count: number;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  chunk_index: number;
  page_number: number | null;
  char_start: number | null;
  char_end: number | null;
  content: string;
  token_count: number;
}

export interface DirectQuote {
  quote: string;
  page_number: number | null;
  chunk_id?: string | null;
}

export interface IndirectQuote {
  paraphrase: string;
  page_number: number | null;
}

export interface LiteratureNote {
  id: string;
  project_id: string;
  document_id: string | null;
  reference_id: string | null;
  title: string;
  bibliographic_reference: string | null;
  study_objective: string | null;
  research_problem: string | null;
  theoretical_framework: string | null;
  methodology: string | null;
  main_results: string | null;
  contributions: string | null;
  limitations: string | null;
  key_concepts: string[];
  direct_quotes: DirectQuote[];
  indirect_quotes: IndirectQuote[];
  source_pages: string | null;
  researcher_observations: string | null;
  keywords: string[];
  ai_assisted: boolean;
  approval_status: "DRAFT" | "DRAFT_AI" | "APPROVED";
  approved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LiteratureReview {
  id: string;
  project_id: string;
  title: string;
  topic_scope: string | null;
  convergences: string | null;
  divergences: string | null;
  identified_gaps: string | null;
  synthesis: string | null;
  reference_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface AcademicReference {
  id: string;
  project_id: string;
  document_id: string | null;
  reference_type: ReferenceType;
  citation_key: string | null;
  title: string;
  authors: string[];
  year: number | null;
  publisher: string | null;
  journal: string | null;
  volume: string | null;
  issue: string | null;
  pages: string | null;
  edition: string | null;
  city: string | null;
  doi: string | null;
  isbn: string | null;
  url: string | null;
  access_date: string | null;
  is_validated: boolean;
  validation_source: string;
  validated_at: string | null;
  created_at: string;
  updated_at: string;
  missing_required_fields: string[];
  citations_count: number;
}
