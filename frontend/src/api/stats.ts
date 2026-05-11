import request from './request'
import type { ProgressStats, LabelDistributionStats, AnnotatorStatsItem, AgreementStats } from '../types/stats'

export function getProgress(projectId: number, signal?: AbortSignal): Promise<ProgressStats> {
  return request.get(`/projects/${projectId}/stats/progress`, { signal })
}

export function getLabelDistribution(projectId: number, signal?: AbortSignal): Promise<LabelDistributionStats> {
  return request.get(`/projects/${projectId}/stats/label-distribution`, { signal })
}

export function getAnnotatorStats(projectId: number, signal?: AbortSignal): Promise<{ items: AnnotatorStatsItem[] }> {
  return request.get(`/projects/${projectId}/stats/annotators`, { signal })
}

export function getAgreement(projectId: number, signal?: AbortSignal): Promise<AgreementStats> {
  return request.get(`/projects/${projectId}/stats/agreement`, { signal })
}
