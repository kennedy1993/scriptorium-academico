export type WorkType =
  | "ACADEMIC_WORK"
  | "RESEARCH_PROJECT"
  | "SCIENTIFIC_ARTICLE"
  | "TCC"
  | "DISSERTATION"
  | "THESIS"
  | "TECHNICAL_REPORT";

export type ProjectStatus =
  | "PLANNING"
  | "IN_PROGRESS"
  | "REVIEW"
  | "COMPLETED"
  | "ARCHIVED";

export type SectionType =
  | "INTRODUCTION"
  | "THEORETICAL_FRAMEWORK"
  | "METHODOLOGY"
  | "RESULTS_ANALYSIS"
  | "DISCUSSION"
  | "CONCLUSION"
  | "REFERENCES"
  | "CUSTOM";

export type SectionStatus = "IDEATION" | "DRAFT" | "IN_REVIEW" | "REVISED" | "FINAL";

export type NoteType =
  | "IDEA"
  | "ANNOTATION"
  | "ARGUMENT"
  | "SOURCE_EXCERPT"
  | "AUTHOR_RELATION"
  | "RESEARCH_DECISION";

export type TaskPriority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";
export type TaskStatus = "TODO" | "IN_PROGRESS" | "DONE";
export type ObjectiveStatus = "PENDING" | "IN_PROGRESS" | "ACHIEVED";

export const WORK_TYPE_LABELS: Record<WorkType, string> = {
  ACADEMIC_WORK: "Trabalho Acadêmico",
  RESEARCH_PROJECT: "Projeto de Pesquisa",
  SCIENTIFIC_ARTICLE: "Artigo Científico",
  TCC: "TCC",
  DISSERTATION: "Dissertação",
  THESIS: "Tese",
  TECHNICAL_REPORT: "Relatório Técnico-Científico",
};

export const PROJECT_STATUS_LABELS: Record<ProjectStatus, string> = {
  PLANNING: "Planejamento",
  IN_PROGRESS: "Em andamento",
  REVIEW: "Em revisão",
  COMPLETED: "Concluído",
  ARCHIVED: "Arquivado",
};

export const SECTION_STATUS_LABELS: Record<SectionStatus, string> = {
  IDEATION: "Ideação",
  DRAFT: "Rascunho",
  IN_REVIEW: "Em revisão",
  REVISED: "Revisado",
  FINAL: "Finalizado",
};

export const NOTE_TYPE_LABELS: Record<NoteType, string> = {
  IDEA: "Ideia",
  ANNOTATION: "Anotação",
  ARGUMENT: "Argumento",
  SOURCE_EXCERPT: "Trecho de Fonte",
  AUTHOR_RELATION: "Relação entre Autores",
  RESEARCH_DECISION: "Decisão de Pesquisa",
};

export const TASK_PRIORITY_LABELS: Record<TaskPriority, string> = {
  LOW: "Baixa",
  MEDIUM: "Média",
  HIGH: "Alta",
  URGENT: "Urgente",
};

export const TASK_STATUS_LABELS: Record<TaskStatus, string> = {
  TODO: "A fazer",
  IN_PROGRESS: "Em progresso",
  DONE: "Concluída",
};

export const ACTIVITY_ACTION_LABELS: Record<string, string> = {
  USER_REGISTERED: "Conta criada",
  USER_LOGIN: "Novo acesso realizado",
  USER_PROFILE_UPDATED: "Perfil atualizado",
  PROJECT_CREATED: "Projeto acadêmico criado",
  PROJECT_UPDATED: "Projeto atualizado",
  PROJECT_DELETED: "Projeto arquivado",
  PROJECT_SETTINGS_UPDATED: "Configurações do projeto atualizadas",
  METHODOLOGY_UPDATED: "Metodologia atualizada",
  METHODOLOGICAL_DECISION_RECORDED: "Decisão metodológica registrada",
  OBJECTIVE_CREATED: "Objetivo adicionado",
  TASK_CREATED: "Tarefa criada",
  TASK_UPDATED: "Tarefa atualizada",
  SECTION_CREATED: "Seção criada no Documento Mestre",
  SECTION_VERSION_SAVED: "Nova versão salva no Documento Mestre",
  SECTION_VERSION_RESTORED: "Versão restaurada no Documento Mestre",
  SECTIONS_REORDERED: "Estrutura de seções reorganizada",
  NOTE_CREATED: "Nota de pesquisa registrada",
};

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProjectSettings {
  id: string;
  project_id: string;
  citation_style: "ABNT" | "APA" | "IEEE" | "VANCOUVER";
  citation_style_overrides: Record<string, unknown>;
  section_guidelines_config: Record<string, unknown>;
  export_template_config: Record<string, unknown>;
  target_word_count: number | null;
}

