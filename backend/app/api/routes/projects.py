from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.deps import get_current_user, require_admin, get_valid_project
from app.schemas.common import ApiResponse, PagedResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectAssignmentRead,
    ProjectAssignmentUpdate,
    ProjectDetail,
    ProjectListItem,
    ProjectRead,
    ProjectStatusRead,
    ProjectStatusUpdate,
    ProjectUpdate,
)
from app.services import project_service
from app.repositories import audit_log_repo
from app.utils.response import success_response, paged_response
from app.utils.date import format_datetime
from app.models.user import User
from app.models.project import Project

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ApiResponse[ProjectRead])
def create_project(request: ProjectCreate, request_obj: Request = None, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    project = project_service.create_project(
        db,
        created_by=admin.id,
        name=request.name,
        description=request.description,
        required_annotations_per_item=request.required_annotations_per_item,
        allow_update_annotation=request.allow_update_annotation,
    )
    audit_log_repo.create(
        db, user_id=admin.id, action="project_create",
        resource_type="project", resource_id=project.id,
        ip_address=request_obj.client.host if request_obj and request_obj.client else None,
        detail={"project_name": project.name},
    )
    db.commit()
    return success_response(data={
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "status": project.status,
        "required_annotations_per_item": project.required_annotations_per_item,
        "allow_update_annotation": project.allow_update_annotation,
        "created_by": project.created_by,
        "created_at": format_datetime(project.created_at),
        "updated_at": format_datetime(project.updated_at),
    })


@router.get("", response_model=PagedResponse[ProjectListItem])
def list_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None, pattern="^(draft|active|paused|completed|archived)$"),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = current_user.role
    annotator_id = current_user.id if role == "annotator" else None
    items, total = project_service.list_projects(db, (page - 1) * page_size, page_size, status, keyword, role, annotator_id)
    for item in items:
        item["created_at"] = format_datetime(item["created_at"])
    return paged_response(items, page, page_size, total)


@router.get("/{project_id}", response_model=ApiResponse[ProjectDetail])
def get_project(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user), project: Project = Depends(get_valid_project)):
    detail = project_service.get_project_detail(db, project_id)
    detail["created_at"] = format_datetime(detail["created_at"])
    detail["updated_at"] = format_datetime(detail["updated_at"])
    return success_response(data=detail)


@router.put("/{project_id}", response_model=ApiResponse[ProjectRead])
def update_project(project_id: int, request: ProjectUpdate, request_obj: Request = None, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    project = project_service.update_project(
        db, project_id,
        **request.model_dump(exclude_unset=True),
    )
    audit_log_repo.create(
        db, user_id=admin.id, action="project_update",
        resource_type="project", resource_id=project_id,
        ip_address=request_obj.client.host if request_obj and request_obj.client else None,
        detail={"updated_fields": list(request.model_dump(exclude_unset=True).keys())},
    )
    db.commit()
    return success_response(data={
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "status": project.status,
        "required_annotations_per_item": project.required_annotations_per_item,
        "allow_update_annotation": project.allow_update_annotation,
        "created_by": project.created_by,
        "created_at": format_datetime(project.created_at),
        "updated_at": format_datetime(project.updated_at),
    })


@router.patch("/{project_id}/status", response_model=ApiResponse[ProjectStatusRead])
def update_project_status(project_id: int, request: ProjectStatusUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    project = project_service.update_status(db, project_id, request.status, operator_id=admin.id)
    db.commit()
    return success_response(data={
        "id": project.id,
        "name": project.name,
        "status": project.status,
    })


@router.get("/{project_id}/assignments", response_model=ApiResponse[ProjectAssignmentRead])
def get_project_assignments(project_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    result = project_service.get_project_assignments(db, project_id)
    return success_response(data=result)


@router.put("/{project_id}/assignments", response_model=ApiResponse[ProjectAssignmentRead])
def update_project_assignments(
    project_id: int,
    request: ProjectAssignmentUpdate,
    request_obj: Request = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    result = project_service.update_project_assignments(db, project_id, request.annotator_ids, admin.id)
    audit_log_repo.create(
        db, user_id=admin.id, action="project_assignments_update",
        resource_type="project", resource_id=project_id,
        ip_address=request_obj.client.host if request_obj and request_obj.client else None,
        detail={"annotator_ids": sorted(set(request.annotator_ids))},
    )
    db.commit()
    return success_response(data=result)
