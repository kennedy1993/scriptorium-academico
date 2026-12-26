import { apiRequest, getAccessToken } from "@/services/api";
import type { MessageResponse } from "@/types/auth";
import type {
  AcademicDocument,
  AcademicReference,
  DirectQuote,
  DocumentChunk,
  IndirectQuote,
  LiteratureNote,
  LiteratureReview,
  ReferenceType,
} from "@/types/library";

const API_BASE_URL =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8020/api/v1";

export const libraryService = {
  // Documentos da Biblioteca
  listDocuments(
    projectId: string,
    params?: { search?: string; category?: string; author?: string; keyword?: string }
  ) {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    if (params?.category) query.set("category", params.category);
    if (params?.author) query.set("author", params.author);
    if (params?.keyword) query.set("keyword", params.keyword);
    const qs = query.toString() ? `?${query.toString()}` : "";
    return apiRequest<AcademicDocument[]>(`/projects/${projectId}/documents${qs}`);
  },

  uploadDocument(
    projectId: string,
    payload: { file: File; category?: string; tags?: string }
  ) {
    const form = new FormData();
    form.append("file", payload.file);
    if (payload.category) form.append("category", payload.category);
    if (payload.tags) form.append("tags", payload.tags);
    return apiRequest<AcademicDocument>(`/projects/${projectId}/documents`, {
      method: "POST",
      body: form,
    });
  },

  updateDocument(
    projectId: string,
    documentId: string,
    payload: {
      category?: string;
      tags?: string[];
      doc_metadata?: {
        extracted_title?: string;
        authors?: string[];
        publication_year?: number | null;
        journal_or_publisher?: string;
        doi?: string;
        isbn?: string;
        keywords?: string[];
        abstract?: string;
        mark_verified?: boolean;
      };
    }
  ) {
    return apiRequest<AcademicDocument>(
      `/projects/${projectId}/documents/${documentId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      }
    );
  },

  listChunks(projectId: string, documentId: string) {
    return apiRequest<DocumentChunk[]>(
      `/projects/${projectId}/documents/${documentId}/chunks`
    );
  },

  async fetchFileBlob(
    projectId: string,
    documentId: string,
    inline = false
  ): Promise<Blob> {
    const token = getAccessToken();
    const response = await fetch(
      `${API_BASE_URL}/projects/${projectId}/documents/${documentId}/file?inline=${inline}`,
      {
        method: "GET",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!response.ok) {
      throw new Error("Não foi possível carregar o arquivo do documento.");
    }
    return response.blob();
  },

  createReferenceFromDocument(projectId: string, documentId: string) {
    return apiRequest<AcademicReference>(
      `/projects/${projectId}/documents/${documentId}/create-reference`,
      { method: "POST" }
    );
  },

  deleteDocument(projectId: string, documentId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/documents/${documentId}`,
      { method: "DELETE" }
    );
  },

  // Fichamentos
  listLiteratureNotes(projectId: string, search?: string) {
    const qs = search ? `?search=${encodeURIComponent(search)}` : "";
    return apiRequest<LiteratureNote[]>(
      `/projects/${projectId}/literature-notes${qs}`
    );
  },

  createLiteratureNote(
    projectId: string,
    payload: {
      document_id?: string | null;
      reference_id?: string | null;
      title: string;
      bibliographic_reference?: string;
      study_objective?: string;
      research_problem?: string;
      theoretical_framework?: string;
      methodology?: string;
      main_results?: string;
      contributions?: string;
      limitations?: string;
      key_concepts?: string[];
      direct_quotes?: DirectQuote[];
      indirect_quotes?: IndirectQuote[];
      source_pages?: string;
      researcher_observations?: string;
      keywords?: string[];
    }
  ) {
    return apiRequest<LiteratureNote>(`/projects/${projectId}/literature-notes`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateLiteratureNote(
    projectId: string,
    noteId: string,
    payload: Partial<Omit<LiteratureNote, "id" | "project_id" | "created_at" | "updated_at">>
  ) {
    return apiRequest<LiteratureNote>(
      `/projects/${projectId}/literature-notes/${noteId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      }
    );
  },

  approveLiteratureNote(projectId: string, noteId: string) {
    return apiRequest<LiteratureNote>(
      `/projects/${projectId}/literature-notes/${noteId}/approve`,
      { method: "POST" }
    );
  },

  deleteLiteratureNote(projectId: string, noteId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/literature-notes/${noteId}`,
      { method: "DELETE" }
    );
  },

  // Revisoes de Literatura
  listLiteratureReviews(projectId: string) {
    return apiRequest<LiteratureReview[]>(
      `/projects/${projectId}/literature-reviews`
    );
  },

  createLiteratureReview(
    projectId: string,
    payload: {
      title: string;
      topic_scope?: string;
      convergences?: string;
      divergences?: string;
      identified_gaps?: string;
      synthesis?: string;
    }
  ) {
    return apiRequest<LiteratureReview>(
      `/projects/${projectId}/literature-reviews`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  deleteLiteratureReview(projectId: string, reviewId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/literature-reviews/${reviewId}`,
      { method: "DELETE" }
    );
  },

  // Referencias
  listReferences(projectId: string, search?: string) {
    const qs = search ? `?search=${encodeURIComponent(search)}` : "";
    return apiRequest<AcademicReference[]>(
      `/projects/${projectId}/references${qs}`
    );
  },

  createReference(
    projectId: string,
    payload: {
      document_id?: string | null;
      reference_type: ReferenceType;
      title: string;
      authors: string[];
      year?: number | null;
      publisher?: string;
      journal?: string;
      volume?: string;
      issue?: string;
      pages?: string;
      city?: string;
      doi?: string;
      isbn?: string;
      url?: string;
      access_date?: string | null;
      is_validated?: boolean;
    }
  ) {
    return apiRequest<AcademicReference>(`/projects/${projectId}/references`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  validateReference(projectId: string, referenceId: string) {
    return apiRequest<AcademicReference>(
      `/projects/${projectId}/references/${referenceId}/validate`,
      { method: "POST" }
    );
  },

  deleteReference(projectId: string, referenceId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/references/${referenceId}`,
      { method: "DELETE" }
    );
  },
};
