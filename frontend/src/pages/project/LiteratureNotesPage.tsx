import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, Plus, Sparkles, Trash2, X } from "lucide-react";
import { useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";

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
import { aiService } from "@/services/aiService";
import { ApiClientError } from "@/services/api";
import { libraryService } from "@/services/libraryService";
import type { DirectQuote, IndirectQuote } from "@/types/library";

export function LiteratureNotesPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<"notes" | "reviews">("notes");
  const [notice, setNotice] = useState<string | null>(null);

  // Formulario dos 14 campos obrigatorios do Fichamento
  const [documentId, setDocumentId] = useState(searchParams.get("doc") || "");
  const [referenceId, setReferenceId] = useState("");
  const [title, setTitle] = useState("");
  const [bibliographicRef, setBibliographicRef] = useState("");
  const [studyObjective, setStudyObjective] = useState("");
  const [researchProblem, setResearchProblem] = useState("");
  const [theoreticalFramework, setTheoreticalFramework] = useState("");
  const [methodology, setMethodology] = useState("");
  const [mainResults, setMainResults] = useState("");
  const [contributions, setContributions] = useState("");
  const [limitations, setLimitations] = useState("");
  const [keyConcepts, setKeyConcepts] = useState("");
  const [sourcePages, setSourcePages] = useState("");
  const [observations, setObservations] = useState("");
  const [keywords, setKeywords] = useState("");
  const [directQuotes, setDirectQuotes] = useState<DirectQuote[]>([]);
  const [indirectQuotes, setIndirectQuotes] = useState<IndirectQuote[]>([]);

  // Formulario de Sintese Comparativa (LiteratureReview)
  const [revTitle, setRevTitle] = useState("");
  const [revScope, setRevScope] = useState("");
  const [revConvergences, setRevConvergences] = useState("");
  const [revDivergences, setRevDivergences] = useState("");
  const [revGaps, setRevGaps] = useState("");
  const [revSynthesis, setRevSynthesis] = useState("");

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => academicService.getProject(projectId!),
    enabled: Boolean(projectId),
  });

  const docsQuery = useQuery({
    queryKey: ["project-documents", projectId],
    queryFn: () => libraryService.listDocuments(projectId!),
    enabled: Boolean(projectId),
  });

  const refsQuery = useQuery({
    queryKey: ["project-references", projectId],
    queryFn: () => libraryService.listReferences(projectId!),
    enabled: Boolean(projectId),
  });

  const notesQuery = useQuery({
    queryKey: ["literature-notes", projectId],
    queryFn: () => libraryService.listLiteratureNotes(projectId!),
    enabled: Boolean(projectId),
  });

  const reviewsQuery = useQuery({
    queryKey: ["literature-reviews", projectId],
    queryFn: () => libraryService.listLiteratureReviews(projectId!),
    enabled: Boolean(projectId),
  });

  const createNoteMutation = useMutation({
    mutationFn: () =>
      libraryService.createLiteratureNote(projectId!, {
        document_id: documentId || null,
        reference_id: referenceId || null,
        title: title.trim(),
        bibliographic_reference: bibliographicRef || undefined,
        study_objective: studyObjective || undefined,
        research_problem: researchProblem || undefined,
        theoretical_framework: theoreticalFramework || undefined,
        methodology: methodology || undefined,
        main_results: mainResults || undefined,
        contributions: contributions || undefined,
        limitations: limitations || undefined,
        key_concepts: keyConcepts
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        direct_quotes: directQuotes.filter((q) => q.quote.trim().length >= 2),
        indirect_quotes: indirectQuotes.filter((q) => q.paraphrase.trim().length >= 2),
        source_pages: sourcePages || undefined,
        researcher_observations: observations || undefined,
        keywords: keywords
          .split(",")
          .map((k) => k.trim())
          .filter(Boolean),
      }),
    onSuccess: () => {
      setTitle("");
      setBibliographicRef("");
      setStudyObjective("");
      setResearchProblem("");
      setTheoreticalFramework("");
      setMethodology("");
      setMainResults("");
      setContributions("");
      setLimitations("");
      setKeyConcepts("");
      setSourcePages("");
      setObservations("");
      setKeywords("");
      setDirectQuotes([]);
      setIndirectQuotes([]);
      setNotice("Fichamento salvo com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["literature-notes", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const approveNoteMutation = useMutation({
    mutationFn: (noteId: string) =>
      libraryService.approveLiteratureNote(projectId!, noteId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["literature-notes", projectId] });
    },
  });

  const assistNoteMutation = useMutation({
    mutationFn: () =>
      aiService.assistLiteratureNote(projectId!, {
        document_id: documentId,
      }),
    onSuccess: () => {
      setNotice(
        "Rascunho de fichamento gerado com apoio da IA (status DRAFT_AI). Revise todos os campos e páginas antes de aprovar."
      );
      queryClient.invalidateQueries({ queryKey: ["literature-notes", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => {
      setNotice(
        err instanceof ApiClientError
          ? err.message
          : "Configure um provedor de IA para gerar fichamento assistido."
      );
    },
  });

  const deleteNoteMutation = useMutation({
    mutationFn: (noteId: string) =>
      libraryService.deleteLiteratureNote(projectId!, noteId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["literature-notes", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const createReviewMutation = useMutation({
    mutationFn: () =>
      libraryService.createLiteratureReview(projectId!, {
        title: revTitle.trim(),
        topic_scope: revScope || undefined,
        convergences: revConvergences || undefined,
        divergences: revDivergences || undefined,
        identified_gaps: revGaps || undefined,
        synthesis: revSynthesis || undefined,
      }),
    onSuccess: () => {
      setRevTitle("");
      setRevScope("");
      setRevConvergences("");
      setRevDivergences("");
      setRevGaps("");
      setRevSynthesis("");
      setNotice("Síntese comparativa registrada.");
      queryClient.invalidateQueries({ queryKey: ["literature-reviews", projectId] });
    },
  });

  const deleteReviewMutation = useMutation({
    mutationFn: (reviewId: string) =>
      libraryService.deleteLiteratureReview(projectId!, reviewId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["literature-reviews", projectId] });
    },
  });

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <div>
          <p className="text-xs text-muted-foreground">Fichamentos Inteligentes</p>
          <h1 className="text-2xl font-semibold tracking-tight">
            {projectQuery.data?.title || "Carregando..."}
          </h1>
        </div>
        {projectId && <ProjectSubNav projectId={projectId} />}
      </div>

      {notice && <Alert variant="success">{notice}</Alert>}

      <div className="flex gap-2">
        <Button
          size="sm"
          variant={activeTab === "notes" ? "default" : "outline"}
          onClick={() => setActiveTab("notes")}
        >
          Fichamentos ({notesQuery.data?.length ?? 0})
        </Button>
        <Button
          size="sm"
          variant={activeTab === "reviews" ? "default" : "outline"}
          onClick={() => setActiveTab("reviews")}
        >
          Sínteses Comparativas ({reviewsQuery.data?.length ?? 0})
        </Button>
      </div>

      {activeTab === "notes" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Novo Fichamento Estruturado</CardTitle>
              <CardDescription>
                Preserve o trecho original e a página exata nas citações diretas. Nunca invente páginas ausentes.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1.5">
                  <Label>Título do fichamento *</Label>
                  <Input
                    placeholder="Ex.: Fichamento — Autor (2025)"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Documento da biblioteca</Label>
                  <select
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                    value={documentId}
                    onChange={(e) => setDocumentId(e.target.value)}
                  >
                    <option value="">Opcional...</option>
                    {docsQuery.data?.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.doc_metadata?.extracted_title || d.original_filename}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label>Referência vinculada</Label>
                  <select
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                    value={referenceId}
                    onChange={(e) => setReferenceId(e.target.value)}
                  >
                    <option value="">Opcional...</option>
                    {refsQuery.data?.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.title} ({r.year || "s.d."})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label>Referência bibliográfica</Label>
                  <Input
                    placeholder="Ex.: SILVA, A. Título. Revista, 2025."
                    value={bibliographicRef}
                    onChange={(e) => setBibliographicRef(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Página(s) de origem</Label>
                  <Input
                    placeholder="Ex.: p. 12-28"
                    value={sourcePages}
                    onChange={(e) => setSourcePages(e.target.value)}
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label>Objetivo do estudo</Label>
                  <Textarea
                    value={studyObjective}
                    onChange={(e) => setStudyObjective(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Problema de pesquisa</Label>
                  <Textarea
                    value={researchProblem}
                    onChange={(e) => setResearchProblem(e.target.value)}
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label>Fundamentação teórica</Label>
                  <Textarea
                    value={theoreticalFramework}
                    onChange={(e) => setTheoreticalFramework(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Metodologia</Label>
                  <Textarea
                    value={methodology}
                    onChange={(e) => setMethodology(e.target.value)}
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1.5">
                  <Label>Principais resultados</Label>
                  <Textarea
                    value={mainResults}
                    onChange={(e) => setMainResults(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Contribuições</Label>
                  <Textarea
                    value={contributions}
                    onChange={(e) => setContributions(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Limitações</Label>
                  <Textarea
                    value={limitations}
                    onChange={(e) => setLimitations(e.target.value)}
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label>Conceitos importantes (vírgula)</Label>
                  <Input
                    value={keyConcepts}
                    onChange={(e) => setKeyConcepts(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Palavras-chave (vírgula)</Label>
                  <Input
                    value={keywords}
                    onChange={(e) => setKeywords(e.target.value)}
                  />
                </div>
              </div>

              {/* Citacoes diretas */}
              <div className="space-y-2 border-t border-border pt-3">
                <div className="flex items-center justify-between">
                  <Label>Citações diretas (trecho literal + página exata)</Label>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      setDirectQuotes((prev) => [
                        ...prev,
                        { quote: "", page_number: null },
                      ])
                    }
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Adicionar citação direta
                  </Button>
                </div>
                {directQuotes.map((dq, idx) => (
                  <div key={idx} className="flex gap-2 items-start">
                    <Textarea
                      className="min-h-[60px] flex-1"
                      placeholder="Trecho exatamente como aparece no documento..."
                      value={dq.quote}
                      onChange={(e) => {
                        const next = [...directQuotes];
                        next[idx] = { ...next[idx], quote: e.target.value };
                        setDirectQuotes(next);
                      }}
                    />
                    <Input
                      className="w-24"
                      type="number"
                      min={1}
                      placeholder="Pág."
                      value={dq.page_number ?? ""}
                      onChange={(e) => {
                        const next = [...directQuotes];
                        next[idx] = {
                          ...next[idx],
                          page_number: e.target.value ? Number(e.target.value) : null,
                        };
                        setDirectQuotes(next);
                      }}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      onClick={() =>
                        setDirectQuotes((prev) => prev.filter((_, i) => i !== idx))
                      }
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>

              {/* Citacoes indiretas */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label>Citações indiretas (paráfrases)</Label>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      setIndirectQuotes((prev) => [
                        ...prev,
                        { paraphrase: "", page_number: null },
                      ])
                    }
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Adicionar citação indireta
                  </Button>
                </div>
                {indirectQuotes.map((iq, idx) => (
                  <div key={idx} className="flex gap-2 items-start">
                    <Textarea
                      className="min-h-[60px] flex-1"
                      placeholder="Paráfrase elaborada pelo pesquisador..."
                      value={iq.paraphrase}
                      onChange={(e) => {
                        const next = [...indirectQuotes];
                        next[idx] = { ...next[idx], paraphrase: e.target.value };
                        setIndirectQuotes(next);
                      }}
                    />
                    <Input
                      className="w-24"
                      type="number"
                      min={1}
                      placeholder="Pág."
                      value={iq.page_number ?? ""}
                      onChange={(e) => {
                        const next = [...indirectQuotes];
                        next[idx] = {
                          ...next[idx],
                          page_number: e.target.value ? Number(e.target.value) : null,
                        };
                        setIndirectQuotes(next);
                      }}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      onClick={() =>
                        setIndirectQuotes((prev) => prev.filter((_, i) => i !== idx))
                      }
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>

              <div className="space-y-1.5">
                <Label>Observações críticas do pesquisador</Label>
                <Textarea
                  value={observations}
                  onChange={(e) => setObservations(e.target.value)}
                />
              </div>
            </CardContent>
            <CardFooter className="flex flex-wrap gap-2">
              <Button
                disabled={title.trim().length < 2 || createNoteMutation.isPending}
                onClick={() => createNoteMutation.mutate()}
              >
                {createNoteMutation.isPending && (
                  <Loader2 className="h-4 w-4 animate-spin" />
                )}
                Salvar fichamento manual
              </Button>
              <Button
                type="button"
                variant="outline"
                disabled={!documentId || assistNoteMutation.isPending}
                onClick={() => assistNoteMutation.mutate()}
              >
                {assistNoteMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                Pré-preencher com IA (Modo 5)
              </Button>
            </CardFooter>
          </Card>

          {/* Listagem */}
          <div className="space-y-3">
            {notesQuery.data?.map((note) => (
              <Card key={note.id}>
                <CardHeader className="pb-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1">
                      <CardTitle className="text-base">{note.title}</CardTitle>
                      {note.bibliographic_reference && (
                        <CardDescription>{note.bibliographic_reference}</CardDescription>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          note.approval_status === "APPROVED" ? "success" : "outline"
                        }
                      >
                        {note.approval_status === "APPROVED"
                          ? "Aprovado"
                          : "Rascunho"}
                      </Badge>
                      {note.approval_status !== "APPROVED" && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => approveNoteMutation.mutate(note.id)}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Aprovar
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => deleteNoteMutation.mutate(note.id)}
                      >
                        <Trash2 className="h-4 w-4 text-muted-foreground" />
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="grid gap-3 sm:grid-cols-2 text-xs">
                  {note.study_objective && (
                    <div>
                      <p className="font-semibold">Objetivo</p>
                      <p className="text-muted-foreground">{note.study_objective}</p>
                    </div>
                  )}
                  {note.methodology && (
                    <div>
                      <p className="font-semibold">Metodologia</p>
                      <p className="text-muted-foreground">{note.methodology}</p>
                    </div>
                  )}
                  {note.main_results && (
                    <div>
                      <p className="font-semibold">Principais resultados</p>
                      <p className="text-muted-foreground">{note.main_results}</p>
                    </div>
                  )}
                  {note.limitations && (
                    <div>
                      <p className="font-semibold">Limitações</p>
                      <p className="text-muted-foreground">{note.limitations}</p>
                    </div>
                  )}
                  {note.direct_quotes.length > 0 && (
                    <div className="sm:col-span-2 space-y-1">
                      <p className="font-semibold">Citações diretas</p>
                      {note.direct_quotes.map((q, i) => (
                        <blockquote
                          key={i}
                          className="border-l-2 border-primary pl-3 italic text-muted-foreground"
                        >
                          "{q.quote}"{" "}
                          {q.page_number ? `(p. ${q.page_number})` : "(pág. não informada)"}
                        </blockquote>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {activeTab === "reviews" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Nova Síntese Comparativa de Literatura
              </CardTitle>
              <CardDescription>
                Compare autores mapeando convergências, divergências e lacunas de pesquisa.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  placeholder="Título da síntese (ex.: Comparação sobre avaliação de RAG)"
                  value={revTitle}
                  onChange={(e) => setRevTitle(e.target.value)}
                />
                <Input
                  placeholder="Recorte temático"
                  value={revScope}
                  onChange={(e) => setRevScope(e.target.value)}
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <Textarea
                  placeholder="Convergências entre autores..."
                  value={revConvergences}
                  onChange={(e) => setRevConvergences(e.target.value)}
                />
                <Textarea
                  placeholder="Divergências entre autores..."
                  value={revDivergences}
                  onChange={(e) => setRevDivergences(e.target.value)}
                />
                <Textarea
                  placeholder="Lacunas identificadas..."
                  value={revGaps}
                  onChange={(e) => setRevGaps(e.target.value)}
                />
              </div>
              <Textarea
                placeholder="Síntese integradora..."
                value={revSynthesis}
                onChange={(e) => setRevSynthesis(e.target.value)}
              />
            </CardContent>
            <CardFooter>
              <Button
                disabled={revTitle.trim().length < 2 || createReviewMutation.isPending}
                onClick={() => createReviewMutation.mutate()}
              >
                Salvar síntese comparativa
              </Button>
            </CardFooter>
          </Card>

          <div className="space-y-3">
            {reviewsQuery.data?.map((rev) => (
              <Card key={rev.id}>
                <CardHeader className="pb-2 flex flex-row items-start justify-between">
                  <div>
                    <CardTitle className="text-base">{rev.title}</CardTitle>
                    {rev.topic_scope && (
                      <CardDescription>{rev.topic_scope}</CardDescription>
                    )}
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => deleteReviewMutation.mutate(rev.id)}
                  >
                    <Trash2 className="h-4 w-4 text-muted-foreground" />
                  </Button>
                </CardHeader>
                <CardContent className="grid gap-3 sm:grid-cols-3 text-xs">
                  {rev.convergences && (
                    <div>
                      <p className="font-semibold">Convergências</p>
                      <p className="text-muted-foreground">{rev.convergences}</p>
                    </div>
                  )}
                  {rev.divergences && (
                    <div>
                      <p className="font-semibold">Divergências</p>
                      <p className="text-muted-foreground">{rev.divergences}</p>
                    </div>
                  )}
                  {rev.identified_gaps && (
                    <div>
                      <p className="font-semibold">Lacunas</p>
                      <p className="text-muted-foreground">{rev.identified_gaps}</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
