export type ProviderType =
  | "OPENAI"
  | "ANTHROPIC"
  | "GEMINI"
  | "OLLAMA"
  | "OPENAI_COMPATIBLE";

export type AssistantMode =
  | "RESEARCH_ADVISOR"
  | "ACADEMIC_REVIEWER"
  | "LITERATURE_ANALYST"
  | "METHODOLOGY_ASSISTANT"
  | "READING_NOTE_ASSISTANT"
  | "REFERENCE_ASSISTANT"
  | "STRUCTURE_REVIEWER";

export const PROVIDER_TYPE_LABELS: Record<ProviderType, string> = {
  OPENAI: "OpenAI",
  ANTHROPIC: "Anthropic Claude",
  GEMINI: "Google Gemini",
  OLLAMA: "Ollama (Local)",
  OPENAI_COMPATIBLE: "API Compatível com OpenAI",
};

export const ASSISTANT_MODES: Array<{
  id: AssistantMode;
  label: string;
  description: string;
}> = [
  {
    id: "RESEARCH_ADVISOR",
    label: "1. Orientador de Pesquisa",
    description: "Estrutura problema, pergunta, objetivos, justificativa e delimitações.",
  },
  {
    id: "ACADEMIC_REVIEWER",
    label: "2. Revisor Acadêmico",
    description: "Analisa clareza, coerência, coesão, argumentação e linguagem científica.",
  },
  {
    id: "LITERATURE_ANALYST",
    label: "3. Analista de Literatura",
    description: "Compara autores, convergências, divergências e lacunas nas fontes reais.",
  },
  {
    id: "METHODOLOGY_ASSISTANT",
    label: "4. Assistente Metodológico",
    description: "Organiza abordagens e decisões metodológicas sem inventar procedimentos.",
  },
  {
    id: "READING_NOTE_ASSISTANT",
    label: "5. Assistente de Fichamentos",
    description: "Extrai e sintetiza informações dos documentos enviados preservando páginas.",
  },
  {
    id: "REFERENCE_ASSISTANT",
    label: "6. Assistente de Referências",
    description: "Verifica consistência e organização bibliográfica conforme a norma.",
  },
  {
    id: "STRUCTURE_REVIEWER",
    label: "7. Revisor de Estrutura",
    description: "Verifica se cada seção cumpre sua função acadêmica no Documento Mestre.",
  },
];

export interface AIProvider {
  id: string;
  name: string;
  provider_type: ProviderType;
  model_name: string;
  embedding_model_name: string | null;
  base_url: string | null;
  has_api_key: boolean;
  api_key_masked: string | null;
  default_params: Record<string, unknown>;
  is_active: boolean;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface AIConversation {
  id: string;
  project_id: string;
  section_id: string | null;
  assistant_mode: AssistantMode;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface RetrievedSource {
  chunk_id: string;
  document_id: string;
  filename: string;
  page_number: number | null;
  excerpt: string;
  score: number;
}

export interface StructuredAIResponse {
  summary: string;
  facts_from_sources: string[];
  interpretations: string[];
  suggestions: string[];
  limitations: string[];
  proposed_text: string | null;
}

export interface AIInteractionLog {
  id: string;
  project_id: string;
  section_id: string | null;
  message_id: string;
  provider_id: string | null;
  applied_version_id: string | null;
  provider_type: string;
  model_name: string;
  assistant_mode: AssistantMode;
  approval_status: "PENDING" | "APPROVED" | "EDITED_AND_APPROVED" | "REJECTED";
  researcher_feedback: string | null;
  decided_at: string | null;
  created_at: string;
}

export interface AIMessage {
  id: string;
  conversation_id: string;
  role: "USER" | "ASSISTANT" | "SYSTEM";
  content: string;
  structured_response: StructuredAIResponse | null;
  retrieved_sources: RetrievedSource[];
  input_tokens: number | null;
  output_tokens: number | null;
  latency_ms: number | null;
  created_at: string;
  interaction_log: AIInteractionLog | null;
}
