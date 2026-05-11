from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.config import settings
from app.db.session import get_db
from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser, LoginRequest, LoginResponse
from app.schemas.common import ApiResponse
from app.services import auth_service
from app.middleware.csrf import generate_csrf_token, _set_csrf_cookie, _CSRF_COOKIE_NAME
from app.utils.response import success_response
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])

_login_limiter = Limiter(key_func=get_remote_address, enabled=settings.env != "test")

_COOKIE_NAME = "annolite_token"
_COOKIE_MAX_AGE = settings.jwt_expire_minutes * 60


@router.post("/login", response_model=ApiResponse[LoginResponse])
@_login_limiter.limit("10/minute")
def login(request: Request, response: Response, body: LoginRequest, db: Session = Depends(get_db)):
    result = auth_service.login(db, body.username, body.password, get_remote_address(request))
    token = result["access_token"]
    response.set_cookie(
        key=_COOKIE_NAME,
        value=token,
        max_age=_COOKIE_MAX_AGE,
        httponly=True,
        secure=settings.env == "production",
        samesite="lax",
    )
    # Set CSRF token in an httpOnly cookie + return value in response body
    # Frontend stores the token in memory (not cookie) to prevent XSS theft
    csrf_token = generate_csrf_token()
    _set_csrf_cookie(response, csrf_token, secure=settings.env == "production")
    return success_response(data={
        "user": result["user"],
        "csrf_token": csrf_token,
    })


@router.post("/logout", response_model=ApiResponse[None])
def logout(response: Response, current_user: User = Depends(get_current_user)):
    response.delete_cookie(_COOKIE_NAME)
    response.delete_cookie(_CSRF_COOKIE_NAME)
    return success_response(message="已退出登录")


@router.get("/me", response_model=ApiResponse[CurrentUser])
def get_me(current_user: User = Depends(get_current_user)):
    result = auth_service.get_current_user_info(current_user)
    return success_response(data=result)
