import { apiRequest } from "@/services/api";
import type {
  AIConversation,
  AIInteractionLog,
  AIMessage,
  AIProvider,
  AssistantMode,
  ProviderType,
} from "@/types/ai";
import type { MessageResponse } from "@/types/auth";
import type { LiteratureNote } from "@/types/library";

export const aiService = {
  // Provedores
  listProviders() {
    return apiRequest<AIProvider[]>("/ai/providers");
  },

  listOllamaModels(baseUrl?: string) {
    const qs = baseUrl ? `?base_url=${encodeURIComponent(baseUrl)}` : "";
    return apiRequest<Array<{ name: string; size_bytes: number }>>(
      `/ai/providers/ollama/models${qs}`
    );
  },

  createProvider(payload: {
    name: string;
    provider_type: ProviderType;
    model_name: string;
    embedding_model_name?: string;
    base_url?: string;
    api_key?: string;
    is_default?: boolean;
  }) {
    return apiRequest<AIProvider>("/ai/providers", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateProvider(
    providerId: string,
    payload: Partial<{
      name: string;
      model_name: string;
      embedding_model_name: string;
      base_url: string;
      api_key: string;
      is_default: boolean;
      is_active: boolean;
    }>
  ) {
    return apiRequest<AIProvider>(`/ai/providers/${providerId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  testProvider(providerId: string) {
    return apiRequest<{ ok: boolean; message: string }>(
      `/ai/providers/${providerId}/test`,
      { method: "POST" }
    );
  },

  deleteProvider(providerId: string) {
    return apiRequest<MessageResponse>(`/ai/providers/${providerId}`, {
      method: "DELETE",
    });
  },

  // RAG e Assistente por Projeto
  indexProjectDocuments(
    projectId: string,
    payload?: { provider_id?: string | null; reindex_all?: boolean }
  ) {
    return apiRequest<{
      indexed_chunks: number;
      skipped_chunks: number;
      embedding_model: string | null;
      message: string;
    }>(`/projects/${projectId}/ai/index-documents`, {
      method: "POST",
      body: JSON.stringify(payload || {}),
    });
  },

  listConversations(projectId: string) {
    return apiRequest<AIConversation[]>(`/projects/${projectId}/ai/conversations`);
  },

  createConversation(
    projectId: string,
    payload: {
      title: string;
      assistant_mode: AssistantMode;
      section_id?: string | null;
    }
  ) {
    return apiRequest<AIConversation>(`/projects/${projectId}/ai/conversations`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteConversation(projectId: string, conversationId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/ai/conversations/${conversationId}`,
      { method: "DELETE" }
    );
  },

  listMessages(projectId: string, conversationId: string) {
    return apiRequest<AIMessage[]>(
      `/projects/${projectId}/ai/conversations/${conversationId}/messages`
    );
  },

  sendMessage(
    projectId: string,
    conversationId: string,
    payload: {
      content: string;
      provider_id?: string | null;
      section_id?: string | null;
      use_rag?: boolean;
    }
  ) {
    return apiRequest<AIMessage>(
      `/projects/${projectId}/ai/conversations/${conversationId}/messages`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  listInteractions(projectId: string) {
    return apiRequest<AIInteractionLog[]>(`/projects/${projectId}/ai/interactions`);
  },

  decideInteraction(
    projectId: string,
    interactionId: string,
    payload: {
      decision: "APPROVED" | "EDITED_AND_APPROVED" | "REJECTED";
      researcher_feedback?: string;
      target_section_id?: string | null;
      approved_text?: string;
      insertion_mode?: "APPEND" | "REPLACE";
    }
  ) {
    return apiRequest<AIInteractionLog>(
      `/projects/${projectId}/ai/interactions/${interactionId}/decision`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  assistLiteratureNote(
    projectId: string,
    payload: { document_id: string; provider_id?: string | null; title?: string }
  ) {
    return apiRequest<LiteratureNote>(
      `/projects/${projectId}/ai/assist-literature-note`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },
};
