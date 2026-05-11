import csv
import io
from collections.abc import Generator
from sqlalchemy.orm import Session
from app.core.constants import LABEL_NAMES
from app.core.exceptions import BusinessError, ErrorCode
from app.repositories import project_repo
from app.utils.date import format_datetime
from app.models.annotation import Annotation
from app.models.text_item import TextItem
from app.models.user import User


BATCH_SIZE = 500


def _sanitize_csv_value(value: str) -> str:
    """Prevent CSV formula injection by prefixing dangerous characters."""
    if not value:
        return value
    if value.startswith(("=", "+", "-", "@", "\t", "\n")):
        return "'" + value
    return value


def export_annotations_csv(db: Session, project_id: int) -> Generator[str, None, None]:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    header_buf = io.StringIO()
    csv.writer(header_buf).writerow([
        "project_id", "text_item_id", "external_id", "content",
        "annotator_id", "annotator_name", "label", "label_name",
        "comment", "elapsed_ms", "created_at", "updated_at",
    ])
    yield header_buf.getvalue()

    last_id = 0
    while True:
        batch = db.query(Annotation).filter(
            Annotation.project_id == project_id,
            Annotation.id > last_id,
        ).order_by(Annotation.id).limit(BATCH_SIZE).all()
        if not batch:
            break

        text_item_ids = {ann.text_item_id for ann in batch}
        annotator_ids = {ann.annotator_id for ann in batch}

        text_items = {ti.id: ti for ti in db.query(TextItem).filter(TextItem.id.in_(text_item_ids)).all()} if text_item_ids else {}
        users = {u.id: u for u in db.query(User).filter(User.id.in_(annotator_ids)).all()} if annotator_ids else {}

        buf = io.StringIO()
        writer = csv.writer(buf)
        for ann in batch:
            text_item = text_items.get(ann.text_item_id)
            user = users.get(ann.annotator_id)
            writer.writerow([
                project_id,
                ann.text_item_id,
                _sanitize_csv_value(text_item.external_id if text_item else ""),
                _sanitize_csv_value(text_item.content if text_item else ""),
                ann.annotator_id,
                _sanitize_csv_value((user.display_name or user.username) if user else ""),
                ann.label,
                LABEL_NAMES.get(ann.label, ann.label),
                _sanitize_csv_value(ann.comment or ""),
                ann.elapsed_ms or "",
                format_datetime(ann.created_at),
                format_datetime(ann.updated_at),
            ])
        yield buf.getvalue()
        last_id = batch[-1].id
