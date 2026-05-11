from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Index
from app.db.base import Base
from app.utils.date import _utcnow


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_logs_created_at", "created_at"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    action = Column(String(128), nullable=False, index=True)
    resource_type = Column(String(64))
    resource_id = Column(Integer)
    ip_address = Column(String(64))
    user_agent = Column(Text)
    detail_json = Column(Text)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
