from app.core.exceptions import ErrorCode


def success_response(data=None, message: str = "success") -> dict:
    return {"code": ErrorCode.SUCCESS, "message": message, "data": data}


def paged_response(items: list, page: int, page_size: int, total: int) -> dict:
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
    return {
        "code": ErrorCode.SUCCESS,
        "message": "success",
        "data": {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        },
    }
