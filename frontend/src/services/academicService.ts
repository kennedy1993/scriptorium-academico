import { apiRequest } from "@/services/api";
import type {
  AcademicProject,
  DashboardSummary,
  GuidanceItem,
  NoteType,
  ObjectiveStatus,
  PaginatedResponse,
  ProjectListItem,
  ProjectSection,
  ProjectSettings,
  ProjectStatus,
  ResearchMethodology,
  ResearchNote,
  ResearchObjective,
  ResearchTask,
  SectionStatus,
  SectionSummary,
  SectionType,
  SectionVersion,
  SectionVersionDiff,
  TaskPriority,
  TaskStatus,
  WorkType,
} from "@/types/academic";
import type { MessageResponse } from "@/types/auth";

export const academicService = {
  // Dashboard
  getDashboardSummary() {
    return apiRequest<DashboardSummary>("/dashboard/summary");
  },

  // Projetos
  listProjects(params?: {
    status?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }) {
    const query = new URLSearchParams();
    if (params?.status) query.set("status", params.status);
    if (params?.search) query.set("search", params.search);
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const qs = query.toString() ? `?${query.toString()}` : "";
    return apiRequest<PaginatedResponse<ProjectListItem>>(`/projects${qs}`);
  },

  createProject(payload: {
    title: string;
    theme?: string;
    knowledge_area?: string;
    work_type: WorkType;
    institution?: string;
    course?: string;
    advisor_name?: string;
    research_problem?: string;
    research_question?: string;
    general_objective?: string;
    specific_objectives?: string[];
    justification?: string;
    methodology_summary?: string;
    start_date?: string | null;
    deadline_date?: string | null;
    status?: ProjectStatus;
    citation_style?: "ABNT" | "APA" | "IEEE" | "VANCOUVER";
    target_word_count?: number | null;
  }) {
    return apiRequest<AcademicProject>("/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getProject(projectId: string) {
    return apiRequest<AcademicProject>(`/projects/${projectId}`);
  },

  updateProject(
    projectId: string,
    payload: Partial<{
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
    }>
  ) {
    return apiRequest<AcademicProject>(`/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteProject(projectId: string) {
    return apiRequest<MessageResponse>(`/projects/${projectId}`, {
      method: "DELETE",
    });
  },

  updateSettings(
    projectId: string,
    payload: Partial<{
      citation_style: "ABNT" | "APA" | "IEEE" | "VANCOUVER";
      target_word_count: number | null;
    }>
  ) {
    return apiRequest<ProjectSettings>(`/projects/${projectId}/settings`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  // Metodologia
  getMethodology(projectId: string) {
    return apiRequest<ResearchMethodology>(`/projects/${projectId}/methodology`);
  },

  updateMethodology(
    projectId: string,
    payload: Partial<{
      general_overview: string;
      epistemological_orientation: string;
      research_approach: string;
      research_strategy: string;
      empirical_context: string;
      data_collection_techniques: string;
      generated_data_description: string;
      data_analysis_procedures: string;
      ethical_considerations: string;
    }>
  ) {
    return apiRequest<ResearchMethodology>(`/projects/${projectId}/methodology`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  addMethodologicalDecision(
    projectId: string,
    payload: { decision: string; rationale: string }
  ) {
    return apiRequest<ResearchMethodology>(
      `/projects/${projectId}/methodology/decisions`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  removeMethodologicalDecision(projectId: string, decisionId: string) {
    return apiRequest<ResearchMethodology>(
      `/projects/${projectId}/methodology/decisions/${decisionId}`,
      { method: "DELETE" }
    );
  },

  // Objetivos
  listObjectives(projectId: string) {
    return apiRequest<ResearchObjective[]>(`/projects/${projectId}/objectives`);
  },

  createObjective(
    projectId: string,
    payload: {
      objective_type: "GENERAL" | "SPECIFIC";
      description: string;
      status?: ObjectiveStatus;
    }
  ) {
    return apiRequest<ResearchObjective>(`/projects/${projectId}/objectives`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateObjective(
    projectId: string,
    objectiveId: string,
    payload: Partial<{
      description: string;
      status: ObjectiveStatus;
      objective_type: "GENERAL" | "SPECIFIC";
    }>
  ) {
    return apiRequest<ResearchObjective>(
      `/projects/${projectId}/objectives/${objectiveId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      }
    );
  },

  deleteObjective(projectId: string, objectiveId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/objectives/${objectiveId}`,
      { method: "DELETE" }
    );
  },

  // Tarefas
  listTasks(projectId: string) {
    return apiRequest<ResearchTask[]>(`/projects/${projectId}/tasks`);
  },

  createTask(
    projectId: string,
    payload: {
      title: string;
      description?: string;
      priority: TaskPriority;
      due_date?: string | null;
      section_id?: string | null;
    }
  ) {
    return apiRequest<ResearchTask>(`/projects/${projectId}/tasks`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateTask(
    projectId: string,
    taskId: string,
    payload: Partial<{
      title: string;
      description: string;
      priority: TaskPriority;
      status: TaskStatus;
      due_date: string | null;
    }>
  ) {
    return apiRequest<ResearchTask>(`/projects/${projectId}/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteTask(projectId: string, taskId: string) {
    return apiRequest<MessageResponse>(`/projects/${projectId}/tasks/${taskId}`, {
      method: "DELETE",
    });
  },

  // Documento Mestre (Secoes e Versoes)
  listSections(projectId: string) {
    return apiRequest<SectionSummary[]>(`/projects/${projectId}/sections`);
  },

  getSection(projectId: string, sectionId: string) {
    return apiRequest<ProjectSection>(
      `/projects/${projectId}/sections/${sectionId}`
    );
  },

  createSection(
    projectId: string,
    payload: {
      title: string;
      section_type: SectionType;
      parent_section_id?: string | null;
    }
  ) {
    return apiRequest<ProjectSection>(`/projects/${projectId}/sections`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateSection(
    projectId: string,
    sectionId: string,
    payload: Partial<{
      title: string;
      status: SectionStatus;
      content_json: Record<string, unknown>;
      guidance_checklist: GuidanceItem[];
      create_version: boolean;
      change_summary: string;
    }>
  ) {
    return apiRequest<ProjectSection>(
      `/projects/${projectId}/sections/${sectionId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      }
    );
  },

  reorderSections(
    projectId: string,
    items: Array<{
      id: string;
      parent_section_id: string | null;
      order_index: number;
    }>
  ) {
    return apiRequest<SectionSummary[]>(`/projects/${projectId}/sections/reorder`, {
      method: "POST",
      body: JSON.stringify({ items }),
    });
  },

  deleteSection(projectId: string, sectionId: string) {
    return apiRequest<MessageResponse>(
      `/projects/${projectId}/sections/${sectionId}`,
      { method: "DELETE" }
    );
  },

  listVersions(projectId: string, sectionId: string) {
    return apiRequest<SectionVersion[]>(
      `/projects/${projectId}/sections/${sectionId}/versions`
    );
  },

  diffVersions(
    projectId: string,
    sectionId: string,
    fromVersion: number,
    toVersion: number
  ) {
    return apiRequest<SectionVersionDiff>(
      `/projects/${projectId}/sections/${sectionId}/versions/diff?from_version=${fromVersion}&to_version=${toVersion}`
    );
  },

  restoreVersion(projectId: string, sectionId: string, versionId: string) {
    return apiRequest<ProjectSection>(
      `/projects/${projectId}/sections/${sectionId}/versions/${versionId}/restore`,
      { method: "POST" }
    );
  },

  // Notas de Pesquisa
  listNotes(projectId: string, sectionId?: string) {
    const qs = sectionId ? `?section_id=${sectionId}` : "";
    return apiRequest<ResearchNote[]>(`/projects/${projectId}/notes${qs}`);
  },

  createNote(
    projectId: string,
    payload: {
      section_id?: string | null;
      note_type: NoteType;
      title: string;
      content: string;
      tags?: string[];
    }
  ) {
    return apiRequest<ResearchNote>(`/projects/${projectId}/notes`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteNote(projectId: string, noteId: string) {
    return apiRequest<MessageResponse>(`/projects/${projectId}/notes/${noteId}`, {
      method: "DELETE",
    });
  },
};
