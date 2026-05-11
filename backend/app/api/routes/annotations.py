from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.db.session import get_db
from app.api.deps import get_current_user, get_valid_project
from app.schemas.annotation import (
    AnnotationCreate,
    AnnotationRead,
    AnnotationUpdate,
    MyAnnotationItem,
    NextTextResponse,
    SkipRequest,
    SkipResponse,
)
from app.schemas.common import ApiResponse, PagedResponse
from app.services import annotation_service
from app.utils.response import success_response, paged_response
from app.models.user import User
from app.models.project import Project
from app.core.config import settings

router = APIRouter(tags=["annotations"])
_limiter = Limiter(key_func=get_remote_address, enabled=settings.env != "test")


@router.get("/projects/{project_id}/annotations/next", response_model=ApiResponse[NextTextResponse])
@_limiter.limit("60/minute")
def get_next_text(request: Request, project_id: int, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = annotation_service.get_next_text(db, project_id, current_user)
    return success_response(data=result)


@router.post("/projects/{project_id}/annotations", response_model=ApiResponse[AnnotationRead])
@_limiter.limit("60/minute")
def submit_annotation(request: Request, project_id: int, body: AnnotationCreate, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = annotation_service.submit_annotation(
        db, project_id, current_user,
        body.text_item_id, body.label, body.comment, body.elapsed_ms,
    )
    return success_response(data=result)


@router.post("/projects/{project_id}/annotations/skip", response_model=ApiResponse[SkipResponse])
@_limiter.limit("60/minute")
def skip_text_item(request: Request, project_id: int, body: SkipRequest, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = annotation_service.skip_text_item(db, project_id, current_user, body.text_item_id)
    return success_response(data=result)


@router.get("/projects/{project_id}/annotations/me", response_model=PagedResponse[MyAnnotationItem])
def get_my_annotations(
    project_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    project: Project = Depends(get_valid_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = annotation_service.get_my_annotations(db, project_id, current_user.id, (page - 1) * page_size, page_size)
    return paged_response(items, page, page_size, total)


@router.put("/annotations/{annotation_id}", response_model=ApiResponse[AnnotationRead])
@_limiter.limit("60/minute")
def update_annotation(request: Request, annotation_id: int, body: AnnotationUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = annotation_service.update_annotation(db, annotation_id, current_user, body.label, body.comment)
    return success_response(data=result)
