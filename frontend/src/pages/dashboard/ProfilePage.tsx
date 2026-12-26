import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Loader2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert } from "@/components/ui/alert";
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
import { useAuth } from "@/contexts/AuthContext";
import {
  type ProfileUpdateFormValues,
  profileUpdateSchema,
} from "@/schemas/auth";
import { ApiClientError } from "@/services/api";
import { authService } from "@/services/authService";

export function ProfilePage() {
  const { user, updateUser } = useAuth();
  const [serverError, setServerError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ProfileUpdateFormValues>({
    resolver: zodResolver(profileUpdateSchema),
    defaultValues: {
      full_name: user?.full_name || "",
      institution: user?.profile?.institution || "",
      department: user?.profile?.department || "",
      academic_degree: user?.profile?.academic_degree || "",
      research_area: user?.profile?.research_area || "",
      orcid: user?.profile?.orcid || "",
      bio: user?.profile?.bio || "",
      preferred_citation_style: user?.profile?.preferred_citation_style || "ABNT",
    },
  });

  const onSubmit = async (values: ProfileUpdateFormValues) => {
    setServerError(null);
    setSavedNotice(false);
    try {
      const updated = await authService.updateMe({
        full_name: values.full_name,
        profile: {
          institution: values.institution,
          department: values.department,
          academic_degree: values.academic_degree,
          research_area: values.research_area,
          orcid: values.orcid,
          bio: values.bio,
          preferred_citation_style: values.preferred_citation_style,
        },
      });
      updateUser(updated);
      setSavedNotice(true);
    } catch (error) {
      if (error instanceof ApiClientError) {
        setServerError(error.message);
      } else {
        setServerError("Não foi possível atualizar seu perfil.");
      }
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Perfil Acadêmico</h1>
        <p className="text-sm text-muted-foreground">
          Mantenha seus dados institucionais e preferências de formatação atualizados.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Dados do Pesquisador</CardTitle>
          <CardDescription>
            Conta vinculada ao e-mail <strong>{user?.email}</strong>
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <CardContent className="space-y-4">
            {serverError && <Alert variant="destructive">{serverError}</Alert>}
            {savedNotice && (
              <Alert variant="success" className="flex items-center gap-2">
                <Check className="h-4 w-4" />
                <span>Perfil atualizado com sucesso.</span>
              </Alert>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="full_name">Nome completo</Label>
                <Input id="full_name" {...register("full_name")} />
                {errors.full_name && (
                  <p className="text-xs text-destructive">
                    {errors.full_name.message}
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="preferred_citation_style">
                  Norma bibliográfica preferencial
                </Label>
                <select
                  id="preferred_citation_style"
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  {...register("preferred_citation_style")}
                >
                  <option value="ABNT">ABNT</option>
                  <option value="APA">APA</option>
                  <option value="IEEE">IEEE</option>
                  <option value="VANCOUVER">Vancouver</option>
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="institution">Instituição</Label>
                <Input
                  id="institution"
                  placeholder="Universidade ou Centro de Pesquisa"
                  {...register("institution")}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="department">Departamento / Programa</Label>
                <Input
                  id="department"
                  placeholder="Ex.: Programa de Pós-Graduação em Educação"
                  {...register("department")}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label htmlFor="academic_degree">Titulação / Nível</Label>
                <Input
                  id="academic_degree"
                  placeholder="Ex.: Doutorando"
                  {...register("academic_degree")}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="research_area">Área de Pesquisa</Label>
                <Input
                  id="research_area"
                  placeholder="Ex.: Engenharia de Software"
                  {...register("research_area")}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="orcid">ORCID</Label>
                <Input
                  id="orcid"
                  placeholder="0000-0000-0000-0000"
                  {...register("orcid")}
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="bio">Resumo acadêmico</Label>
              <Textarea
                id="bio"
                placeholder="Breve descrição da sua linha de pesquisa e interesses científicos..."
                {...register("bio")}
              />
            </div>
          </CardContent>
          <CardFooter>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Salvar alterações
            </Button>
          </CardFooter>
        </form>
      </Card>
    </div>
  );
}
