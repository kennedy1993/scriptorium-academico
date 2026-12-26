import json
import re
from typing import Any

from pydantic import BaseModel, Field


class StructuredAIResponse(BaseModel):
    summary: str = ""
    facts_from_sources: list[str] = Field(default_factory=list)
    interpretations: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    proposed_text: str | None = None


def _extract_json_block(raw_text: str) -> dict[str, Any] | None:
    stripped = raw_text.strip()
    candidates = [stripped]
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, flags=re.DOTALL)
    candidates.extend(fenced)

    first_brace = stripped.find("{")
    last_brace = stripped.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        candidates.append(stripped[first_brace : last_brace + 1])

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    return None


def _as_str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def parse_structured_ai_response(
    raw_text: str, *, has_retrieved_sources: bool
) -> StructuredAIResponse:
    parsed = _extract_json_block(raw_text)
    if parsed is not None:
        result = StructuredAIResponse(
            summary=str(parsed.get("summary") or "").strip(),
            facts_from_sources=_as_str_list(parsed.get("facts_from_sources")),
            interpretations=_as_str_list(parsed.get("interpretations")),
            suggestions=_as_str_list(parsed.get("suggestions")),
            limitations=_as_str_list(parsed.get("limitations")),
            proposed_text=(
                str(parsed["proposed_text"]).strip()
                if parsed.get("proposed_text")
                else None
            ),
        )
    else:
        # Fallback seguro quando o modelo nao obedece estritamente o JSON
        result = StructuredAIResponse(
            summary=raw_text.strip(),
            interpretations=[raw_text.strip()] if raw_text.strip() else [],
            limitations=[],
        )

    if not has_retrieved_sources and not result.limitations:
        result.limitations.append(
            "Nao foram encontrados trechos suficientes nos documentos enviados deste projeto para fundamentacao documental direta."
        )
    return result
