from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.deps import get_current_user, require_admin, get_valid_project
from app.schemas.common import ApiResponse
from app.schemas.stats import (
    AgreementStats,
    AnnotatorStatsData,
    LabelDistributionStats,
    ProgressStats,
)
from app.services import stats_service
from app.utils.response import success_response
from app.models.user import User
from app.models.project import Project

router = APIRouter(tags=["stats"])


@router.get("/projects/{project_id}/stats/progress", response_model=ApiResponse[ProgressStats])
def get_progress_stats(project_id: int, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = stats_service.get_progress_stats(db, project_id)
    return success_response(data=result)


@router.get("/projects/{project_id}/stats/label-distribution", response_model=ApiResponse[LabelDistributionStats])
def get_label_distribution(project_id: int, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = stats_service.get_label_distribution(db, project_id)
    return success_response(data=result)


@router.get("/projects/{project_id}/stats/annotators", response_model=ApiResponse[AnnotatorStatsData])
def get_annotator_stats(project_id: int, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    result = stats_service.get_annotator_stats(db, project_id)
    return success_response(data={"items": result})


@router.get("/projects/{project_id}/stats/agreement", response_model=ApiResponse[AgreementStats])
def get_agreement_stats(project_id: int, project: Project = Depends(get_valid_project), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = stats_service.get_agreement_stats(db, project_id)
    return success_response(data=result)
