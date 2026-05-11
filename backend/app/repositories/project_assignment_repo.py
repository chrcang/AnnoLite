from sqlalchemy.orm import Session

from app.models.project_assignment import ProjectAssignment
from app.models.user import User


def is_assigned(db: Session, project_id: int, annotator_id: int) -> bool:
    return db.query(ProjectAssignment.id).filter(
        ProjectAssignment.project_id == project_id,
        ProjectAssignment.annotator_id == annotator_id,
    ).first() is not None


def list_annotator_ids(db: Session, project_id: int) -> list[int]:
    rows = db.query(ProjectAssignment.annotator_id).filter(
        ProjectAssignment.project_id == project_id,
    ).order_by(ProjectAssignment.annotator_id.asc()).all()
    return [row[0] for row in rows]


def list_annotators(db: Session, project_id: int) -> list[User]:
    return db.query(User).join(
        ProjectAssignment,
        ProjectAssignment.annotator_id == User.id,
    ).filter(
        ProjectAssignment.project_id == project_id,
    ).order_by(User.id.asc()).all()


def replace_assignments(db: Session, project_id: int, annotator_ids: list[int], assigned_by: int) -> None:
    unique_ids = sorted(set(annotator_ids))
    existing = {
        row[0]
        for row in db.query(ProjectAssignment.annotator_id).filter(
            ProjectAssignment.project_id == project_id,
        ).all()
    }
    requested = set(unique_ids)

    if existing - requested:
        db.query(ProjectAssignment).filter(
            ProjectAssignment.project_id == project_id,
            ProjectAssignment.annotator_id.in_(existing - requested),
        ).delete(synchronize_session=False)

    for annotator_id in unique_ids:
        if annotator_id not in existing:
            db.add(ProjectAssignment(
                project_id=project_id,
                annotator_id=annotator_id,
                assigned_by=assigned_by,
            ))

    db.flush()
