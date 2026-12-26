import { QueryClientProvider } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "@/contexts/AuthContext";
import { AppLayout } from "@/layouts/AppLayout";
import { AuthLayout } from "@/layouts/AuthLayout";
import { queryClient } from "@/lib/queryClient";
import { ForgotPasswordPage } from "@/pages/auth/ForgotPasswordPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { ResetPasswordPage } from "@/pages/auth/ResetPasswordPage";
import { DashboardPage } from "@/pages/dashboard/DashboardPage";
import { ProfilePage } from "@/pages/dashboard/ProfilePage";
import { SecuritySessionsPage } from "@/pages/dashboard/SecuritySessionsPage";
import { NewProjectPage } from "@/pages/project/NewProjectPage";
import { ProjectOverviewPage } from "@/pages/project/ProjectOverviewPage";
import { ProjectsListPage } from "@/pages/project/ProjectsListPage";
import { ProtectedRoute, PublicOnlyRoute } from "@/routes/ProtectedRoute";

const AIProvidersPage = lazy(() =>
  import("@/pages/dashboard/AIProvidersPage").then((m) => ({
    default: m.AIProvidersPage,
  }))
);
const MasterDocumentPage = lazy(() =>
  import("@/pages/project/MasterDocumentPage").then((m) => ({
    default: m.MasterDocumentPage,
  }))
);
const LibraryPage = lazy(() =>
  import("@/pages/project/LibraryPage").then((m) => ({
    default: m.LibraryPage,
  }))
);
const LiteratureNotesPage = lazy(() =>
  import("@/pages/project/LiteratureNotesPage").then((m) => ({
    default: m.LiteratureNotesPage,
  }))
);
const ReferencesPage = lazy(() =>
  import("@/pages/project/ReferencesPage").then((m) => ({
    default: m.ReferencesPage,
  }))
);
const AIAssistantPage = lazy(() =>
  import("@/pages/project/AIAssistantPage").then((m) => ({
    default: m.AIAssistantPage,
  }))
);
const ExportPage = lazy(() =>
  import("@/pages/project/ExportPage").then((m) => ({
    default: m.ExportPage,
  }))
);

function PageLoader() {
  return (
    <div className="flex items-center justify-center gap-2 py-16 text-sm text-muted-foreground">
      <Loader2 className="h-4 w-4 animate-spin text-primary" />
      Carregando módulo...
    </div>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter
          future={{
            v7_startTransition: true,
            v7_relativeSplatPath: true,
          }}
        >
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route element={<PublicOnlyRoute />}>
                <Route element={<AuthLayout />}>
                  <Route path="/entrar" element={<LoginPage />} />
                  <Route path="/cadastro" element={<RegisterPage />} />
                  <Route path="/recuperar-senha" element={<ForgotPasswordPage />} />
                  <Route path="/redefinir-senha" element={<ResetPasswordPage />} />
                </Route>
              </Route>

              <Route element={<ProtectedRoute />}>
                <Route element={<AppLayout />}>
                  <Route path="/" element={<DashboardPage />} />
                  <Route path="/projetos" element={<ProjectsListPage />} />
                  <Route path="/projetos/novo" element={<NewProjectPage />} />
                  <Route path="/projetos/:projectId" element={<ProjectOverviewPage />} />
                  <Route
                    path="/projetos/:projectId/documento-mestre"
                    element={<MasterDocumentPage />}
                  />
                  <Route path="/projetos/:projectId/biblioteca" element={<LibraryPage />} />
                  <Route
                    path="/projetos/:projectId/fichamentos"
                    element={<LiteratureNotesPage />}
                  />
                  <Route
                    path="/projetos/:projectId/referencias"
                    element={<ReferencesPage />}
                  />
                  <Route
                    path="/projetos/:projectId/assistente-ia"
                    element={<AIAssistantPage />}
                  />
                  <Route
                    path="/projetos/:projectId/exportacao"
                    element={<ExportPage />}
                  />
                  <Route path="/provedores-ia" element={<AIProvidersPage />} />
                  <Route path="/perfil" element={<ProfilePage />} />
                  <Route path="/seguranca" element={<SecuritySessionsPage />} />
                </Route>
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
