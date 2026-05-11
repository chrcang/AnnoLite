from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.exceptions import BusinessError, ErrorCode
from app.repositories import project_repo, audit_log_repo, text_item_repo, project_assignment_repo
from app.models.project import Project
from app.models.text_item import TextItem
from app.models.annotation import Annotation
from app.models.user import User


def create_project(db: Session, created_by: int, name: str, description: str | None,
                   required_annotations_per_item: int, allow_update_annotation: bool) -> Project:
    return project_repo.create(
        db,
        name=name,
        description=description,
        required_annotations_per_item=required_annotations_per_item,
        allow_update_annotation=allow_update_annotation,
        created_by=created_by,
    )


def get_project(db: Session, project_id: int) -> Project:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)
    return project


_ALLOWED_UPDATE_FIELDS = {"name", "description", "required_annotations_per_item", "allow_update_annotation"}


def update_project(db: Session, project_id: int, **kwargs) -> Project:
    project = get_project(db, project_id)
    if project.status == "archived":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="已归档的项目不允许修改", status_code=400)
    sanitized = {k: v for k, v in kwargs.items() if k in _ALLOWED_UPDATE_FIELDS}
    project = project_repo.update(db, project_id, **sanitized)
    if "required_annotations_per_item" in sanitized:
        _reevaluate_item_statuses(db, project_id, sanitized["required_annotations_per_item"])
    return project


def _reevaluate_item_statuses(db: Session, project_id: int, required: int) -> None:
    count_map = dict(
        db.query(Annotation.text_item_id, func.count(Annotation.id))
        .filter(Annotation.text_item_id.in_(
            db.query(TextItem.id).filter(TextItem.project_id == project_id)
        ))
        .group_by(Annotation.text_item_id)
        .all()
    )
    items = db.query(TextItem).filter(TextItem.project_id == project_id).all()
    for item in items:
        count = count_map.get(item.id, 0)
        item.status = text_item_repo.status_for_annotation_count(count, required)


def _ensure_project_can_complete(db: Session, project: Project) -> None:
    if not project_repo.has_text_items(db, project.id):
        raise BusinessError(
            code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED,
            message="Project has no text items and cannot be completed",
            status_code=400,
        )

    annotation_counts = db.query(
        Annotation.text_item_id,
        func.count(Annotation.id).label("count"),
    ).filter(
        Annotation.project_id == project.id,
    ).group_by(Annotation.text_item_id).subquery()

    incomplete_count = db.query(func.count(TextItem.id)).outerjoin(
        annotation_counts,
        TextItem.id == annotation_counts.c.text_item_id,
    ).filter(
        TextItem.project_id == project.id,
        func.coalesce(annotation_counts.c.count, 0) < project.required_annotations_per_item,
    ).scalar() or 0

    if incomplete_count:
        raise BusinessError(
            code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED,
            message="Project has incomplete text items and cannot be completed",
            status_code=400,
        )


_VALID_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"active", "archived"},
    "active": {"paused", "completed", "archived"},
    "paused": {"active", "archived"},
    "completed": {"archived"},
    "archived": set(),
}


def update_status(db: Session, project_id: int, new_status: str, operator_id: int | None = None) -> Project:
    project = get_project(db, project_id)

    allowed = _VALID_TRANSITIONS.get(project.status, set())
    if new_status not in allowed:
        raise BusinessError(
            code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED,
            message=f"不允许从 {project.status} 转换为 {new_status}",
            status_code=400,
        )

    if new_status == "active" and project.status == "draft":
        if not project_repo.has_text_items(db, project_id):
            raise BusinessError(
                code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED,
                message="没有待标注文本的项目不允许激活",
                status_code=400,
            )

    if new_status == "completed":
        _ensure_project_can_complete(db, project)

    old_status = project.status
    project.status = new_status

    if operator_id:
        audit_log_repo.create(
            db, user_id=operator_id, action="project_status_change",
            resource_type="project", resource_id=project_id,
            detail={"old_status": old_status, "new_status": new_status},
        )

    db.flush()
    db.refresh(project)

    return project


def list_projects(db: Session, offset: int, limit: int, status: str | None = None,
                  keyword: str | None = None, role: str | None = None,
                  annotator_id: int | None = None) -> tuple[list, int]:
    items, total = project_repo.list_projects(db, offset, limit, status, keyword, role, annotator_id)
    project_ids = [p.id for p in items]
    stats_map = project_repo.get_projects_stats_batch(db, project_ids)
    ann_count_map = project_repo.get_annotator_counts_batch(db, project_ids, annotator_id) if annotator_id else {}

    result = []
    for p in items:
        stats = stats_map.get(p.id, {"total_items": 0, "completed_items": 0, "progress": 0.0})
        item = {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "status": p.status,
            "total_items": stats["total_items"],
            "completed_items": stats["completed_items"],
            "progress": stats["progress"],
            "created_at": p.created_at,
        }
        if annotator_id:
            my_count = ann_count_map.get(p.id, 0)
            item["my_completed"] = my_count
            item["my_progress"] = round(my_count / stats["total_items"], 4) if stats["total_items"] > 0 else 0.0
        result.append(item)
    return result, total


def get_project_detail(db: Session, project_id: int) -> dict:
    project = get_project(db, project_id)
    stats = project_repo.get_project_stats(db, project_id)
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "status": project.status,
        "required_annotations_per_item": project.required_annotations_per_item,
        "allow_update_annotation": project.allow_update_annotation,
        "created_by": project.created_by,
        "total_items": stats["total_items"],
        "completed_items": stats["completed_items"],
        "progress": stats["progress"],
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }


def get_project_assignments(db: Session, project_id: int) -> dict:
    project = get_project(db, project_id)
    annotators = project_assignment_repo.list_annotators(db, project.id)
    return {
        "project_id": project.id,
        "annotators": [
            {
                "id": user.id,
                "username": user.username,
                "display_name": user.display_name,
            }
            for user in annotators
        ],
    }


def update_project_assignments(
    db: Session,
    project_id: int,
    annotator_ids: list[int],
    assigned_by: int,
) -> dict:
    project = get_project(db, project_id)
    unique_ids = sorted(set(annotator_ids))

    if unique_ids:
        users = db.query(User).filter(User.id.in_(unique_ids)).all()
        found_ids = {user.id for user in users}
        missing_ids = set(unique_ids) - found_ids
        invalid_users = [user for user in users if user.role != "annotator" or not user.is_active]
        if missing_ids or invalid_users:
            raise BusinessError(
                code=ErrorCode.PARAM_ERROR,
                message="Project assignments must target active annotators",
                status_code=400,
            )

    project_assignment_repo.replace_assignments(db, project.id, unique_ids, assigned_by)
    return get_project_assignments(db, project.id)
