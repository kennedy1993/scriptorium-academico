import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Loader2, Plus, X } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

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
import { academicService } from "@/services/academicService";
import { ApiClientError } from "@/services/api";
import {
  PROJECT_STATUS_LABELS,
  type ProjectStatus,
  WORK_TYPE_LABELS,
  type WorkType,
} from "@/types/academic";

export function NewProjectPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [title, setTitle] = useState("");
  const [theme, setTheme] = useState("");
  const [knowledgeArea, setKnowledgeArea] = useState("");
  const [workType, setWorkType] = useState<WorkType>("SCIENTIFIC_ARTICLE");
  const [institution, setInstitution] = useState(user?.profile?.institution || "");
  const [course, setCourse] = useState("");
  const [advisorName, setAdvisorName] = useState("");
  const [researchProblem, setResearchProblem] = useState("");
  const [researchQuestion, setResearchQuestion] = useState("");
  const [generalObjective, setGeneralObjective] = useState("");
  const [specificObjectives, setSpecificObjectives] = useState<string[]>([""]);
  const [justification, setJustification] = useState("");
  const [methodologySummary, setMethodologySummary] = useState("");
  const [startDate, setStartDate] = useState("");
  const [deadlineDate, setDeadlineDate] = useState("");
  const [status, setStatus] = useState<ProjectStatus>("PLANNING");
  const [citationStyle, setCitationStyle] = useState<
    "ABNT" | "APA" | "IEEE" | "VANCOUVER"
  >(user?.profile?.preferred_citation_style || "ABNT");
  const [targetWordCount, setTargetWordCount] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (title.trim().length < 3) {
      setErrorMsg("Informe um título com pelo menos 3 caracteres.");
      return;
    }

    setErrorMsg(null);
    setSubmitting(true);
    try {
      const created = await academicService.createProject({
        title: title.trim(),
        theme: theme || undefined,
        knowledge_area: knowledgeArea || undefined,
        work_type: workType,
        institution: institution || undefined,
        course: course || undefined,
        advisor_name: advisorName || undefined,
        research_problem: researchProblem || undefined,
        research_question: researchQuestion || undefined,
        general_objective: generalObjective || undefined,
        specific_objectives: specificObjectives
          .map((s) => s.trim())
          .filter(Boolean),
        justification: justification || undefined,
        methodology_summary: methodologySummary || undefined,
        start_date: startDate || null,
        deadline_date: deadlineDate || null,
        status,
        citation_style: citationStyle,
        target_word_count: targetWordCount ? Number(targetWordCount) : null,
      });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      navigate(`/projetos/${created.id}`);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg("Não foi possível criar o projeto acadêmico.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Button asChild variant="ghost" size="sm">
          <Link to="/projetos">
            <ArrowLeft className="h-4 w-4" />
            Voltar
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Novo Projeto Acadêmico
          </h1>
          <p className="text-sm text-muted-foreground">
            As 7 seções iniciais do Documento Mestre e suas orientações serão criadas automaticamente.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {errorMsg && <Alert variant="destructive">{errorMsg}</Alert>}

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Identificação e Vínculo</CardTitle>
            <CardDescription>
              Informações institucionais, tipo de trabalho e cronograma.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="title">Título do trabalho *</Label>
              <Input
                id="title"
                required
                placeholder="Ex.: Avaliação de Modelos de Recuperação Aumentada na Revisão de Literatura"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="theme">Tema</Label>
                <Input
                  id="theme"
                  placeholder="Tema central da pesquisa"
                  value={theme}
                  onChange={(e) => setTheme(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="knowledge_area">Área do conhecimento</Label>
                <Input
                  id="knowledge_area"
                  placeholder="Ex.: Ciência da Computação / Educação / Saúde"
                  value={knowledgeArea}
                  onChange={(e) => setKnowledgeArea(e.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label htmlFor="work_type">Tipo de trabalho</Label>
                <select
                  id="work_type"
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={workType}
                  onChange={(e) => setWorkType(e.target.value as WorkType)}
                >
                  {(Object.keys(WORK_TYPE_LABELS) as WorkType[]).map((key) => (
                    <option key={key} value={key}>
                      {WORK_TYPE_LABELS[key]}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="status">Status inicial</Label>
                <select
                  id="status"
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={status}
                  onChange={(e) => setStatus(e.target.value as ProjectStatus)}
                >
                  {(Object.keys(PROJECT_STATUS_LABELS) as ProjectStatus[]).map((st) => (
                    <option key={st} value={st}>
                      {PROJECT_STATUS_LABELS[st]}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="citation_style">Norma bibliográfica</Label>
                <select
                  id="citation_style"
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
                  value={citationStyle}
                  onChange={(e) =>
                    setCitationStyle(
                      e.target.value as "ABNT" | "APA" | "IEEE" | "VANCOUVER"
                    )
                  }
                >
                  <option value="ABNT">ABNT</option>
                  <option value="APA">APA</option>
                  <option value="IEEE">IEEE</option>
                  <option value="VANCOUVER">Vancouver</option>
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label htmlFor="institution">Instituição</Label>
                <Input
                  id="institution"
                  value={institution}
                  onChange={(e) => setInstitution(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="course">Curso / Programa</Label>
                <Input
                  id="course"
                  value={course}
                  onChange={(e) => setCourse(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="advisor_name">Orientador(a)</Label>
                <Input
                  id="advisor_name"
                  value={advisorName}
                  onChange={(e) => setAdvisorName(e.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label htmlFor="start_date">Data de início</Label>
                <Input
                  id="start_date"
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="deadline_date">Prazo de entrega</Label>
                <Input
                  id="deadline_date"
                  type="date"
                  value={deadlineDate}
                  onChange={(e) => setDeadlineDate(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="target_word_count">Meta de palavras (opcional)</Label>
                <Input
                  id="target_word_count"
                  type="number"
                  min={100}
                  placeholder="Ex.: 12000"
                  value={targetWordCount}
                  onChange={(e) => setTargetWordCount(e.target.value)}
                />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Delimitação Científica</CardTitle>
            <CardDescription>
              Problema, pergunta, objetivos, justificativa e visão inicial do método.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="research_problem">Problema de pesquisa</Label>
              <Textarea
                id="research_problem"
                value={researchProblem}
                onChange={(e) => setResearchProblem(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="research_question">Pergunta de pesquisa</Label>
              <Textarea
                id="research_question"
                value={researchQuestion}
                onChange={(e) => setResearchQuestion(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="general_objective">Objetivo geral</Label>
              <Textarea
                id="general_objective"
                value={generalObjective}
                onChange={(e) => setGeneralObjective(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label>Objetivos específicos</Label>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setSpecificObjectives((prev) => [...prev, ""])}
                >
                  <Plus className="h-3.5 w-3.5" />
                  Adicionar objetivo
                </Button>
              </div>
              <div className="space-y-2">
                {specificObjectives.map((obj, index) => (
                  <div key={index} className="flex gap-2">
                    <Input
                      placeholder={`Objetivo específico ${index + 1}`}
                      value={obj}
                      onChange={(e) => {
                        const updated = [...specificObjectives];
                        updated[index] = e.target.value;
                        setSpecificObjectives(updated);
                      }}
                    />
                    {specificObjectives.length > 1 && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        onClick={() =>
                          setSpecificObjectives((prev) =>
                            prev.filter((_, i) => i !== index)
                          )
                        }
                      >
                        <X className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="justification">Justificativa</Label>
              <Textarea
                id="justification"
                value={justification}
                onChange={(e) => setJustification(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="methodology_summary">Resumo metodológico</Label>
              <Textarea
                id="methodology_summary"
                value={methodologySummary}
                onChange={(e) => setMethodologySummary(e.target.value)}
              />
            </div>
          </CardContent>
          <CardFooter className="flex justify-end gap-3">
            <Button asChild type="button" variant="outline">
              <Link to="/projetos">Cancelar</Link>
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Criar projeto e inicializar Documento Mestre
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
