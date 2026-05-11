from datetime import datetime, timedelta

from sqlalchemy.orm import Session
from app.core.security import verify_password, create_access_token
from app.core.config import settings
from app.core.exceptions import BusinessError, ErrorCode
from app.repositories import user_repo, audit_log_repo
from app.models.user import User
from app.utils.date import _utcnow


_DUMMY_PASSWORD_HASH = "$2b$12$M4O.owE0x0cxKfhdq6n2BOlNaYYdJE2niOdZIkHvPyGnFq38uMe6."


def _is_account_locked(user: User, now: datetime) -> bool:
    locked_until = user.locked_until
    if locked_until is None:
        return False
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=now.tzinfo)
    return locked_until > now


def _clear_expired_lockout(user: User, now: datetime) -> None:
    locked_until = user.locked_until
    if locked_until is None:
        return
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=now.tzinfo)
    if locked_until <= now:
        user.failed_login_attempts = 0
        user.locked_until = None


def _record_failed_login(db: Session, user: User | None, username: str, ip_address: str | None, now: datetime) -> None:
    detail = {"username": username, "reason": "invalid_credentials", "ip": ip_address}
    if user:
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.auth_max_failed_attempts:
            user.locked_until = now + timedelta(minutes=settings.auth_lockout_minutes)
            detail["reason"] = "account_locked"
            detail["locked_until"] = user.locked_until.isoformat()
    audit_log_repo.create(
        db,
        user_id=user.id if user else None,
        action="login_failed",
        resource_type="auth",
        detail=detail,
    )
    db.commit()


def login(db: Session, username: str, password: str, ip_address: str | None = None) -> dict:
    user = user_repo.get_by_username(db, username)
    password_hash = user.password_hash if user else _DUMMY_PASSWORD_HASH
    password_valid = verify_password(password, password_hash)
    now = _utcnow()
    if user:
        _clear_expired_lockout(user, now)
    if user and _is_account_locked(user, now):
        audit_log_repo.create(
            db,
            user_id=user.id,
            action="login_blocked",
            resource_type="auth",
            detail={"username": username, "reason": "account_locked", "ip": ip_address},
        )
        db.commit()
        raise BusinessError(code=ErrorCode.NO_PERMISSION, message="Account is temporarily locked", status_code=403)

    if not user or not password_valid:
        _record_failed_login(db, user, username, ip_address, now)
        raise BusinessError(code=ErrorCode.PARAM_ERROR, message="用户名或密码错误", status_code=400)
    if not user.is_active:
        raise BusinessError(code=ErrorCode.NO_PERMISSION, message="用户已被禁用", status_code=403)

    if user.failed_login_attempts or user.locked_until is not None:
        user.failed_login_attempts = 0
        user.locked_until = None

    token = create_access_token({
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
    })

    audit_log_repo.create(db, user_id=user.id, action="login", resource_type="auth",
                          detail={"ip": ip_address})
    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_expire_minutes * 60,
        "user": {
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "role": user.role,
            "is_active": user.is_active,
        },
    }


def get_current_user_info(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "is_active": user.is_active,
    }
