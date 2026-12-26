import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, LogOut, Monitor, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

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
import { useAuth } from "@/contexts/AuthContext";
import {
  type ChangePasswordFormValues,
  changePasswordSchema,
} from "@/schemas/auth";
import { ApiClientError } from "@/services/api";
import { authService } from "@/services/authService";

export function SecuritySessionsPage() {
  const { logoutAll } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(changePasswordSchema),
  });

  const sessionsQuery = useQuery({
    queryKey: ["auth-sessions"],
    queryFn: () => authService.listSessions(),
  });

  const revokeMutation = useMutation({
    mutationFn: (sessionId: string) => authService.revokeSession(sessionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
    },
  });

  const onChangePassword = async (values: ChangePasswordFormValues) => {
    setPasswordError(null);
    setPasswordSuccess(null);
    try {
      const response = await authService.changePassword({
        current_password: values.current_password,
        new_password: values.new_password,
      });
      setPasswordSuccess(response.message);
      reset();
      queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
    } catch (error) {
      if (error instanceof ApiClientError) {
        setPasswordError(error.message);
      } else {
        setPasswordError("Não foi possível alterar sua senha.");
      }
    }
  };

  const handleLogoutAll = async () => {
    await logoutAll();
    navigate("/entrar", { replace: true });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Segurança e Sessões
        </h1>
        <p className="text-sm text-muted-foreground">
          Atualize sua senha e monitore os dispositivos com sessão ativa.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Alterar senha</CardTitle>
          <CardDescription>
            Ao alterar sua senha, todas as outras sessões ativas serão encerradas automaticamente.
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit(onChangePassword)} noValidate>
          <CardContent className="space-y-4 max-w-lg">
            {passwordError && <Alert variant="destructive">{passwordError}</Alert>}
            {passwordSuccess && <Alert variant="success">{passwordSuccess}</Alert>}

            <div className="space-y-2">
              <Label htmlFor="current_password">Senha atual</Label>
              <Input
                id="current_password"
                type="password"
                autoComplete="current-password"
                {...register("current_password")}
              />
              {errors.current_password && (
                <p className="text-xs text-destructive">
                  {errors.current_password.message}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="new_password">Nova senha</Label>
              <Input
                id="new_password"
                type="password"
                autoComplete="new-password"
                {...register("new_password")}
              />
              {errors.new_password && (
                <p className="text-xs text-destructive">
                  {errors.new_password.message}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="confirm_password">Confirmar nova senha</Label>
              <Input
                id="confirm_password"
                type="password"
                autoComplete="new-password"
                {...register("confirm_password")}
              />
              {errors.confirm_password && (
                <p className="text-xs text-destructive">
                  {errors.confirm_password.message}
                </p>
              )}
            </div>
          </CardContent>
          <CardFooter>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Atualizar senha
            </Button>
          </CardFooter>
        </form>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between gap-4">
          <div>
            <CardTitle className="text-base">Sessões ativas</CardTitle>
            <CardDescription>
              Revogue qualquer dispositivo que você não reconhece.
            </CardDescription>
          </div>
          <Button variant="destructive" size="sm" onClick={handleLogoutAll}>
            <LogOut className="h-4 w-4" />
            Encerrar todas
          </Button>
        </CardHeader>
        <CardContent className="space-y-3">
          {sessionsQuery.isLoading && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground py-4">
              <Loader2 className="h-4 w-4 animate-spin" />
              Carregando sessões...
            </div>
          )}

          {sessionsQuery.isError && (
            <Alert variant="destructive">
              Não foi possível carregar suas sessões ativas.
            </Alert>
          )}

          {sessionsQuery.data?.map((session) => (
            <div
              key={session.id}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-md border border-border p-3"
            >
              <div className="flex items-start gap-3 min-w-0">
                <Monitor className="h-4 w-4 text-muted-foreground mt-0.5 shrink-0" />
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium">
                      IP: {session.ip_address || "Desconhecido"}
                    </span>
                    {session.is_current && (
                      <Badge variant="success">Sessão atual</Badge>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground truncate max-w-md">
                    {session.user_agent || "Navegador não identificado"}
                  </p>
                  <p className="text-[11px] text-muted-foreground mt-0.5">
                    Iniciada em{" "}
                    {new Date(session.created_at).toLocaleString("pt-BR")}
                  </p>
                </div>
              </div>

              {!session.is_current && (
                <Button
                  variant="outline"
                  size="sm"
                  disabled={revokeMutation.isPending}
                  onClick={() => revokeMutation.mutate(session.id)}
                >
                  <Trash2 className="h-4 w-4" />
                  Revogar
                </Button>
              )}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
