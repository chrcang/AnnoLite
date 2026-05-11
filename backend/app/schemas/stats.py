from pydantic import BaseModel


class ProgressStats(BaseModel):
    project_id: int
    total_items: int
    pending_items: int
    in_progress_items: int
    completed_items: int
    skipped_items: int
    required_annotations_per_item: int
    total_required_annotations: int
    submitted_annotations: int
    item_completion_rate: float
    annotation_completion_rate: float


class LabelDistributionItem(BaseModel):
    label: str
    label_name: str
    count: int
    ratio: float


class LabelDistributionStats(BaseModel):
    project_id: int
    labels: list[LabelDistributionItem]
    total: int


class AnnotatorStatsItem(BaseModel):
    annotator_id: int
    annotator_name: str
    completed_count: int
    avg_elapsed_ms: float
    label_distribution: dict[str, int]


class AnnotatorStatsData(BaseModel):
    items: list[AnnotatorStatsItem]


class ConflictLabel(BaseModel):
    label: str
    label_name: str
    count: int


class ConflictExample(BaseModel):
    text_item_id: int
    content: str
    labels: list[ConflictLabel]


class AgreementStats(BaseModel):
    project_id: int
    items_with_multiple_annotations: int
    fully_agreed_items: int
    conflicted_items: int
    agreement_rate: float
    conflict_examples: list[ConflictExample]