export interface AcademicProject {
  id: string;
  owner_id: string;
  title: string;
  theme: string | null;
  knowledge_area: string | null;
  work_type: WorkType;
  institution: string | null;
  course: string | null;
  advisor_name: string | null;
  research_problem: string | null;
  research_question: string | null;
  general_objective: string | null;
  justification: string | null;
  methodology_summary: string | null;
  start_date: string | null;
  deadline_date: string | null;
  status: ProjectStatus;
  created_at: string;
  updated_at: string;
  settings: ProjectSettings | null;
}

export interface ProjectListItem {
  id: string;
  title: string;
  theme: string | null;
  work_type: WorkType;
  institution: string | null;
  status: ProjectStatus;
  deadline_date: string | null;
  updated_at: string;
  word_count: number;
  progress_percent: number;
  sections_count: number;
  pending_tasks_count: number;
}

export interface MethodologicalDecision {
  id: string;
  decision: string;
  rationale: string;
  decided_at: string;
}

export interface ResearchMethodology {
  id: string;
  project_id: string;
  general_overview: string | null;
  epistemological_orientation: string | null;
  research_approach: string | null;
  research_strategy: string | null;
  empirical_context: string | null;
  data_collection_techniques: string | null;
  generated_data_description: string | null;
  data_analysis_procedures: string | null;
  methodological_decisions: MethodologicalDecision[];
  ethical_considerations: string | null;
  updated_at: string;
}

export interface ResearchObjective {
  id: string;
  project_id: string;
  objective_type: "GENERAL" | "SPECIFIC";
  description: string;
  order_index: number;
  status: ObjectiveStatus;
  created_at: string;
  updated_at: string;
}

export interface ResearchTask {
  id: string;
  project_id: string;
  section_id: string | null;
  title: string;
  description: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  due_date: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface GuidanceItem {
  id: string;
  label: string;
  description: string;
  completed: boolean;
  custom: boolean;
}

export interface SectionSummary {
  id: string;
  project_id: string;
  parent_section_id: string | null;
  section_type: SectionType;
  title: string;
  order_index: number;
  status: SectionStatus;
  word_count: number;
  current_version_number: number;
  updated_at: string;
}

export interface ProjectSection extends SectionSummary {
  content_json: Record<string, unknown>;
  content_text: string;
  guidance_checklist: GuidanceItem[];
  created_at: string;
}

export interface SectionVersion {
  id: string;
  section_id: string;
  created_by: string | null;
  version_number: number;
  content_json: Record<string, unknown>;
  content_text: string;
  word_count: number;
  change_source: string;
  change_summary: string | null;
  created_at: string;
}

export interface SectionVersionDiff {
  from_version: number;
  to_version: number;
  lines: Array<{
    type: "hunk" | "added" | "removed" | "context";
    content: string;
  }>;
}

export interface ResearchNote {
  id: string;
  project_id: string;
  section_id: string | null;
  author_id: string;
  note_type: NoteType;
  title: string;
  content: string;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface DashboardSummary {
  total_projects: number;
  in_progress_projects: number;
  completed_projects: number;
  stored_documents: number;
  literature_notes_count: number;
  references_count: number;
  total_words_written: number;
  projects_progress: Array<{
    id: string;
    title: string;
    work_type: WorkType;
    status: ProjectStatus;
    deadline_date: string | null;
    word_count: number;
    target_word_count: number | null;
    progress_percent: number;
    updated_at: string;
  }>;
  upcoming_tasks: Array<{
    id: string;
    project_id: string;
    project_title: string;
    title: string;
    priority: TaskPriority;
    status: TaskStatus;
    due_date: string | null;
  }>;
  recent_activities: Array<{
    id: string;
    project_id: string | null;
    entity_type: string;
    action: string;
    created_at: string;
  }>;
}
