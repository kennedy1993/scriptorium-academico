from app.ai.rag.retriever import RetrievedChunk
from app.models.literature import LiteratureNote
from app.models.project import AcademicProject
from app.models.reference import AcademicReference
from app.models.research import ResearchMethodology, ResearchObjective
from app.models.section import ProjectSection


def build_project_context(
    *,
    project: AcademicProject,
    section: ProjectSection | None,
    methodology: ResearchMethodology | None,
    objectives: list[ResearchObjective],
    literature_notes: list[LiteratureNote],
    references: list[AcademicReference],
    retrieved_chunks: list[RetrievedChunk],
) -> str:
    blocks: list[str] = []

    proj_lines = [
        f"Titulo: {project.title}",
        f"Tipo de trabalho: {project.work_type}",
        f"Norma bibliografica: {project.settings.citation_style if project.settings else 'ABNT'}",
    ]
    if project.theme:
        proj_lines.append(f"Tema: {project.theme}")
    if project.research_problem:
        proj_lines.append(f"Problema de pesquisa: {project.research_problem}")
    if project.research_question:
        proj_lines.append(f"Pergunta de pesquisa: {project.research_question}")
    if project.general_objective:
        proj_lines.append(f"Objetivo geral: {project.general_objective}")
    if objectives:
        obj_str = "; ".join(f"[{o.objective_type}] {o.description}" for o in objectives[:10])
        proj_lines.append(f"Objetivos cadastrados: {obj_str}")
    blocks.append("### DADOS DO PROJETO\n" + "\n".join(proj_lines))

    if methodology:
        meth_lines: list[str] = []
        if methodology.epistemological_orientation:
            meth_lines.append(f"Epistemologia: {methodology.epistemological_orientation}")
        if methodology.research_approach:
            meth_lines.append(f"Abordagem: {methodology.research_approach}")
        if methodology.research_strategy:
            meth_lines.append(f"Estrategia: {methodology.research_strategy}")
        if methodology.data_collection_techniques:
            meth_lines.append(f"Coleta: {methodology.data_collection_techniques}")
        if methodology.data_analysis_procedures:
            meth_lines.append(f"Analise: {methodology.data_analysis_procedures}")
        if methodology.methodological_decisions:
            dec_lines = [
                f"- {d.get('decision')} (Justificativa: {d.get('rationale')})"
                for d in methodology.methodological_decisions[:8]
            ]
            meth_lines.append("Decisoes metodologicas do pesquisador:\n" + "\n".join(dec_lines))
        if meth_lines:
            blocks.append("### METODOLOGIA REGISTRADA PELO PESQUISADOR\n" + "\n".join(meth_lines))

    if section:
        sec_text = section.content_text[:3500] if section.content_text else "(secao ainda vazia)"
        blocks.append(
            f"### SECAO ATUAL DO DOCUMENTO MESTRE\n"
            f"Titulo: {section.title} | Tipo: {section.section_type} | Status: {section.status}\n"
            f"Conteudo atual:\n{sec_text}"
        )

    if references:
        ref_lines = [
            f"- {r.title} ({', '.join(r.authors) if r.authors else 'autor nao informado'}, "
            f"{r.year or 's.d.'}) [{'VALIDADA' if r.is_validated else 'NAO VALIDADA'}]"
            for r in references[:15]
        ]
        blocks.append("### REFERENCIAS CADASTRADAS NO PROJETO\n" + "\n".join(ref_lines))

    if literature_notes:
        note_lines = [
            f"- {n.title}: Obj={n.study_objective or 'n/d'} | Resultados={n.main_results or 'n/d'}"
            for n in literature_notes[:8]
        ]
        blocks.append("### FICHAMENTOS DO PROJETO\n" + "\n".join(note_lines))

    if retrieved_chunks:
        chunk_tags = []
        for ch in retrieved_chunks:
            page_attr = str(ch.page_number) if ch.page_number is not None else "desconhecida"
            chunk_tags.append(
                f'<source_chunk chunk_id="{ch.chunk_id}" document_id="{ch.document_id}" '
                f'filename="{ch.filename}" page="{page_attr}">\n{ch.content}\n</source_chunk>'
            )
        blocks.append("### TRECHOS RECUPERADOS DOS DOCUMENTOS DO PROJETO\n" + "\n\n".join(chunk_tags))
    else:
        blocks.append(
            "### TRECHOS RECUPERADOS DOS DOCUMENTOS DO PROJETO\n"
            "(Nenhum trecho documental relevante foi recuperado para esta consulta. "
            "Informe esta limitacao claramente se a pergunta exigir evidencias documentais.)"
        )

    return "\n\n".join(blocks)
