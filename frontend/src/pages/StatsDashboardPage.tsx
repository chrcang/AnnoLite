import { useEffect, useState } from 'react'
import { useParams, Navigate } from 'react-router-dom'
import * as statsApi from '../api/stats'
import * as projectsApi from '../api/projects'
import type { ProgressStats, LabelDistributionStats, AnnotatorStatsItem, AgreementStats } from '../types/stats'
import LabelDistributionChart from '../components/LabelDistributionChart'
import ProgressBar from '../components/ProgressBar'
import { formatPercent, formatDuration } from '../utils/format'
import { useAuthStore } from '../stores/authStore'
import { getRoleHomeRoute } from '../router'

export default function StatsDashboardPage() {
  const { id } = useParams()
  const projectId = Number(id)
  const { user } = useAuthStore()
  const isAdmin = user?.role === 'admin'

  const [projectName, setProjectName] = useState('')
  const [progress, setProgress] = useState<ProgressStats | null>(null)
  const [labelDist, setLabelDist] = useState<LabelDistributionStats | null>(null)
  const [annotators, setAnnotators] = useState<AnnotatorStatsItem[]>([])
  const [agreement, setAgreement] = useState<AgreementStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [errors, setErrors] = useState<string[]>([])

  useEffect(() => {
    if (!id || isNaN(projectId)) return
    const controller = new AbortController()
    projectsApi.getProject(projectId, controller.signal)
      .then((res) => setProjectName(res.name))
      .catch((err: any) => {
        if (err?.name !== 'CanceledError') setErrors((prev) => [...prev, err.displayMessage || err.message || '获取项目信息失败'])
      })

    const labels = ['进度', '标签分布', '标注员统计', '一致性']
    Promise.allSettled([
      statsApi.getProgress(projectId, controller.signal).then((res) => setProgress(res)),
      statsApi.getLabelDistribution(projectId, controller.signal).then((res) => setLabelDist(res)),
      isAdmin ? statsApi.getAnnotatorStats(projectId, controller.signal).then((res) => setAnnotators(res?.items || [])) : Promise.resolve(),
      statsApi.getAgreement(projectId, controller.signal).then((res) => setAgreement(res)),
    ])
      .then((results) => {
        const failed: string[] = []
        results.forEach((r, i) => {
          if (r.status === 'rejected' && r.reason?.name !== 'CanceledError') {
            failed.push(`${labels[i]}: ${r.reason?.message || '加载失败'}`)
          }
        })
        if (failed.length > 0) setErrors((prev) => [...prev, ...failed])
      })
      .finally(() => setLoading(false))
    return () => controller.abort()
  }, [projectId, isAdmin, id])

  if (!id || isNaN(projectId)) return <Navigate to={getRoleHomeRoute(user?.role)} replace />

  if (loading) return <div role="status" style={{ textAlign: 'center', padding: 48, color: '#999' }}>加载中...</div>

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>{projectName} - 统计看板</h2>
      {errors.length > 0 && (
        <div role="alert" style={{ marginBottom: 16, padding: '10px 16px', background: '#fff2f0', border: '1px solid #ffccc7', borderRadius: 6, color: '#ff4d4f', fontSize: 13 }}>
          {errors.map((e, i) => <div key={i}>{e}</div>)}
        </div>
      )}

      {/* Progress Overview */}
      {progress && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16, marginBottom: 24 }}>
          <StatCard title="总文本数" value={progress.total_items} />
          <StatCard title="已完成" value={progress.completed_items} color="#52c41a" />
          <StatCard title="标注中" value={progress.in_progress_items} color="#1890ff" />
          <StatCard title="待标注" value={progress.pending_items} color="#faad14" />
          <StatCard title="文本完成率" value={formatPercent(progress.item_completion_rate)} color="#52c41a" />
          <StatCard title="已提交标注" value={progress.submitted_annotations} />
        </div>
      )}

      {progress && (
        <div style={{ background: '#fff', padding: 20, borderRadius: 8, border: '1px solid #e8e8e8', marginBottom: 24 }}>
          <h4 style={{ margin: '0 0 12px', color: '#555' }}>整体进度</h4>
          <ProgressBar percent={progress.item_completion_rate} height={12} />
        </div>
      )}

      {/* Label Distribution */}
      {labelDist && labelDist.labels.length > 0 && (
        <div style={{ background: '#fff', padding: 20, borderRadius: 8, border: '1px solid #e8e8e8', marginBottom: 24 }}>
          <h4 style={{ margin: '0 0 12px', color: '#555' }}>标签分布 (共 {labelDist.total} 条标注)</h4>
          <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap' }}>
            <div style={{ flex: 1, minWidth: 300 }}>
              <LabelDistributionChart data={labelDist.labels} />
            </div>
            <div style={{ flex: 1, minWidth: 200 }}>
              {labelDist.labels.map((l) => (
                <div key={l.label} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid #f0f0f0' }}>
                  <span>{l.label_name || l.label}</span>
                  <span>{l.count} ({formatPercent(l.ratio)})</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Annotator Stats */}
      {isAdmin && annotators.length > 0 && (
        <div style={{ background: '#fff', padding: 20, borderRadius: 8, border: '1px solid #e8e8e8', marginBottom: 24 }}>
          <h4 style={{ margin: '0 0 12px', color: '#555' }}>标注员排行</h4>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: '#fafafa' }}>
                <th style={thStyle}>标注员</th>
                <th style={thStyle}>完成数</th>
                <th style={thStyle}>平均耗时</th>
                <th style={thStyle}>正面</th>
                <th style={thStyle}>负面</th>
                <th style={thStyle}>中性</th>
              </tr>
            </thead>
            <tbody>
              {annotators.map((a) => (
                <tr key={a.annotator_id} style={{ borderBottom: '1px solid #f0f0f0' }}>
                  <td style={tdStyle}>{a.annotator_name}</td>
                  <td style={tdStyle}>{a.completed_count}</td>
                  <td style={tdStyle}>{formatDuration(a.avg_elapsed_ms)}</td>
                  <td style={{ ...tdStyle, color: '#52c41a' }}>{a.label_distribution.positive}</td>
                  <td style={{ ...tdStyle, color: '#ff4d4f' }}>{a.label_distribution.negative}</td>
                  <td style={{ ...tdStyle, color: '#8c8c8c' }}>{a.label_distribution.neutral}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Agreement Stats */}
      {agreement && (
        <div style={{ background: '#fff', padding: 20, borderRadius: 8, border: '1px solid #e8e8e8', marginBottom: 24 }}>
          <h4 style={{ margin: '0 0 12px', color: '#555' }}>一致性统计</h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 16, marginBottom: 16 }}>
            <StatCard title="多人标注文本数" value={agreement.items_with_multiple_annotations} />
            <StatCard title="完全一致" value={agreement.fully_agreed_items} color="#52c41a" />
            <StatCard title="存在冲突" value={agreement.conflicted_items} color="#ff4d4f" />
            <StatCard title="一致率" value={formatPercent(agreement.agreement_rate)} color="#1890ff" />
          </div>
          {agreement.conflict_examples.length > 0 && (
            <>
              <h5 style={{ margin: '16px 0 8px', color: '#555' }}>冲突样本示例</h5>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: '#fafafa' }}>
                    <th style={thStyle}>文本内容</th>
                    <th style={thStyle}>标注分布</th>
                  </tr>
                </thead>
                <tbody>
                  {agreement.conflict_examples.map((ex) => (
                    <tr key={ex.text_item_id} style={{ borderBottom: '1px solid #f0f0f0' }}>
                      <td style={{ ...tdStyle, maxWidth: 400 }}>{ex.content}</td>
                      <td style={tdStyle}>
                        {ex.labels.map((l) => (
                          <span key={l.label} style={{ marginRight: 8, padding: '2px 8px', background: '#f5f5f5', borderRadius: 4, fontSize: 12 }}>
                            {l.label_name || l.label}: {l.count}
                          </span>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </div>
  )
}

function StatCard({ title, value, color }: { title: string; value: number | string; color?: string }) {
  return (
    <div style={{ background: '#fff', padding: 16, borderRadius: 8, border: '1px solid #e8e8e8' }}>
      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>{title}</div>
      <div style={{ fontSize: 24, fontWeight: 600, color: color || '#333' }}>{value}</div>
    </div>
  )
}

const thStyle: React.CSSProperties = { padding: '10px 12px', textAlign: 'left', fontSize: 13, fontWeight: 600, color: '#555' }
const tdStyle: React.CSSProperties = { padding: '10px 12px', fontSize: 13, color: '#333' }
