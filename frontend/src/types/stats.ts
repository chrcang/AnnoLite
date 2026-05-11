export interface ProgressStats {
  project_id: number
  total_items: number
  pending_items: number
  in_progress_items: number
  completed_items: number
  skipped_items: number
  required_annotations_per_item: number
  total_required_annotations: number
  submitted_annotations: number
  item_completion_rate: number
  annotation_completion_rate: number
}

export interface LabelDistributionItem {
  label: string
  label_name: string
  count: number
  ratio: number
}

export interface LabelDistributionStats {
  project_id: number
  labels: LabelDistributionItem[]
  total: number
}

export interface AnnotatorStatsItem {
  annotator_id: number
  annotator_name: string
  completed_count: number
  avg_elapsed_ms: number
  label_distribution: {
    positive: number
    negative: number
    neutral: number
  }
}

export interface AgreementStats {
  project_id: number
  items_with_multiple_annotations: number
  fully_agreed_items: number
  conflicted_items: number
  agreement_rate: number
  conflict_examples: ConflictExample[]
}

export interface ConflictExample {
  text_item_id: number
  content: string
  labels: { label: string; label_name: string; count: number }[]
}
