// src/components/RiskBadge.tsx
// Badge màu sắc tái sử dụng cho risk level, severity, v.v.
import React from 'react'

interface Props {
  label: string
  value?: string | number
  variant?: 'critical' | 'warning' | 'info' | 'default'
}

function autoVariant(label: string): Props['variant'] {
  const l = label.toLowerCase()
  if (['critical','imminent','high'].includes(l)) return 'critical'
  if (['warning','moderate','intermediate'].includes(l)) return 'warning'
  if (['info','low','strong'].includes(l)) return 'info'
  return 'default'
}

export const RiskBadge: React.FC<Props> = ({ label, value, variant }) => {
  const cls = variant ?? autoVariant(label)
  return (
    <span className={`badge ${cls}`}>
      {value !== undefined ? `${label}: ${value}` : label}
    </span>
  )
}
