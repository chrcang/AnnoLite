import csv
import io

from sqlalchemy.orm import Session
from app.core.exceptions import BusinessError, ErrorCode
from app.repositories import text_item_repo
from app.repositories import project_repo
from app.utils.csv_parser import parse_csv, parse_txt


SUPPORTED_EXTENSIONS = {"csv", "txt"}
TEXT_CONTROL_BYTES = {9, 10, 13}
DISALLOWED_BINARY_SIGNATURES = (
    b"%PDF-",
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"GIF87a",
    b"GIF89a",
    b"PK\x03\x04",
    b"PK\x05\x06",
    b"PK\x07\x08",
    b"Rar!\x1a\x07\x00",
    b"7z\xbc\xaf\x27\x1c",
    b"\x1f\x8b\x08",
    b"SQLite format 3\x00",
    b"MZ",
)


def _raise_file_format_error(message: str = "文件内容与 CSV/TXT 格式不匹配") -> None:
    raise BusinessError(code=ErrorCode.FILE_FORMAT_ERROR, message=message, status_code=400)


def _reject_binary_content(file_content: bytes) -> None:
    if not file_content:
        return

    if any(file_content.startswith(signature) for signature in DISALLOWED_BINARY_SIGNATURES):
        _raise_file_format_error()

    sample = file_content[:4096]
    if b"\x00" in sample:
        _raise_file_format_error()

    control_count = sum(1 for byte in sample if byte < 32 and byte not in TEXT_CONTROL_BYTES)
    if control_count > max(1, len(sample) // 100):
        _raise_file_format_error()


def _decode_text_content(file_content: bytes) -> str:
    try:
        return file_content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return file_content.decode("gbk")
        except UnicodeDecodeError:
            _raise_file_format_error("文件编码不支持，请使用 UTF-8 或 GBK")


def _validate_csv_content(text: str, has_header: bool, content_column: str) -> None:
    normalized_text = text.lstrip("\ufeff")
    if not normalized_text.strip():
        return

    try:
        rows = list(csv.reader(io.StringIO(normalized_text), strict=True))
    except csv.Error:
        _raise_file_format_error("CSV 文件格式不正确")

    rows = [row for row in rows if row]
    if not rows:
        return

    if has_header:
        headers = [header.strip().lower() for header in rows[0]]
        try:
            content_idx = headers.index(content_column.lower())
        except ValueError:
            _raise_file_format_error(f"CSV 文件缺少内容列：{content_column}")
        data_rows = rows[1:]
    else:
        content_idx = 0
        data_rows = rows

    if data_rows and not any(content_idx < len(row) and row[content_idx].strip() for row in data_rows):
        _raise_file_format_error(f"CSV 文件内容列为空：{content_column}")


def upload_text_items(db: Session, project_id: int, file_content: bytes, filename: str,
                      has_header: bool = True, content_column: str = "content",
                      external_id_column: str = "external_id") -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    if project.status == "completed":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="已完成项目不允许上传文本", status_code=400)
    if project.status == "archived":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="已归档项目不允许上传文本", status_code=400)

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise BusinessError(code=ErrorCode.FILE_FORMAT_ERROR, message="仅支持 CSV 和 TXT 文件", status_code=400)

    _reject_binary_content(file_content)
    text = _decode_text_content(file_content)

    if ext == "csv":
        _validate_csv_content(text, has_header, content_column)
        items = parse_csv(text, has_header, content_column, external_id_column)
    else:
        items = parse_txt(text)

    total_rows = len(items)
    if total_rows == 0:
        raise BusinessError(code=ErrorCode.UPLOAD_EMPTY, message="上传内容为空", status_code=400)

    inserted, duplicate, invalid_count, errors = text_item_repo.bulk_create(db, project_id, items)

    return {
        "project_id": project_id,
        "total_rows": total_rows,
        "inserted_count": inserted,
        "duplicate_count": duplicate,
        "invalid_count": invalid_count,
        "errors": errors,
    }
