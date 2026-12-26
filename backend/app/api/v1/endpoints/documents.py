import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_authorized_project, get_current_user
from app.core.rate_limit import expensive_rate_limit_dependency
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.document import DocumentChunkResponse, DocumentResponse, DocumentUpdate
from app.schemas.reference import ReferenceResponse
from app.services.document_service import DocumentService
from app.services.reference_service import compute_missing_fields

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["Biblioteca Academica"])


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    search: Annotated[str | None, Query(max_length=120)] = None,
    category: Annotated[str | None, Query(max_length=120)] = None,
    author: Annotated[str | None, Query(max_length=120)] = None,
    keyword: Annotated[str | None, Query(max_length=120)] = None,
) -> list[DocumentResponse]:
    service = DocumentService(db)
    return await service.list_documents(
        project.id,
        search=search,
        category=category,
        author=author,
        keyword=keyword,
    )


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(expensive_rate_limit_dependency)],
)
async def upload_document(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    file: Annotated[UploadFile, File(...)],
    category: Annotated[str | None, Form()] = None,
    tags: Annotated[str | None, Form()] = None,
) -> DocumentResponse:
    content = await file.read()
    parsed_tags = [t.strip() for t in (tags or "").split(",") if t.strip()]
    service = DocumentService(db)
    return await service.upload_document(
        project_id=project.id,
        user_id=current_user.id,
        filename=file.filename or "documento.pdf",
        content=content,
        category=category,
        tags=parsed_tags,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> DocumentResponse:
    service = DocumentService(db)
    return await service.get_document(project.id, document_id)


@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: uuid.UUID,
    payload: DocumentUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> DocumentResponse:
    service = DocumentService(db)
    return await service.update_document(
        project_id=project.id,
        document_id=document_id,
        user_id=current_user.id,
        payload=payload,
    )


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkResponse])
async def list_document_chunks(
    document_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DocumentChunkResponse]:
    service = DocumentService(db)
    chunks = await service.list_chunks(project.id, document_id)
    return [DocumentChunkResponse.model_validate(c) for c in chunks]


@router.get("/{document_id}/file")
async def download_document_file(
    document_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    inline: Annotated[bool, Query()] = False,
) -> FileResponse:
    service = DocumentService(db)
    file_path, doc = await service.get_file_for_download(project.id, document_id)
    disposition = "inline" if inline else "attachment"
    return FileResponse(
        path=file_path,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{doc.original_filename}"',
        },
    )


@router.post(
    "/{document_id}/create-reference",
    response_model=ReferenceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_reference_from_document(
    document_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReferenceResponse:
    service = DocumentService(db)
    ref = await service.create_reference_from_document(
        project_id=project.id,
        document_id=document_id,
        user_id=current_user.id,
    )
    response = ReferenceResponse.model_validate(ref)
    response.missing_required_fields = compute_missing_fields(ref)
    return response


@router.delete("/{document_id}", response_model=MessageResponse)
async def delete_document(
    document_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = DocumentService(db)
    await service.delete_document(
        project_id=project.id,
        document_id=document_id,
        user_id=current_user.id,
    )
    return MessageResponse(message="Documento removido da biblioteca.")
