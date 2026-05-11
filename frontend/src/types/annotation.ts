export interface TextItem {
  id: number
  external_id: string | null
  content: string
  status: string
  annotation_count?: number
  created_at?: string
}

export interface Annotation {
  id: number
  text_item_id: number
  label: 'positive' | 'negative' | 'neutral'
  comment?: string
  elapsed_ms?: number
  created_at: string
}

export interface NextTextResponse {
  text_item: TextItem | null
  progress: {
    my_completed: number
    project_total: number
    my_progress: number
  }
}

export interface AnnotationSubmitParams {
  text_item_id: number
  label: 'positive' | 'negative' | 'neutral'
  comment?: string
  elapsed_ms?: number
}

export interface AnnotationProgress {
  project_total_items: number
  project_completed_items: number
  project_progress: number
  my_completed: number
  my_progress: number
}

export interface AnnotationResponse {
  id: number
  project_id: number
  text_item_id: number
  annotator_id: number
  label: 'positive' | 'negative' | 'neutral'
  comment: string | null
  created_at: string
  progress: AnnotationProgress
}

export interface MyAnnotationItem {
  annotation_id: number
  text_item_id: number
  content: string
  label: 'positive' | 'negative' | 'neutral'
  created_at: string
}

export const LABEL_OPTIONS = [
  { value: 'positive', label: '正面', color: '#52c41a' },
  { value: 'negative', label: '负面', color: '#ff4d4f' },
  { value: 'neutral', label: '中性', color: '#8c8c8c' },
] as const
