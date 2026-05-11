import re

from app.core.constants import LABEL_VALUES
from pydantic import BaseModel, Field


_LABEL_PATTERN = f"^({'|'.join(re.escape(value) for value in LABEL_VALUES)})$"


class AnnotationCreate(BaseModel):
    text_item_id: int
    label: str = Field(pattern=_LABEL_PATTERN)
    comment: str | None = Field(default=None, max_length=1000)
    elapsed_ms: int | None = Field(default=None, ge=0, le=86400000)


class AnnotationUpdate(BaseModel):
    label: str = Field(pattern=_LABEL_PATTERN)
    comment: str | None = Field(default=None, max_length=1000)


class SkipRequest(BaseModel):
    text_item_id: int


class NextTextItem(BaseModel):
    id: int
    external_id: str | None
    content: str


class NextTextProgress(BaseModel):
    my_completed: int
    project_total: int
    my_progress: float


class NextTextResponse(BaseModel):
    text_item: NextTextItem | None
    progress: NextTextProgress


class AnnotationProgress(BaseModel):
    project_total_items: int
    project_completed_items: int
    project_progress: float
    my_completed: int
    my_progress: float


class AnnotationRead(BaseModel):
    id: int
    project_id: int
    text_item_id: int
    annotator_id: int
    label: str
    comment: str | None
    created_at: str
    progress: AnnotationProgress


class SkipResponse(BaseModel):
    text_item_id: int
    status: str
    progress: AnnotationProgress


class MyAnnotationItem(BaseModel):
    annotation_id: int
    text_item_id: int
    content: str
    label: str
    created_at: str
