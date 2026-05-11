import request from './request'
import type { Project, ProjectAssignments, ProjectCreateParams, ProjectUpdateParams } from '../types/project'

interface PagedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export function getProjects(params: { page?: number; page_size?: number; status?: string; keyword?: string }, signal?: AbortSignal): Promise<PagedResponse<Project>> {
  return request.get('/projects', { params, signal })
}

export function getProject(id: number, signal?: AbortSignal): Promise<Project> {
  return request.get(`/projects/${id}`, { signal })
}

export function createProject(data: ProjectCreateParams): Promise<Project> {
  return request.post('/projects', data)
}

export function updateProject(id: number, data: ProjectUpdateParams): Promise<Project> {
  return request.put(`/projects/${id}`, data)
}

export function updateProjectStatus(id: number, status: string): Promise<Project> {
  return request.patch(`/projects/${id}/status`, { status })
}

export function getProjectAssignments(id: number, signal?: AbortSignal): Promise<ProjectAssignments> {
  return request.get(`/projects/${id}/assignments`, { signal })
}

export function updateProjectAssignments(id: number, annotator_ids: number[]): Promise<ProjectAssignments> {
  return request.put(`/projects/${id}/assignments`, { annotator_ids })
}

export function uploadTextItems(projectId: number, file: File, options: { has_header?: boolean; content_column?: string; external_id_column?: string }): Promise<{ total_rows: number; inserted_count: number; duplicate_count: number; invalid_count: number; errors: { row: number; reason: string }[] }> {
  const formData = new FormData()
  formData.append('file', file)
  if (options.has_header !== undefined) formData.append('has_header', String(options.has_header))
  if (options.content_column) formData.append('content_column', options.content_column)
  if (options.external_id_column) formData.append('external_id_column', options.external_id_column)
  return request.post(`/projects/${projectId}/text-items/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getTextItems(projectId: number, params: { page?: number; page_size?: number; status?: string; keyword?: string }, signal?: AbortSignal): Promise<PagedResponse<{ id: number; external_id: string | null; content: string; status: string; annotation_count: number; created_at: string }>> {
  return request.get(`/projects/${projectId}/text-items`, { params, signal })
}

export function exportAnnotations(projectId: number): Promise<Blob> {
  return request.get(`/projects/${projectId}/exports/annotations.csv`, { responseType: 'blob' })
}
