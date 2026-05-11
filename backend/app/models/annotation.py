from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint, Index, CheckConstraint
from app.core.constants import LABEL_VALUES
from app.db.base import Base
from app.utils.date import _utcnow


class Annotation(Base):
    __tablename__ = "annotations"
    __table_args__ = (
        UniqueConstraint("text_item_id", "annotator_id", name="uq_annotation_text_annotator"),
        Index("idx_annotations_project_label", "project_id", "label"),
        Index("idx_annotations_project_annotator", "project_id", "annotator_id"),
        CheckConstraint(f"label IN {tuple(LABEL_VALUES)}", name="ck_annotations_label"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    text_item_id = Column(Integer, ForeignKey("text_items.id"), nullable=False, index=True)
    annotator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    label = Column(String(32), nullable=False)
    comment = Column(Text)
    elapsed_ms = Column(Integer)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)
