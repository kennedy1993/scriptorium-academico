import math

from app.ai.base import VECTOR_DIMENSION, normalize_embedding_dimension
from app.ai.prompts.modes import ASSISTANT_MODE_PROMPTS, build_system_prompt
from app.ai.schemas import parse_structured_ai_response


def test_embedding_normalization_pads_and_unit_normalizes() -> None:
    vec = normalize_embedding_dimension([3.0, 4.0])
    assert len(vec) == VECTOR_DIMENSION
    assert math.isclose(vec[0], 0.6, rel_tol=1e-5)
    assert math.isclose(vec[1], 0.8, rel_tol=1e-5)
    assert vec[2] == 0.0


def test_structured_response_parser_and_no_source_limitation() -> None:
    raw = """```json
    {
      "summary": "Analise inicial.",
      "facts_from_sources": ["O artigo aponta ganho de precisao (p. 2)."],
      "interpretations": ["Indica tendencia consolidada."],
      "suggestions": ["Expandir amostra."],
      "limitations": [],
      "proposed_text": "Paragrafo sugerido para revisao."
    }
    ```"""
    parsed = parse_structured_ai_response(raw, has_retrieved_sources=True)
    assert parsed.summary == "Analise inicial."
    assert len(parsed.facts_from_sources) == 1
    assert parsed.proposed_text == "Paragrafo sugerido para revisao."

    # Sem fontes recuperadas, limitacao explicita e garantida
    no_src = parse_structured_ai_response("Resposta simples sem fontes", has_retrieved_sources=False)
    assert len(no_src.limitations) >= 1


def test_all_seven_assistant_modes_exist_and_include_integrity_rules() -> None:
    assert len(ASSISTANT_MODE_PROMPTS) == 7
    for mode_key in ASSISTANT_MODE_PROMPTS:
        prompt = build_system_prompt(mode_key)
        assert "NUNCA invente autores" in prompt
        assert "<source_chunk>" in prompt
