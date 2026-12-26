from app.document_processing.citation_styles.formatter import (
    format_bibtex,
    format_in_text_citation,
    format_reference_entry,
)
from app.models.reference import AcademicReference


def _make_ref() -> AcademicReference:
    return AcademicReference(
        reference_type="ARTICLE",
        title="Arquiteturas de Busca Hibrida em Ciencia",
        authors=["Ana Silva", "Bruno Costa"],
        year=2026,
        journal="Revista de Engenharia Academica",
        volume="12",
        issue="3",
        pages="45-62",
        doi="10.1234/rea.2026.12",
    )


def test_formats_in_text_and_reference_across_all_four_styles() -> None:
    ref = _make_ref()

    assert format_in_text_citation(ref, style="ABNT", page_reference="48") == "(SILVA; COSTA, 2026, p. 48)"
    assert format_in_text_citation(ref, style="APA", page_reference="48") == "(Silva & Costa, 2026, p. 48)"
    assert format_in_text_citation(ref, style="IEEE", page_reference="48", citation_index=2) == "[2, p. 48]"
    assert format_in_text_citation(ref, style="VANCOUVER", citation_index=2) == "(2)"

    abnt = format_reference_entry(ref, style="ABNT")
    apa = format_reference_entry(ref, style="APA")
    ieee = format_reference_entry(ref, style="IEEE", index=2)
    vanc = format_reference_entry(ref, style="VANCOUVER", index=2)

    assert "SILVA, Ana; COSTA, Bruno." in abnt
    assert "Silva, A., & Costa, B. (2026)." in apa
    assert '[2] A. Silva and B. Costa, "Arquiteturas de Busca Hibrida em Ciencia,"' in ieee
    assert "2. Silva A, Costa B." in vanc


def test_exports_valid_bibtex() -> None:
    bib = format_bibtex([_make_ref()])
    assert "@article{" in bib
    assert "title = {Arquiteturas de Busca Hibrida em Ciencia}" in bib
    assert "doi = {10.1234/rea.2026.12}" in bib
