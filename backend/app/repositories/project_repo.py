from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.models.project import Project
from app.models.text_item import TextItem
from app.models.annotation import Annotation
from app.models.project_assignment import ProjectAssignment


def _escape_like(value: str) -> str:
    """Escape LIKE special characters % and _ for literal matching."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_by_id(db: Session, project_id: int) -> Project | None:
    return db.query(Project).filter(Project.id == project_id).first()


def create(db: Session, **kwargs) -> Project:
    project = Project(**kwargs)
    db.add(project)
    db.flush()
    db.refresh(project)
    return project


_ALLOWED_UPDATE_FIELDS = {"name", "description", "required_annotations_per_item", "allow_update_annotation"}


def update(db: Session, project_id: int, **kwargs) -> Project | None:
    project = get_by_id(db, project_id)
    if not project:
        return None
    for key, value in kwargs.items():
        if key not in _ALLOWED_UPDATE_FIELDS:
            from app.core.exceptions import BusinessError, ErrorCode
            raise BusinessError(code=ErrorCode.PARAM_ERROR, message=f"不允许更新字段 '{key}'", status_code=400)
        setattr(project, key, value)
    db.flush()
    db.refresh(project)
    return project


def list_projects(db: Session, offset: int, limit: int, status: str | None = None,
                  keyword: str | None = None, role: str | None = None,
                  annotator_id: int | None = None):
    query = db.query(Project)
    if role == "annotator":
        annotated_subq = db.query(Annotation.project_id).filter(
            Annotation.annotator_id == annotator_id,
        ).subquery()
        assigned_subq = db.query(ProjectAssignment.project_id).filter(
            ProjectAssignment.annotator_id == annotator_id,
        ).subquery()
        query = query.filter(or_(
            (Project.status == "active") & Project.id.in_(db.query(assigned_subq.c.project_id)),
            (Project.status != "active") & Project.id.in_(db.query(annotated_subq.c.project_id)),
        ))
        if status:
            query = query.filter(Project.status == status)
    elif status:
        query = query.filter(Project.status == status)
    if keyword:
        escaped = _escape_like(keyword)
        pattern = f"%{escaped}%"
        query = query.filter(or_(Project.name.like(pattern), Project.description.like(pattern)))
    total = query.count()
    items = query.order_by(Project.id.desc()).offset(offset).limit(limit).all()
    return items, total


def get_project_stats(db: Session, project_id: int) -> dict:
    total_items = db.query(func.count(TextItem.id)).filter(TextItem.project_id == project_id).scalar() or 0
    completed_items = db.query(func.count(TextItem.id)).filter(
        TextItem.project_id == project_id, TextItem.status == "completed"
    ).scalar() or 0
    progress = completed_items / total_items if total_items > 0 else 0.0
    return {"total_items": total_items, "completed_items": completed_items, "progress": round(progress, 4)}


def get_projects_stats_batch(db: Session, project_ids: list[int]) -> dict[int, dict]:
    if not project_ids:
        return {}
    total_sq = db.query(
        TextItem.project_id,
        func.count(TextItem.id).label("total"),
    ).filter(TextItem.project_id.in_(project_ids)).group_by(TextItem.project_id).subquery()
    completed_sq = db.query(
        TextItem.project_id,
        func.count(TextItem.id).label("completed"),
    ).filter(TextItem.project_id.in_(project_ids), TextItem.status == "completed").group_by(TextItem.project_id).subquery()

    rows = db.query(
        total_sq.c.project_id,
        total_sq.c.total,
        func.coalesce(completed_sq.c.completed, 0),
    ).outerjoin(completed_sq, total_sq.c.project_id == completed_sq.c.project_id).all()

    result = {}
    for pid, total, completed in rows:
        progress = completed / total if total > 0 else 0.0
        result[pid] = {"total_items": total, "completed_items": completed, "progress": round(progress, 4)}
    return result


def get_annotator_counts_batch(db: Session, project_ids: list[int], annotator_id: int) -> dict[int, int]:
    if not project_ids:
        return {}
    rows = db.query(
        Annotation.project_id,
        func.count(Annotation.id),
    ).filter(
        Annotation.project_id.in_(project_ids),
        Annotation.annotator_id == annotator_id,
    ).group_by(Annotation.project_id).all()
    return {pid: cnt for pid, cnt in rows}


def has_text_items(db: Session, project_id: int) -> bool:
    count = db.query(func.count(TextItem.id)).filter(TextItem.project_id == project_id).scalar() or 0
    return count > 0
