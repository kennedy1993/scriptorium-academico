import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FileEdit,
  FolderKanban,
  Loader2,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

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
import { academicService } from "@/services/academicService";
import {
  PROJECT_STATUS_LABELS,
  type ProjectStatus,
  WORK_TYPE_LABELS,
} from "@/types/academic";

export function ProjectsListPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("");

  const projectsQuery = useQuery({
    queryKey: ["projects", search, statusFilter],
    queryFn: () =>
      academicService.listProjects({
        search: search || undefined,
        status: statusFilter || undefined,
      }),
  });

  const deleteMutation = useMutation({
    mutationFn: (projectId: string) => academicService.deleteProject(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Projetos Acadêmicos
          </h1>
          <p className="text-sm text-muted-foreground">
            Cada projeto mantém estrutura, metodologia, documentos, versões e configurações independentes.
          </p>
        </div>
        <Button asChild>
          <Link to="/projetos/novo">
            <Plus className="h-4 w-4" />
            Novo projeto
          </Link>
        </Button>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-muted-foreground absolute left-3 top-3" />
          <Input
            className="pl-9"
            placeholder="Buscar por título, tema ou área do conhecimento..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="h-10 rounded-md border border-input bg-card px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">Todos os status</option>
          {(Object.keys(PROJECT_STATUS_LABELS) as ProjectStatus[]).map((st) => (
            <option key={st} value={st}>
              {PROJECT_STATUS_LABELS[st]}
            </option>
          ))}
        </select>
      </div>

      {projectsQuery.isLoading && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground py-8">
          <Loader2 className="h-4 w-4 animate-spin text-primary" />
          Carregando projetos...
        </div>
      )}

      {projectsQuery.isError && (
        <Alert variant="destructive">
          Não foi possível carregar sua lista de projetos.
        </Alert>
      )}

      {projectsQuery.data && projectsQuery.data.items.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center space-y-3">
            <FolderKanban className="h-8 w-8 text-muted-foreground mx-auto" />
            <p className="text-sm font-medium">Nenhum projeto encontrado</p>
            <p className="text-xs text-muted-foreground">
              Crie um novo projeto para estruturar sua pesquisa e iniciar o Documento Mestre.
            </p>
            <Button asChild size="sm">
              <Link to="/projetos/novo">
                <Plus className="h-4 w-4" />
                Criar projeto acadêmico
              </Link>
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {projectsQuery.data?.items.map((proj) => (
          <Card key={proj.id} className="flex flex-col justify-between">
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <div className="space-y-1 min-w-0">
                  <CardTitle className="text-base leading-snug">
                    <Link
                      to={`/projetos/${proj.id}`}
                      className="hover:text-primary transition-colors"
                    >
                      {proj.title}
                    </Link>
                  </CardTitle>
                  {proj.theme && (
                    <CardDescription className="line-clamp-2">
                      {proj.theme}
                    </CardDescription>
                  )}
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  title="Remover projeto"
                  onClick={() => {
                    if (
                      window.confirm(
                        `Deseja arquivar/remover o projeto "${proj.title}"?`
                      )
                    ) {
                      deleteMutation.mutate(proj.id);
                    }
                  }}
                >
                  <Trash2 className="h-4 w-4 text-muted-foreground hover:text-destructive" />
                </Button>
              </div>
              <div className="flex flex-wrap gap-2 pt-2">
                <Badge variant="secondary">
                  {WORK_TYPE_LABELS[proj.work_type]}
                </Badge>
                <Badge variant="outline">
                  {PROJECT_STATUS_LABELS[proj.status]}
                </Badge>
              </div>
            </CardHeader>

            <CardContent className="space-y-3">
              <div className="grid grid-cols-3 gap-2 text-xs text-muted-foreground">
                <div>
                  <span className="block font-medium text-foreground">
                    {proj.sections_count}
                  </span>
                  seções
                </div>
                <div>
                  <span className="block font-medium text-foreground">
                    {proj.word_count.toLocaleString("pt-BR")}
                  </span>
                  palavras
                </div>
                <div>
                  <span className="block font-medium text-foreground">
                    {proj.pending_tasks_count}
                  </span>
                  pendências
                </div>
              </div>

              <div className="space-y-1">
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Progresso</span>
                  <span className="font-medium text-foreground">
                    {proj.progress_percent}%
                  </span>
                </div>
                <div className="h-1.5 w-full rounded-full bg-secondary overflow-hidden">
                  <div
                    className="h-full bg-primary"
                    style={{ width: `${proj.progress_percent}%` }}
                  />
                </div>
              </div>
            </CardContent>

            <CardFooter className="flex justify-between gap-2 border-t border-border/60 pt-4">
              <Button asChild variant="outline" size="sm">
                <Link to={`/projetos/${proj.id}`}>Planejamento</Link>
              </Button>
              <Button asChild size="sm">
                <Link to={`/projetos/${proj.id}/documento-mestre`}>
                  <FileEdit className="h-4 w-4" />
                  Documento Mestre
                </Link>
              </Button>
            </CardFooter>
          </Card>
        ))}
      </div>
    </div>
  );
}
