import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  CheckCircle2,
  Copy,
  Download,
  Link2,
  Loader2,
  Plus,
  Trash2,
} from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router-dom";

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
import { academicService } from "@/services/academicService";
import { exportService } from "@/services/exportService";
import { libraryService } from "@/services/libraryService";
import { REFERENCE_TYPE_LABELS, type ReferenceType } from "@/types/library";

export function ReferencesPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const queryClient = useQueryClient();

  const [previewStyle, setPreviewStyle] = useState<"ABNT" | "APA" | "IEEE" | "VANCOUVER">(
    "ABNT"
  );
  const [refType, setRefType] = useState<ReferenceType>("ARTICLE");
  const [title, setTitle] = useState("");
  const [authors, setAuthors] = useState("");
  const [year, setYear] = useState("");
  const [journal, setJournal] = useState("");
  const [publisher, setPublisher] = useState("");
  const [volume, setVolume] = useState("");
  const [pages, setPages] = useState("");
  const [doi, setDoi] = useState("");
  const [url, setUrl] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  // Registro de citacao no texto
  const [citeRefId, setCiteRefId] = useState("");
  const [citeSectionId, setCiteSectionId] = useState("");
  const [citeType, setCiteType] = useState<"DIRECT" | "INDIRECT" | "APUD">("INDIRECT");
  const [citePage, setCitePage] = useState("");

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => academicService.getProject(projectId!),
    enabled: Boolean(projectId),
  });

  const sectionsQuery = useQuery({
    queryKey: ["project-sections", projectId],
    queryFn: () => academicService.listSections(projectId!),
    enabled: Boolean(projectId),
  });

  const refsQuery = useQuery({
    queryKey: ["project-references", projectId],
    queryFn: () => libraryService.listReferences(projectId!),
    enabled: Boolean(projectId),
  });

  const bibQuery = useQuery({
    queryKey: ["project-bibliography", projectId, previewStyle],
    queryFn: () => exportService.getBibliographyReport(projectId!, previewStyle),
    enabled: Boolean(projectId),
  });

  const citationsQuery = useQuery({
    queryKey: ["project-citations", projectId],
    queryFn: () => exportService.listCitations(projectId!),
    enabled: Boolean(projectId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      libraryService.createReference(projectId!, {
        reference_type: refType,
        title: title.trim(),
        authors: authors
          .split(";")
          .map((a) => a.trim())
          .filter(Boolean),
        year: year ? Number(year) : null,
        journal: journal || undefined,
        publisher: publisher || undefined,
        volume: volume || undefined,
        pages: pages || undefined,
        doi: doi || undefined,
        url: url || undefined,
        is_validated: false,
      }),
    onSuccess: () => {
      setTitle("");
      setAuthors("");
      setYear("");
      setJournal("");
      setPublisher("");
      setVolume("");
      setPages("");
      setDoi("");
      setUrl("");
      setNotice("Referência cadastrada. Confirme os metadados para marcá-la como validada.");
      queryClient.invalidateQueries({ queryKey: ["project-references", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-bibliography", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const validateMutation = useMutation({
    mutationFn: (refId: string) => libraryService.validateReference(projectId!, refId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-references", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-bibliography", projectId] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (refId: string) => libraryService.deleteReference(projectId!, refId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-references", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-bibliography", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const createCitationMutation = useMutation({
    mutationFn: () =>
      exportService.createCitation(projectId!, {
        reference_id: citeRefId,
        section_id: citeSectionId,
        citation_type: citeType,
        page_reference: citePage || undefined,
      }),
    onSuccess: (created) => {
      setCitePage("");
      setNotice(
        `Citação registrada: ${created.formatted_in_text} (pronta para copiar e colar no Documento Mestre).`
      );
      queryClient.invalidateQueries({ queryKey: ["project-citations", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-references", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-bibliography", projectId] });
    },
  });

  const deleteCitationMutation = useMutation({
    mutationFn: (citationId: string) =>
      exportService.deleteCitation(projectId!, citationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-citations", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-references", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-bibliography", projectId] });
    },
  });

  const handleDownloadBibtex = async () => {
    const blob = await exportService.downloadBibtex(projectId!);
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = "referencias.bib";
    a.click();
    URL.revokeObjectURL(blobUrl);
  };

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs text-muted-foreground">
              Gerenciador Bibliográfico & Formatação (ABNT / APA / IEEE / Vancouver)
            </p>
            <h1 className="text-2xl font-semibold tracking-tight">
              {projectQuery.data?.title || "Carregando..."}
            </h1>
          </div>
          <Button variant="outline" size="sm" onClick={handleDownloadBibtex}>
            <Download className="h-4 w-4" />
            Exportar BibTeX (.bib)
          </Button>
        </div>
        {projectId && <ProjectSubNav projectId={projectId} />}
      </div>

      {notice && <Alert variant="success">{notice}</Alert>}

      {/* Auditoria Bibliografica & Preview por Norma */}
      {bibQuery.data && (
        <Card>
          <CardHeader className="pb-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <CardTitle className="text-base">
                Auditoria e Lista Formatada ({bibQuery.data.citation_style})
              </CardTitle>
              <CardDescription className="text-xs">
                Total: {bibQuery.data.total_references} · Citadas:{" "}
                {bibQuery.data.cited_count} · Não utilizadas:{" "}
                <strong>{bibQuery.data.unused_count}</strong> · Não validadas:{" "}
                <strong>{bibQuery.data.unvalidated_count}</strong>
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Label className="text-xs">Norma:</Label>
              <select
                className="h-9 rounded-md border border-input bg-card px-3 text-xs"
                value={previewStyle}
                onChange={(e) =>
                  setPreviewStyle(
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
          </CardHeader>
          <CardContent className="space-y-2.5">
            {bibQuery.data.entries.length === 0 ? (
              <p className="text-xs text-muted-foreground">
                Cadastre referências abaixo para visualizar a lista formatada na norma escolhida.
              </p>
            ) : (
              bibQuery.data.entries.map((entry) => (
                <div
                  key={entry.reference_id}
                  className="rounded-md border border-border p-3 space-y-1.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="secondary">{entry.formatted_in_text}</Badge>
                      {entry.citations_count === 0 ? (
                        <Badge variant="outline" className="text-amber-700 border-amber-300">
                          Não utilizada no texto
                        </Badge>
                      ) : (
                        <Badge variant="success">
                          {entry.citations_count} citação(ões)
                        </Badge>
                      )}
                      {!entry.is_validated && (
                        <Badge variant="outline">Pendente de conferência</Badge>
                      )}
                    </div>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 text-xs"
                      onClick={() => {
                        navigator.clipboard.writeText(entry.formatted_in_text);
                        setNotice(`Citação ${entry.formatted_in_text} copiada.`);
                      }}
                    >
                      <Copy className="h-3 w-3" />
                      Copiar citação
                    </Button>
                  </div>
                  <p className="font-serif text-sm text-foreground">
                    {entry.formatted_reference}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      )}

      {/* Registrar Citacao em Secao */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">
            Vincular Citação a uma Seção do Documento Mestre
          </CardTitle>
          <CardDescription className="text-xs">
            Rastreia quais referências estão efetivamente citadas no manuscrito e identifica referências sobrando.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-5 items-end">
          <div className="sm:col-span-2 space-y-1">
            <Label className="text-xs">Referência</Label>
            <select
              className="flex h-9 w-full rounded-md border border-input bg-card px-2.5 text-xs"
              value={citeRefId}
              onChange={(e) => setCiteRefId(e.target.value)}
            >
              <option value="">Selecione...</option>
              {refsQuery.data?.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title} ({r.year || "s.d."})
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <Label className="text-xs">Seção</Label>
            <select
              className="flex h-9 w-full rounded-md border border-input bg-card px-2.5 text-xs"
              value={citeSectionId}
              onChange={(e) => setCiteSectionId(e.target.value)}
            >
              <option value="">Selecione...</option>
              {sectionsQuery.data?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <Label className="text-xs">Tipo / Página</Label>
            <div className="flex gap-1.5">
              <select
                className="h-9 rounded-md border border-input bg-card px-2 text-xs"
                value={citeType}
                onChange={(e) =>
                  setCiteType(e.target.value as "DIRECT" | "INDIRECT" | "APUD")
                }
              >
                <option value="INDIRECT">Indireta</option>
                <option value="DIRECT">Direta</option>
                <option value="APUD">Apud</option>
              </select>
              <Input
                className="h-9 text-xs"
                placeholder="p. 12"
                value={citePage}
                onChange={(e) => setCitePage(e.target.value)}
              />
            </div>
          </div>
          <Button
            size="sm"
            className="h-9"
            disabled={!citeRefId || !citeSectionId || createCitationMutation.isPending}
            onClick={() => createCitationMutation.mutate()}
          >
            <Link2 className="h-3.5 w-3.5" />
            Vincular citação
          </Button>
        </CardContent>
        {citationsQuery.data && citationsQuery.data.length > 0 && (
          <CardContent className="pt-0 space-y-1.5">
            {citationsQuery.data.map((c) => (
              <div
                key={c.id}
                className="flex items-center justify-between rounded border border-border px-3 py-1.5 text-xs"
              >
                <span>
                  <strong>{c.formatted_in_text}</strong> · {c.citation_type}
                  {c.page_reference ? ` · p. ${c.page_reference}` : ""}
                </span>
                <button
                  type="button"
                  onClick={() => deleteCitationMutation.mutate(c.id)}
                  className="text-muted-foreground hover:text-destructive"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </CardContent>
        )}
      </Card>

      {/* Cadastro Manual de Referencia */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Cadastrar Referência Bibliográfica</CardTitle>
          <CardDescription>
            Referências só são marcadas como validadas após conferência explícita do pesquisador.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label>Tipo</Label>
              <select
                className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                value={refType}
                onChange={(e) => setRefType(e.target.value as ReferenceType)}
              >
                {(Object.keys(REFERENCE_TYPE_LABELS) as ReferenceType[]).map((k) => (
                  <option key={k} value={k}>
                    {REFERENCE_TYPE_LABELS[k]}
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2 space-y-1.5">
              <Label>Título *</Label>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2 space-y-1.5">
              <Label>Autores (separados por ;)</Label>
              <Input
                placeholder="SOUZA, Maria; PEREIRA, Ricardo"
                value={authors}
                onChange={(e) => setAuthors(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Ano</Label>
              <Input
                type="number"
                value={year}
                onChange={(e) => setYear(e.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-4">
            <div className="space-y-1.5">
              <Label>Periódico</Label>
              <Input value={journal} onChange={(e) => setJournal(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>Editora</Label>
              <Input value={publisher} onChange={(e) => setPublisher(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>Volume</Label>
              <Input value={volume} onChange={(e) => setVolume(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>Páginas</Label>
              <Input
                placeholder="10-25"
                value={pages}
                onChange={(e) => setPages(e.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>DOI</Label>
              <Input value={doi} onChange={(e) => setDoi(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>URL</Label>
              <Input value={url} onChange={(e) => setUrl(e.target.value)} />
            </div>
          </div>
        </CardContent>
        <CardFooter>
          <Button
            disabled={title.trim().length < 2 || createMutation.isPending}
            onClick={() => createMutation.mutate()}
          >
            {createMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
            Adicionar referência
          </Button>
        </CardFooter>
      </Card>

      {/* Gestao das Referencias Cadastradas */}
      <div className="space-y-3">
        {refsQuery.data?.map((ref) => (
          <Card key={ref.id}>
            <CardContent className="p-4 flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="secondary">
                    {REFERENCE_TYPE_LABELS[ref.reference_type]}
                  </Badge>
                  <Badge variant={ref.is_validated ? "success" : "outline"}>
                    {ref.is_validated ? "Validada" : "Pendente de conferência"}
                  </Badge>
                  <Badge variant="outline">
                    {ref.citations_count} citação(ões)
                  </Badge>
                </div>
                <p className="text-sm font-medium">{ref.title}</p>
                <p className="text-xs text-muted-foreground">
                  {ref.authors.length > 0 ? ref.authors.join("; ") : "Autor não informado"}{" "}
                  · {ref.year || "s.d."}
                  {ref.journal ? ` · ${ref.journal}` : ""}
                  {ref.doi ? ` · DOI: ${ref.doi}` : ""}
                </p>
                {ref.missing_required_fields.length > 0 && (
                  <div className="flex items-center gap-1.5 text-xs text-amber-700">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                    <span>
                      Campos obrigatórios ausentes: {ref.missing_required_fields.join(", ")}
                    </span>
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {!ref.is_validated && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => validateMutation.mutate(ref.id)}
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Validar
                  </Button>
                )}
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => deleteMutation.mutate(ref.id)}
                >
                  <Trash2 className="h-4 w-4 text-muted-foreground" />
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
