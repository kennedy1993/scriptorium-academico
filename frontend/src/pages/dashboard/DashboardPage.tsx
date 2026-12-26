import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  BookMarked,
  CalendarClock,
  CheckCircle2,
  Clock,
  FileText,
  FolderKanban,
  Library,
  Loader2,
  Plus,
  StickyNote,
} from "lucide-react";
import { Link } from "react-router-dom";

import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useAuth } from "@/contexts/AuthContext";
import { academicService } from "@/services/academicService";
import {
  ACTIVITY_ACTION_LABELS,
  PROJECT_STATUS_LABELS,
  TASK_PRIORITY_LABELS,
  WORK_TYPE_LABELS,
} from "@/types/academic";

export function DashboardPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const summaryQuery = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => academicService.getDashboardSummary(),
  });

  const completeTaskMutation = useMutation({
    mutationFn: ({ projectId, taskId }: { projectId: string; taskId: string }) =>
      academicService.updateTask(projectId, taskId, { status: "DONE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const data = summaryQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Dashboard de Pesquisa
          </h1>
          <p className="text-sm text-muted-foreground">
            Bem-vindo(a), {user?.full_name}. Acompanhe o progresso real dos seus trabalhos acadêmicos.
          </p>
        </div>
        <Button asChild>
          <Link to="/projetos/novo">
            <Plus className="h-4 w-4" />
            Novo projeto acadêmico
          </Link>
        </Button>
      </div>

      {summaryQuery.isLoading && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground py-8">
          <Loader2 className="h-4 w-4 animate-spin text-primary" />
          Carregando indicadores do banco de dados...
        </div>
      )}

      {summaryQuery.isError && (
        <Alert variant="destructive">
          Não foi possível carregar os dados do dashboard. Verifique a conexão com a API.
        </Alert>
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="flex items-center gap-2">
                  <FolderKanban className="h-4 w-4 text-primary" />
                  Projetos Acadêmicos
                </CardDescription>
                <CardTitle className="text-2xl">{data.total_projects}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                {data.in_progress_projects} em andamento · {data.completed_projects} concluído(s)
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-primary" />
                  Palavras Redigidas
                </CardDescription>
                <CardTitle className="text-2xl">
                  {data.total_words_written.toLocaleString("pt-BR")}
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                Somatório real das seções dos Documentos Mestres
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="flex items-center gap-2">
                  <Library className="h-4 w-4 text-primary" />
                  Documentos na Biblioteca
                </CardDescription>
                <CardTitle className="text-2xl">{data.stored_documents}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                PDFs e DOCX indexados nas bibliotecas dos projetos
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="flex items-center gap-2">
                  <StickyNote className="h-4 w-4 text-primary" />
                  Fichamentos Realizados
                </CardDescription>
                <CardTitle className="text-2xl">{data.literature_notes_count}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                Fichamentos estruturados com citações rastreáveis
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="flex items-center gap-2">
                  <BookMarked className="h-4 w-4 text-primary" />
                  Referências Cadastradas
                </CardDescription>
                <CardTitle className="text-2xl">{data.references_count}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                Fontes bibliográficas cadastradas nos projetos
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="flex items-center gap-2">
                  <CalendarClock className="h-4 w-4 text-primary" />
                  Tarefas Pendentes
                </CardDescription>
                <CardTitle className="text-2xl">{data.upcoming_tasks.length}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                Próximas entregas e marcos de pesquisa
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            {/* Progresso por Pesquisa */}
            <Card className="lg:col-span-2">
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="text-base">Progresso das Pesquisas</CardTitle>
                  <CardDescription>
                    Acesse rapidamente o planejamento ou o Documento Mestre de cada projeto.
                  </CardDescription>
                </div>
                <Button asChild variant="ghost" size="sm">
                  <Link to="/projetos">
                    Ver todos
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </CardHeader>
              <CardContent className="space-y-4">
                {data.projects_progress.length === 0 ? (
                  <div className="rounded-md border border-dashed border-border p-8 text-center space-y-3">
                    <p className="text-sm text-muted-foreground">
                      Você ainda não possui nenhum projeto acadêmico cadastrado.
                    </p>
                    <Button asChild size="sm">
                      <Link to="/projetos/novo">
                        <Plus className="h-4 w-4" />
                        Criar meu primeiro projeto
                      </Link>
                    </Button>
                  </div>
                ) : (
                  data.projects_progress.slice(0, 6).map((proj) => (
                    <div
                      key={proj.id}
                      className="rounded-md border border-border p-4 space-y-3 hover:border-primary/40 transition-colors"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0">
                          <Link
                            to={`/projetos/${proj.id}`}
                            className="font-medium text-sm hover:text-primary transition-colors"
                          >
                            {proj.title}
                          </Link>
                          <div className="flex flex-wrap items-center gap-2 mt-1">
                            <Badge variant="secondary">
                              {WORK_TYPE_LABELS[proj.work_type]}
                            </Badge>
                            <Badge variant="outline">
                              {PROJECT_STATUS_LABELS[proj.status]}
                            </Badge>
                            {proj.deadline_date && (
                              <span className="text-xs text-muted-foreground">
                                Prazo:{" "}
                                {new Date(`${proj.deadline_date}T00:00:00`).toLocaleDateString(
                                  "pt-BR"
                                )}
                              </span>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <Button asChild variant="outline" size="sm">
                            <Link to={`/projetos/${proj.id}/documento-mestre`}>
                              Documento Mestre
                            </Link>
                          </Button>
                        </div>
                      </div>

                      <div className="space-y-1">
                        <div className="flex justify-between text-xs text-muted-foreground">
                          <span>
                            {proj.word_count.toLocaleString("pt-BR")} palavras
                            {proj.target_word_count
                              ? ` / meta ${proj.target_word_count.toLocaleString("pt-BR")}`
                              : ""}
                          </span>
                          <span className="font-medium text-foreground">
                            {proj.progress_percent}%
                          </span>
                        </div>
                        <div className="h-2 w-full rounded-full bg-secondary overflow-hidden">
                          <div
                            className="h-full bg-primary transition-all"
                            style={{ width: `${proj.progress_percent}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {/* Tarefas Pendentes e Atividades Recentes */}
            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Prazos e Tarefas Pendentes</CardTitle>
                  <CardDescription>
                    Marque tarefas concluídas diretamente do painel.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {data.upcoming_tasks.length === 0 ? (
                    <p className="text-xs text-muted-foreground py-2">
                      Nenhuma tarefa pendente registrada.
                    </p>
                  ) : (
                    data.upcoming_tasks.map((task) => (
                      <div
                        key={task.id}
                        className="flex items-start justify-between gap-2 rounded-md border border-border p-3"
                      >
                        <div className="min-w-0 space-y-1">
                          <p className="text-sm font-medium leading-snug">
                            {task.title}
                          </p>
                          <p className="text-xs text-muted-foreground truncate">
                            {task.project_title}
                          </p>
                          <div className="flex items-center gap-2">
                            <Badge variant="outline" className="text-[10px]">
                              {TASK_PRIORITY_LABELS[task.priority]}
                            </Badge>
                            {task.due_date && (
                              <span className="text-[11px] text-muted-foreground">
                                {new Date(`${task.due_date}T00:00:00`).toLocaleDateString(
                                  "pt-BR"
                                )}
                              </span>
                            )}
                          </div>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          title="Concluir tarefa"
                          disabled={completeTaskMutation.isPending}
                          onClick={() =>
                            completeTaskMutation.mutate({
                              projectId: task.project_id,
                              taskId: task.id,
                            })
                          }
                        >
                          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                        </Button>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Atividades Recentes</CardTitle>
                  <CardDescription>Registro auditável das suas ações.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {data.recent_activities.length === 0 ? (
                    <p className="text-xs text-muted-foreground">
                      Nenhuma atividade registrada ainda.
                    </p>
                  ) : (
                    data.recent_activities.slice(0, 6).map((act) => (
                      <div
                        key={act.id}
                        className="flex items-start gap-2.5 text-xs border-b border-border/60 pb-2 last:border-none last:pb-0"
                      >
                        <Clock className="h-3.5 w-3.5 text-muted-foreground mt-0.5 shrink-0" />
                        <div className="min-w-0">
                          <p className="font-medium text-foreground">
                            {ACTIVITY_ACTION_LABELS[act.action] || act.action}
                          </p>
                          <p className="text-muted-foreground">
                            {new Date(act.created_at).toLocaleString("pt-BR")}
                          </p>
                        </div>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
