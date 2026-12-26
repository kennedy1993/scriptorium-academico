import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  BookPlus,
  CheckCircle2,
  Download,
  Eye,
  FileText,
  Loader2,
  Search,
  Trash2,
  Upload,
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
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { academicService } from "@/services/academicService";
import { ApiClientError } from "@/services/api";
import { libraryService } from "@/services/libraryService";
import type { AcademicDocument } from "@/types/library";

export function LibraryPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadCategory, setUploadCategory] = useState("");
  const [uploadTags, setUploadTags] = useState("");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const [selectedDoc, setSelectedDoc] = useState<AcademicDocument | null>(null);
  const [viewerMode, setViewerMode] = useState<"metadata" | "chunks" | "pdf">("metadata");
  const [pdfPreviewUrl, setPdfPreviewUrl] = useState<string | null>(null);

  // Edicao de metadados
  const [metaTitle, setMetaTitle] = useState("");
  const [metaAuthors, setMetaAuthors] = useState("");
  const [metaYear, setMetaYear] = useState("");
  const [metaJournal, setMetaJournal] = useState("");
  const [metaDoi, setMetaDoi] = useState("");
  const [metaKeywords, setMetaKeywords] = useState("");

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => academicService.getProject(projectId!),
    enabled: Boolean(projectId),
  });

  const docsQuery = useQuery({
    queryKey: ["project-documents", projectId, search, categoryFilter],
    queryFn: () =>
      libraryService.listDocuments(projectId!, {
        search: search || undefined,
        category: categoryFilter || undefined,
      }),
    enabled: Boolean(projectId),
  });

  const chunksQuery = useQuery({
    queryKey: ["document-chunks", projectId, selectedDoc?.id],
    queryFn: () => libraryService.listChunks(projectId!, selectedDoc!.id),
    enabled: Boolean(projectId && selectedDoc && viewerMode === "chunks"),
  });

  useEffect(() => {
    if (selectedDoc) {
      setMetaTitle(selectedDoc.doc_metadata?.extracted_title || "");
      setMetaAuthors((selectedDoc.doc_metadata?.authors || []).join("; "));
      setMetaYear(
        selectedDoc.doc_metadata?.publication_year
          ? String(selectedDoc.doc_metadata.publication_year)
          : ""
      );
      setMetaJournal(selectedDoc.doc_metadata?.journal_or_publisher || "");
      setMetaDoi(selectedDoc.doc_metadata?.doi || "");
      setMetaKeywords((selectedDoc.doc_metadata?.keywords || []).join(", "));
    }
  }, [selectedDoc]);

  useEffect(() => {
    let activeUrl: string | null = null;
    if (viewerMode === "pdf" && selectedDoc && selectedDoc.mime_type === "application/pdf") {
      libraryService
        .fetchFileBlob(projectId!, selectedDoc.id, true)
        .then((blob) => {
          activeUrl = URL.createObjectURL(blob);
          setPdfPreviewUrl(activeUrl);
        })
        .catch(() => setPdfPreviewUrl(null));
    } else {
      setPdfPreviewUrl(null);
    }
    return () => {
      if (activeUrl) URL.revokeObjectURL(activeUrl);
    };
  }, [viewerMode, selectedDoc, projectId]);

  const uploadMutation = useMutation({
    mutationFn: () =>
      libraryService.uploadDocument(projectId!, {
        file: selectedFile!,
        category: uploadCategory || undefined,
        tags: uploadTags || undefined,
      }),
    onSuccess: (doc) => {
      setSelectedFile(null);
      setUploadCategory("");
      setUploadTags("");
      setSelectedDoc(doc);
      setFeedback({
        type: "success",
        text: `Documento "${doc.original_filename}" processado (${doc.chunks_count} trechos extraídos). Confira os metadados antes de validar.`,
      });
      queryClient.invalidateQueries({ queryKey: ["project-documents", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => {
      const msg =
        err instanceof ApiClientError
          ? err.message
          : "Não foi possível enviar o documento.";
      setFeedback({ type: "error", text: msg });
    },
  });

  const updateMetaMutation = useMutation({
    mutationFn: (markVerified: boolean) =>
      libraryService.updateDocument(projectId!, selectedDoc!.id, {
        doc_metadata: {
          extracted_title: metaTitle || undefined,
          authors: metaAuthors
            .split(";")
            .map((a) => a.trim())
            .filter(Boolean),
          publication_year: metaYear ? Number(metaYear) : null,
          journal_or_publisher: metaJournal || undefined,
          doi: metaDoi || undefined,
          keywords: metaKeywords
            .split(",")
            .map((k) => k.trim())
            .filter(Boolean),
          mark_verified: markVerified,
        },
      }),
    onSuccess: (updated) => {
      setSelectedDoc(updated);
      setFeedback({ type: "success", text: "Metadados do documento salvos com sucesso." });
      queryClient.invalidateQueries({ queryKey: ["project-documents", projectId] });
    },
  });

  const createRefMutation = useMutation({
    mutationFn: (docId: string) =>
      libraryService.createReferenceFromDocument(projectId!, docId),
    onSuccess: () => {
      setFeedback({
        type: "success",
        text: "Referência bibliográfica criada na aba Referências.",
      });
      queryClient.invalidateQueries({ queryKey: ["project-references", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (docId: string) => libraryService.deleteDocument(projectId!, docId),
    onSuccess: (_, deletedId) => {
      if (selectedDoc?.id === deletedId) setSelectedDoc(null);
      queryClient.invalidateQueries({ queryKey: ["project-documents", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const handleDownload = async (doc: AcademicDocument) => {
    const blob = await libraryService.fetchFileBlob(projectId!, doc.id, false);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = doc.original_filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <div>
          <p className="text-xs text-muted-foreground">Biblioteca Acadêmica</p>
          <h1 className="text-2xl font-semibold tracking-tight">
            {projectQuery.data?.title || "Carregando..."}
          </h1>
        </div>
        {projectId && <ProjectSubNav projectId={projectId} />}
      </div>

      {feedback && (
        <Alert variant={feedback.type === "error" ? "destructive" : "success"}>
          {feedback.text}
        </Alert>
      )}

      {/* Upload */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Enviar Artigo ou Documento Científico</CardTitle>
          <CardDescription>
            Suporte a PDF e DOCX (até 50 MB). A plataforma valida a assinatura binária, detecta duplicidades (SHA-256) e extrai texto preservando a numeração das páginas.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-4 items-end">
          <div className="sm:col-span-2 space-y-1.5">
            <Label htmlFor="doc-file">Arquivo PDF ou DOCX</Label>
            <Input
              id="doc-file"
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="doc-cat">Categoria</Label>
            <Input
              id="doc-cat"
              placeholder="Ex.: Marco Teórico"
              value={uploadCategory}
              onChange={(e) => setUploadCategory(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="doc-tags">Palavras-chave (vírgula)</Label>
            <div className="flex gap-2">
              <Input
                id="doc-tags"
                placeholder="rag, metodologia"
                value={uploadTags}
                onChange={(e) => setUploadTags(e.target.value)}
              />
              <Button
                disabled={!selectedFile || uploadMutation.isPending}
                onClick={() => uploadMutation.mutate()}
              >
                {uploadMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Upload className="h-4 w-4" />
                )}
                Enviar
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Filtros */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-muted-foreground absolute left-3 top-3" />
          <Input
            className="pl-9"
            placeholder="Pesquisar por título, autor, palavra-chave ou nome do arquivo..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Input
          className="sm:w-60"
          placeholder="Filtrar por categoria..."
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
        />
      </div>

      {/* Lista + Painel de Inspecao */}
      <div className="grid gap-5 lg:grid-cols-12 items-start">
        <div className="lg:col-span-5 space-y-3">
          {docsQuery.isLoading && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground py-6">
              <Loader2 className="h-4 w-4 animate-spin" />
              Carregando documentos...
            </div>
          )}

          {docsQuery.data?.length === 0 && (
            <Card>
              <CardContent className="py-10 text-center text-sm text-muted-foreground">
                Nenhum documento cadastrado na biblioteca deste projeto.
              </CardContent>
            </Card>
          )}

          {docsQuery.data?.map((doc) => {
            const isVerified = doc.doc_metadata?.validation_status !== "UNVERIFIED";
            return (
              <Card
                key={doc.id}
                className={
                  selectedDoc?.id === doc.id
                    ? "border-primary ring-1 ring-primary cursor-pointer"
                    : "cursor-pointer hover:border-primary/40"
                }
                onClick={() => setSelectedDoc(doc)}
              >
                <CardContent className="p-4 space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-start gap-2.5 min-w-0">
                      <FileText className="h-4 w-4 text-primary mt-0.5 shrink-0" />
                      <div className="min-w-0">
                        <p className="text-sm font-medium leading-snug line-clamp-2">
                          {doc.doc_metadata?.extracted_title || doc.original_filename}
                        </p>
                        <p className="text-xs text-muted-foreground truncate">
                          {doc.original_filename}
                        </p>
                      </div>
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={(e) => {
                        e.stopPropagation();
                        if (window.confirm(`Remover "${doc.original_filename}"?`)) {
                          deleteMutation.mutate(doc.id);
                        }
                      }}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground hover:text-destructive" />
                    </Button>
                  </div>

                  <div className="flex flex-wrap gap-1.5">
                    {doc.category && <Badge variant="secondary">{doc.category}</Badge>}
                    {doc.page_count && (
                      <Badge variant="outline">{doc.page_count} pág.</Badge>
                    )}
                    <Badge variant="outline">{doc.chunks_count} trechos</Badge>
                    <Badge variant={isVerified ? "success" : "outline"}>
                      {isVerified ? "Metadados validados" : "Não validado"}
                    </Badge>
                  </div>

                  {doc.processing_status === "NO_TEXT_LAYER" && (
                    <div className="flex items-center gap-1.5 text-xs text-amber-700 bg-amber-50 p-2 rounded">
                      <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                      <span>PDF sem camada de texto pesquisável (requer OCR).</span>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2 pt-1">
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 text-xs"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDownload(doc);
                      }}
                    >
                      <Download className="h-3 w-3" />
                      Baixar
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 text-xs"
                      onClick={(e) => {
                        e.stopPropagation();
                        createRefMutation.mutate(doc.id);
                      }}
                    >
                      <BookPlus className="h-3 w-3" />
                      Gerar Referência
                    </Button>
                    <Button
                      asChild
                      variant="outline"
                      size="sm"
                      className="h-7 text-xs"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Link to={`/projetos/${projectId}/fichamentos?doc=${doc.id}`}>
                        Fichar
                      </Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Painel direito: Metadados / Texto por Pagina / Viewer PDF */}
        <Card className="lg:col-span-7">
          {!selectedDoc ? (
            <CardContent className="py-16 text-center text-sm text-muted-foreground">
              Selecione um documento à esquerda para conferir metadados, visualizar o PDF ou ler os trechos extraídos por página.
            </CardContent>
          ) : (
            <>
              <CardHeader className="pb-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="min-w-0">
                  <CardTitle className="text-base truncate">
                    {selectedDoc.doc_metadata?.extracted_title ||
                      selectedDoc.original_filename}
                  </CardTitle>
                  <CardDescription className="text-xs">
                    SHA-256: {selectedDoc.file_hash_sha256.slice(0, 16)}...
                  </CardDescription>
                </div>
                <div className="flex gap-1">
                  <Button
                    size="sm"
                    variant={viewerMode === "metadata" ? "default" : "outline"}
                    onClick={() => setViewerMode("metadata")}
                  >
                    Metadados
                  </Button>
                  <Button
                    size="sm"
                    variant={viewerMode === "chunks" ? "default" : "outline"}
                    onClick={() => setViewerMode("chunks")}
                  >
                    Trechos/Páginas
                  </Button>
                  {selectedDoc.mime_type === "application/pdf" && (
                    <Button
                      size="sm"
                      variant={viewerMode === "pdf" ? "default" : "outline"}
                      onClick={() => setViewerMode("pdf")}
                    >
                      <Eye className="h-3.5 w-3.5" />
                      PDF
                    </Button>
                  )}
                </div>
              </CardHeader>

              <CardContent className="space-y-4">
                {viewerMode === "metadata" && (
                  <div className="space-y-3">
                    <div className="space-y-1.5">
                      <Label>Título da obra</Label>
                      <Input
                        value={metaTitle}
                        onChange={(e) => setMetaTitle(e.target.value)}
                      />
                    </div>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div className="space-y-1.5">
                        <Label>Autores (separados por ;)</Label>
                        <Input
                          placeholder="Silva, A.; Costa, B."
                          value={metaAuthors}
                          onChange={(e) => setMetaAuthors(e.target.value)}
                        />
                      </div>
                      <div className="space-y-1.5">
                        <Label>Ano de publicação</Label>
                        <Input
                          type="number"
                          value={metaYear}
                          onChange={(e) => setMetaYear(e.target.value)}
                        />
                      </div>
                    </div>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div className="space-y-1.5">
                        <Label>Periódico / Editora</Label>
                        <Input
                          value={metaJournal}
                          onChange={(e) => setMetaJournal(e.target.value)}
                        />
                      </div>
                      <div className="space-y-1.5">
                        <Label>DOI</Label>
                        <Input
                          placeholder="10.xxxx/..."
                          value={metaDoi}
                          onChange={(e) => setMetaDoi(e.target.value)}
                        />
                      </div>
                    </div>
                    <div className="space-y-1.5">
                      <Label>Palavras-chave (separadas por vírgula)</Label>
                      <Input
                        value={metaKeywords}
                        onChange={(e) => setMetaKeywords(e.target.value)}
                      />
                    </div>
                    <div className="flex flex-wrap gap-2 pt-2">
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={updateMetaMutation.isPending}
                        onClick={() => updateMetaMutation.mutate(false)}
                      >
                        Salvar rascunho
                      </Button>
                      <Button
                        size="sm"
                        disabled={updateMetaMutation.isPending}
                        onClick={() => updateMetaMutation.mutate(true)}
                      >
                        <CheckCircle2 className="h-4 w-4" />
                        Conferir e validar metadados
                      </Button>
                    </div>
                  </div>
                )}

                {viewerMode === "chunks" && (
                  <div className="space-y-3 max-h-[540px] overflow-y-auto">
                    {chunksQuery.isLoading && (
                      <p className="text-xs text-muted-foreground">Carregando trechos...</p>
                    )}
                    {chunksQuery.data?.map((chunk) => (
                      <div
                        key={chunk.id}
                        className="rounded-md border border-border p-3 space-y-1.5"
                      >
                        <div className="flex items-center justify-between">
                          <Badge variant="secondary">
                            {chunk.page_number
                              ? `Página ${chunk.page_number}`
                              : "Sem numeração fixa (DOCX)"}
                          </Badge>
                          <span className="text-[11px] text-muted-foreground">
                            Trecho #{chunk.chunk_index + 1} · ~{chunk.token_count} tokens
                          </span>
                        </div>
                        <p className="text-xs leading-relaxed whitespace-pre-wrap text-foreground">
                          {chunk.content}
                        </p>
                      </div>
                    ))}
                  </div>
                )}

                {viewerMode === "pdf" && (
                  <div className="h-[600px] rounded-md border border-border overflow-hidden bg-secondary/30">
                    {pdfPreviewUrl ? (
                      <iframe
                        src={pdfPreviewUrl}
                        title={selectedDoc.original_filename}
                        className="w-full h-full"
                      />
                    ) : (
                      <div className="flex items-center justify-center h-full text-sm text-muted-foreground">
                        Carregando visualizador PDF...
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
