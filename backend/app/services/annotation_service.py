from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import BusinessError, ErrorCode
from app.repositories import annotation_repo, text_item_repo, project_repo, audit_log_repo
from app.utils.date import format_datetime
from app.models.user import User
from app.models.text_item import TextItem


def _build_annotation_response(db: Session, annotation) -> dict:
    stats = project_repo.get_project_stats(db, annotation.project_id)
    my_completed = annotation_repo.count_by_annotator_in_project(db, annotation.project_id, annotation.annotator_id)

    return {
        "id": annotation.id,
        "project_id": annotation.project_id,
        "text_item_id": annotation.text_item_id,
        "annotator_id": annotation.annotator_id,
        "label": annotation.label,
        "comment": annotation.comment,
        "created_at": format_datetime(annotation.created_at),
        "progress": {
            "project_total_items": stats["total_items"],
            "project_completed_items": stats["completed_items"],
            "project_progress": stats["progress"],
            "my_completed": my_completed,
            "my_progress": round(my_completed / stats["total_items"], 4) if stats["total_items"] > 0 else 0.0,
        },
    }


def get_next_text(db: Session, project_id: int, user: User) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)

    if project.status != "active":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="项目不在进行中", status_code=400)

    stats = project_repo.get_project_stats(db, project_id)
    my_completed = annotation_repo.count_by_annotator_in_project(db, project_id, user.id)

    text_item = text_item_repo.get_next_for_annotator(db, project_id, user.id, project.required_annotations_per_item)

    return {
        "text_item": {
            "id": text_item.id,
            "external_id": text_item.external_id,
            "content": text_item.content,
        } if text_item else None,
        "progress": {
            "my_completed": my_completed,
            "project_total": stats["total_items"],
            "my_progress": round(my_completed / stats["total_items"], 4) if stats["total_items"] > 0 else 0.0,
        },
    }


def submit_annotation(db: Session, project_id: int, user: User,
                      text_item_id: int, label: str, comment: str | None, elapsed_ms: int | None) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)
    if project.status != "active":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="项目不在进行中", status_code=400)

    text_item = text_item_repo.get_by_id_for_update(db, text_item_id)
    if not text_item or text_item.project_id != project_id:
        raise BusinessError(code=ErrorCode.TEXT_ITEM_NOT_FOUND, message="文本不存在或不属于该项目", status_code=404)

    existing = annotation_repo.get_by_text_and_annotator(db, text_item_id, user.id)
    if not existing and text_item.status == "skipped":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="该文本已跳过", status_code=400)
    if not existing:
        ann_count = annotation_repo.count_by_text_item(db, text_item_id)
        if ann_count >= project.required_annotations_per_item:
            raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="该文本已完成标注", status_code=400)
    if existing:
        if project.allow_update_annotation:
            existing.label = label
            existing.comment = comment
            if elapsed_ms is not None:
                existing.elapsed_ms = elapsed_ms
            db.flush()
            db.refresh(existing)
            annotation = existing
        else:
            raise BusinessError(code=ErrorCode.DUPLICATE_ANNOTATION, message="已存在标注记录且项目不允许修改", status_code=409)
    else:
        savepoint = db.begin_nested()
        try:
            annotation = annotation_repo.create(
                db,
                project_id=project_id,
                text_item_id=text_item_id,
                annotator_id=user.id,
                label=label,
                comment=comment,
                elapsed_ms=elapsed_ms,
            )
        except IntegrityError:
            savepoint.rollback()
            raise BusinessError(code=ErrorCode.DUPLICATE_ANNOTATION, message="已存在标注记录", status_code=409)

        # Post-insert guard: re-check count inside savepoint for databases
        # that don't support SELECT FOR UPDATE (e.g., SQLite)
        ann_count_post = annotation_repo.count_by_text_item(db, text_item_id)
        if ann_count_post > project.required_annotations_per_item:
            savepoint.rollback()
            raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="该文本已完成标注", status_code=400)

    ann_count = annotation_repo.count_by_text_item(db, text_item_id)
    if ann_count >= project.required_annotations_per_item:
        text_item.status = "completed"
    else:
        text_item.status = "in_progress"

    audit_log_repo.create(
        db, user_id=user.id, action="annotation_submit",
        resource_type="annotation", resource_id=annotation.id,
        detail={"project_id": project_id, "text_item_id": text_item_id, "label": label},
    )
    db.commit()

    return _build_annotation_response(db, annotation)


