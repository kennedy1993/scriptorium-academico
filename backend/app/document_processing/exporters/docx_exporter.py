import io
from datetime import UTC, datetime
from typing import Any

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from app.document_processing.exporters.template import (
    ExportTemplateConfig,
    OrderedSectionItem,
)
from app.models.ai import AIInteractionLog
from app.models.project import AcademicProject
from app.models.user import User

WORK_TYPE_PT: dict[str, str] = {
    "ACADEMIC_WORK": "Trabalho Acadêmico",
    "RESEARCH_PROJECT": "Projeto de Pesquisa",
    "SCIENTIFIC_ARTICLE": "Artigo Científico",
    "TCC": "Trabalho de Conclusão de Curso (TCC)",
    "DISSERTATION": "Dissertação de Mestrado",
    "THESIS": "Tese de Doutorado",
    "TECHNICAL_REPORT": "Relatório Técnico-Científico",
}


def _add_page_number_to_footer(section: Any) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_separate = OxmlElement("w:fldChar")
    fld_separate.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_separate)
    run._r.append(fld_end)


def _append_inline_nodes(paragraph: Any, nodes: list[dict[str, Any]]) -> None:
    for node in nodes:
        node_type = node.get("type")
        if node_type == "text":
            run = paragraph.add_run(str(node.get("text") or ""))
            marks = {m.get("type") for m in (node.get("marks") or []) if isinstance(m, dict)}
            if "bold" in marks:
                run.bold = True
            if "italic" in marks:
                run.italic = True
            if "underline" in marks:
                run.underline = True
        elif node_type == "hardBreak":
            paragraph.add_run("\n")


def _render_tiptap_nodes(
    doc: Any,
    nodes: list[dict[str, Any]],
    *,
    line_spacing: float,
    base_heading_level: int = 2,
) -> None:
    for node in nodes:
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        children = node.get("content") or []

        if ntype == "heading":
            rel_level = int((node.get("attrs") or {}).get("level", 2))
            level = min(base_heading_level + rel_level - 1, 4)
            p = doc.add_heading("", level=level)
            _append_inline_nodes(p, children)
        elif ntype == "paragraph":
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = line_spacing
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _append_inline_nodes(p, children)
        elif ntype == "blockquote":
            for child in children:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(4.0)
                p.paragraph_format.line_spacing = 1.0
                _append_inline_nodes(p, child.get("content") or [])
        elif ntype in {"bulletList", "orderedList"}:
            style_name = "List Bullet" if ntype == "bulletList" else "List Number"
            for item in children:
                for sub in item.get("content") or []:
                    p = doc.add_paragraph(style=style_name)
                    _append_inline_nodes(p, sub.get("content") or [])
        elif ntype == "table":
            rows = [r for r in children if isinstance(r, dict) and r.get("type") == "tableRow"]
            if rows:
                col_count = max(len(r.get("content") or []) for r in rows)
                if col_count > 0:
                    table = doc.add_table(rows=len(rows), cols=col_count)
                    table.style = "Table Grid"
                    for r_idx, row in enumerate(rows):
                        for c_idx, cell in enumerate((row.get("content") or [])[:col_count]):
                            cell_p = table.cell(r_idx, c_idx).paragraphs[0]
                            for sub in cell.get("content") or []:
                                _append_inline_nodes(cell_p, sub.get("content") or [])
        elif ntype == "image":
            alt = str((node.get("attrs") or {}).get("alt") or "Figura")
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(f"[Imagem: {alt}]")
            run.italic = True


