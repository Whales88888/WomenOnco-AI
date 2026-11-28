// src/components/TrajectorySvg.tsx
// SVG inline chart cho Digital Tumor Twin trajectory (Tier 5)
import React from 'react'

interface TrajectoryPoint { week: number; tumor_burden_pct_of_baseline: number }
interface Scenario { scenario_name: string; trajectory: TrajectoryPoint[]; week_end_tumor_burden_pct: number; predicted_recist_category: string }

interface Props {
  scenarios: Scenario[]
  horizonWeeks: number
}

const COLORS = ['#94a3b8', '#38bdf8', '#22c55e', '#f59e0b', '#a855f7', '#ec4899']

export const TrajectorySvg: React.FC<Props> = ({ scenarios, horizonWeeks }) => {
  const W = 640, H = 210, PAD = 32, MAX_Y = 200
  const xScale = (wk: number) => PAD + (wk / horizonWeeks) * (W - PAD * 2)
  const yScale = (pct: number) => H - PAD - (Math.min(pct, MAX_Y) / MAX_Y) * (H - PAD * 2)

  return (
    <svg className="chart" viewBox={`0 0 ${W} ${H}`}>
      <line x1={PAD} y1={yScale(100)} x2={W - PAD} y2={yScale(100)} stroke="#334155" strokeDasharray="4" />
      <text x={PAD} y={yScale(100) - 4} fill="#94a3b8" fontSize="10">Baseline 100%</text>
      {scenarios.map((sc, idx) => {
        const pts = sc.trajectory
          .map(pt => `${xScale(pt.week).toFixed(1)},${yScale(pt.tumor_burden_pct_of_baseline).toFixed(1)}`)
          .join(' ')
        return (
          <polyline
            key={idx}
            fill="none"
            stroke={COLORS[idx % COLORS.length]}
            strokeWidth={2.2}
            points={pts}
          />
        )
      })}
    </svg>
  )
}
