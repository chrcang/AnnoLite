import traceback

from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger


class BusinessError(Exception):
    def __init__(self, code: int, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class ErrorCode:
    SUCCESS = 0
    PARAM_ERROR = 40001
    FILE_FORMAT_ERROR = 40002
    UPLOAD_EMPTY = 40003
    NOT_LOGGED_IN = 40101
    TOKEN_EXPIRED = 40102
    NO_PERMISSION = 40301
    USER_NOT_FOUND = 40401
    PROJECT_NOT_FOUND = 40402
    TEXT_ITEM_NOT_FOUND = 40403
    ANNOTATION_NOT_FOUND = 40404
    USERNAME_EXISTS = 40901
    DUPLICATE_ANNOTATION = 40902
    PROJECT_STATUS_NOT_ALLOWED = 40903
    INTERNAL_ERROR = 50001


async def business_error_handler(request: Request, exc: BusinessError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": None,
        },
    )


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(f"Unhandled exception: {type(exc).__name__}: {exc}")
    logger.debug(f"Full traceback:\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={
            "code": ErrorCode.INTERNAL_ERROR,
            "message": "系统内部错误",
            "data": None,
        },
    )