def build_docx_bytes(
    *,
    project: AcademicProject,
    author: User,
    ordered_sections: list[OrderedSectionItem],
    formatted_references: list[str],
    template: ExportTemplateConfig,
    ai_logs: list[AIInteractionLog] | None = None,
) -> bytes:
    doc = DocxDocument()
    year_str = str(datetime.now(UTC).year)

    # Configuracao de margens, fonte e numeracao de pagina
    normal_style = doc.styles["Normal"]
    normal_style.font.name = template.font_family
    normal_style.font.size = Pt(template.font_size_pt)

    for sec in doc.sections:
        sec.top_margin = Cm(template.margins_cm.top)
        sec.left_margin = Cm(template.margins_cm.left)
        sec.bottom_margin = Cm(template.margins_cm.bottom)
        sec.right_margin = Cm(template.margins_cm.right)
        if template.include_page_numbers:
            sec.different_first_page_header_footer = template.include_cover
            _add_page_number_to_footer(sec)

    # 1. Capa
    if template.include_cover:
        p_inst = doc.add_paragraph()
        p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_inst = p_inst.add_run((project.institution or "INSTITUIÇÃO DE ENSINO").upper())
        r_inst.bold = True

        if project.course:
            p_course = doc.add_paragraph()
            p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_course.add_run(project.course.upper())

        doc.add_paragraph("\n\n")
        p_auth = doc.add_paragraph()
        p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_auth.add_run(author.full_name.upper())

        doc.add_paragraph("\n\n\n")
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_title = p_title.add_run(project.title.upper())
        r_title.bold = True
        r_title.font.size = Pt(template.font_size_pt + 2)

        if project.theme:
            p_sub = doc.add_paragraph()
            p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_sub.add_run(project.theme)

        doc.add_paragraph("\n\n\n\n\n")
        p_bottom = doc.add_paragraph()
        p_bottom.alignment = WD_ALIGN_PARAGRAPH.CENTER
        city_line = f"{template.city}\n" if template.city else ""
        p_bottom.add_run(f"{city_line}{year_str}")
        doc.add_page_break()

    # 2. Folha de Rosto
    if template.include_title_page:
        p_auth = doc.add_paragraph()
        p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_auth.add_run(author.full_name.upper())

        doc.add_paragraph("\n\n\n")
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_t = p_title.add_run(project.title.upper())
        r_t.bold = True

        doc.add_paragraph("\n\n")
        work_label = WORK_TYPE_PT.get(project.work_type, "Trabalho Acadêmico")
        p_nat = doc.add_paragraph()
        p_nat.paragraph_format.left_indent = Cm(7.5)
        p_nat.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        advisor_clause = (
            f" sob orientação de {project.advisor_name}" if project.advisor_name else ""
        )
        inst_clause = f" à {project.institution}" if project.institution else ""
        course_clause = f" ({project.course})" if project.course else ""
        p_nat.add_run(
            f"{work_label} apresentado{inst_clause}{course_clause}{advisor_clause}."
        )

        doc.add_paragraph("\n\n\n\n")
        p_bottom = doc.add_paragraph()
        p_bottom.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_bottom.add_run(f"{template.city + chr(10) if template.city else ''}{year_str}")
        doc.add_page_break()

    # 3. Sumario
    if template.include_toc:
        h_toc = doc.add_heading("SUMÁRIO", level=1)
        h_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for item in ordered_sections:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(item.depth * 0.8)
            run = p.add_run(item.section.title)
            if item.depth == 0:
                run.bold = True
        doc.add_page_break()

    # 4. Secoes do Documento Mestre
    for item in ordered_sections:
        sec_obj = item.section
        if sec_obj.section_type == "REFERENCES" and template.include_references:
            continue
        heading_level = min(item.depth + 1, 4)
        doc.add_heading(sec_obj.title, level=heading_level)
        doc_nodes = (sec_obj.content_json or {}).get("content") or []
        if doc_nodes:
            _render_tiptap_nodes(
                doc,
                doc_nodes,
                line_spacing=template.line_spacing,
                base_heading_level=min(heading_level + 1, 4),
            )

    # 5. Referencias formatadas
    if template.include_references:
        doc.add_page_break()
        h_ref = doc.add_heading(f"REFERÊNCIAS ({template.citation_style.upper()})", level=1)
        h_ref.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if formatted_references:
            for ref_line in formatted_references:
                p = doc.add_paragraph(ref_line)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(8)
        else:
            doc.add_paragraph("Nenhuma referência cadastrada neste projeto.")

    # 6. Anexo opcional de Transparencia de Uso de IA (Principio 9)
    if template.include_ai_transparency_appendix:
        doc.add_page_break()
        doc.add_heading("ANEXO — REGISTRO DE USO DE INTELIGÊNCIA ARTIFICIAL", level=1)
        logs = ai_logs or []
        if not logs:
            doc.add_paragraph(
                "Nenhuma interação assistida por inteligência artificial foi registrada neste projeto."
            )
        else:
            for log in logs:
                doc.add_paragraph(
                    f"• {log.created_at.strftime('%d/%m/%Y %H:%M')} | Modo: {log.assistant_mode} | "
                    f"Modelo: {log.provider_type}/{log.model_name} | Decisão do pesquisador: {log.approval_status}"
                )

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