def skip_text_item(db: Session, project_id: int, user: User, text_item_id: int) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="项目不存在", status_code=404)
    if project.status != "active":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="项目不在进行中", status_code=400)

    text_item = text_item_repo.get_by_id_for_update(db, text_item_id)
    if not text_item or text_item.project_id != project_id:
        raise BusinessError(code=ErrorCode.TEXT_ITEM_NOT_FOUND, message="文本不存在或不属于该项目", status_code=404)

    existing = annotation_repo.get_by_text_and_annotator(db, text_item_id, user.id)
    if existing:
        raise BusinessError(code=ErrorCode.DUPLICATE_ANNOTATION, message="已存在标注记录，无法跳过", status_code=409)
    if text_item.status == "completed":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="该文本已完成标注", status_code=400)
    if text_item.status == "skipped":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="该文本已跳过", status_code=400)

    text_item.status = "skipped"

    audit_log_repo.create(
        db, user_id=user.id, action="text_item_skip",
        resource_type="text_item", resource_id=text_item_id,
        detail={"project_id": project_id},
    )
    db.commit()

    stats = project_repo.get_project_stats(db, project_id)
    my_completed = annotation_repo.count_by_annotator_in_project(db, project_id, user.id)

    return {
        "text_item_id": text_item_id,
        "status": "skipped",
        "progress": {
            "project_total_items": stats["total_items"],
            "project_completed_items": stats["completed_items"],
            "project_progress": stats["progress"],
            "my_completed": my_completed,
            "my_progress": round(my_completed / stats["total_items"], 4) if stats["total_items"] > 0 else 0.0,
        },
    }


def unskip_text_item(db: Session, project_id: int, user: User, text_item_id: int) -> dict:
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise BusinessError(code=ErrorCode.PROJECT_NOT_FOUND, message="Project not found", status_code=404)
    if project.status in {"completed", "archived"}:
        raise BusinessError(
            code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED,
            message="Completed or archived projects cannot restore skipped text items",
            status_code=400,
        )

    text_item = text_item_repo.get_by_id_for_update(db, text_item_id)
    if not text_item or text_item.project_id != project_id:
        raise BusinessError(code=ErrorCode.TEXT_ITEM_NOT_FOUND, message="Text item not found", status_code=404)
    if text_item.status != "skipped":
        raise BusinessError(
            code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED,
            message="Text item is not skipped",
            status_code=400,
        )

    text_item = text_item_repo.reevaluate_status(db, text_item, project.required_annotations_per_item)

    audit_log_repo.create(
        db, user_id=user.id, action="text_item_unskip",
        resource_type="text_item", resource_id=text_item_id,
        detail={"project_id": project_id, "status": text_item.status},
    )
    db.commit()

    return {
        "text_item_id": text_item_id,
        "status": text_item.status,
    }


def get_my_annotations(db: Session, project_id: int, user_id: int, offset: int, limit: int):
    items, total = annotation_repo.list_by_annotator(db, project_id, user_id, offset, limit)
    text_item_ids = {ann.text_item_id for ann in items}
    text_items = {}
    if text_item_ids:
        for ti in db.query(TextItem).filter(TextItem.id.in_(text_item_ids)).all():
            text_items[ti.id] = ti
    result = []
    for ann in items:
        text_item = text_items.get(ann.text_item_id)
        result.append({
            "annotation_id": ann.id,
            "text_item_id": ann.text_item_id,
            "content": text_item.content if text_item else "",
            "label": ann.label,
            "created_at": format_datetime(ann.created_at),
        })
    return result, total


def update_annotation(db: Session, annotation_id: int, user: User, label: str, comment: str | None) -> dict:
    annotation = annotation_repo.get_by_id(db, annotation_id)
    if not annotation:
        raise BusinessError(code=ErrorCode.ANNOTATION_NOT_FOUND, message="标注记录不存在", status_code=404)

    if annotation.annotator_id != user.id and user.role != "admin":
        raise BusinessError(code=ErrorCode.NO_PERMISSION, message="无权修改此标注", status_code=403)

    project = project_repo.get_by_id(db, annotation.project_id)
    if project and project.status != "active" and user.role != "admin":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="项目不在进行中，不允许修改标注", status_code=400)
    if project and not project.allow_update_annotation and user.role != "admin":
        raise BusinessError(code=ErrorCode.PROJECT_STATUS_NOT_ALLOWED, message="项目不允许修改标注", status_code=400)

    audit_log_repo.create(
        db, user_id=user.id, action="annotation_update",
        resource_type="annotation", resource_id=annotation_id,
        detail={"old_label": annotation.label, "new_label": label, "project_id": annotation.project_id},
    )

    annotation.label = label
    annotation.comment = comment
    db.commit()
    db.refresh(annotation)

    return _build_annotation_response(db, annotation)
