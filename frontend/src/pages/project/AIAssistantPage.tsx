import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  Check,
  DatabaseZap,
  History,
  Loader2,
  Plus,
  Send,
  Sparkles,
  Trash2,
  X,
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
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";
import { academicService } from "@/services/academicService";
import { aiService } from "@/services/aiService";
import { ApiClientError } from "@/services/api";
import {
  ASSISTANT_MODES,
  type AssistantMode,
  type AIMessage,
} from "@/types/ai";

export function AIAssistantPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const queryClient = useQueryClient();

  const [viewTab, setViewTab] = useState<"chat" | "audit">("chat");
  const [selectedMode, setSelectedMode] = useState<AssistantMode>("RESEARCH_ADVISOR");
  const [selectedSectionId, setSelectedSectionId] = useState<string>("");
  const [selectedProviderId, setSelectedProviderId] = useState<string>("");
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [newConvTitle, setNewConvTitle] = useState("");
  const [promptText, setPromptText] = useState("");
  const [useRag, setUseRag] = useState(true);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  // Estado para edicao/aprovacao humana por interaction_id
  const [editableProposals, setEditableProposals] = useState<Record<string, string>>({});
  const [targetSectionByInteraction, setTargetSectionByInteraction] = useState<
    Record<string, string>
  >({});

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

  const providersQuery = useQuery({
    queryKey: ["ai-providers"],
    queryFn: () => aiService.listProviders(),
  });

  const conversationsQuery = useQuery({
    queryKey: ["ai-conversations", projectId],
    queryFn: () => aiService.listConversations(projectId!),
    enabled: Boolean(projectId),
  });

  const messagesQuery = useQuery({
    queryKey: ["ai-messages", projectId, activeConvId],
    queryFn: () => aiService.listMessages(projectId!, activeConvId!),
    enabled: Boolean(projectId && activeConvId),
  });

  const interactionsQuery = useQuery({
    queryKey: ["ai-interactions", projectId],
    queryFn: () => aiService.listInteractions(projectId!),
    enabled: Boolean(projectId && viewTab === "audit"),
  });

  useEffect(() => {
    if (!activeConvId && conversationsQuery.data && conversationsQuery.data.length > 0) {
      setActiveConvId(conversationsQuery.data[0].id);
    }
  }, [conversationsQuery.data, activeConvId]);

  const indexMutation = useMutation({
    mutationFn: () =>
      aiService.indexProjectDocuments(projectId!, {
        provider_id: selectedProviderId || null,
      }),
    onSuccess: (res) => {
      setNotice({ type: "success", text: res.message });
    },
    onError: (err) => {
      setNotice({
        type: "error",
        text: err instanceof ApiClientError ? err.message : "Erro ao indexar documentos.",
      });
    },
  });

  const createConvMutation = useMutation({
    mutationFn: () => {
      const modeObj = ASSISTANT_MODES.find((m) => m.id === selectedMode);
      return aiService.createConversation(projectId!, {
        title:
          newConvTitle.trim() ||
          `${modeObj?.label || selectedMode} — ${new Date().toLocaleDateString("pt-BR")}`,
        assistant_mode: selectedMode,
        section_id: selectedSectionId || null,
      });
    },
    onSuccess: (conv) => {
      setNewConvTitle("");
      setActiveConvId(conv.id);
      queryClient.invalidateQueries({ queryKey: ["ai-conversations", projectId] });
    },
  });

  const deleteConvMutation = useMutation({
    mutationFn: (convId: string) => aiService.deleteConversation(projectId!, convId),
    onSuccess: (_, deletedId) => {
      if (activeConvId === deletedId) setActiveConvId(null);
      queryClient.invalidateQueries({ queryKey: ["ai-conversations", projectId] });
    },
  });

  const sendMessageMutation = useMutation({
    mutationFn: async () => {
      let convId = activeConvId;
      if (!convId) {
        const modeObj = ASSISTANT_MODES.find((m) => m.id === selectedMode);
        const created = await aiService.createConversation(projectId!, {
          title: `${modeObj?.label || selectedMode}`,
          assistant_mode: selectedMode,
          section_id: selectedSectionId || null,
        });
        convId = created.id;
        setActiveConvId(convId);
        queryClient.invalidateQueries({ queryKey: ["ai-conversations", projectId] });
      }
      return aiService.sendMessage(projectId!, convId, {
        content: promptText.trim(),
        provider_id: selectedProviderId || null,
        section_id: selectedSectionId || null,
        use_rag: useRag,
      });
    },
    onSuccess: () => {
      setPromptText("");
      setNotice(null);
      queryClient.invalidateQueries({
        queryKey: ["ai-messages", projectId, activeConvId],
      });
      queryClient.invalidateQueries({ queryKey: ["ai-interactions", projectId] });
    },
    onError: (err) => {
      setNotice({
        type: "error",
        text:
          err instanceof ApiClientError
            ? err.message
            : "Não foi possível obter resposta do provedor de IA.",
      });
    },
  });

  const decideMutation = useMutation({
    mutationFn: (payload: {
      interactionId: string;
      decision: "APPROVED" | "EDITED_AND_APPROVED" | "REJECTED";
      targetSectionId?: string | null;
      approvedText?: string;
    }) =>
      aiService.decideInteraction(projectId!, payload.interactionId, {
        decision: payload.decision,
        target_section_id: payload.targetSectionId,
        approved_text: payload.approvedText,
        insertion_mode: "APPEND",
      }),
    onSuccess: (_, vars) => {
      setNotice({
        type: "success",
        text:
          vars.decision === "REJECTED"
            ? "Sugestão rejeitada e registrada no histórico. O Documento Mestre permaneceu intacto."
            : "Conteúdo revisado incorporado ao Documento Mestre como nova versão (AI_APPROVED).",
      });
      queryClient.invalidateQueries({
        queryKey: ["ai-messages", projectId, activeConvId],
      });
      queryClient.invalidateQueries({ queryKey: ["ai-interactions", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project-sections", projectId] });
    },
    onError: (err) => {
      setNotice({
        type: "error",
        text: err instanceof ApiClientError ? err.message : "Erro ao registrar decisão.",
      });
    },
  });

  const renderAssistantCard = (msg: AIMessage) => {
    const sr = msg.structured_response;
    const log = msg.interaction_log;
    const interactionId = log?.id;
    const proposalInitial = sr?.proposed_text || sr?.summary || msg.content;
    const currentDraft =
      interactionId && editableProposals[interactionId] !== undefined
        ? editableProposals[interactionId]
        : proposalInitial;
    const chosenSection =
      (interactionId && targetSectionByInteraction[interactionId]) ||
      selectedSectionId ||
      sectionsQuery.data?.[0]?.id ||
      "";

    return (
      <div className="space-y-3 rounded-lg border border-border bg-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-medium text-primary">
            <Bot className="h-4 w-4" />
            <span>Assistente Acadêmico</span>
            {log && (
              <Badge variant="secondary" className="text-[10px]">
                {log.model_name}
              </Badge>
            )}
          </div>
          {log && (
            <Badge
              variant={
                log.approval_status === "APPROVED" ||
                log.approval_status === "EDITED_AND_APPROVED"
                  ? "success"
                  : "outline"
              }
            >
              {log.approval_status === "PENDING" && "Aguardando revisão humana"}
              {log.approval_status === "APPROVED" && "Aprovado no manuscrito"}
              {log.approval_status === "EDITED_AND_APPROVED" &&
                "Editado e aprovado no manuscrito"}
              {log.approval_status === "REJECTED" && "Rejeitado pelo pesquisador"}
            </Badge>
          )}
        </div>

        {sr?.summary && (
          <p className="text-sm leading-relaxed text-foreground">{sr.summary}</p>
        )}

        <div className="grid gap-2.5 sm:grid-cols-2 text-xs">
          {sr && sr.facts_from_sources.length > 0 && (
            <div className="rounded-md border border-emerald-200 bg-emerald-50/50 p-3 space-y-1">
              <p className="font-semibold text-emerald-900">
                Fatos extraídos das fontes
              </p>
              <ul className="list-disc pl-4 space-y-1 text-emerald-950">
                {sr.facts_from_sources.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {sr && sr.interpretations.length > 0 && (
            <div className="rounded-md border border-blue-200 bg-blue-50/50 p-3 space-y-1">
              <p className="font-semibold text-blue-900">Interpretações</p>
              <ul className="list-disc pl-4 space-y-1 text-blue-950">
                {sr.interpretations.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {sr && sr.suggestions.length > 0 && (
            <div className="rounded-md border border-border bg-secondary/40 p-3 space-y-1">
              <p className="font-semibold">Sugestões ao pesquisador</p>
              <ul className="list-disc pl-4 space-y-1 text-muted-foreground">
                {sr.suggestions.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {sr && sr.limitations.length > 0 && (
            <div className="rounded-md border border-amber-200 bg-amber-50/60 p-3 space-y-1">
              <p className="font-semibold text-amber-900 flex items-center gap-1">
                <AlertTriangle className="h-3.5 w-3.5" />
                Limitações de evidência
              </p>
              <ul className="list-disc pl-4 space-y-1 text-amber-950">
                {sr.limitations.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Fontes Recuperadas (RAG) */}
        {msg.retrieved_sources.length > 0 && (
          <div className="space-y-1.5 border-t border-border pt-2.5">
            <p className="text-[11px] font-semibold text-muted-foreground flex items-center gap-1.5">
              <BookOpen className="h-3.5 w-3.5" />
              Fontes recuperadas do projeto ({msg.retrieved_sources.length})
            </p>
            <div className="grid gap-1.5 sm:grid-cols-2">
              {msg.retrieved_sources.map((src, idx) => (
                <div
                  key={`${src.chunk_id}-${idx}`}
                  className="rounded border border-border bg-secondary/30 p-2 text-[11px]"
                >
                  <p className="font-medium truncate">
                    {src.filename} ·{" "}
                    {src.page_number ? `p. ${src.page_number}` : "pág. n/d"}
                  </p>
                  <p className="text-muted-foreground line-clamp-2 mt-0.5">
                    {src.excerpt}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Fluxo obrigatorio de Revisao e Aprovacao Humana (Principio 5) */}
        {log && log.approval_status === "PENDING" && interactionId && (
          <div className="rounded-md border border-primary/30 bg-primary/5 p-3 space-y-2.5">
            <p className="text-xs font-semibold text-primary">
              Revisão e Aprovação Humana (obrigatória antes de incorporar ao manuscrito)
            </p>
            <Textarea
              className="min-h-[76px] text-xs bg-card"
              value={currentDraft}
              onChange={(e) =>
                setEditableProposals((prev) => ({
                  ...prev,
                  [interactionId]: e.target.value,
                }))
              }
            />
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
              <select
                className="h-8 rounded-md border border-input bg-card px-2 text-xs flex-1"
                value={chosenSection}
                onChange={(e) =>
                  setTargetSectionByInteraction((prev) => ({
                    ...prev,
                    [interactionId]: e.target.value,
                  }))
                }
              >
                <option value="">Selecione a seção destino...</option>
                {sectionsQuery.data?.map((sec) => (
                  <option key={sec.id} value={sec.id}>
                    {sec.title}
                  </option>
                ))}
              </select>
              <Button
                size="sm"
                className="h-8 text-xs"
                disabled={!chosenSection || decideMutation.isPending}
                onClick={() =>
                  decideMutation.mutate({
                    interactionId,
                    decision:
                      currentDraft !== proposalInitial
                        ? "EDITED_AND_APPROVED"
                        : "APPROVED",
                    targetSectionId: chosenSection,
                    approvedText: currentDraft,
                  })
                }
              >
                <Check className="h-3.5 w-3.5" />
                Aprovar e incorporar
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="h-8 text-xs"
                disabled={decideMutation.isPending}
                onClick={() =>
                  decideMutation.mutate({
                    interactionId,
                    decision: "REJECTED",
                  })
                }
              >
                <X className="h-3.5 w-3.5" />
                Rejeitar
              </Button>
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs text-muted-foreground">
              Assistente de Inteligência Artificial (7 Modos + RAG)
            </p>
            <h1 className="text-2xl font-semibold tracking-tight">
              {projectQuery.data?.title || "Carregando..."}
            </h1>
          </div>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant={viewTab === "chat" ? "default" : "outline"}
              onClick={() => setViewTab("chat")}
            >
              <Sparkles className="h-4 w-4" />
              Assistente
            </Button>
            <Button
              size="sm"
              variant={viewTab === "audit" ? "default" : "outline"}
              onClick={() => setViewTab("audit")}
            >
              <History className="h-4 w-4" />
              Registro de Uso de IA
            </Button>
          </div>
        </div>
        {projectId && <ProjectSubNav projectId={projectId} />}
      </div>

      {providersQuery.data && providersQuery.data.length === 0 && (
        <Alert>
          Nenhum provedor de IA cadastrado ainda.{" "}
          <Link to="/provedores-ia" className="font-semibold underline text-primary">
            Configure OpenAI, Claude, Gemini ou Ollama aqui
          </Link>{" "}
          para começar a usar o assistente.
        </Alert>
      )}

      {notice && (
        <Alert variant={notice.type === "error" ? "destructive" : "success"}>
          {notice.text}
        </Alert>
      )}

      {viewTab === "chat" ? (
        <div className="grid gap-5 lg:grid-cols-12 items-start">
          {/* Coluna esquerda: Modos, Configuracoes e Conversas */}
          <div className="lg:col-span-4 space-y-4">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-sm">Configuração da Consulta</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="space-y-1">
                  <label className="text-xs font-medium">Modo do Assistente</label>
                  <select
                    className="flex h-9 w-full rounded-md border border-input bg-card px-2.5 text-xs"
                    value={selectedMode}
                    onChange={(e) =>
                      setSelectedMode(e.target.value as AssistantMode)
                    }
                  >
                    {ASSISTANT_MODES.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.label}
                      </option>
                    ))}
                  </select>
                  <p className="text-[11px] text-muted-foreground">
                    {ASSISTANT_MODES.find((m) => m.id === selectedMode)?.description}
                  </p>
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-medium">Seção em foco (opcional)</label>
                  <select
                    className="flex h-9 w-full rounded-md border border-input bg-card px-2.5 text-xs"
                    value={selectedSectionId}
                    onChange={(e) => setSelectedSectionId(e.target.value)}
                  >
                    <option value="">Projeto inteiro</option>
                    {sectionsQuery.data?.map((sec) => (
                      <option key={sec.id} value={sec.id}>
                        {sec.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-medium">Provedor de IA</label>
                  <select
                    className="flex h-9 w-full rounded-md border border-input bg-card px-2.5 text-xs"
                    value={selectedProviderId}
                    onChange={(e) => setSelectedProviderId(e.target.value)}
                  >
                    <option value="">Padrão da conta</option>
                    {providersQuery.data?.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.model_name})
                      </option>
                    ))}
                  </select>
                </div>

                <label className="flex items-center gap-2 text-xs">
                  <input
                    type="checkbox"
                    checked={useRag}
                    onChange={(e) => setUseRag(e.target.checked)}
                  />
                  Consultar documentos do projeto (RAG híbrido)
                </label>

                <Button
                  size="sm"
                  variant="outline"
                  className="w-full h-8 text-xs"
                  disabled={indexMutation.isPending}
                  onClick={() => indexMutation.mutate()}
                >
                  {indexMutation.isPending ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <DatabaseZap className="h-3.5 w-3.5" />
                  )}
                  Indexar embeddings (pgvector)
                </Button>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-sm">Conversas do Projeto</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5">
                <div className="flex gap-1.5">
                  <Input
                    className="h-8 text-xs"
                    placeholder="Nova conversa..."
                    value={newConvTitle}
                    onChange={(e) => setNewConvTitle(e.target.value)}
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-8 px-2"
                    onClick={() => createConvMutation.mutate()}
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </Button>
                </div>

                <div className="space-y-1 max-h-[300px] overflow-y-auto">
                  {conversationsQuery.data?.map((conv) => (
                    <div
                      key={conv.id}
                      onClick={() => {
                        setActiveConvId(conv.id);
                        setSelectedMode(conv.assistant_mode);
                      }}
                      className={cn(
                        "flex items-center justify-between gap-2 rounded-md px-2.5 py-2 text-xs cursor-pointer",
                        activeConvId === conv.id
                          ? "bg-primary/10 text-primary font-medium"
                          : "hover:bg-secondary text-foreground"
                      )}
                    >
                      <div className="min-w-0">
                        <p className="truncate">{conv.title}</p>
                        <p className="text-[10px] text-muted-foreground">
                          {
                            ASSISTANT_MODES.find((m) => m.id === conv.assistant_mode)
                              ?.label
                          }
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteConvMutation.mutate(conv.id);
                        }}
                        className="text-muted-foreground hover:text-destructive"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Coluna direita: Conversa */}
          <Card className="lg:col-span-8 flex flex-col">
            <CardHeader className="pb-3 border-b border-border">
              <CardTitle className="text-base">Diálogo Contextual com Fontes</CardTitle>
              <CardDescription className="text-xs">
                Todas as respostas separam fatos das fontes, interpretações, sugestões e limitações. Nada entra no Documento Mestre sem sua aprovação explícita.
              </CardDescription>
            </CardHeader>

            <CardContent className="p-4 space-y-4 min-h-[420px] max-h-[600px] overflow-y-auto bg-secondary/20">
              {messagesQuery.isLoading && (
                <p className="text-xs text-muted-foreground">Carregando histórico...</p>
              )}
              {(!messagesQuery.data || messagesQuery.data.length === 0) && (
                <div className="py-16 text-center text-sm text-muted-foreground space-y-2">
                  <Bot className="h-8 w-8 mx-auto text-primary/60" />
                  <p>
                    Envie uma pergunta abaixo para consultar seu projeto, metodologia, fichamentos e documentos da biblioteca.
                  </p>
                </div>
              )}

              {messagesQuery.data?.map((msg) =>
                msg.role === "USER" ? (
                  <div key={msg.id} className="flex justify-end">
                    <div className="max-w-[85%] rounded-lg bg-primary px-4 py-2.5 text-sm text-primary-foreground">
                      {msg.content}
                    </div>
                  </div>
                ) : (
                  <div key={msg.id}>{renderAssistantCard(msg)}</div>
                )
              )}
            </CardContent>

            <div className="border-t border-border p-3 flex gap-2 items-end bg-card">
              <Textarea
                className="min-h-[64px] text-sm flex-1"
                placeholder="Ex.: Com base nos artigos enviados, quais convergências e divergências existem sobre o problema de pesquisa?"
                value={promptText}
                onChange={(e) => setPromptText(e.target.value)}
              />
              <Button
                disabled={promptText.trim().length < 2 || sendMessageMutation.isPending}
                onClick={() => sendMessageMutation.mutate()}
              >
                {sendMessageMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                Enviar
              </Button>
            </div>
          </Card>
        </div>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              Registro Transparente do Uso de IA (Princípio 9)
            </CardTitle>
            <CardDescription>
              Auditoria completa de modelos utilizados, modo do assistente, data e decisão humana de aprovação ou rejeição.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {interactionsQuery.data?.length === 0 && (
              <p className="text-sm text-muted-foreground">
                Nenhuma interação com IA registrada neste projeto ainda.
              </p>
            )}
            {interactionsQuery.data?.map((item) => (
              <div
                key={item.id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-md border border-border p-3 text-xs"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="secondary">
                      {ASSISTANT_MODES.find((m) => m.id === item.assistant_mode)?.label ||
                        item.assistant_mode}
                    </Badge>
                    <Badge variant="outline">
                      {item.provider_type} · {item.model_name}
                    </Badge>
                  </div>
                  <p className="text-muted-foreground">
                    Em {new Date(item.created_at).toLocaleString("pt-BR")}
                    {item.researcher_feedback
                      ? ` · Observação: ${item.researcher_feedback}`
                      : ""}
                  </p>
                </div>
                <Badge
                  variant={
                    item.approval_status === "APPROVED" ||
                    item.approval_status === "EDITED_AND_APPROVED"
                      ? "success"
                      : "outline"
                  }
                >
                  {item.approval_status}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
