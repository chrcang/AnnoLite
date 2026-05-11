from sqlalchemy import Column, Integer, String, Boolean, DateTime, CheckConstraint
from app.core.constants import USER_ROLES
from app.db.base import Base
from app.utils.date import _utcnow


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"role IN {USER_ROLES}", name="ck_users_role"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    display_name = Column(String(128))
    role = Column(String(32), nullable=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    failed_login_attempts = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)
