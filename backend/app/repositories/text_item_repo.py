import hashlib
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import BusinessError, ErrorCode
from app.models.text_item import TextItem
from app.models.annotation import Annotation

MAX_CONTENT_LENGTH = 2000


def _escape_like(value: str) -> str:
    """Escape LIKE special characters % and _ for literal matching."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def bulk_create(db: Session, project_id: int, items: list[dict]) -> tuple[int, int, int, list]:
    inserted = 0
    duplicate = 0
    errors = []
    seen_hashes: set[str] = set()
    valid_items: list[tuple[dict, str]] = []  # (item, content_hash)

    for idx, item in enumerate(items):
        content = item.get("content", "").strip()
        if not content:
            errors.append({"row": idx + 1, "reason": "content 为空"})
            continue
        if len(content) > MAX_CONTENT_LENGTH:
            errors.append({"row": idx + 1, "reason": f"content 超过 {MAX_CONTENT_LENGTH} 字符"})
            continue
        content_hash = compute_hash(content)
        if content_hash in seen_hashes:
            duplicate += 1
            continue
        seen_hashes.add(content_hash)
        valid_items.append((item, content_hash))

    # Batch query for existing hashes instead of per-item queries
    if seen_hashes:
        existing_hashes = set(
            row[0] for row in db.query(TextItem.content_hash).filter(
                TextItem.project_id == project_id,
                TextItem.content_hash.in_(list(seen_hashes)),
            ).all()
        )
    else:
        existing_hashes = set()

    for item, content_hash in valid_items:
        if content_hash in existing_hashes:
            duplicate += 1
            continue
        text_item = TextItem(
            project_id=project_id,
            external_id=item.get("external_id"),
            content=item["content"].strip(),
            content_hash=content_hash,
        )
        db.add(text_item)
        inserted += 1
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise BusinessError(code=ErrorCode.PARAM_ERROR, message="上传内容存在重复数据，请重试", status_code=409)
    return inserted, duplicate, len(errors), errors


def get_by_id(db: Session, text_item_id: int) -> TextItem | None:
    return db.query(TextItem).filter(TextItem.id == text_item_id).first()


def get_by_id_for_update(db: Session, text_item_id: int) -> TextItem | None:
    return db.query(TextItem).filter(TextItem.id == text_item_id).with_for_update().first()


def status_for_annotation_count(annotation_count: int, required_count: int) -> str:
    if annotation_count >= required_count:
        return "completed"
    if annotation_count > 0:
        return "in_progress"
    return "pending"


def reevaluate_status(db: Session, text_item: TextItem, required_count: int) -> TextItem:
    annotation_count = db.query(func.count(Annotation.id)).filter(
        Annotation.text_item_id == text_item.id,
    ).scalar() or 0
    text_item.status = status_for_annotation_count(annotation_count, required_count)
    db.flush()
    db.refresh(text_item)
    return text_item


def list_text_items(db: Session, project_id: int, offset: int, limit: int,
                    status: str | None = None, keyword: str | None = None):
    query = db.query(TextItem).filter(TextItem.project_id == project_id)
    if status:
        query = query.filter(TextItem.status == status)
    if keyword:
        escaped = _escape_like(keyword)
        query = query.filter(TextItem.content.like(f"%{escaped}%"))
    total = query.count()
    items = query.order_by(TextItem.id).offset(offset).limit(limit).all()

    item_ids = [item.id for item in items]
    ann_counts: dict[int, int] = {}
    if item_ids:
        rows = db.query(
            Annotation.text_item_id,
            func.count(Annotation.id),
        ).filter(Annotation.text_item_id.in_(item_ids)).group_by(Annotation.text_item_id).all()
        ann_counts = {tid: cnt for tid, cnt in rows}

    result = []
    for item in items:
        result.append({
            "id": item.id,
            "external_id": item.external_id,
            "content": item.content,
            "status": item.status,
            "annotation_count": ann_counts.get(item.id, 0),
            "created_at": item.created_at,
        })
    return result, total


def get_next_for_annotator(db: Session, project_id: int, annotator_id: int, required_count: int) -> TextItem | None:
    annotated_subq = db.query(Annotation.text_item_id).filter(
        Annotation.project_id == project_id,
        Annotation.annotator_id == annotator_id,
    ).subquery()

    completed_subq = db.query(
        Annotation.text_item_id,
        func.count(Annotation.id).label("cnt"),
    ).filter(
        Annotation.project_id == project_id,
    ).group_by(Annotation.text_item_id).subquery()

    item = db.query(TextItem).filter(
        TextItem.project_id == project_id,
        TextItem.status != "skipped",
        ~TextItem.id.in_(db.query(annotated_subq.c.text_item_id)),
    ).outerjoin(
        completed_subq, TextItem.id == completed_subq.c.text_item_id
    ).filter(
        or_(completed_subq.c.cnt.is_(None), completed_subq.c.cnt < required_count)
    ).order_by(TextItem.id).first()

    return item


def count_by_status(db: Session, project_id: int) -> dict:
    results = db.query(
        TextItem.status,
        func.count(TextItem.id),
    ).filter(TextItem.project_id == project_id).group_by(TextItem.status).all()
    counts = {"pending": 0, "in_progress": 0, "completed": 0, "skipped": 0}
    for status, count in results:
        counts[status] = count
    return counts
