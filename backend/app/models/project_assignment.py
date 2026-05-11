from sqlalchemy import Column, DateTime, ForeignKey, Integer, UniqueConstraint, Index

from app.db.base import Base
from app.utils.date import _utcnow


class ProjectAssignment(Base):
    __tablename__ = "project_assignments"
    __table_args__ = (
        UniqueConstraint("project_id", "annotator_id", name="uq_project_assignment_project_annotator"),
        Index("idx_project_assignments_annotator_project", "annotator_id", "project_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    annotator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assigned_by = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
