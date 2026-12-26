import difflib
import re
from typing import Any


def extract_text_from_tiptap(node: dict[str, Any] | None) -> str:
    """Extrai texto estruturado a partir de um documento ProseMirror/Tiptap JSON."""
    if not node:
        return ""

    parts: list[str] = []

    def _walk(current: Any) -> None:
        if not isinstance(current, dict):
            return
        node_type = current.get("type")
        if node_type == "text":
            text_val = current.get("text", "")
            if isinstance(text_val, str):
                parts.append(text_val)
            return
        if node_type == "hardBreak":
            parts.append("\n")
            return

        children = current.get("content")
        if isinstance(children, list):
            for child in children:
                _walk(child)

        if node_type in {"paragraph", "heading", "blockquote", "listItem", "tableRow"}:
            parts.append("\n")

    _walk(node)
    raw = "".join(parts)
    # Normaliza quebras excessivas mantendo paragrafos legiveis
    normalized = re.sub(r"\n{3,}", "\n\n", raw).strip()
    return normalized


def count_words(text: str) -> int:
    if not text:
        return 0
    return len(re.findall(r"\b\w+(?:[-']\w+)*\b", text, flags=re.UNICODE))


def compute_line_diff(
    old_text: str,
    new_text: str,
    *,
    from_label: str = "versao_anterior",
    to_label: str = "versao_nova",
) -> list[dict[str, str]]:
    """Retorna diff linha a linha estruturado para exibicao amigavel no frontend."""
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    diff_lines = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=from_label,
            tofile=to_label,
            lineterm="",
            n=2,
        )
    )
    structured: list[dict[str, str]] = []
    for line in diff_lines:
        if line.startswith(("---", "+++")):
            continue
        if line.startswith("@@"):
            structured.append({"type": "hunk", "content": line})
        elif line.startswith("+"):
            structured.append({"type": "added", "content": line[1:]})
        elif line.startswith("-"):
            structured.append({"type": "removed", "content": line[1:]})
        else:
            structured.append({"type": "context", "content": line[1:] if line.startswith(" ") else line})
    return structured
