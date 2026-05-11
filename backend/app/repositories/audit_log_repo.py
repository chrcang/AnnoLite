import json
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog


def create(db: Session, user_id: int, action: str, resource_type: str | None = None,
           resource_id: int | None = None, detail: dict | None = None,
           ip_address: str | None = None, user_agent: str | None = None) -> AuditLog:
    log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        detail_json=json.dumps(detail, ensure_ascii=False) if detail else None,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(log)
    db.flush()
    return log
