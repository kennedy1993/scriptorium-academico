import uuid
from dataclasses import dataclass

from pydantic import BaseModel, Field

from app.models.section import ProjectSection


class MarginsConfig(BaseModel):
    top: float = Field(default=3.0, ge=1.0, le=5.0)
    left: float = Field(default=3.0, ge=1.0, le=5.0)
    bottom: float = Field(default=2.0, ge=1.0, le=5.0)
    right: float = Field(default=2.0, ge=1.0, le=5.0)


class ExportTemplateConfig(BaseModel):
    include_cover: bool = True
    include_title_page: bool = True
    include_toc: bool = True
    include_page_numbers: bool = True
    include_references: bool = True
    include_ai_transparency_appendix: bool = False
    citation_style: str = "ABNT"
    font_family: str = "Times New Roman"
    font_size_pt: int = Field(default=12, ge=10, le=14)
    line_spacing: float = Field(default=1.5, ge=1.0, le=2.5)
    margins_cm: MarginsConfig = Field(default_factory=MarginsConfig)
    city: str = ""


@dataclass(slots=True)
class OrderedSectionItem:
    section: ProjectSection
    depth: int


def order_sections_hierarchically(sections: list[ProjectSection]) -> list[OrderedSectionItem]:
    by_parent: dict[uuid.UUID | None, list[ProjectSection]] = {}
    for sec in sections:
        by_parent.setdefault(sec.parent_section_id, []).append(sec)
    for children in by_parent.values():
        children.sort(key=lambda s: (s.order_index, s.created_at))

    ordered: list[OrderedSectionItem] = []

    def _walk(parent_id: uuid.UUID | None, depth: int) -> None:
        for child in by_parent.get(parent_id, []):
            ordered.append(OrderedSectionItem(section=child, depth=depth))
            _walk(child.id, depth + 1)

    _walk(None, 0)
    return ordered
