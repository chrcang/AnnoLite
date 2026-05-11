from typing import TYPE_CHECKING

from fastapi import Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import verify_token
from app.core.exceptions import BusinessError, ErrorCode
from app.models.user import User

if TYPE_CHECKING:
    from app.models.project import Project

security = HTTPBearer(auto_error=False)

_COOKIE_NAME = "annolite_token"


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    # Read JWT from httpOnly cookie first, fallback to Authorization header
    token = request.cookies.get(_COOKIE_NAME)
    if not token and credentials is not None:
        token = credentials.credentials
    if not token:
        raise BusinessError(code=ErrorCode.NOT_LOGGED_IN, message="未登录", status_code=401)
    payload = verify_token(token)
    if payload is None:
        raise BusinessError(code=ErrorCode.TOKEN_EXPIRED, message="Token 无效或已过期", status_code=401)

    user_id = payload.get("sub")
    if user_id is None:
        raise BusinessError(code=ErrorCode.NOT_LOGGED_IN, message="未登录", status_code=401)

    try:
        user_id_int = int(user_id)
    except (ValueError, TypeError):
        raise BusinessError(code=ErrorCode.TOKEN_EXPIRED, message="Token 无效", status_code=401)

    user = db.query(User).filter(User.id == user_id_int).first()
    if user is None:
        raise BusinessError(code=ErrorCode.USER_NOT_FOUND, message="用户不存在", status_code=404)
    if not user.is_active:
        raise BusinessError(code=ErrorCode.NO_PERMISSION, message="用户已被禁用", status_code=403)

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise BusinessError(code=ErrorCode.NO_PERMISSION, message="权限不足", status_code=403)
    return current_user


def get_valid_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> "Project":
    from app.models.project import Project
    from app.models.annotation import Annotation
    from app.models.project_assignment import ProjectAssignment
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    # Admin can access any project
    if current_user.role == "admin":
        return project

    # Annotator can only access assigned projects or historical projects
    # where they already have annotations.
    is_assigned = db.query(ProjectAssignment.id).filter(
        ProjectAssignment.project_id == project_id,
        ProjectAssignment.annotator_id == current_user.id,
    ).first()
    if project.status == "active" and is_assigned:
        return project
    has_annotation = db.query(Annotation.id).filter(
        Annotation.project_id == project_id,
        Annotation.annotator_id == current_user.id,
    ).first()
    if project.status != "active" and has_annotation:
        return project

    raise BusinessError(code=ErrorCode.NO_PERMISSION, message="无权访问该项目", status_code=403)
