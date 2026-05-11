import ReactECharts from 'echarts-for-react'
import type { LabelDistributionItem } from '../types/stats'

interface Props {
  data: LabelDistributionItem[]
}

const COLOR_MAP: Record<string, string> = {
  positive: '#52c41a',
  negative: '#ff4d4f',
  neutral: '#8c8c8c',
}

export default function LabelDistributionChart({ data }: Props) {
  if (!data || data.length === 0) {
    return (
      <div style={{ height: 350, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999', fontSize: 14 }}>
        暂无标注数据
      </div>
    )
  }

  const option = {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: true,
        label: { show: true, formatter: '{b}\n{d}%' },
        data: data.map((item) => ({
          name: item.label_name || item.label,
          value: item.count,
          itemStyle: { color: COLOR_MAP[item.label] || '#1890ff' },
        })),
      },
    ],
  }

  return <ReactECharts option={option} style={{ height: 350 }} />
}
