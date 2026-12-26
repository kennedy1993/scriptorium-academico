import html
from datetime import UTC, datetime
from typing import Any

from weasyprint import HTML

from app.document_processing.exporters.docx_exporter import WORK_TYPE_PT
from app.document_processing.exporters.template import (
    ExportTemplateConfig,
    OrderedSectionItem,
)
from app.models.ai import AIInteractionLog
from app.models.project import AcademicProject
from app.models.user import User


def _render_inline_html(nodes: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        if ntype == "text":
            txt = html.escape(str(node.get("text") or ""))
            marks = {m.get("type") for m in (node.get("marks") or []) if isinstance(m, dict)}
            if "bold" in marks:
                txt = f"<strong>{txt}</strong>"
            if "italic" in marks:
                txt = f"<em>{txt}</em>"
            if "underline" in marks:
                txt = f"<u>{txt}</u>"
            parts.append(txt)
        elif ntype == "hardBreak":
            parts.append("<br/>")
    return "".join(parts)


def _render_tiptap_html(nodes: list[dict[str, Any]], base_heading_level: int = 2) -> str:
    out: list[str] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        children = node.get("content") or []

        if ntype == "heading":
            rel = int((node.get("attrs") or {}).get("level", 2))
            lvl = min(base_heading_level + rel - 1, 6)
            out.append(f"<h{lvl}>{_render_inline_html(children)}</h{lvl}>")
        elif ntype == "paragraph":
            inner = _render_inline_html(children)
            if inner.strip():
                out.append(f"<p>{inner}</p>")
        elif ntype == "blockquote":
            inner = _render_tiptap_html(children, base_heading_level=base_heading_level)
            out.append(f"<blockquote>{inner}</blockquote>")
        elif ntype == "bulletList":
            lis = "".join(
                f"<li>{_render_tiptap_html(item.get('content') or [], base_heading_level)}</li>"
                for item in children
            )
            out.append(f"<ul>{lis}</ul>")
        elif ntype == "orderedList":
            lis = "".join(
                f"<li>{_render_tiptap_html(item.get('content') or [], base_heading_level)}</li>"
                for item in children
            )
            out.append(f"<ol>{lis}</ol>")
        elif ntype == "table":
            rows_html: list[str] = []
            for row in children:
                cells_html: list[str] = []
                for cell in row.get("content") or []:
                    tag = "th" if cell.get("type") == "tableHeader" else "td"
                    cell_inner = _render_tiptap_html(
                        cell.get("content") or [], base_heading_level
                    )
                    cells_html.append(f"<{tag}>{cell_inner}</{tag}>")
                rows_html.append(f"<tr>{''.join(cells_html)}</tr>")
            out.append(f"<table>{''.join(rows_html)}</table>")
        elif ntype == "image":
            alt = html.escape(str((node.get("attrs") or {}).get("alt") or "Figura"))
            out.append(f'<p class="caption"><em>[Imagem: {alt}]</em></p>')
    return "\n".join(out)


def build_pdf_html(
    *,
    project: AcademicProject,
    author: User,
    ordered_sections: list[OrderedSectionItem],
    formatted_references: list[str],
    template: ExportTemplateConfig,
    ai_logs: list[AIInteractionLog] | None = None,
) -> str:
    year_str = str(datetime.now(UTC).year)
    page_counter_css = (
        '@bottom-right { content: counter(page); font-size: 10pt; color: #333; }'
        if template.include_page_numbers
        else ""
    )
    first_page_css = (
        "@page :first { @bottom-right { content: normal; } }"
        if template.include_cover
        else ""
    )

    body_parts: list[str] = []

    if template.include_cover:
        body_parts.append(
            f"""
            <section class="cover-page">
              <div class="cover-top">
                <p class="upper bold">{html.escape(project.institution or "INSTITUIÇÃO DE ENSINO")}</p>
                {f'<p class="upper">{html.escape(project.course)}</p>' if project.course else ""}
                <p class="upper author-line">{html.escape(author.full_name)}</p>
              </div>
              <div class="cover-center">
                <h1 class="cover-title">{html.escape(project.title)}</h1>
                {f'<p class="cover-theme">{html.escape(project.theme)}</p>' if project.theme else ""}
              </div>
              <div class="cover-bottom">
                {f'<p>{html.escape(template.city)}</p>' if template.city else ""}
                <p>{year_str}</p>
              </div>
            </section>
            """
        )

    if template.include_title_page:
        work_label = WORK_TYPE_PT.get(project.work_type, "Trabalho Acadêmico")
        advisor_clause = (
            f" sob orientação de {project.advisor_name}" if project.advisor_name else ""
        )
        inst_clause = f" à {project.institution}" if project.institution else ""
        course_clause = f" ({project.course})" if project.course else ""
        nature_text = f"{work_label} apresentado{inst_clause}{course_clause}{advisor_clause}."
        body_parts.append(
            f"""
            <section class="title-page">
              <p class="upper center">{html.escape(author.full_name)}</p>
              <h1 class="cover-title center">{html.escape(project.title)}</h1>
              <div class="nature-box">{html.escape(nature_text)}</div>
              <div class="cover-bottom">
                {f'<p>{html.escape(template.city)}</p>' if template.city else ""}
                <p>{year_str}</p>
              </div>
            </section>
            """
        )

    if template.include_toc:
        toc_items = "\n".join(
            f'<li style="margin-left: {item.depth * 18}px" class="{"bold" if item.depth == 0 else ""}">'
            f"{html.escape(item.section.title)}</li>"
            for item in ordered_sections
        )
        body_parts.append(
            f"""
            <section class="toc-page">
              <h1 class="center">SUMÁRIO</h1>
              <ul class="toc-list">{toc_items}</ul>
            </section>
            """
        )

    for item in ordered_sections:
        sec = item.section
        if sec.section_type == "REFERENCES" and template.include_references:
            continue
        lvl = min(item.depth + 1, 4)
        nodes = (sec.content_json or {}).get("content") or []
        content_html = _render_tiptap_html(nodes, base_heading_level=min(lvl + 1, 6))
        body_parts.append(
            f"<section class='manuscript-section'><h{lvl}>{html.escape(sec.title)}</h{lvl}>{content_html}</section>"
        )

    if template.include_references:
        ref_html = (
            "\n".join(f'<p class="ref-entry">{html.escape(line)}</p>' for line in formatted_references)
            if formatted_references
            else "<p>Nenhuma referência cadastrada neste projeto.</p>"
        )
        body_parts.append(
            f"""
            <section class="references-page">
              <h1 class="center">REFERÊNCIAS ({html.escape(template.citation_style.upper())})</h1>
              {ref_html}
            </section>
            """
        )

    if template.include_ai_transparency_appendix:
        logs = ai_logs or []
        if logs:
            rows = "\n".join(
                f"<li>{log.created_at.strftime('%d/%m/%Y %H:%M')} — "
                f"{html.escape(log.assistant_mode)} ({html.escape(log.provider_type)}/{html.escape(log.model_name)}) — "
                f"Decisão: <strong>{html.escape(log.approval_status)}</strong></li>"
                for log in logs
            )
            appendix_content = f"<ul>{rows}</ul>"
        else:
            appendix_content = "<p>Nenhuma interação assistida por IA registrada neste projeto.</p>"
        body_parts.append(
            f"""
            <section class="references-page">
              <h1>ANEXO — REGISTRO DE USO DE INTELIGÊNCIA ARTIFICIAL</h1>
              {appendix_content}
            </section>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(project.title)}</title>
  <style>
    @page {{
      size: A4;
      margin: {template.margins_cm.top}cm {template.margins_cm.right}cm {template.margins_cm.bottom}cm {template.margins_cm.left}cm;
      {page_counter_css}
    }}
    {first_page_css}
    body {{
      font-family: "{html.escape(template.font_family)}", "Liberation Serif", "DejaVu Serif", serif;
      font-size: {template.font_size_pt}pt;
      line-height: {template.line_spacing};
      color: #111;
    }}
    .upper {{ text-transform: uppercase; }}
    .bold {{ font-weight: bold; }}
    .center {{ text-align: center; }}
    .cover-page, .title-page, .toc-page {{
      page-break-after: always;
    }}
    .cover-page {{
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      min-height: 23cm;
      text-align: center;
    }}
    .author-line {{ margin-top: 2cm; }}
    .cover-title {{ font-size: {template.font_size_pt + 2}pt; text-transform: uppercase; margin-top: 2cm; }}
    .cover-theme {{ font-size: {template.font_size_pt}pt; margin-top: 0.5cm; }}
    .nature-box {{ margin-left: 7cm; margin-top: 2.5cm; text-align: justify; font-size: {max(template.font_size_pt - 1, 10)}pt; line-height: 1.2; }}
    .cover-bottom {{ margin-top: 4cm; text-align: center; }}
    .toc-list {{ list-style: none; padding: 0; }}
    .toc-list li {{ margin-bottom: 0.35cm; }}
    .manuscript-section p {{ text-align: justify; margin: 0 0 0.4cm 0; }}
    blockquote {{ margin-left: 4cm; font-size: {max(template.font_size_pt - 2, 9)}pt; line-height: 1.15; text-align: justify; }}
    table {{ width: 100%; border-collapse: collapse; margin: 0.6cm 0; font-size: {max(template.font_size_pt - 1, 10)}pt; }}
    th, td {{ border: 1px solid #444; padding: 6px 8px; text-align: left; }}
    th {{ background-color: #f0f0f0; font-weight: bold; }}
    .references-page {{ page-break-before: always; }}
    .ref-entry {{ line-height: 1.15; margin-bottom: 0.4cm; text-align: left; }}
    .caption {{ text-align: center; font-size: 10pt; }}
  </style>
</head>
<body>
  {"".join(body_parts)}
</body>
</html>
"""


def build_pdf_bytes(
    *,
    project: AcademicProject,
    author: User,
    ordered_sections: list[OrderedSectionItem],
    formatted_references: list[str],
    template: ExportTemplateConfig,
    ai_logs: list[AIInteractionLog] | None = None,
) -> bytes:
    html_str = build_pdf_html(
        project=project,
        author=author,
        ordered_sections=ordered_sections,
        formatted_references=formatted_references,
        template=template,
        ai_logs=ai_logs,
    )
    return HTML(string=html_str).write_pdf()
