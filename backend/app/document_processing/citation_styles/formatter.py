import re
from typing import Any

from app.models.reference import AcademicReference


def _extract_surname(author: str) -> str:
    clean = author.strip()
    if "," in clean:
        return clean.split(",", 1)[0].strip()
    parts = clean.split()
    return parts[-1] if parts else clean


def _format_author_abnt(author: str, *, uppercase_surname: bool = True) -> str:
    clean = author.strip()
    if "," in clean:
        surname, rest = [p.strip() for p in clean.split(",", 1)]
    else:
        parts = clean.split()
        if len(parts) == 1:
            surname, rest = parts[0], ""
        else:
            surname, rest = parts[-1], " ".join(parts[:-1])
    formatted_surname = surname.upper() if uppercase_surname else surname
    return f"{formatted_surname}, {rest}".strip(", ")


def _format_author_apa(author: str) -> str:
    clean = author.strip()
    if "," in clean:
        surname, rest = [p.strip() for p in clean.split(",", 1)]
    else:
        parts = clean.split()
        surname, rest = (parts[-1], " ".join(parts[:-1])) if len(parts) > 1 else (clean, "")
    initials = " ".join(f"{token[0].upper()}." for token in rest.split() if token)
    return f"{surname}, {initials}".strip(", ")


def _format_author_vancouver(author: str) -> str:
    clean = author.strip()
    if "," in clean:
        surname, rest = [p.strip() for p in clean.split(",", 1)]
    else:
        parts = clean.split()
        surname, rest = (parts[-1], " ".join(parts[:-1])) if len(parts) > 1 else (clean, "")
    initials = "".join(token[0].upper() for token in rest.split() if token)
    return f"{surname} {initials}".strip()


def _format_author_ieee(author: str) -> str:
    clean = author.strip()
    if "," in clean:
        surname, rest = [p.strip() for p in clean.split(",", 1)]
    else:
        parts = clean.split()
        surname, rest = (parts[-1], " ".join(parts[:-1])) if len(parts) > 1 else (clean, "")
    initials = " ".join(f"{token[0].upper()}." for token in rest.split() if token)
    return f"{initials} {surname}".strip()


def format_in_text_citation(
    ref: AcademicReference,
    *,
    style: str = "ABNT",
    page_reference: str | None = None,
    citation_index: int = 1,
    overrides: dict[str, Any] | None = None,
) -> str:
    """Formata citacao no texto conforme norma configuravel."""
    cfg = overrides or {}
    norm = style.upper()
    year_str = str(ref.year) if ref.year else "s.d."
    authors = ref.authors or []
    et_al_limit = int(cfg.get("et_al_threshold", 3))

    if norm == "IEEE":
        if page_reference:
            return f"[{citation_index}, p. {page_reference}]"
        return f"[{citation_index}]"

    if norm == "VANCOUVER":
        return f"({citation_index})"

    if not authors:
        short_title = " ".join(ref.title.split()[:3])
        if norm == "ABNT":
            base = f"{short_title.upper()}..., {year_str}"
        else:
            base = f'"{short_title}...", {year_str}'
    else:
        surnames = [_extract_surname(a) for a in authors]
        if norm == "ABNT":
            uppercase = bool(cfg.get("abnt_uppercase_citation", True))
            formatted = [s.upper() if uppercase else s for s in surnames]
            if len(formatted) > et_al_limit:
                author_part = f"{formatted[0]} et al."
            else:
                author_part = "; ".join(formatted)
            base = f"{author_part}, {year_str}"
        else:  # APA
            if len(surnames) == 1:
                author_part = surnames[0]
            elif len(surnames) == 2:
                author_part = f"{surnames[0]} & {surnames[1]}"
            else:
                author_part = f"{surnames[0]} et al."
            base = f"{author_part}, {year_str}"

    if page_reference:
        return f"({base}, p. {page_reference})"
    return f"({base})"


