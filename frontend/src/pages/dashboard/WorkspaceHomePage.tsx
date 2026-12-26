import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  Database,
  Shield,
  UserCircle,
} from "lucide-react";
import { Link } from "react-router-dom";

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
import { authService } from "@/services/authService";

export function WorkspaceHomePage() {
  const { user } = useAuth();

  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: () => authService.health(),
  });

  const sessionsQuery = useQuery({
    queryKey: ["auth-sessions"],
    queryFn: () => authService.listSessions(),
  });

  const profileFields = [
    Boolean(user?.profile?.institution),
    Boolean(user?.profile?.academic_degree),
    Boolean(user?.profile?.research_area),
    Boolean(user?.profile?.orcid),
  ];
  const filledProfileCount = profileFields.filter(Boolean).length;

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">
            Olá, {user?.full_name}
          </h1>
          <Badge variant="success">Sessão autenticada</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Fundação do ambiente acadêmico ativa. Gerencie seu perfil de pesquisador e a segurança da sua conta.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-2">
              <Database className="h-4 w-4 text-primary" />
              Status da Plataforma
            </CardDescription>
            <CardTitle className="text-xl">
              {healthQuery.isLoading
                ? "Verificando..."
                : healthQuery.data?.database === "connected"
                  ? "Operacional"
                  : "Indisponível"}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            {healthQuery.data
              ? `API v${healthQuery.data.version} conectada ao PostgreSQL`
              : "Aguardando resposta da API"}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-2">
              <UserCircle className="h-4 w-4 text-primary" />
              Perfil Acadêmico
            </CardDescription>
            <CardTitle className="text-xl">
              {filledProfileCount} / {profileFields.length} campos
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Norma preferencial:{" "}
            <span className="font-medium text-foreground">
              {user?.profile?.preferred_citation_style || "ABNT"}
            </span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-primary" />
              Sessões Ativas
            </CardDescription>
            <CardTitle className="text-xl">
              {sessionsQuery.isLoading
                ? "..."
                : `${sessionsQuery.data?.length ?? 0} ativa(s)`}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Refresh Token rotacionado via cookie HttpOnly
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Completar Perfil de Pesquisador</CardTitle>
            <CardDescription>
              Informe sua instituição, titulação, área de pesquisa e ORCID para pré-preencher futuros projetos e folhas de rosto.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild variant="default" size="sm">
              <Link to="/perfil">
                Editar perfil acadêmico
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Segurança e Controle de Sessões</CardTitle>
            <CardDescription>
              Altere sua senha ou revogue dispositivos conectados à sua conta a qualquer momento.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild variant="outline" size="sm">
              <Link to="/seguranca">
                Gerenciar segurança
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Módulos Ativos da Fase 2</CardTitle>
          <CardDescription>
            Os próximos módulos (Projetos, Documento Mestre com Tiptap, Biblioteca, Fichamentos e Assistente de IA) serão acoplados diretamente sobre esta fundação.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-2 sm:grid-cols-2 text-sm">
          {[
            "Cadastro e login com Argon2id + JWT",
            "Refresh Token rotacionado em cookie HttpOnly",
            "Perfil acadêmico persistido em PostgreSQL",
            "Controle e revogação de sessões ativas",
            "Recuperação e alteração segura de senha",
            "Trilha de auditoria de eventos críticos",
          ].map((item) => (
            <div key={item} className="flex items-center gap-2 text-muted-foreground">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
              <span>{item}</span>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
