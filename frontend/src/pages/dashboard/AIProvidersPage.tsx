import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Cpu, Loader2, Plus, Star, Trash2, Zap } from "lucide-react";
import { useState } from "react";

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
import { aiService } from "@/services/aiService";
import { ApiClientError } from "@/services/api";
import { PROVIDER_TYPE_LABELS, type ProviderType } from "@/types/ai";

const DEFAULT_MODELS: Record<ProviderType, { model: string; embed: string; url: string }> = {
  OPENAI: { model: "gpt-4o-mini", embed: "text-embedding-3-small", url: "" },
  ANTHROPIC: { model: "claude-3-5-sonnet-latest", embed: "", url: "" },
  GEMINI: { model: "gemini-2.0-flash", embed: "text-embedding-004", url: "" },
  OLLAMA: {
    model: "qwen3.5:2b",
    embed: "qwen3-embedding:0.6b",
    url: "http://host.docker.internal:11434",
  },
  OPENAI_COMPATIBLE: {
    model: "llama-3.1-8b-instant",
    embed: "",
    url: "https://api.groq.com/openai/v1",
  },
};

export function AIProvidersPage() {
  const queryClient = useQueryClient();

  const [providerType, setProviderType] = useState<ProviderType>("OPENAI_COMPATIBLE");
  const [name, setName] = useState("Groq (Llama 3.1 8B Instant)");
  const [modelName, setModelName] = useState(DEFAULT_MODELS.OPENAI_COMPATIBLE.model);
  const [embeddingModel, setEmbeddingModel] = useState(DEFAULT_MODELS.OPENAI_COMPATIBLE.embed);
  const [baseUrl, setBaseUrl] = useState(DEFAULT_MODELS.OPENAI_COMPATIBLE.url);
  const [apiKey, setApiKey] = useState("");
  const [isDefault, setIsDefault] = useState(true);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const providersQuery = useQuery({
    queryKey: ["ai-providers"],
    queryFn: () => aiService.listProviders(),
  });

  const ollamaModelsQuery = useQuery({
    queryKey: ["ollama-models", baseUrl],
    queryFn: () => aiService.listOllamaModels(baseUrl || undefined),
    enabled: providerType === "OLLAMA",
    retry: false,
  });

  const handleTypeChange = (nextType: ProviderType) => {
    setProviderType(nextType);
    setName(PROVIDER_TYPE_LABELS[nextType]);
    setModelName(DEFAULT_MODELS[nextType].model);
    setEmbeddingModel(DEFAULT_MODELS[nextType].embed);
    setBaseUrl(DEFAULT_MODELS[nextType].url);
    setApiKey("");
  };

  const createMutation = useMutation({
    mutationFn: () =>
      aiService.createProvider({
        name: name.trim(),
        provider_type: providerType,
        model_name: modelName.trim(),
        embedding_model_name: embeddingModel.trim() || undefined,
        base_url: baseUrl.trim() || undefined,
        api_key: apiKey.trim() || undefined,
        is_default: isDefault,
      }),
    onSuccess: () => {
      setApiKey("");
      setFeedback({
        type: "success",
        text: "Provedor configurado com chave cifrada em repouso.",
      });
      queryClient.invalidateQueries({ queryKey: ["ai-providers"] });
    },
    onError: (err) => {
      setFeedback({
        type: "error",
        text:
          err instanceof ApiClientError
            ? err.message
            : "Não foi possível salvar o provedor.",
      });
    },
  });

  const setDefaultMutation = useMutation({
    mutationFn: (id: string) => aiService.updateProvider(id, { is_default: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["ai-providers"] });
    },
  });

  const testMutation = useMutation({
    mutationFn: (id: string) => aiService.testProvider(id),
    onSuccess: (res) => {
      setFeedback({
        type: res.ok ? "success" : "error",
        text: res.message,
      });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => aiService.deleteProvider(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["ai-providers"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Provedores de IA</h1>
        <p className="text-sm text-muted-foreground">
          Configure provedores intercambiáveis (OpenAI, Anthropic Claude, Google Gemini, Ollama local ou APIs compatíveis com OpenAI). Chaves de API são cifradas em repouso.
        </p>
      </div>

      {feedback && (
        <Alert variant={feedback.type === "error" ? "destructive" : "success"}>
          {feedback.text}
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Adicionar Provedor de LLM</CardTitle>
          <CardDescription>
            Você pode alternar modelos a qualquer momento sem impactar o conteúdo ou histórico dos projetos.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label>Provedor</Label>
              <select
                className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                value={providerType}
                onChange={(e) => handleTypeChange(e.target.value as ProviderType)}
              >
                {(Object.keys(PROVIDER_TYPE_LABELS) as ProviderType[]).map((key) => (
                  <option key={key} value={key}>
                    {PROVIDER_TYPE_LABELS[key]}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <Label>Nome de exibição</Label>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>Modelo principal (Chat)</Label>
              <Input
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label>Modelo de Embeddings (RAG)</Label>
              <Input
                placeholder="Opcional (ex.: text-embedding-3-small)"
                value={embeddingModel}
                onChange={(e) => setEmbeddingModel(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Base URL (Ollama / Compatível)</Label>
              <Input
                placeholder="Opcional para provedores oficiais"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label>
                Chave de API {providerType === "OLLAMA" ? "(opcional)" : "*"}
              </Label>
              <Input
                type="password"
                placeholder="Armazenada cifrada (Fernet)"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={isDefault}
              onChange={(e) => setIsDefault(e.target.checked)}
            />
            Definir como provedor padrão da conta
          </label>

          {providerType === "OLLAMA" && ollamaModelsQuery.data && ollamaModelsQuery.data.length > 0 && (
            <div className="rounded-md border border-border bg-secondary/40 p-3 space-y-2">
              <p className="text-xs font-medium">
                Modelos detectados no Ollama local (clique para selecionar):
              </p>
              <div className="flex flex-wrap gap-1.5">
                {ollamaModelsQuery.data.map((m) => {
                  const isEmbed = m.name.toLowerCase().includes("embed");
                  return (
                    <Button
                      key={m.name}
                      type="button"
                      size="sm"
                      variant="outline"
                      className="h-7 text-xs"
                      onClick={() =>
                        isEmbed ? setEmbeddingModel(m.name) : setModelName(m.name)
                      }
                    >
                      {m.name} {isEmbed ? "(embeddings)" : "(chat)"}
                    </Button>
                  );
                })}
              </div>
            </div>
          )}
        </CardContent>
        <CardFooter>
          <Button
            disabled={!name.trim() || !modelName.trim() || createMutation.isPending}
            onClick={() => createMutation.mutate()}
          >
            {createMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
            Salvar provedor
          </Button>
        </CardFooter>
      </Card>

      <div className="space-y-3">
        {providersQuery.data?.length === 0 && (
          <Card>
            <CardContent className="py-10 text-center text-sm text-muted-foreground">
              Nenhum provedor configurado ainda. Cadastre acima para ativar o Assistente de IA.
            </CardContent>
          </Card>
        )}

        {providersQuery.data?.map((prov) => (
          <Card key={prov.id}>
            <CardContent className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Cpu className="h-4 w-4 text-primary" />
                  <span className="font-medium text-sm">{prov.name}</span>
                  <Badge variant="secondary">
                    {PROVIDER_TYPE_LABELS[prov.provider_type]}
                  </Badge>
                  {prov.is_default && <Badge variant="success">Padrão</Badge>}
                </div>
                <p className="text-xs text-muted-foreground">
                  Chat: <span className="text-foreground">{prov.model_name}</span>
                  {prov.embedding_model_name
                    ? ` · Embeddings: ${prov.embedding_model_name}`
                    : ""}
                  {prov.api_key_masked ? ` · Chave: ${prov.api_key_masked}` : ""}
                </p>
                {prov.base_url && (
                  <p className="text-[11px] text-muted-foreground">{prov.base_url}</p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={testMutation.isPending}
                  onClick={() => testMutation.mutate(prov.id)}
                >
                  <Zap className="h-3.5 w-3.5" />
                  Testar conexão
                </Button>
                {!prov.is_default && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setDefaultMutation.mutate(prov.id)}
                  >
                    <Star className="h-3.5 w-3.5" />
                    Tornar padrão
                  </Button>
                )}
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => deleteMutation.mutate(prov.id)}
                >
                  <Trash2 className="h-4 w-4 text-muted-foreground" />
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardContent className="p-4 flex items-start gap-2.5 text-xs text-muted-foreground">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
          <span>
            Todas as chamadas aos provedores passam por uma camada central de governança: prompts anti-alucinação, recuperação RAG restrita aos documentos do projeto e registro completo em log de transparência.
          </span>
        </CardContent>
      </Card>
    </div>
  );
}