def format_reference_entry(
    ref: AcademicReference,
    *,
    style: str = "ABNT",
    index: int = 1,
    overrides: dict[str, Any] | None = None,
) -> str:
    """Formata entrada completa da lista de referencias conforme estilo e overrides."""
    cfg = overrides or {}
    norm = style.upper()
    authors = ref.authors or []
    year_str = str(ref.year) if ref.year else "s.d."

    if norm == "ABNT":
        uppercase = bool(cfg.get("abnt_uppercase_author", True))
        if authors:
            auth_str = "; ".join(
                _format_author_abnt(a, uppercase_surname=uppercase) for a in authors
            )
        else:
            auth_str = "AUTOR DESCONHECIDO"
        parts = [f"{auth_str}.", f"{ref.title}."]
        if ref.journal:
            journal_chunk = ref.journal
            if ref.volume:
                journal_chunk += f", v. {ref.volume}"
            if ref.issue:
                journal_chunk += f", n. {ref.issue}"
            if ref.pages:
                journal_chunk += f", p. {ref.pages}"
            journal_chunk += f", {year_str}."
            parts.append(journal_chunk)
        else:
            pub_parts = [p for p in [ref.city, ref.publisher, year_str] if p]
            parts.append(", ".join(pub_parts) + ".")
        if ref.doi:
            parts.append(f"DOI: {ref.doi}.")
        elif ref.url:
            access = (
                f" Acesso em: {ref.access_date.strftime('%d/%m/%Y')}."
                if ref.access_date
                else ""
            )
            parts.append(f"Disponível em: {ref.url}.{access}")
        return " ".join(parts)

    if norm == "APA":
        if not authors:
            auth_str = "Autor desconhecido"
        elif len(authors) == 1:
            auth_str = _format_author_apa(authors[0])
        else:
            formatted = [_format_author_apa(a) for a in authors]
            auth_str = ", ".join(formatted[:-1]) + f", & {formatted[-1]}"
        parts = [f"{auth_str} ({year_str}).", f"{ref.title}."]
        if ref.journal:
            j_str = ref.journal
            if ref.volume:
                j_str += f", {ref.volume}"
                if ref.issue:
                    j_str += f"({ref.issue})"
            if ref.pages:
                j_str += f", {ref.pages}"
            parts.append(j_str + ".")
        elif ref.publisher:
            parts.append(f"{ref.publisher}.")
        if ref.doi:
            doi_url = ref.doi if ref.doi.startswith("http") else f"https://doi.org/{ref.doi}"
            parts.append(doi_url)
        elif ref.url:
            parts.append(ref.url)
        return " ".join(parts)

    if norm == "IEEE":
        if not authors:
            auth_str = "Unknown Author"
        elif len(authors) == 1:
            auth_str = _format_author_ieee(authors[0])
        else:
            formatted = [_format_author_ieee(a) for a in authors]
            auth_str = ", ".join(formatted[:-1]) + f" and {formatted[-1]}"
        parts = [f"[{index}]", f"{auth_str},", f'"{ref.title},"']
        if ref.journal:
            j_parts = [ref.journal]
            if ref.volume:
                j_parts.append(f"vol. {ref.volume}")
            if ref.issue:
                j_parts.append(f"no. {ref.issue}")
            if ref.pages:
                j_parts.append(f"pp. {ref.pages}")
            j_parts.append(f"{year_str}.")
            parts.append(", ".join(j_parts))
        else:
            pub = ref.publisher or "s.l."
            parts.append(f"{pub}, {year_str}.")
        if ref.doi:
            parts.append(f"doi: {ref.doi}.")
        return " ".join(parts)

    # VANCOUVER
    if authors:
        auth_str = ", ".join(_format_author_vancouver(a) for a in authors[:6])
        if len(authors) > 6:
            auth_str += ", et al"
    else:
        auth_str = "Autor desconhecido"
    parts = [f"{index}.", f"{auth_str}.", f"{ref.title}."]
    if ref.journal:
        vol_issue = f";{ref.volume}" if ref.volume else ""
        if ref.issue:
            vol_issue += f"({ref.issue})"
        pages_part = f":{ref.pages}" if ref.pages else ""
        parts.append(f"{ref.journal}. {year_str}{vol_issue}{pages_part}.")
    elif ref.publisher:
        parts.append(f"{ref.publisher}; {year_str}.")
    if ref.doi:
        parts.append(f"doi:{ref.doi}")
    return " ".join(parts)


def format_bibtex(references: list[AcademicReference]) -> str:
    """Exporta lista de referencias do projeto em formato BibTeX padrao."""
    type_map = {
        "ARTICLE": "article",
        "BOOK": "book",
        "BOOK_CHAPTER": "incollection",
        "THESIS": "phdthesis",
        "DISSERTATION": "mastersthesis",
        "CONFERENCE": "inproceedings",
        "REPORT": "techreport",
        "WEBSITE": "misc",
        "OTHER": "misc",
    }
    entries: list[str] = []
    for idx, ref in enumerate(references, start=1):
        bib_type = type_map.get(ref.reference_type, "misc")
        if ref.citation_key:
            key = re.sub(r"[^A-Za-z0-9_-]", "", ref.citation_key)
        else:
            surname = _extract_surname(ref.authors[0]) if ref.authors else f"ref{idx}"
            clean_surname = re.sub(r"[^A-Za-z0-9]", "", surname).lower() or f"ref{idx}"
            key = f"{clean_surname}{ref.year or 'nd'}_{idx}"

        fields: list[tuple[str, str]] = [("title", ref.title)]
        if ref.authors:
            fields.append(("author", " and ".join(ref.authors)))
        if ref.year:
            fields.append(("year", str(ref.year)))
        if ref.journal:
            fields.append(("journal", ref.journal))
        if ref.publisher:
            fields.append(("publisher", ref.publisher))
        if ref.volume:
            fields.append(("volume", ref.volume))
        if ref.issue:
            fields.append(("number", ref.issue))
        if ref.pages:
            fields.append(("pages", ref.pages))
        if ref.doi:
            fields.append(("doi", ref.doi))
        if ref.isbn:
            fields.append(("isbn", ref.isbn))
        if ref.url:
            fields.append(("url", ref.url))

        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields)
        entries.append(f"@{bib_type}{{{key},\n{body}\n}}")
    return "\n\n".join(entries)
