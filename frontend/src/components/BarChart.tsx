// src/components/BarChart.tsx
// Biểu đồ thanh ngang (SVG inline) – dùng cho drug prediction, metastasis risk, v.v.
import React from 'react'

interface BarItem {
  label: string
  value: number         // 0–100
  badge?: string
  badgeVariant?: string
}

interface Props {
  items: BarItem[]
}

export const BarChart: React.FC<Props> = ({ items }) => (
  <div>
    {items.map((item, i) => (
      <div className="bar-row" key={i}>
        <div className="bar-head">
          <span>
            {item.label}
            {item.badge && (
              <span className={`badge ${item.badgeVariant ?? ''}`} style={{ marginLeft: '0.4rem' }}>
                {item.badge}
              </span>
            )}
          </span>
          <strong>{item.value}%</strong>
        </div>
        <div className="bar-track">
          <div className="bar-fill" style={{ width: `${Math.min(item.value, 100)}%` }} />
        </div>
      </div>
    ))}
  </div>
)
