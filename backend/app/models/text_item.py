from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint, Index, CheckConstraint
from app.core.constants import TEXT_ITEM_STATUSES
from app.db.base import Base
from app.utils.date import _utcnow


class TextItem(Base):
    __tablename__ = "text_items"
    __table_args__ = (
        UniqueConstraint("project_id", "content_hash", name="uq_text_item_project_hash"),
        Index("idx_text_items_project_status", "project_id", "status"),
        CheckConstraint(f"status IN {TEXT_ITEM_STATUSES}", name="ck_text_items_status"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    external_id = Column(String(128))
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False, default="pending", index=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)
