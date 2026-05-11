import logging
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db.session import get_db, SessionLocal
from app.api.deps import require_admin
from app.services import export_service
from app.repositories import audit_log_repo
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(tags=["exports"])


async def _stream_with_cleanup(gen, db: Session, request: Request):
    """Stream CSV chunks and ensure generator + db session cleanup on completion or disconnect."""
    try:
        for chunk in gen:
            if await request.is_disconnected():
                logger.info("Client disconnected during CSV export")
                break
            yield chunk.encode("utf-8-sig")
    finally:
        gen.close()
        db.close()


@router.get("/projects/{project_id}/exports/annotations.csv")
def export_annotations(request: Request, project_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    audit_log_repo.create(
        db, user_id=admin.id, action="annotation_export",
        resource_type="project", resource_id=project_id,
        ip_address=request.client.host if request.client else None,
        detail={"format": "csv"},
    )
    db.commit()
    # Use a separate session for streaming to avoid sharing the request session
    stream_db = SessionLocal()
    gen = export_service.export_annotations_csv(stream_db, project_id)
    return StreamingResponse(
        _stream_with_cleanup(gen, stream_db, request),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="annotations_project_{project_id}.csv"'},
    )
