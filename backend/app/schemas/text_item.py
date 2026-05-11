from datetime import datetime

from pydantic import BaseModel


class UploadError(BaseModel):
    row: int
    reason: str


class UploadResult(BaseModel):
    project_id: int
    total_rows: int
    inserted_count: int
    duplicate_count: int
    invalid_count: int
    errors: list[UploadError]


class TextItemListItem(BaseModel):
    id: int
    external_id: str | None
    content: str
    status: str
    annotation_count: int
    created_at: datetime


class TextItemAnnotation(BaseModel):
    annotator_id: int
    annotator_name: str
    label: str
    created_at: datetime


class TextItemDetail(BaseModel):
    id: int
    project_id: int
    external_id: str | None
    content: str
    status: str
    annotations: list[TextItemAnnotation]
    created_at: datetime


class TextItemStatusResult(BaseModel):
    text_item_id: int
    status: str
