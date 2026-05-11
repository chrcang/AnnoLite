from sqlalchemy.orm import Session
from app.core.constants import LABEL_NAMES
from app.core.exceptions import BusinessError, ErrorCode
from app.repositories import project_repo, text_item_repo, annotation_repo


def get_progress_stats(db: Session, project_id: int) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    status_counts = text_item_repo.count_by_status(db, project_id)
    total_items = sum(status_counts.values())
    submitted = annotation_repo.count_total_in_project(db, project_id)
    total_required = total_items * project.required_annotations_per_item

    return {
        "project_id": project_id,
        "total_items": total_items,
        "pending_items": status_counts["pending"],
        "in_progress_items": status_counts["in_progress"],
        "completed_items": status_counts["completed"],
        "skipped_items": status_counts["skipped"],
        "required_annotations_per_item": project.required_annotations_per_item,
        "total_required_annotations": total_required,
        "submitted_annotations": submitted,
        "item_completion_rate": round(status_counts["completed"] / total_items, 4) if total_items > 0 else 0.0,
        "annotation_completion_rate": round(submitted / total_required, 4) if total_required > 0 else 0.0,
    }


def get_label_distribution(db: Session, project_id: int) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    raw = annotation_repo.get_label_distribution(db, project_id)
    total = sum(count for _, count in raw)

    labels = []
    for label, count in raw:
        labels.append({
            "label": label,
            "label_name": LABEL_NAMES.get(label, label),
            "count": count,
            "ratio": round(count / total, 4) if total > 0 else 0.0,
        })

    return {
        "project_id": project_id,
        "labels": labels,
        "total": total,
    }


def get_annotator_stats(db: Session, project_id: int) -> list:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    return annotation_repo.get_annotator_stats(db, project_id)


def get_agreement_stats(db: Session, project_id: int) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    return annotation_repo.get_agreement_stats(db, project_id)
