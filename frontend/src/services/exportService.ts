import { apiRequest, getAccessToken } from "@/services/api";
import type { MessageResponse } from "@/types/auth";

const API_BASE_URL =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8020/api/v1";

export interface CitationItem {
  id: string;
  project_id: string;
  section_id: string;
  reference_id: string;
  citation_type: "DIRECT" | "INDIRECT" | "APUD";
  page_reference: string | null;
  quoted_text: string | null;
  formatted_in_text: string;
  created_at: string;
}

export interface BibliographyEntry {
  reference_id: string;
  title: string;
  is_validated: boolean;
  citations_count: number;
  missing_required_fields: string[];
  formatted_in_text: string;
  formatted_reference: string;
}

export interface BibliographyReport {
  citation_style: string;
  total_references: number;
  cited_count: number;
  unused_count: number;
  unvalidated_count: number;
  entries: BibliographyEntry[];
  unused_reference_ids: string[];
  unvalidated_reference_ids: string[];
}

export interface ExportTemplatePayload {
  include_cover: boolean;
  include_title_page: boolean;
  include_toc: boolean;
  include_page_numbers: boolean;
  include_references: boolean;
  include_ai_transparency_appendix: boolean;
  citation_style: "ABNT" | "APA" | "IEEE" | "VANCOUVER";
  font_family: string;
  font_size_pt: number;
  line_spacing: number;
  margins_cm: { top: number; left: number; bottom: number; right: number };
  city: string;
}

export interface ExportRecord {
  id: string;
  project_id: string;
  export_format: "DOCX" | "PDF";
  citation_style: string;
  template_snapshot: Record<string, unknown>;
  filename: string;
  file_size_bytes: number | null;
  status: string;
  error_message: string | null;
  created_at: string;
}

export const exportService = {
  listCitations(projectId: string, sectionId?: string) {
    const qs = sectionId ? `?section_id=${sectionId}` : "";
    return apiRequest<CitationItem[]>(`/projects/${projectId}/citations${qs}`);
  },

  createCitation(
    projectId: string,
    payload: {
      section_id: string;
      reference_id: string;
      citation_type: "DIRECT" | "INDIRECT" | "APUD";
      page_reference?: string;
      quoted_text?: string;
    }
  ) {
    return apiRequest<CitationItem>(`/projects/${projectId}/citations`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteCitation(projectId: string, citationId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/citations/${citationId}`,
      { method: "DELETE" }
    );
  },

  getBibliographyReport(projectId: string, style?: string) {
    const qs = style ? `?style=${encodeURIComponent(style)}` : "";
    return apiRequest<BibliographyReport>(
      `/projects/${projectId}/references/bibliography${qs}`
    );
  },

  async downloadBibtex(projectId: string): Promise<Blob> {
    const token = getAccessToken();
    const res = await fetch(
      `${API_BASE_URL}/projects/${projectId}/references/export-bibtex`,
      {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) throw new Error("Não foi possível exportar BibTeX.");
    return res.blob();
  },

  listExports(projectId: string) {
    return apiRequest<ExportRecord[]>(`/projects/${projectId}/exports`);
  },

  createExport(
    projectId: string,
    payload: {
      export_format: "DOCX" | "PDF";
      template: ExportTemplatePayload;
    }
  ) {
    return apiRequest<ExportRecord>(`/projects/${projectId}/exports`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async downloadExport(projectId: string, exportId: string): Promise<Blob> {
    const token = getAccessToken();
    const res = await fetch(
      `${API_BASE_URL}/projects/${projectId}/exports/${exportId}/download`,
      {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) throw new Error("Não foi possível baixar o arquivo exportado.");
    return res.blob();
  },

  deleteExport(projectId: string, exportId: string) {
    return apiRequest<MessageResponse>(`/projects/${projectId}/exports/${exportId}`, {
      method: "DELETE",
    });
  },
};
