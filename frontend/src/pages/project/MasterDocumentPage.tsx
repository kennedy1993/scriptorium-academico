import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  Check,
  CheckSquare,
  GitCompare,
  History,
  Loader2,
  Plus,
  RotateCcw,
  Save,
  StickyNote,
  Trash2,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ProjectSubNav } from "@/components/common/ProjectSubNav";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { AcademicEditor } from "@/features/master-document/AcademicEditor";
import { cn } from "@/lib/utils";
import { academicService } from "@/services/academicService";
import {
  type GuidanceItem,
  NOTE_TYPE_LABELS,
  type NoteType,
  SECTION_STATUS_LABELS,
  type SectionStatus,
  type SectionSummary,
} from "@/types/academic";

type RightPanelTab = "guidance" | "notes" | "versions";

export function MasterDocumentPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const queryClient = useQueryClient();

  const [selectedSectionId, setSelectedSectionId] = useState<string | null>(null);
  const [rightTab, setRightTab] = useState<RightPanelTab>("guidance");

  // Estado de edicao + autosave
  const [titleDraft, setTitleDraft] = useState("");
  const [statusDraft, setStatusDraft] = useState<SectionStatus>("IDEATION");
  const [contentDraft, setContentDraft] = useState<Record<string, unknown>>({
    type: "doc",
    content: [{ type: "paragraph" }],
  });
  const [saveState, setSaveState] = useState<"saved" | "saving" | "dirty" | "error">(
    "saved"
  );
  const [versionSummary, setVersionSummary] = useState("");

  // Criacao de nova secao / subsecao
  const [newSectionTitle, setNewSectionTitle] = useState("");
  const [newSectionAsChild, setNewSectionAsChild] = useState(false);

  // Novo item de orientacao personalizada (Modulo 8)
  const [customGuidanceLabel, setCustomGuidanceLabel] = useState("");

  // Nova nota de pesquisa
  const [noteType, setNoteType] = useState<NoteType>("IDEA");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");

  // Comparacao de versoes (diff)
  const [diffFrom, setDiffFrom] = useState<number | null>(null);
  const [diffTo, setDiffTo] = useState<number | null>(null);

  const autosaveTimerRef = useRef<number | null>(null);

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

  // Seleciona automaticamente a primeira secao
  useEffect(() => {
    if (!selectedSectionId && sectionsQuery.data && sectionsQuery.data.length > 0) {
      setSelectedSectionId(sectionsQuery.data[0].id);
    }
  }, [sectionsQuery.data, selectedSectionId]);

  const activeSectionQuery = useQuery({
    queryKey: ["section-detail", projectId, selectedSectionId],
    queryFn: () => academicService.getSection(projectId!, selectedSectionId!),
    enabled: Boolean(projectId && selectedSectionId),
  });

  const notesQuery = useQuery({
    queryKey: ["section-notes", projectId, selectedSectionId],
    queryFn: () => academicService.listNotes(projectId!, selectedSectionId || undefined),
    enabled: Boolean(projectId && selectedSectionId),
  });

  const versionsQuery = useQuery({
    queryKey: ["section-versions", projectId, selectedSectionId],
    queryFn: () => academicService.listVersions(projectId!, selectedSectionId!),
    enabled: Boolean(projectId && selectedSectionId),
  });

  const diffQuery = useQuery({
    queryKey: ["section-diff", projectId, selectedSectionId, diffFrom, diffTo],
    queryFn: () =>
      academicService.diffVersions(projectId!, selectedSectionId!, diffFrom!, diffTo!),
    enabled: Boolean(
      projectId && selectedSectionId && diffFrom !== null && diffTo !== null
    ),
  });

  // Sincroniza rascunho local quando troca de secao ou restaura versao
  useEffect(() => {
    if (activeSectionQuery.data) {
      setTitleDraft(activeSectionQuery.data.title);
      setStatusDraft(activeSectionQuery.data.status);
      setContentDraft(activeSectionQuery.data.content_json);
      setSaveState("saved");
      setDiffFrom(null);
      setDiffTo(null);
    }
  }, [activeSectionQuery.data]);

  const saveSectionMutation = useMutation({
    mutationFn: (payload: {
      sectionId: string;
      title?: string;
      status?: SectionStatus;
      content_json?: Record<string, unknown>;
      guidance_checklist?: GuidanceItem[];
      create_version?: boolean;
      change_summary?: string;
    }) => {
      const { sectionId, ...body } = payload;
      return academicService.updateSection(projectId!, sectionId, body);
    },
    onSuccess: (updated, vars) => {
      setSaveState("saved");
      queryClient.setQueryData(
        ["section-detail", projectId, updated.id],
        updated
      );
      queryClient.invalidateQueries({ queryKey: ["project-sections", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      if (vars.create_version) {
        setVersionSummary("");
        queryClient.invalidateQueries({
          queryKey: ["section-versions", projectId, updated.id],
        });
      }
    },
    onError: () => {
      setSaveState("error");
    },
  });

  // Autosave com debounce de 1.5s
  const scheduleAutosave = (
    sectionId: string,
    nextContent: Record<string, unknown>,
    nextTitle: string,
    nextStatus: SectionStatus
  ) => {
    setSaveState("dirty");
    if (autosaveTimerRef.current) {
      window.clearTimeout(autosaveTimerRef.current);
    }
    autosaveTimerRef.current = window.setTimeout(() => {
      setSaveState("saving");
      saveSectionMutation.mutate({
        sectionId,
        title: nextTitle,
        status: nextStatus,
        content_json: nextContent,
      });
    }, 1500);
  };

  useEffect(() => {
    return () => {
      if (autosaveTimerRef.current) {
        window.clearTimeout(autosaveTimerRef.current);
      }
    };
  }, []);

  const createSectionMutation = useMutation({
    mutationFn: () =>
      academicService.createSection(projectId!, {
        title: newSectionTitle.trim(),
        section_type: "CUSTOM",
        parent_section_id: newSectionAsChild ? selectedSectionId : null,
      }),
    onSuccess: (created) => {
      setNewSectionTitle("");
      queryClient.invalidateQueries({ queryKey: ["project-sections", projectId] });
      setSelectedSectionId(created.id);
    },
  });

  const deleteSectionMutation = useMutation({
    mutationFn: (secId: string) => academicService.deleteSection(projectId!, secId),
    onSuccess: (_, deletedId) => {
      queryClient.invalidateQueries({ queryKey: ["project-sections", projectId] });
      if (selectedSectionId === deletedId) {
        setSelectedSectionId(null);
      }
    },
  });

  const reorderMutation = useMutation({
    mutationFn: (
      items: Array<{ id: string; parent_section_id: string | null; order_index: number }>
    ) => academicService.reorderSections(projectId!, items),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["project-sections", projectId] });
    },
  });

  const createNoteMutation = useMutation({
    mutationFn: () =>
      academicService.createNote(projectId!, {
        section_id: selectedSectionId,
        note_type: noteType,
        title: noteTitle.trim(),
        content: noteContent.trim(),
      }),
    onSuccess: () => {
      setNoteTitle("");
      setNoteContent("");
      queryClient.invalidateQueries({
        queryKey: ["section-notes", projectId, selectedSectionId],
      });
    },
  });

  const deleteNoteMutation = useMutation({
    mutationFn: (noteId: string) => academicService.deleteNote(projectId!, noteId),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["section-notes", projectId, selectedSectionId],
      });
    },
  });

  const restoreVersionMutation = useMutation({
    mutationFn: (versionId: string) =>
      academicService.restoreVersion(projectId!, selectedSectionId!, versionId),
    onSuccess: (restored) => {
      queryClient.setQueryData(
        ["section-detail", projectId, restored.id],
        restored
      );
      queryClient.invalidateQueries({
        queryKey: ["section-versions", projectId, restored.id],
      });
      queryClient.invalidateQueries({ queryKey: ["project-sections", projectId] });
    },
  });

  // Organiza secoes em arvore (raiz + filhas)
  const orderedFlatTree = useMemo(() => {
    const all = sectionsQuery.data || [];
    const result: Array<{ section: SectionSummary; depth: number }> = [];
    const byParent = new Map<string | null, SectionSummary[]>();
    for (const sec of all) {
      const key = sec.parent_section_id;
      const list = byParent.get(key) || [];
      list.push(sec);
      byParent.set(key, list);
    }
    for (const list of byParent.values()) {
      list.sort((a, b) => a.order_index - b.order_index);
    }

    const walk = (parentId: string | null, depth: number) => {
      const children = byParent.get(parentId) || [];
      for (const child of children) {
        result.push({ section: child, depth });
        walk(child.id, depth + 1);
      }
    };
    walk(null, 0);
    return result;
  }, [sectionsQuery.data]);

  const moveSection = (target: SectionSummary, direction: -1 | 1) => {
    const all = sectionsQuery.data || [];
    const siblings = all
      .filter((s) => s.parent_section_id === target.parent_section_id)
      .sort((a, b) => a.order_index - b.order_index);
    const idx = siblings.findIndex((s) => s.id === target.id);
    const swapIdx = idx + direction;
    if (idx < 0 || swapIdx < 0 || swapIdx >= siblings.length) return;

    const reordered = [...siblings];
    [reordered[idx], reordered[swapIdx]] = [reordered[swapIdx], reordered[idx]];
    reorderMutation.mutate(
      reordered.map((item, orderIdx) => ({
        id: item.id,
        parent_section_id: item.parent_section_id,
        order_index: orderIdx,
      }))
    );
  };

  const handleToggleGuidance = (itemId: string) => {
    if (!activeSectionQuery.data) return;
    const updated = activeSectionQuery.data.guidance_checklist.map((g) =>
      g.id === itemId ? { ...g, completed: !g.completed } : g
    );
    saveSectionMutation.mutate({
      sectionId: activeSectionQuery.data.id,
      guidance_checklist: updated,
    });
  };

  const handleAddCustomGuidance = () => {
    if (!activeSectionQuery.data || !customGuidanceLabel.trim()) return;
    const updated: GuidanceItem[] = [
      ...activeSectionQuery.data.guidance_checklist,
      {
        id: `custom_${Date.now()}`,
        label: customGuidanceLabel.trim(),
        description: "Critério personalizado do pesquisador ou orientador.",
        completed: false,
        custom: true,
      },
    ];
    setCustomGuidanceLabel("");
    saveSectionMutation.mutate({
      sectionId: activeSectionQuery.data.id,
      guidance_checklist: updated,
    });
  };

  const handleRemoveGuidance = (itemId: string) => {
    if (!activeSectionQuery.data) return;
    const updated = activeSectionQuery.data.guidance_checklist.filter(
      (g) => g.id !== itemId
    );
    saveSectionMutation.mutate({
      sectionId: activeSectionQuery.data.id,
      guidance_checklist: updated,
    });
  };

  const handleManualSnapshot = () => {
    if (!selectedSectionId) return;
    if (autosaveTimerRef.current) {
      window.clearTimeout(autosaveTimerRef.current);
    }
    setSaveState("saving");
    saveSectionMutation.mutate({
      sectionId: selectedSectionId,
      title: titleDraft,
      status: statusDraft,
      content_json: contentDraft,
      create_version: true,
      change_summary: versionSummary.trim() || undefined,
    });
  };

  const activeSection = activeSectionQuery.data;

  return (
    <div className="space-y-4">
      {/* Cabecalho */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
        <div className="flex items-center gap-3 min-w-0">
          <Button asChild variant="ghost" size="sm" className="-ml-2">
            <Link to={`/projetos/${projectId}`}>
              <ArrowLeft className="h-4 w-4" />
              Planejamento
            </Link>
          </Button>
          <div className="min-w-0">
            <p className="text-xs text-muted-foreground">Documento Mestre</p>
            <h1 className="text-lg font-semibold truncate">
              {projectQuery.data?.title || "Carregando..."}
            </h1>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs">
          {saveState === "saving" && (
            <Badge variant="secondary" className="gap-1">
              <Loader2 className="h-3 w-3 animate-spin" />
              Salvando...
            </Badge>
          )}
          {saveState === "dirty" && (
            <Badge variant="outline">Alterações pendentes</Badge>
          )}
          {saveState === "saved" && (
            <Badge variant="success" className="gap-1">
              <Check className="h-3 w-3" />
              Salvo
            </Badge>
          )}
          {saveState === "error" && (
            <Badge variant="outline" className="text-destructive border-destructive">
              Erro ao salvar
            </Badge>
          )}
        </div>
      </div>

      {projectId && <ProjectSubNav projectId={projectId} />}

      {/* Layout 3 colunas */}
      <div className="grid gap-4 lg:grid-cols-12 items-start">
        {/* Coluna 1: Arvore de Secoes */}
        <Card className="lg:col-span-3">
          <CardHeader className="py-3 px-4">
            <CardTitle className="text-sm">Estrutura do Trabalho</CardTitle>
          </CardHeader>
          <CardContent className="p-3 pt-0 space-y-3">
            <div className="space-y-1">
              {orderedFlatTree.map(({ section, depth }) => (
                <div
                  key={section.id}
                  style={{ paddingLeft: `${depth * 14}px` }}
                  className={cn(
                    "group flex items-center justify-between gap-1 rounded-md px-2 py-1.5 text-sm cursor-pointer transition-colors",
                    selectedSectionId === section.id
                      ? "bg-primary/10 text-primary font-medium"
                      : "hover:bg-secondary text-foreground"
                  )}
                  onClick={() => setSelectedSectionId(section.id)}
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs leading-snug">{section.title}</p>
                    <p className="text-[10px] text-muted-foreground">
                      {section.word_count} palavras · v{section.current_version_number}
                    </p>
                  </div>
                  <div className="hidden group-hover:flex items-center shrink-0">
                    <button
                      type="button"
                      title="Mover para cima"
                      className="p-0.5 text-muted-foreground hover:text-foreground"
                      onClick={(e) => {
                        e.stopPropagation();
                        moveSection(section, -1);
                      }}
                    >
                      <ArrowUp className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      title="Mover para baixo"
                      className="p-0.5 text-muted-foreground hover:text-foreground"
                      onClick={(e) => {
                        e.stopPropagation();
                        moveSection(section, 1);
                      }}
                    >
                      <ArrowDown className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      title="Remover seção"
                      className="p-0.5 text-muted-foreground hover:text-destructive"
                      onClick={(e) => {
                        e.stopPropagation();
                        if (window.confirm(`Remover a seção "${section.title}"?`)) {
                          deleteSectionMutation.mutate(section.id);
                        }
                      }}
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="border-t border-border pt-3 space-y-2">
              <Input
                className="h-8 text-xs"
                placeholder="Título da nova seção..."
                value={newSectionTitle}
                onChange={(e) => setNewSectionTitle(e.target.value)}
              />
              <label className="flex items-center gap-2 text-[11px] text-muted-foreground">
                <input
                  type="checkbox"
                  checked={newSectionAsChild}
                  onChange={(e) => setNewSectionAsChild(e.target.checked)}
                />
                Criar como subseção da selecionada
              </label>
              <Button
                size="sm"
                variant="outline"
                className="w-full h-8 text-xs"
                disabled={!newSectionTitle.trim() || createSectionMutation.isPending}
                onClick={() => createSectionMutation.mutate()}
              >
                <Plus className="h-3.5 w-3.5" />
                Adicionar seção
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Coluna 2: Editor Academico Tiptap */}
        <div className="lg:col-span-6 space-y-3">
          {activeSectionQuery.isLoading && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground py-12 justify-center">
              <Loader2 className="h-4 w-4 animate-spin text-primary" />
              Carregando seção...
            </div>
          )}

          {activeSection && (
            <>
              <div className="flex flex-col sm:flex-row gap-2">
                <Input
                  className="font-semibold text-base flex-1"
                  value={titleDraft}
                  onChange={(e) => {
                    const next = e.target.value;
                    setTitleDraft(next);
                    scheduleAutosave(activeSection.id, contentDraft, next, statusDraft);
                  }}
                />
                <select
                  className="h-10 rounded-md border border-input bg-card px-3 text-sm"
                  value={statusDraft}
                  onChange={(e) => {
                    const next = e.target.value as SectionStatus;
                    setStatusDraft(next);
                    scheduleAutosave(activeSection.id, contentDraft, titleDraft, next);
                  }}
                >
                  {(Object.keys(SECTION_STATUS_LABELS) as SectionStatus[]).map((st) => (
                    <option key={st} value={st}>
                      {SECTION_STATUS_LABELS[st]}
                    </option>
                  ))}
                </select>
              </div>

              <AcademicEditor
                sectionId={activeSection.id}
                content={contentDraft}
                onChange={(json) => {
                  setContentDraft(json);
                  scheduleAutosave(activeSection.id, json, titleDraft, statusDraft);
                }}
              />

              {/* Barra de Snapshot de Versao */}
              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 rounded-md border border-border bg-card p-3">
                <Input
                  className="h-9 text-xs flex-1"
                  placeholder="Resumo opcional da versão (ex.: Revisão de argumentos com base na bibliografia)"
                  value={versionSummary}
                  onChange={(e) => setVersionSummary(e.target.value)}
                />
                <Button
                  size="sm"
                  disabled={saveSectionMutation.isPending}
                  onClick={handleManualSnapshot}
                >
                  <Save className="h-4 w-4" />
                  Salvar versão (v{activeSection.current_version_number + 1})
                </Button>
              </div>
            </>
          )}
        </div>

        {/* Coluna 3: Painel Contextual (Orientacoes / Notas / Versoes) */}
        <Card className="lg:col-span-3">
          <div className="grid grid-cols-3 border-b border-border p-1 gap-1">
            <button
              type="button"
              onClick={() => setRightTab("guidance")}
              className={cn(
                "flex items-center justify-center gap-1 rounded py-1.5 text-xs font-medium",
                rightTab === "guidance"
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-secondary"
              )}
            >
              <CheckSquare className="h-3.5 w-3.5" />
              Guia
            </button>
            <button
              type="button"
              onClick={() => setRightTab("notes")}
              className={cn(
                "flex items-center justify-center gap-1 rounded py-1.5 text-xs font-medium",
                rightTab === "notes"
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-secondary"
              )}
            >
              <StickyNote className="h-3.5 w-3.5" />
              Notas
            </button>
            <button
              type="button"
              onClick={() => setRightTab("versions")}
              className={cn(
                "flex items-center justify-center gap-1 rounded py-1.5 text-xs font-medium",
                rightTab === "versions"
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-secondary"
              )}
            >
              <History className="h-3.5 w-3.5" />
              Versões
            </button>
          </div>

          <CardContent className="p-3 space-y-3">
            {/* ABA 1: ORIENTACOES CONFIGURAVEIS (MODULO 8) */}
            {rightTab === "guidance" && activeSection && (
              <div className="space-y-3">
                <p className="text-[11px] text-muted-foreground">
                  Orientações configuráveis para estruturar esta seção. Adapte conforme exigências institucionais.
                </p>

                {activeSection.guidance_checklist.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    Nenhum item de orientação nesta seção. Adicione critérios abaixo.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {activeSection.guidance_checklist.map((item) => (
                      <div
                        key={item.id}
                        className="rounded-md border border-border p-2.5 space-y-1"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <label className="flex items-start gap-2 cursor-pointer text-xs font-medium leading-snug">
                            <input
                              type="checkbox"
                              className="mt-0.5"
                              checked={item.completed}
                              onChange={() => handleToggleGuidance(item.id)}
                            />
                            <span
                              className={
                                item.completed ? "line-through text-muted-foreground" : ""
                              }
                            >
                              {item.label}
                            </span>
                          </label>
                          <button
                            type="button"
                            title="Remover orientação"
                            className="text-muted-foreground hover:text-destructive"
                            onClick={() => handleRemoveGuidance(item.id)}
                          >
                            <Trash2 className="h-3 w-3" />
                          </button>
                        </div>
                        {item.description && (
                          <p className="text-[11px] text-muted-foreground pl-5">
                            {item.description}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                <div className="flex gap-1.5 pt-2 border-t border-border">
                  <Input
                    className="h-8 text-xs"
                    placeholder="Adicionar critério..."
                    value={customGuidanceLabel}
                    onChange={(e) => setCustomGuidanceLabel(e.target.value)}
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-8 px-2"
                    disabled={!customGuidanceLabel.trim()}
                    onClick={handleAddCustomGuidance}
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            )}

            {/* ABA 2: NOTAS, IDEIAS E ARGUMENTOS */}
            {rightTab === "notes" && (
              <div className="space-y-3">
                <div className="space-y-2 border-b border-border pb-3">
                  <select
                    className="flex h-8 w-full rounded-md border border-input bg-card px-2 text-xs"
                    value={noteType}
                    onChange={(e) => setNoteType(e.target.value as NoteType)}
                  >
                    {(Object.keys(NOTE_TYPE_LABELS) as NoteType[]).map((nt) => (
                      <option key={nt} value={nt}>
                        {NOTE_TYPE_LABELS[nt]}
                      </option>
                    ))}
                  </select>
                  <Input
                    className="h-8 text-xs"
                    placeholder="Título da nota ou argumento..."
                    value={noteTitle}
                    onChange={(e) => setNoteTitle(e.target.value)}
                  />
                  <Textarea
                    className="min-h-[68px] text-xs"
                    placeholder="Registre ideias, argumentos, relações entre autores ou decisões..."
                    value={noteContent}
                    onChange={(e) => setNoteContent(e.target.value)}
                  />
                  <Button
                    size="sm"
                    className="w-full h-8 text-xs"
                    disabled={
                      !noteTitle.trim() ||
                      !noteContent.trim() ||
                      createNoteMutation.isPending
                    }
                    onClick={() => createNoteMutation.mutate()}
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Salvar nota nesta seção
                  </Button>
                </div>

                <div className="space-y-2 max-h-[380px] overflow-y-auto">
                  {notesQuery.data?.length === 0 && (
                    <p className="text-xs text-muted-foreground">
                      Nenhuma nota registrada nesta seção ainda.
                    </p>
                  )}
                  {notesQuery.data?.map((note) => (
                    <div
                      key={note.id}
                      className="rounded-md border border-border p-2.5 space-y-1"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <Badge variant="secondary" className="text-[10px]">
                          {NOTE_TYPE_LABELS[note.note_type]}
                        </Badge>
                        <button
                          type="button"
                          onClick={() => deleteNoteMutation.mutate(note.id)}
                          className="text-muted-foreground hover:text-destructive"
                        >
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                      <p className="text-xs font-medium">{note.title}</p>
                      <p className="text-[11px] text-muted-foreground whitespace-pre-wrap">
                        {note.content}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ABA 3: HISTORICO DE VERSOES E DIFF */}
            {rightTab === "versions" && (
              <div className="space-y-3">
                {versionsQuery.data && versionsQuery.data.length >= 2 && (
                  <div className="rounded-md bg-secondary/50 p-2.5 space-y-2">
                    <div className="flex items-center gap-1.5 text-xs font-medium">
                      <GitCompare className="h-3.5 w-3.5" />
                      Comparar versões
                    </div>
                    <div className="grid grid-cols-2 gap-1.5">
                      <select
                        className="h-8 rounded border border-input bg-card px-2 text-xs"
                        value={diffFrom ?? ""}
                        onChange={(e) =>
                          setDiffFrom(e.target.value ? Number(e.target.value) : null)
                        }
                      >
                        <option value="">De...</option>
                        {versionsQuery.data.map((v) => (
                          <option key={v.id} value={v.version_number}>
                            v{v.version_number}
                          </option>
                        ))}
                      </select>
                      <select
                        className="h-8 rounded border border-input bg-card px-2 text-xs"
                        value={diffTo ?? ""}
                        onChange={(e) =>
                          setDiffTo(e.target.value ? Number(e.target.value) : null)
                        }
                      >
                        <option value="">Para...</option>
                        {versionsQuery.data.map((v) => (
                          <option key={v.id} value={v.version_number}>
                            v{v.version_number}
                          </option>
                        ))}
                      </select>
                    </div>
                    {diffQuery.data && (
                      <div className="max-h-40 overflow-y-auto rounded border border-border bg-card p-2 font-mono text-[11px] space-y-0.5">
                        {diffQuery.data.lines.length === 0 ? (
                          <p className="text-muted-foreground">
                            Sem diferenças textuais entre essas versões.
                          </p>
                        ) : (
                          diffQuery.data.lines.map((line, i) => (
                            <div
                              key={i}
                              className={cn(
                                "px-1 rounded whitespace-pre-wrap",
                                line.type === "added" && "bg-emerald-50 text-emerald-900",
                                line.type === "removed" && "bg-red-50 text-red-900",
                                line.type === "hunk" && "text-muted-foreground font-semibold"
                              )}
                            >
                              {line.type === "added"
                                ? `+ ${line.content}`
                                : line.type === "removed"
                                  ? `- ${line.content}`
                                  : line.content}
                            </div>
                          ))
                        )}
                      </div>
                    )}
                  </div>
                )}

                <div className="space-y-2 max-h-[380px] overflow-y-auto">
                  {versionsQuery.data?.map((ver) => (
                    <div
                      key={ver.id}
                      className="rounded-md border border-border p-2.5 space-y-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <Badge variant="outline">v{ver.version_number}</Badge>
                        <span className="text-[10px] text-muted-foreground">
                          {ver.word_count} palavras
                        </span>
                      </div>
                      <p className="text-xs font-medium">
                        {ver.change_summary || ver.change_source}
                      </p>
                      <p className="text-[10px] text-muted-foreground">
                        {new Date(ver.created_at).toLocaleString("pt-BR")}
                      </p>
                      {activeSection &&
                        ver.version_number !== activeSection.current_version_number && (
                          <Button
                            size="sm"
                            variant="outline"
                            className="h-7 w-full text-[11px]"
                            disabled={restoreVersionMutation.isPending}
                            onClick={() => restoreVersionMutation.mutate(ver.id)}
                          >
                            <RotateCcw className="h-3 w-3" />
                            Restaurar como nova versão
                          </Button>
                        )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {activeSectionQuery.isError && (
        <Alert variant="destructive">
          Não foi possível carregar o conteúdo da seção selecionada.
        </Alert>
      )}
    </div>
  );
}
