import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    RequestContext,
    get_authorized_project,
    get_current_user,
    get_request_context,
)
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.project import (
    MethodologicalDecisionCreate,
    ProjectCreate,
    ProjectListItem,
    ProjectResponse,
    ProjectSettingsResponse,
    ProjectSettingsUpdate,
    ProjectUpdate,
    ResearchMethodologyResponse,
    ResearchMethodologyUpdate,
    ResearchObjectiveCreate,
    ResearchObjectiveResponse,
    ResearchObjectiveUpdate,
    ResearchTaskCreate,
    ResearchTaskResponse,
    ResearchTaskUpdate,
)
from app.services.project_service import ProjectService
from app.services.research_service import ResearchService

router = APIRouter(prefix="/projects", tags=["Projetos Academicos"])


@router.get("", response_model=PaginatedResponse[ProjectListItem])
async def list_projects(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[ProjectListItem]:
    service = ProjectService(db)
    return await service.list_projects(
        owner_id=current_user.id,
        status=status_filter,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> ProjectResponse:
    service = ProjectService(db)
    project = await service.create_project(
        owner=current_user,
        payload=payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return ProjectResponse.model_validate(project)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
) -> ProjectResponse:
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    payload: ProjectUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> ProjectResponse:
    service = ProjectService(db)
    updated = await service.update_project(
        project=project,
        user_id=current_user.id,
        payload=payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return ProjectResponse.model_validate(updated)


@router.delete("/{project_id}", response_model=MessageResponse)
async def delete_project(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = ProjectService(db)
    await service.delete_project(
        project=project,
        user_id=current_user.id,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return MessageResponse(message="Projeto arquivado/removido com sucesso.")


# --- Configuracoes do Projeto ---


@router.patch("/{project_id}/settings", response_model=ProjectSettingsResponse)
async def update_project_settings(
    payload: ProjectSettingsUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> ProjectSettingsResponse:
    service = ProjectService(db)
    updated = await service.update_settings(
        project=project,
        user_id=current_user.id,
        payload=payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return ProjectSettingsResponse.model_validate(updated)


# --- Metodologia e Decisoes Metodologicas ---


@router.get("/{project_id}/methodology", response_model=ResearchMethodologyResponse)
async def get_methodology(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchMethodologyResponse:
    service = ResearchService(db)
    methodology = await service.get_methodology(project)
    return ResearchMethodologyResponse.model_validate(methodology)


@router.patch("/{project_id}/methodology", response_model=ResearchMethodologyResponse)
async def update_methodology(
    payload: ResearchMethodologyUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchMethodologyResponse:
    service = ResearchService(db)
    methodology = await service.update_methodology(
        project=project,
        user_id=current_user.id,
        payload=payload,
    )
    return ResearchMethodologyResponse.model_validate(methodology)


@router.post(
    "/{project_id}/methodology/decisions",
    response_model=ResearchMethodologyResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_methodological_decision(
    payload: MethodologicalDecisionCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchMethodologyResponse:
    service = ResearchService(db)
    methodology = await service.add_methodological_decision(
        project=project,
        user_id=current_user.id,
        payload=payload,
    )
    return ResearchMethodologyResponse.model_validate(methodology)


@router.delete(
    "/{project_id}/methodology/decisions/{decision_id}",
    response_model=ResearchMethodologyResponse,
)
async def remove_methodological_decision(
    decision_id: str,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchMethodologyResponse:
    service = ResearchService(db)
    methodology = await service.remove_methodological_decision(
        project=project,
        user_id=current_user.id,
        decision_id=decision_id,
    )
    return ResearchMethodologyResponse.model_validate(methodology)


# --- Objetivos ---


@router.get("/{project_id}/objectives", response_model=list[ResearchObjectiveResponse])
async def list_objectives(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ResearchObjectiveResponse]:
    service = ResearchService(db)
    items = await service.list_objectives(project.id)
    return [ResearchObjectiveResponse.model_validate(obj) for obj in items]


@router.post(
    "/{project_id}/objectives",
    response_model=ResearchObjectiveResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_objective(
    payload: ResearchObjectiveCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchObjectiveResponse:
    service = ResearchService(db)
    obj = await service.create_objective(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )
    return ResearchObjectiveResponse.model_validate(obj)


@router.patch(
    "/{project_id}/objectives/{objective_id}",
    response_model=ResearchObjectiveResponse,
)
async def update_objective(
    objective_id: uuid.UUID,
    payload: ResearchObjectiveUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchObjectiveResponse:
    service = ResearchService(db)
    obj = await service.update_objective(
        project_id=project.id,
        objective_id=objective_id,
        payload=payload,
    )
    return ResearchObjectiveResponse.model_validate(obj)


@router.delete("/{project_id}/objectives/{objective_id}", response_model=MessageResponse)
async def delete_objective(
    objective_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = ResearchService(db)
    await service.delete_objective(project_id=project.id, objective_id=objective_id)
    return MessageResponse(message="Objetivo removido com sucesso.")


# --- Tarefas e Prazos ---


@router.get("/{project_id}/tasks", response_model=list[ResearchTaskResponse])
async def list_tasks(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    status_filter: str | None = Query(default=None, alias="status"),
) -> list[ResearchTaskResponse]:
    service = ResearchService(db)
    tasks = await service.list_tasks(project.id, status=status_filter)
    return [ResearchTaskResponse.model_validate(task) for task in tasks]


@router.post(
    "/{project_id}/tasks",
    response_model=ResearchTaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_task(
    payload: ResearchTaskCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchTaskResponse:
    service = ResearchService(db)
    task = await service.create_task(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )
    return ResearchTaskResponse.model_validate(task)


@router.patch("/{project_id}/tasks/{task_id}", response_model=ResearchTaskResponse)
async def update_task(
    task_id: uuid.UUID,
    payload: ResearchTaskUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchTaskResponse:
    service = ResearchService(db)
    task = await service.update_task(
        project_id=project.id,
        task_id=task_id,
        user_id=current_user.id,
        payload=payload,
    )
    return ResearchTaskResponse.model_validate(task)


@router.delete("/{project_id}/tasks/{task_id}", response_model=MessageResponse)
async def delete_task(
    task_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = ResearchService(db)
    await service.delete_task(
        project_id=project.id,
        task_id=task_id,
        user_id=current_user.id,
    )
    return MessageResponse(message="Tarefa removida com sucesso.")
