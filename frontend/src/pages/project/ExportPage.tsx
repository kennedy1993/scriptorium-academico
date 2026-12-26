import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileDown, FileText, Loader2, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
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
import { ApiClientError } from "@/services/api";
import {
  type ExportRecord,
  type ExportTemplatePayload,
  exportService,
} from "@/services/exportService";

export function ExportPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const queryClient = useQueryClient();

  const [exportFormat, setExportFormat] = useState<"DOCX" | "PDF">("PDF");
  const [template, setTemplate] = useState<ExportTemplatePayload>({
    include_cover: true,
    include_title_page: true,
    include_toc: true,
    include_page_numbers: true,
    include_references: true,
    include_ai_transparency_appendix: false,
    citation_style: "ABNT",
    font_family: "Times New Roman",
    font_size_pt: 12,
    line_spacing: 1.5,
    margins_cm: { top: 3.0, left: 3.0, bottom: 2.0, right: 2.0 },
    city: "",
  });
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => academicService.getProject(projectId!),
    enabled: Boolean(projectId),
  });

  const exportsQuery = useQuery({
    queryKey: ["project-exports", projectId],
    queryFn: () => exportService.listExports(projectId!),
    enabled: Boolean(projectId),
  });

  useEffect(() => {
    if (projectQuery.data?.settings?.citation_style) {
      setTemplate((prev) => ({
        ...prev,
        citation_style: projectQuery.data!.settings!.citation_style,
      }));
    }
  }, [projectQuery.data]);

  const triggerDownload = async (record: ExportRecord) => {
    const blob = await exportService.downloadExport(projectId!, record.id);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = record.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const createExportMutation = useMutation({
    mutationFn: () =>
      exportService.createExport(projectId!, {
        export_format: exportFormat,
        template,
      }),
    onSuccess: async (record) => {
      setFeedback({
        type: "success",
        text: `Documento ${record.export_format} gerado com sucesso (${record.filename}). Iniciando download...`,
      });
      queryClient.invalidateQueries({ queryKey: ["project-exports", projectId] });
      await triggerDownload(record);
    },
    onError: (err) => {
      setFeedback({
        type: "error",
        text:
          err instanceof ApiClientError
            ? err.message
            : "Não foi possível gerar a exportação.",
      });
    },
  });

  const deleteExportMutation = useMutation({
    mutationFn: (exportId: string) => exportService.deleteExport(projectId!, exportId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-exports", projectId] });
    },
  });

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <div>
          <p className="text-xs text-muted-foreground">
            Exportação de Documentos (DOCX e PDF)
          </p>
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

      <div className="grid gap-6 lg:grid-cols-12 items-start">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="text-base">Modelo Configurável de Exportação</CardTitle>
            <CardDescription>
              Preserva toda a hierarquia do Documento Mestre, tabelas, citações e referências conforme as normas institucionais.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label>Formato final</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={exportFormat}
                  onChange={(e) => setExportFormat(e.target.value as "DOCX" | "PDF")}
                >
                  <option value="PDF">PDF (Pronto para entrega)</option>
                  <option value="DOCX">DOCX (Editável Word/LibreOffice)</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label>Norma bibliográfica</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={template.citation_style}
                  onChange={(e) =>
                    setTemplate({
                      ...template,
                      citation_style: e.target.value as
                        | "ABNT"
                        | "APA"
                        | "IEEE"
                        | "VANCOUVER",
                    })
                  }
                >
                  <option value="ABNT">ABNT</option>
                  <option value="APA">APA</option>
                  <option value="IEEE">IEEE</option>
                  <option value="VANCOUVER">Vancouver</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label>Cidade (Capa / Folha de Rosto)</Label>
                <Input
                  placeholder="Ex.: São Paulo"
                  value={template.city}
                  onChange={(e) => setTemplate({ ...template, city: e.target.value })}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label>Tipografia</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={template.font_family}
                  onChange={(e) =>
                    setTemplate({ ...template, font_family: e.target.value })
                  }
                >
                  <option value="Times New Roman">Times New Roman</option>
                  <option value="Arial">Arial</option>
                  <option value="Liberation Serif">Liberation Serif</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label>Tamanho da fonte (pt)</Label>
                <Input
                  type="number"
                  min={10}
                  max={14}
                  value={template.font_size_pt}
                  onChange={(e) =>
                    setTemplate({ ...template, font_size_pt: Number(e.target.value) })
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label>Espaçamento entre linhas</Label>
                <Input
                  type="number"
                  step="0.1"
                  min={1.0}
                  max={2.5}
                  value={template.line_spacing}
                  onChange={(e) =>
                    setTemplate({ ...template, line_spacing: Number(e.target.value) })
                  }
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label>Margens em centímetros (padrão ABNT: 3 / 3 / 2 / 2)</Label>
              <div className="grid grid-cols-4 gap-2">
                {(["top", "left", "bottom", "right"] as const).map((side) => (
                  <div key={side} className="space-y-1">
                    <span className="text-[11px] text-muted-foreground">
                      {side === "top" && "Superior"}
                      {side === "left" && "Esquerda"}
                      {side === "bottom" && "Inferior"}
                      {side === "right" && "Direita"}
                    </span>
                    <Input
                      type="number"
                      step="0.5"
                      min={1}
                      max={5}
                      value={template.margins_cm[side]}
                      onChange={(e) =>
                        setTemplate({
                          ...template,
                          margins_cm: {
                            ...template.margins_cm,
                            [side]: Number(e.target.value),
                          },
                        })
                      }
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="grid gap-2.5 sm:grid-cols-2 border-t border-border pt-4 text-sm">
              {[
                { key: "include_cover", label: "Incluir Capa" },
                { key: "include_title_page", label: "Incluir Folha de Rosto" },
                { key: "include_toc", label: "Incluir Sumário" },
                { key: "include_page_numbers", label: "Numeração de páginas" },
                { key: "include_references", label: "Lista de Referências automática" },
                {
                  key: "include_ai_transparency_appendix",
                  label: "Anexo de transparência do uso de IA",
                },
              ].map((opt) => (
                <label key={opt.key} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={Boolean(
                      template[opt.key as keyof ExportTemplatePayload]
                    )}
                    onChange={(e) =>
                      setTemplate({
                        ...template,
                        [opt.key]: e.target.checked,
                      })
                    }
                  />
                  <span>{opt.label}</span>
                </label>
              ))}
            </div>
          </CardContent>
          <CardFooter>
            <Button
              disabled={createExportMutation.isPending}
              onClick={() => createExportMutation.mutate()}
            >
              {createExportMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <FileDown className="h-4 w-4" />
              )}
              Gerar e baixar {exportFormat}
            </Button>
          </CardFooter>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="text-base">Histórico de Exportações</CardTitle>
            <CardDescription>
              Baixe novamente qualquer versão exportada anteriormente.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {exportsQuery.data?.length === 0 && (
              <p className="text-sm text-muted-foreground">
                Nenhuma exportação gerada para este projeto ainda.
              </p>
            )}
            {exportsQuery.data?.map((exp) => (
              <div
                key={exp.id}
                className="flex items-start justify-between gap-2 rounded-md border border-border p-3"
              >
                <div className="flex items-start gap-2.5 min-w-0">
                  <FileText className="h-4 w-4 text-primary mt-0.5 shrink-0" />
                  <div className="min-w-0 space-y-1">
                    <p className="text-xs font-medium truncate">{exp.filename}</p>
                    <div className="flex flex-wrap gap-1.5">
                      <Badge variant="secondary">{exp.export_format}</Badge>
                      <Badge variant="outline">{exp.citation_style}</Badge>
                      {exp.file_size_bytes && (
                        <span className="text-[11px] text-muted-foreground">
                          {(exp.file_size_bytes / 1024).toFixed(1)} KB
                        </span>
                      )}
                    </div>
                    <p className="text-[10px] text-muted-foreground">
                      {new Date(exp.created_at).toLocaleString("pt-BR")}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <Button
                    size="icon"
                    variant="outline"
                    title="Baixar"
                    onClick={() => triggerDownload(exp)}
                  >
                    <Download className="h-3.5 w-3.5" />
                  </Button>
                  <Button
                    size="icon"
                    variant="ghost"
                    title="Remover"
                    onClick={() => deleteExportMutation.mutate(exp.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-muted-foreground" />
                  </Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
