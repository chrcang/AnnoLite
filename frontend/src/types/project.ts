export interface Project {
  id: number
  name: string
  description: string | null
  status: 'draft' | 'active' | 'paused' | 'completed' | 'archived'
  required_annotations_per_item: number
  allow_update_annotation: boolean
  created_by?: number
  total_items: number
  completed_items: number
  progress: number
  my_completed?: number
  my_progress?: number
  created_at: string
  updated_at?: string
}

export interface ProjectCreateParams {
  name: string
  description?: string
  required_annotations_per_item?: number
  allow_update_annotation?: boolean
}

export interface ProjectUpdateParams {
  name?: string
  description?: string
  required_annotations_per_item?: number
  allow_update_annotation?: boolean
}

export interface ProjectAssignmentUser {
  id: number
  username: string
  display_name: string | null
}

export interface ProjectAssignments {
  project_id: number
  annotators: ProjectAssignmentUser[]
}
