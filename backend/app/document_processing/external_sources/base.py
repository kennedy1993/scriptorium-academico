from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import httpx


@dataclass(slots=True)
class ExternalBibliographicRecord:
    source: str
    title: str | None = None
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    journal: str | None = None
    publisher: str | None = None
    volume: str | None = None
    issue: str | None = None
    pages: str | None = None
    doi: str | None = None
    url: str | None = None


class ExternalMetadataSource(ABC):
    """Interface preparada para integracoes com Crossref, OpenAlex e demais bases."""

    @abstractmethod
    async def fetch_by_doi(self, doi: str) -> ExternalBibliographicRecord | None:
        raise NotImplementedError


class CrossrefAdapter(ExternalMetadataSource):
    BASE_URL = "https://api.crossref.org/works"

    async def fetch_by_doi(self, doi: str) -> ExternalBibliographicRecord | None:
        clean_doi = doi.strip()
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self.BASE_URL}/{clean_doi}")
            if response.status_code != 200:
                return None
            msg = response.json().get("message", {})
            titles = msg.get("title") or []
            authors = [
                f"{a.get('given', '')} {a.get('family', '')}".strip()
                for a in (msg.get("author") or [])
                if a.get("family")
            ]
            issued = (msg.get("issued") or {}).get("date-parts") or [[]]
            year = issued[0][0] if issued and issued[0] else None
            container = msg.get("container-title") or []
            return ExternalBibliographicRecord(
                source="CROSSREF",
                title=titles[0] if titles else None,
                authors=authors,
                year=int(year) if isinstance(year, int) else None,
                journal=container[0] if container else None,
                publisher=msg.get("publisher"),
                volume=msg.get("volume"),
                issue=msg.get("issue"),
                pages=msg.get("page"),
                doi=msg.get("DOI") or clean_doi,
                url=msg.get("URL"),
            )


class OpenAlexAdapter(ExternalMetadataSource):
    BASE_URL = "https://api.openalex.org/works"

    async def fetch_by_doi(self, doi: str) -> ExternalBibliographicRecord | None:
        clean_doi = doi.strip()
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self.BASE_URL}/https://doi.org/{clean_doi}")
            if response.status_code != 200:
                return None
            data = response.json()
            authors = [
                auth.get("author", {}).get("display_name", "")
                for auth in (data.get("authorships") or [])
                if auth.get("author", {}).get("display_name")
            ]
            primary = (data.get("primary_location") or {}).get("source") or {}
            return ExternalBibliographicRecord(
                source="OPENALEX",
                title=data.get("title"),
                authors=authors,
                year=data.get("publication_year"),
                journal=primary.get("display_name"),
                doi=clean_doi,
                url=data.get("id"),
            )
