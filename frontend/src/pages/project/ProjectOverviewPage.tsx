import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Check,
  CheckCircle2,
  FileEdit,
  Loader2,
  Plus,
  Trash2,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ProjectSubNav } from "@/components/common/ProjectSubNav";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { academicService } from "@/services/academicService";
import {
  PROJECT_STATUS_LABELS,
  type ProjectStatus,
  TASK_PRIORITY_LABELS,
  TASK_STATUS_LABELS,
  type TaskPriority,
  type TaskStatus,
  WORK_TYPE_LABELS,
  type WorkType,
} from "@/types/academic";

type TabId = "overview" | "objectives" | "methodology" | "tasks" | "settings";

export function ProjectOverviewPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [notice, setNotice] = useState<string | null>(null);

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => academicService.getProject(projectId!),
    enabled: Boolean(projectId),
  });

  const methodologyQuery = useQuery({
    queryKey: ["project-methodology", projectId],
    queryFn: () => academicService.getMethodology(projectId!),
    enabled: Boolean(projectId),
  });

  const objectivesQuery = useQuery({
    queryKey: ["project-objectives", projectId],
    queryFn: () => academicService.listObjectives(projectId!),
    enabled: Boolean(projectId),
  });

  const tasksQuery = useQuery({
    queryKey: ["project-tasks", projectId],
    queryFn: () => academicService.listTasks(projectId!),
    enabled: Boolean(projectId),
  });

  // Estado local do formulario de projeto
  const [projectForm, setProjectForm] = useState({
    title: "",
    theme: "",
    knowledge_area: "",
    work_type: "SCIENTIFIC_ARTICLE" as WorkType,
    institution: "",
    course: "",
    advisor_name: "",
    research_problem: "",
    research_question: "",
    general_objective: "",
    justification: "",
    methodology_summary: "",
    start_date: "",
    deadline_date: "",
    status: "PLANNING" as ProjectStatus,
  });

  // Estado de metodologia e decisao
  const [methForm, setMethForm] = useState({
    general_overview: "",
    epistemological_orientation: "",
    research_approach: "",
    research_strategy: "",
    empirical_context: "",
    data_collection_techniques: "",
    generated_data_description: "",
    data_analysis_procedures: "",
    ethical_considerations: "",
  });
  const [decisionText, setDecisionText] = useState("");
  const [decisionRationale, setDecisionRationale] = useState("");

  // Estado de novo objetivo / nova tarefa / settings
  const [newObjType, setNewObjType] = useState<"GENERAL" | "SPECIFIC">("SPECIFIC");
  const [newObjDesc, setNewObjDesc] = useState("");

  const [newTaskTitle, setNewTaskTitle] = useState("");
  const [newTaskPriority, setNewTaskPriority] = useState<TaskPriority>("MEDIUM");
  const [newTaskDueDate, setNewTaskDueDate] = useState("");

  const [citationStyle, setCitationStyle] = useState<
    "ABNT" | "APA" | "IEEE" | "VANCOUVER"
  >("ABNT");
  const [targetWordCount, setTargetWordCount] = useState("");

  useEffect(() => {
    if (projectQuery.data) {
      const p = projectQuery.data;
      setProjectForm({
        title: p.title,
        theme: p.theme || "",
        knowledge_area: p.knowledge_area || "",
        work_type: p.work_type,
        institution: p.institution || "",
        course: p.course || "",
        advisor_name: p.advisor_name || "",
        research_problem: p.research_problem || "",
        research_question: p.research_question || "",
        general_objective: p.general_objective || "",
        justification: p.justification || "",
        methodology_summary: p.methodology_summary || "",
        start_date: p.start_date || "",
        deadline_date: p.deadline_date || "",
        status: p.status,
      });
      if (p.settings) {
        setCitationStyle(p.settings.citation_style);
        setTargetWordCount(
          p.settings.target_word_count ? String(p.settings.target_word_count) : ""
        );
      }
    }
  }, [projectQuery.data]);

  useEffect(() => {
    if (methodologyQuery.data) {
      const m = methodologyQuery.data;
      setMethForm({
        general_overview: m.general_overview || "",
        epistemological_orientation: m.epistemological_orientation || "",
        research_approach: m.research_approach || "",
        research_strategy: m.research_strategy || "",
        empirical_context: m.empirical_context || "",
        data_collection_techniques: m.data_collection_techniques || "",
        generated_data_description: m.generated_data_description || "",
        data_analysis_procedures: m.data_analysis_procedures || "",
        ethical_considerations: m.ethical_considerations || "",
      });
    }
  }, [methodologyQuery.data]);

  const showNotice = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 3500);
  };

  const updateProjectMutation = useMutation({
    mutationFn: () =>
      academicService.updateProject(projectId!, {
        ...projectForm,
        start_date: projectForm.start_date || null,
        deadline_date: projectForm.deadline_date || null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      showNotice("Dados do projeto atualizados com sucesso.");
    },
  });

  const updateSettingsMutation = useMutation({
    mutationFn: () =>
      academicService.updateSettings(projectId!, {
        citation_style: citationStyle,
        target_word_count: targetWordCount ? Number(targetWordCount) : null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      showNotice("Configurações do projeto salvas.");
    },
  });

  const updateMethodologyMutation = useMutation({
    mutationFn: () => academicService.updateMethodology(projectId!, methForm),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-methodology", projectId] });
      showNotice("Metodologia atualizada.");
    },
  });

  const addDecisionMutation = useMutation({
    mutationFn: () =>
      academicService.addMethodologicalDecision(projectId!, {
        decision: decisionText,
        rationale: decisionRationale,
      }),
    onSuccess: () => {
      setDecisionText("");
      setDecisionRationale("");
      queryClient.invalidateQueries({ queryKey: ["project-methodology", projectId] });
      showNotice("Decisão metodológica registrada.");
    },
  });

  const removeDecisionMutation = useMutation({
    mutationFn: (decisionId: string) =>
      academicService.removeMethodologicalDecision(projectId!, decisionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-methodology", projectId] });
    },
  });

  const createObjectiveMutation = useMutation({
    mutationFn: () =>
      academicService.createObjective(projectId!, {
        objective_type: newObjType,
        description: newObjDesc,
      }),
    onSuccess: () => {
      setNewObjDesc("");
      queryClient.invalidateQueries({ queryKey: ["project-objectives", projectId] });
    },
  });

  const toggleObjectiveMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: "PENDING" | "IN_PROGRESS" | "ACHIEVED" }) =>
      academicService.updateObjective(projectId!, id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-objectives", projectId] });
    },
  });

  const deleteObjectiveMutation = useMutation({
    mutationFn: (id: string) => academicService.deleteObjective(projectId!, id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-objectives", projectId] });
    },
  });

  const createTaskMutation = useMutation({
    mutationFn: () =>
      academicService.createTask(projectId!, {
        title: newTaskTitle,
        priority: newTaskPriority,
        due_date: newTaskDueDate || null,
      }),
    onSuccess: () => {
      setNewTaskTitle("");
      setNewTaskDueDate("");
      queryClient.invalidateQueries({ queryKey: ["project-tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const updateTaskStatusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: TaskStatus }) =>
      academicService.updateTask(projectId!, id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const deleteTaskMutation = useMutation({
    mutationFn: (id: string) => academicService.deleteTask(projectId!, id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  if (projectQuery.isLoading) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground py-8">
        <Loader2 className="h-4 w-4 animate-spin text-primary" />
        Carregando projeto acadêmico...
      </div>
    );
  }

  if (projectQuery.isError || !projectQuery.data) {
    return (
      <Alert variant="destructive">
        Projeto não encontrado ou acesso não autorizado.
      </Alert>
    );
  }

  const project = projectQuery.data;
  const tabs: Array<{ id: TabId; label: string }> = [
    { id: "overview", label: "Visão & Metadados" },
    { id: "objectives", label: `Objetivos (${objectivesQuery.data?.length ?? 0})` },
    { id: "methodology", label: "Metodologia & Decisões" },
    { id: "tasks", label: `Tarefas (${tasksQuery.data?.length ?? 0})` },
    { id: "settings", label: "Configurações" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <Button asChild variant="ghost" size="sm" className="-ml-2">
              <Link to="/projetos">
                <ArrowLeft className="h-4 w-4" />
                Projetos
              </Link>
            </Button>
            <Badge variant="secondary">{WORK_TYPE_LABELS[project.work_type]}</Badge>
            <Badge variant="outline">{PROJECT_STATUS_LABELS[project.status]}</Badge>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">{project.title}</h1>
          {project.theme && (
            <p className="text-sm text-muted-foreground">{project.theme}</p>
          )}
        </div>

        <Button asChild size="lg">
          <Link to={`/projetos/${project.id}/documento-mestre`}>
            <FileEdit className="h-4 w-4" />
            Abrir Documento Mestre
          </Link>
        </Button>
      </div>

      <ProjectSubNav projectId={project.id} />

      {notice && (
        <Alert variant="success" className="flex items-center gap-2">
          <Check className="h-4 w-4" />
          <span>{notice}</span>
        </Alert>
      )}

      <div className="flex flex-wrap gap-1 border-b border-border pb-2">
        {tabs.map((tab) => (
          <Button
            key={tab.id}
            variant={activeTab === tab.id ? "default" : "ghost"}
            size="sm"
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </Button>
        ))}
      </div>

      {activeTab === "overview" && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Planejamento e Metadados do Projeto</CardTitle>
            <CardDescription>
              Atualize informações institucionais, problema, pergunta de pesquisa e justificativa.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Título</Label>
              <Input
                value={projectForm.title}
                onChange={(e) =>
                  setProjectForm({ ...projectForm, title: e.target.value })
                }
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label>Tipo de trabalho</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={projectForm.work_type}
                  onChange={(e) =>
                    setProjectForm({
                      ...projectForm,
                      work_type: e.target.value as WorkType,
                    })
                  }
                >
                  {(Object.keys(WORK_TYPE_LABELS) as WorkType[]).map((wt) => (
                    <option key={wt} value={wt}>
                      {WORK_TYPE_LABELS[wt]}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label>Status</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={projectForm.status}
                  onChange={(e) =>
                    setProjectForm({
                      ...projectForm,
                      status: e.target.value as ProjectStatus,
                    })
                  }
                >
                  {(Object.keys(PROJECT_STATUS_LABELS) as ProjectStatus[]).map((st) => (
                    <option key={st} value={st}>
                      {PROJECT_STATUS_LABELS[st]}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label>Área do conhecimento</Label>
                <Input
                  value={projectForm.knowledge_area}
                  onChange={(e) =>
                    setProjectForm({ ...projectForm, knowledge_area: e.target.value })
                  }
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label>Instituição</Label>
                <Input
                  value={projectForm.institution}
                  onChange={(e) =>
                    setProjectForm({ ...projectForm, institution: e.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label>Curso</Label>
                <Input
                  value={projectForm.course}
                  onChange={(e) =>
                    setProjectForm({ ...projectForm, course: e.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label>Orientador(a)</Label>
                <Input
                  value={projectForm.advisor_name}
                  onChange={(e) =>
                    setProjectForm({ ...projectForm, advisor_name: e.target.value })
                  }
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label>Data de início</Label>
                <Input
                  type="date"
                  value={projectForm.start_date}
                  onChange={(e) =>
                    setProjectForm({ ...projectForm, start_date: e.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label>Prazo de entrega</Label>
                <Input
                  type="date"
                  value={projectForm.deadline_date}
                  onChange={(e) =>
                    setProjectForm({ ...projectForm, deadline_date: e.target.value })
                  }
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label>Problema de pesquisa</Label>
              <Textarea
                value={projectForm.research_problem}
                onChange={(e) =>
                  setProjectForm({ ...projectForm, research_problem: e.target.value })
                }
              />
            </div>

            <div className="space-y-2">
              <Label>Pergunta de pesquisa</Label>
              <Textarea
                value={projectForm.research_question}
                onChange={(e) =>
                  setProjectForm({
                    ...projectForm,
                    research_question: e.target.value,
                  })
                }
              />
            </div>

            <div className="space-y-2">
              <Label>Justificativa</Label>
              <Textarea
                value={projectForm.justification}
                onChange={(e) =>
                  setProjectForm({ ...projectForm, justification: e.target.value })
                }
              />
            </div>
          </CardContent>
          <CardFooter>
            <Button
              disabled={updateProjectMutation.isPending}
              onClick={() => updateProjectMutation.mutate()}
            >
              {updateProjectMutation.isPending && (
                <Loader2 className="h-4 w-4 animate-spin" />
              )}
              Salvar dados do projeto
            </Button>
          </CardFooter>
        </Card>
      )}

      {activeTab === "objectives" && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Adicionar Objetivo</CardTitle>
              <CardDescription>
                Estruture o objetivo geral e os objetivos específicos da pesquisa.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col sm:flex-row gap-3">
              <select
                className="h-10 rounded-md border border-input bg-card px-3 text-sm"
                value={newObjType}
                onChange={(e) =>
                  setNewObjType(e.target.value as "GENERAL" | "SPECIFIC")
                }
              >
                <option value="GENERAL">Objetivo Geral</option>
                <option value="SPECIFIC">Objetivo Específico</option>
              </select>
              <Input
                className="flex-1"
                placeholder="Descreva o objetivo de forma mensurável..."
                value={newObjDesc}
                onChange={(e) => setNewObjDesc(e.target.value)}
              />
              <Button
                disabled={!newObjDesc.trim() || createObjectiveMutation.isPending}
                onClick={() => createObjectiveMutation.mutate()}
              >
                <Plus className="h-4 w-4" />
                Adicionar
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Objetivos Cadastrados</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {objectivesQuery.data?.length === 0 && (
                <p className="text-sm text-muted-foreground">
                  Nenhum objetivo cadastrado ainda.
                </p>
              )}
              {objectivesQuery.data?.map((obj) => (
                <div
                  key={obj.id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-md border border-border p-3"
                >
                  <div className="space-y-1">
                    <Badge
                      variant={obj.objective_type === "GENERAL" ? "default" : "secondary"}
                    >
                      {obj.objective_type === "GENERAL" ? "Geral" : "Específico"}
                    </Badge>
                    <p className="text-sm">{obj.description}</p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <select
                      className="h-8 rounded-md border border-input bg-card px-2 text-xs"
                      value={obj.status}
                      onChange={(e) =>
                        toggleObjectiveMutation.mutate({
                          id: obj.id,
                          status: e.target.value as
                            | "PENDING"
                            | "IN_PROGRESS"
                            | "ACHIEVED",
                        })
                      }
                    >
                      <option value="PENDING">Pendente</option>
                      <option value="IN_PROGRESS">Em andamento</option>
                      <option value="ACHIEVED">Alcançado</option>
                    </select>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => deleteObjectiveMutation.mutate(obj.id)}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground" />
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === "methodology" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Desenho Metodológico</CardTitle>
              <CardDescription>
                Registre formalmente as definições metodológicas da pesquisa (Princípio 7: autoria exclusiva do pesquisador).
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="space-y-2">
                  <Label>Orientação epistemológica</Label>
                  <Input
                    placeholder="Ex.: Interpretativista / Pragmática"
                    value={methForm.epistemological_orientation}
                    onChange={(e) =>
                      setMethForm({
                        ...methForm,
                        epistemological_orientation: e.target.value,
                      })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label>Abordagem</Label>
                  <Input
                    placeholder="Ex.: Qualitativa / Mista / Quantitativa"
                    value={methForm.research_approach}
                    onChange={(e) =>
                      setMethForm({ ...methForm, research_approach: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label>Estratégia de pesquisa</Label>
                  <Input
                    placeholder="Ex.: Estudo de Caso / Survey / Experimento"
                    value={methForm.research_strategy}
                    onChange={(e) =>
                      setMethForm({ ...methForm, research_strategy: e.target.value })
                    }
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label>Apresentação geral da pesquisa</Label>
                <Textarea
                  value={methForm.general_overview}
                  onChange={(e) =>
                    setMethForm({ ...methForm, general_overview: e.target.value })
                  }
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label>Contexto empírico</Label>
                  <Textarea
                    value={methForm.empirical_context}
                    onChange={(e) =>
                      setMethForm({ ...methForm, empirical_context: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label>Técnicas de coleta de dados</Label>
                  <Textarea
                    value={methForm.data_collection_techniques}
                    onChange={(e) =>
                      setMethForm({
                        ...methForm,
                        data_collection_techniques: e.target.value,
                      })
                    }
                  />
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label>Dados gerados</Label>
                  <Textarea
                    value={methForm.generated_data_description}
                    onChange={(e) =>
                      setMethForm({
                        ...methForm,
                        generated_data_description: e.target.value,
                      })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label>Procedimentos de análise dos dados</Label>
                  <Textarea
                    value={methForm.data_analysis_procedures}
                    onChange={(e) =>
                      setMethForm({
                        ...methForm,
                        data_analysis_procedures: e.target.value,
                      })
                    }
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label>Considerações éticas</Label>
                <Textarea
                  value={methForm.ethical_considerations}
                  onChange={(e) =>
                    setMethForm({
                      ...methForm,
                      ethical_considerations: e.target.value,
                    })
                  }
                />
              </div>
            </CardContent>
            <CardFooter>
              <Button
                disabled={updateMethodologyMutation.isPending}
                onClick={() => updateMethodologyMutation.mutate()}
              >
                {updateMethodologyMutation.isPending && (
                  <Loader2 className="h-4 w-4 animate-spin" />
                )}
                Salvar desenho metodológico
              </Button>
            </CardFooter>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Registro de Decisões Metodológicas
              </CardTitle>
              <CardDescription>
                Documente cada escolha metodológica tomada durante a pesquisa e sua justificativa científica.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3">
                <Input
                  placeholder="Decisão tomada (ex.: Critério de inclusão de artigos publicados entre 2020 e 2026)"
                  value={decisionText}
                  onChange={(e) => setDecisionText(e.target.value)}
                />
                <Textarea
                  placeholder="Justificativa metodológica..."
                  value={decisionRationale}
                  onChange={(e) => setDecisionRationale(e.target.value)}
                />
                <div>
                  <Button
                    size="sm"
                    disabled={
                      decisionText.trim().length < 3 ||
                      decisionRationale.trim().length < 3 ||
                      addDecisionMutation.isPending
                    }
                    onClick={() => addDecisionMutation.mutate()}
                  >
                    <Plus className="h-4 w-4" />
                    Registrar decisão metodológica
                  </Button>
                </div>
              </div>

              <div className="space-y-2 pt-2">
                {methodologyQuery.data?.methodological_decisions.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-start justify-between gap-3 rounded-md border border-border p-3"
                  >
                    <div className="space-y-1">
                      <p className="text-sm font-medium">{item.decision}</p>
                      <p className="text-xs text-muted-foreground">{item.rationale}</p>
                      <p className="text-[11px] text-muted-foreground">
                        Registrada em{" "}
                        {new Date(item.decided_at).toLocaleString("pt-BR")}
                      </p>
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => removeDecisionMutation.mutate(item.id)}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground" />
                    </Button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === "tasks" && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Nova Tarefa ou Prazo</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-4">
              <Input
                className="sm:col-span-2"
                placeholder="Ex.: Enviar capítulo 2 para revisão do orientador"
                value={newTaskTitle}
                onChange={(e) => setNewTaskTitle(e.target.value)}
              />
              <select
                className="h-10 rounded-md border border-input bg-card px-3 text-sm"
                value={newTaskPriority}
                onChange={(e) =>
                  setNewTaskPriority(e.target.value as TaskPriority)
                }
              >
                {(Object.keys(TASK_PRIORITY_LABELS) as TaskPriority[]).map((p) => (
                  <option key={p} value={p}>
                    Prioridade: {TASK_PRIORITY_LABELS[p]}
                  </option>
                ))}
              </select>
              <div className="flex gap-2">
                <Input
                  type="date"
                  value={newTaskDueDate}
                  onChange={(e) => setNewTaskDueDate(e.target.value)}
                />
                <Button
                  disabled={!newTaskTitle.trim() || createTaskMutation.isPending}
                  onClick={() => createTaskMutation.mutate()}
                >
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Lista de Tarefas do Projeto</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {tasksQuery.data?.length === 0 && (
                <p className="text-sm text-muted-foreground">
                  Nenhuma tarefa cadastrada para este projeto.
                </p>
              )}
              {tasksQuery.data?.map((task) => (
                <div
                  key={task.id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-md border border-border p-3"
                >
                  <div className="flex items-start gap-2.5">
                    <CheckCircle2
                      className={
                        task.status === "DONE"
                          ? "h-4 w-4 text-emerald-600 mt-0.5"
                          : "h-4 w-4 text-muted-foreground mt-0.5"
                      }
                    />
                    <div>
                      <p
                        className={
                          task.status === "DONE"
                            ? "text-sm line-through text-muted-foreground"
                            : "text-sm font-medium"
                        }
                      >
                        {task.title}
                      </p>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge variant="outline" className="text-[11px]">
                          {TASK_PRIORITY_LABELS[task.priority]}
                        </Badge>
                        {task.due_date && (
                          <span className="text-xs text-muted-foreground">
                            Prazo:{" "}
                            {new Date(`${task.due_date}T00:00:00`).toLocaleDateString(
                              "pt-BR"
                            )}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      className="h-8 rounded-md border border-input bg-card px-2 text-xs"
                      value={task.status}
                      onChange={(e) =>
                        updateTaskStatusMutation.mutate({
                          id: task.id,
                          status: e.target.value as TaskStatus,
                        })
                      }
                    >
                      {(Object.keys(TASK_STATUS_LABELS) as TaskStatus[]).map((st) => (
                        <option key={st} value={st}>
                          {TASK_STATUS_LABELS[st]}
                        </option>
                      ))}
                    </select>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => deleteTaskMutation.mutate(task.id)}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground" />
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === "settings" && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Configurações Independentes do Projeto</CardTitle>
            <CardDescription>
              Defina a norma bibliográfica padrão e a meta de extensão deste trabalho.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2 max-w-xl">
            <div className="space-y-2">
              <Label>Norma bibliográfica</Label>
              <select
                className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                value={citationStyle}
                onChange={(e) =>
                  setCitationStyle(
                    e.target.value as "ABNT" | "APA" | "IEEE" | "VANCOUVER"
                  )
                }
              >
                <option value="ABNT">ABNT</option>
                <option value="APA">APA</option>
                <option value="IEEE">IEEE</option>
                <option value="VANCOUVER">Vancouver</option>
              </select>
            </div>
            <div className="space-y-2">
              <Label>Meta de palavras</Label>
              <Input
                type="number"
                min={100}
                placeholder="Ex.: 15000"
                value={targetWordCount}
                onChange={(e) => setTargetWordCount(e.target.value)}
              />
            </div>
          </CardContent>
          <CardFooter>
            <Button
              disabled={updateSettingsMutation.isPending}
              onClick={() => updateSettingsMutation.mutate()}
            >
              Salvar configurações
            </Button>
          </CardFooter>
        </Card>
      )}
    </div>
  );
}
