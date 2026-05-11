from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.constants import LABEL_NAMES
from app.models.annotation import Annotation
from app.models.text_item import TextItem
from app.models.user import User


def get_by_id(db: Session, annotation_id: int) -> Annotation | None:
    return db.query(Annotation).filter(Annotation.id == annotation_id).first()


def get_by_text_and_annotator(db: Session, text_item_id: int, annotator_id: int) -> Annotation | None:
    return db.query(Annotation).filter(
        Annotation.text_item_id == text_item_id,
        Annotation.annotator_id == annotator_id,
    ).first()


def create(db: Session, **kwargs) -> Annotation:
    annotation = Annotation(**kwargs)
    db.add(annotation)
    db.flush()
    db.refresh(annotation)
    return annotation


def count_by_text_item(db: Session, text_item_id: int) -> int:
    return db.query(func.count(Annotation.id)).filter(Annotation.text_item_id == text_item_id).scalar() or 0


def count_by_annotator_in_project(db: Session, project_id: int, annotator_id: int) -> int:
    return db.query(func.count(Annotation.id)).filter(
        Annotation.project_id == project_id,
        Annotation.annotator_id == annotator_id,
    ).scalar() or 0


def list_by_annotator(db: Session, project_id: int, annotator_id: int, offset: int, limit: int):
    query = db.query(Annotation).filter(
        Annotation.project_id == project_id,
        Annotation.annotator_id == annotator_id,
    )
    total = query.count()
    items = query.order_by(Annotation.id.desc()).offset(offset).limit(limit).all()
    return items, total


def count_total_in_project(db: Session, project_id: int) -> int:
    return db.query(func.count(Annotation.id)).filter(Annotation.project_id == project_id).scalar() or 0


def get_label_distribution(db: Session, project_id: int) -> list:
    results = db.query(
        Annotation.label,
        func.count(Annotation.id),
    ).filter(Annotation.project_id == project_id).group_by(Annotation.label).all()
    return results


def get_annotator_stats(db: Session, project_id: int) -> list:
    results = db.query(
        Annotation.annotator_id,
        User.display_name,
        User.username,
        func.count(Annotation.id).label("count"),
        func.avg(Annotation.elapsed_ms).label("avg_ms"),
    ).join(User, Annotation.annotator_id == User.id).filter(
        Annotation.project_id == project_id,
    ).group_by(Annotation.annotator_id, User.display_name, User.username).all()

    label_rows = db.query(
        Annotation.annotator_id,
        Annotation.label,
        func.count(Annotation.id),
    ).filter(
        Annotation.project_id == project_id,
    ).group_by(Annotation.annotator_id, Annotation.label).all()

    label_map: dict[int, dict[str, int]] = {}
    for aid, label, cnt in label_rows:
        if aid not in label_map:
            label_map[aid] = {k: 0 for k in LABEL_NAMES}
        label_map[aid][label] = cnt

    annotator_data = []
    for row in results:
        dist = label_map.get(row.annotator_id, {k: 0 for k in LABEL_NAMES})
        annotator_data.append({
            "annotator_id": row.annotator_id,
            "annotator_name": row.display_name or row.username,
            "completed_count": row.count,
            "avg_elapsed_ms": round(row.avg_ms or 0, 0),
            "label_distribution": dist,
        })
    return annotator_data


def get_agreement_stats(db: Session, project_id: int) -> dict:
    multi_annotated = db.query(
        Annotation.text_item_id,
        func.count(Annotation.id).label("ann_count"),
        func.count(func.distinct(Annotation.label)).label("distinct_labels"),
    ).filter(
        Annotation.project_id == project_id,
    ).group_by(Annotation.text_item_id).having(func.count(Annotation.id) >= 2).all()

    total_multi = len(multi_annotated)
    fully_agreed = sum(1 for r in multi_annotated if r.distinct_labels == 1)
    conflicted = sum(1 for r in multi_annotated if r.distinct_labels > 1)
    agreement_rate = fully_agreed / total_multi if total_multi > 0 else 0.0

    conflict_ids = [r.text_item_id for r in multi_annotated if r.distinct_labels > 1][:10]
    conflict_examples = []
    for tid in conflict_ids:
        text_item = db.query(TextItem).filter(TextItem.id == tid).first()
        if not text_item:
            continue
        labels = db.query(
            Annotation.label,
            func.count(Annotation.id),
        ).filter(Annotation.text_item_id == tid).group_by(Annotation.label).all()
        conflict_examples.append({
            "text_item_id": tid,
            "content": text_item.content[:200],
            "labels": [{"label": label, "label_name": LABEL_NAMES.get(label, label), "count": count} for label, count in labels],
        })

    return {
        "project_id": project_id,
        "items_with_multiple_annotations": total_multi,
        "fully_agreed_items": fully_agreed,
        "conflicted_items": conflicted,
        "agreement_rate": round(agreement_rate, 4),
        "conflict_examples": conflict_examples,
    }
