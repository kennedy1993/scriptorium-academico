from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai_assistant,
    ai_providers,
    auth,
    dashboard,
    documents,
    exports,
    health,
    literature_notes,
    notes,
    projects,
    references,
    sections,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(dashboard.router)
api_router.include_router(projects.router)
api_router.include_router(sections.router)
api_router.include_router(notes.router)
api_router.include_router(documents.router)
api_router.include_router(literature_notes.router)
api_router.include_router(references.router)
api_router.include_router(ai_providers.router)
api_router.include_router(ai_assistant.router)
api_router.include_router(exports.router)
