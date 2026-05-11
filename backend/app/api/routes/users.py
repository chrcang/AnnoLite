from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.deps import require_admin
from app.schemas.common import ApiResponse, PagedResponse
from app.schemas.user import UserCreate, UserRead, UserStatusRead, UserStatusUpdate
from app.repositories import user_repo, audit_log_repo
from app.core.security import get_password_hash
from app.core.exceptions import BusinessError, ErrorCode
from app.utils.response import success_response, paged_response
from app.models.user import User

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=ApiResponse[UserRead])
def create_user(request: UserCreate, request_obj: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    existing = user_repo.get_by_username(db, request.username)
    if existing:
        raise BusinessError(code=ErrorCode.USERNAME_EXISTS, message="用户名已存在", status_code=409)

    password_hash = get_password_hash(request.password)
    user = user_repo.create(
        db,
        username=request.username,
        password_hash=password_hash,
        display_name=request.display_name,
        role=request.role,
    )
    audit_log_repo.create(
        db, user_id=admin.id, action="user_create",
        resource_type="user", resource_id=user.id,
        ip_address=request_obj.client.host if request_obj.client else None,
        detail={"created_username": user.username, "created_role": user.role},
    )
    db.commit()
    return success_response(data={
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "is_active": user.is_active,
    })


@router.get("", response_model=PagedResponse[UserRead])
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    role: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    items, total = user_repo.list_users(db, (page - 1) * page_size, page_size, role, keyword)
    user_list = [
        {
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "role": u.role,
            "is_active": u.is_active,
        }
        for u in items
    ]
    return paged_response(user_list, page, page_size, total)


@router.patch("/{user_id}/status", response_model=ApiResponse[UserStatusRead])
def update_user_status(user_id: int, request: UserStatusUpdate, request_obj: Request = None, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = user_repo.get_by_id(db, user_id)
    if not user:
        raise BusinessError(code=ErrorCode.USER_NOT_FOUND, message="用户不存在", status_code=404)

    if not request.is_active:
        if user.id == admin.id:
            raise BusinessError(code=ErrorCode.NO_PERMISSION, message="不能禁用自己的账户", status_code=403)
        if user.role == "admin":
            active_admin_count = db.query(User).filter(
                User.role == "admin", User.is_active.is_(True), User.id != user.id
            ).count()
            if active_admin_count == 0:
                raise BusinessError(code=ErrorCode.NO_PERMISSION, message="不能禁用最后一个管理员", status_code=403)

    user = user_repo.update_status(db, user_id, request.is_active)
    audit_log_repo.create(
        db, user_id=admin.id, action="user_status_change",
        resource_type="user", resource_id=user.id,
        ip_address=request_obj.client.host if request_obj and request_obj.client else None,
        detail={"target_user_id": user.id, "is_active": request.is_active},
    )
    db.commit()
    return success_response(data={
        "id": user.id,
        "username": user.username,
        "is_active": user.is_active,
    })
