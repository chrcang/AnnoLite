from pydantic import BaseModel, Field
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=2000)
    required_annotations_per_item: int = Field(default=1, ge=1, le=10)
    allow_update_annotation: bool = True


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=2000)
    required_annotations_per_item: int | None = Field(default=None, ge=1, le=10)
    allow_update_annotation: bool | None = None


class ProjectStatusUpdate(BaseModel):
    status: str = Field(pattern="^(draft|active|paused|completed|archived)$")


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    status: str
    required_annotations_per_item: int
    allow_update_annotation: bool
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectListItem(BaseModel):
    id: int
    name: str
    description: str | None
    status: str
    total_items: int = 0
    completed_items: int = 0
    progress: float = 0.0
    my_completed: int | None = None
    my_progress: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetail(ProjectRead):
    total_items: int = 0
    completed_items: int = 0
    progress: float = 0.0


class ProjectStatusRead(BaseModel):
    id: int
    name: str
    status: str


class ProjectAssignmentUpdate(BaseModel):
    annotator_ids: list[int] = Field(default_factory=list)


class ProjectAssignmentUser(BaseModel):
    id: int
    username: str
    display_name: str | None


class ProjectAssignmentRead(BaseModel):
    project_id: int
    annotators: list[ProjectAssignmentUser]
