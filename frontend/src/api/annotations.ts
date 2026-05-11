import request from './request'
import type { NextTextResponse, AnnotationSubmitParams, MyAnnotationItem, AnnotationResponse } from '../types/annotation'

interface PagedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export function getNextText(projectId: number, signal?: AbortSignal): Promise<NextTextResponse> {
  return request.get(`/projects/${projectId}/annotations/next`, { signal })
}

export function submitAnnotation(projectId: number, data: AnnotationSubmitParams): Promise<AnnotationResponse> {
  return request.post(`/projects/${projectId}/annotations`, data)
}

export function getMyAnnotations(projectId: number, params: { page?: number; page_size?: number }, signal?: AbortSignal): Promise<PagedResponse<MyAnnotationItem>> {
  return request.get(`/projects/${projectId}/annotations/me`, { params, signal })
}

export function skipTextItem(projectId: number, textItemId: number): Promise<void> {
  return request.post(`/projects/${projectId}/annotations/skip`, { text_item_id: textItemId })
}

export function updateAnnotation(annotationId: number, data: { label: string; comment?: string }): Promise<AnnotationResponse> {
  return request.put(`/annotations/${annotationId}`, data)
}
