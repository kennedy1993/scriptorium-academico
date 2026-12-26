import { BookOpenCheck, ShieldCheck } from "lucide-react";
import { Outlet } from "react-router-dom";

export function AuthLayout() {
  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-background">
      <div className="hidden lg:flex flex-col justify-between bg-primary p-10 text-primary-foreground">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/15">
            <BookOpenCheck className="h-5 w-5" />
          </div>
          <div>
            <span className="text-lg font-semibold tracking-tight">Scriptorium</span>
            <p className="text-xs text-primary-foreground/75">
              Plataforma de Produção Acadêmica
            </p>
          </div>
        </div>

        <div className="space-y-6 max-w-md">
          <h1 className="font-serif text-3xl font-semibold leading-snug">
            Pesquisa rigorosa, autoria preservada e inteligência artificial com rastreabilidade.
          </h1>
          <p className="text-sm leading-relaxed text-primary-foreground/80">
            Organize projetos, biblioteca científica, fichamentos, decisões metodológicas e versões do seu manuscrito em um ambiente concebido para o método acadêmico.
          </p>
          <div className="rounded-lg border border-white/15 bg-white/5 p-4 space-y-2">
            <div className="flex items-center gap-2 text-sm font-medium">
              <ShieldCheck className="h-4 w-4" />
              <span>Compromisso com a Integridade Científica</span>
            </div>
            <p className="text-xs leading-relaxed text-primary-foreground/75">
              Nenhuma citação ou referência é inventada. Toda sugestão da IA exige revisão e aprovação explícita do pesquisador antes de integrar o manuscrito.
            </p>
          </div>
        </div>

        <p className="text-xs text-primary-foreground/60">
          Scriptorium — Ambiente Seguro de Produção Científica
        </p>
      </div>

      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-2 lg:hidden">
            <BookOpenCheck className="h-6 w-6 text-primary" />
            <span className="text-lg font-semibold tracking-tight">Scriptorium</span>
          </div>
          <Outlet />
        </div>
      </div>
    </div>
  );
}
