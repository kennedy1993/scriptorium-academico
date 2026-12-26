from app.utils.text import compute_line_diff, count_words, extract_text_from_tiptap


def test_extract_text_from_tiptap_and_count_words() -> None:
    doc = {
        "type": "doc",
        "content": [
            {
                "type": "heading",
                "attrs": {"level": 2},
                "content": [{"type": "text", "text": "Panorama do tema"}],
            },
            {
                "type": "paragraph",
                "content": [
                    {"type": "text", "text": "A produção acadêmica exige rigor metodológico."}
                ],
            },
        ],
    }
    text = extract_text_from_tiptap(doc)
    assert "Panorama do tema" in text
    assert "produção acadêmica exige rigor metodológico." in text
    assert count_words(text) == 9


def test_compute_line_diff_detects_added_and_removed_lines() -> None:
    diff = compute_line_diff("Linha original\nLinha mantida", "Linha revisada\nLinha mantida")
    types = [item["type"] for item in diff]
    assert "removed" in types
    assert "added" in types
    assert any(item["content"] == "Linha original" for item in diff)
    assert any(item["content"] == "Linha revisada" for item in diff)
