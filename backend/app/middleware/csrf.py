import hmac
import secrets

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

_CSRF_COOKIE_NAME = "annolite_csrf"
_CSRF_HEADER_NAME = "X-CSRF-Token"
_CSRF_RESPONSE_HEADER = "X-CSRF-Token"
_CSRF_MAX_AGE = 86400  # 24 hours
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def generate_csrf_token() -> str:
    """Generate a random CSRF token."""
    return secrets.token_urlsafe(32)


def _set_csrf_cookie(response, token: str, secure: bool):
    """Set the CSRF token as an httpOnly cookie."""
    response.set_cookie(
        key=_CSRF_COOKIE_NAME,
        value=token,
        max_age=_CSRF_MAX_AGE,
        httponly=True,
        secure=secure,
        samesite="lax",
    )


class CSRFMiddleware(BaseHTTPMiddleware):
    """
    CSRF protection with a stable per-session token.

    Uses httpOnly cookies to store the CSRF token (preventing XSS theft).
    On login, the token is also returned in the response body.
    On authenticated responses, the middleware echoes the current token via the
    X-CSRF-Token response header so a freshly loaded frontend tab can populate
    its in-memory copy without invalidating other tabs.

    The frontend sends the token in the X-CSRF-Token request header on
    state-changing requests (POST/PUT/PATCH/DELETE), and the middleware
    validates that the header matches the cookie.
    """

    def __init__(self, app, enabled: bool = True):
        super().__init__(app)
        self.enabled = enabled

    async def dispatch(self, request: Request, call_next):
        # Skip CSRF for login (the cookie isn't set yet)
        if request.url.path == "/api/v1/auth/login":
            response = await call_next(request)
            # Login route sets its own CSRF cookie; just pass through
            return response

        # Validate CSRF on state-changing requests
        if self.enabled and request.method not in _SAFE_METHODS:
            cookie_token = request.cookies.get(_CSRF_COOKIE_NAME)
            if not cookie_token:
                return JSONResponse(
                    status_code=403,
                    content={"code": 40301, "message": "缺少 CSRF token", "data": None},
                )

            header_token = request.headers.get(_CSRF_HEADER_NAME)
            if not header_token:
                return JSONResponse(
                    status_code=403,
                    content={"code": 40301, "message": "缺少 CSRF 请求头", "data": None},
                )

            if not hmac.compare_digest(cookie_token, header_token):
                return JSONResponse(
                    status_code=403,
                    content={"code": 40301, "message": "CSRF token 不匹配", "data": None},
                )

        response = await call_next(request)

        # Echo the current token for frontend memory hydration without rotating
        # the shared browser cookie and invalidating other tabs.
        csrf_token = request.cookies.get(_CSRF_COOKIE_NAME)
        if self.enabled and csrf_token:
            response.headers[_CSRF_RESPONSE_HEADER] = csrf_token

        return response
