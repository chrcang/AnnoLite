from fastapi import APIRouter, Depends, Query, Request, UploadFile, File, Form
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.db.session import get_db
from app.api.deps import require_admin, get_valid_project
from app.services import upload_service
from app.services import annotation_service
from app.repositories import text_item_repo, audit_log_repo
from app.schemas.common import ApiResponse, PagedResponse
from app.schemas.text_item import TextItemDetail, TextItemListItem, TextItemStatusResult, UploadResult
from app.utils.response import success_response, paged_response
from app.utils.date import format_datetime
from app.core.exceptions import BusinessError, ErrorCode
from app.core.config import settings
from app.models.user import User
from app.models.annotation import Annotation
from app.models.project import Project

router = APIRouter(tags=["text-items"])
_limiter = Limiter(key_func=get_remote_address, enabled=settings.env != "test")


@router.post("/projects/{project_id}/text-items/upload", response_model=ApiResponse[UploadResult])
@_limiter.limit("10/minute")
async def upload_text_items(
    request: Request,
    project_id: int,
    file: UploadFile = File(...),
    has_header: bool = Form(default=True),
    content_column: str = Form(default="content"),
    external_id_column: str = Form(default="external_id"),
    project: Project = Depends(get_valid_project),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise BusinessError(code=ErrorCode.PARAM_ERROR, message=f"文件大小超过 {settings.max_upload_size_mb}MB 限制", status_code=400)

    result = upload_service.upload_text_items(
        db, project_id, content, file.filename,
        has_header, content_column, external_id_column,
    )
    audit_log_repo.create(
        db, user_id=admin.id, action="text_items_upload",
        resource_type="project", resource_id=project_id,
        ip_address=request.client.host if request.client else None,
        detail={"filename": file.filename, "total_rows": result["total_rows"],
                "inserted_count": result["inserted_count"], "duplicate_count": result["duplicate_count"],
                "invalid_count": result["invalid_count"]},
    )
    db.commit()
    return success_response(data=result)


@router.get("/projects/{project_id}/text-items", response_model=PagedResponse[TextItemListItem])
def list_text_items(
    project_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    project: Project = Depends(get_valid_project),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    items, total = text_item_repo.list_text_items(db, project_id, (page - 1) * page_size, page_size, status, keyword)
    for item in items:
        item["created_at"] = format_datetime(item["created_at"])
    return paged_response(items, page, page_size, total)


@router.post("/projects/{project_id}/text-items/{text_item_id}/unskip", response_model=ApiResponse[TextItemStatusResult])
def unskip_text_item(
    project_id: int,
    text_item_id: int,
    project: Project = Depends(get_valid_project),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    result = annotation_service.unskip_text_item(db, project_id, admin, text_item_id)
    return success_response(data=result)


@router.get("/text-items/{text_item_id}", response_model=ApiResponse[TextItemDetail])
def get_text_item(text_item_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    text_item = text_item_repo.get_by_id(db, text_item_id)
    if not text_item:
        raise BusinessError(code=ErrorCode.TEXT_ITEM_NOT_FOUND, message="文本不存在", status_code=404)

    annotations = db.query(Annotation).filter(Annotation.text_item_id == text_item_id).all()
    annotator_ids = {ann.annotator_id for ann in annotations}
    users_map = {}
    if annotator_ids:
        for u in db.query(User).filter(User.id.in_(annotator_ids)).all():
            users_map[u.id] = u

    ann_list = []
    for ann in annotations:
        user = users_map.get(ann.annotator_id)
        ann_list.append({
            "annotator_id": ann.annotator_id,
            "annotator_name": (user.display_name or user.username) if user else "",
            "label": ann.label,
            "created_at": format_datetime(ann.created_at),
        })

    return success_response(data={
        "id": text_item.id,
        "project_id": text_item.project_id,
        "external_id": text_item.external_id,
        "content": text_item.content,
        "status": text_item.status,
        "annotations": ann_list,
        "created_at": format_datetime(text_item.created_at),
    })
