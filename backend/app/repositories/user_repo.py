from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.user import User


def _escape_like(value: str) -> str:
    """Escape LIKE special characters % and _ for literal matching."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def get_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()


def create(db: Session, username: str, password_hash: str, display_name: str | None, role: str) -> User:
    user = User(
        username=username,
        password_hash=password_hash,
        display_name=display_name,
        role=role,
        failed_login_attempts=0,
    )
    db.add(user)
    db.flush()
    db.refresh(user)
    return user


def list_users(db: Session, offset: int, limit: int, role: str | None = None, keyword: str | None = None):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if keyword:
        escaped = _escape_like(keyword)
        pattern = f"%{escaped}%"
        query = query.filter(or_(User.username.like(pattern), User.display_name.like(pattern)))
    total = query.count()
    items = query.order_by(User.id).offset(offset).limit(limit).all()
    return items, total


def update_status(db: Session, user_id: int, is_active: bool) -> User | None:
    user = get_by_id(db, user_id)
    if user:
        user.is_active = is_active
        db.flush()
        db.refresh(user)
    return user
