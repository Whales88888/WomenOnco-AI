// src/pages/Tier5Frontier.tsx
import React from 'react'
import { useTierData } from '../hooks/useTierData'
import { api } from '../services/api'
import { TrajectorySvg } from '../components/TrajectorySvg'

interface Props { patientId: number }

const COLORS = ['#94a3b8', '#38bdf8', '#22c55e', '#f59e0b', '#a855f7', '#ec4899']

export const Tier5Frontier: React.FC<Props> = ({ patientId }) => {
  const { data: sim } = useTierData(() => api.simulate(patientId), [patientId])
  const { data: hyp } = useTierData(() => api.getHypotheses(), [patientId])
  const { data: inv } = useTierData(() => api.getFutureInventions(patientId), [patientId])

  if (!sim) return <div className="spinner">Loading frontier research data…</div>

  return (
    <>
      <div className="card">
        <h2>5.1 Digital Tumor Twin &amp; Treatment Simulation (24 Weeks)</h2>
        <p>
          Proliferation: <strong>{sim.twin_state?.proliferation_rate_per_week}/wk</strong> ·
          Heterogeneity: <strong>{sim.twin_state?.clonal_heterogeneity_index}</strong> ·
          Baseline Resistant Clone: <strong>{sim.twin_state?.baseline_resistant_clone_pct}%</strong> ·
          Optimal Scenario: <span className="badge info">{sim.optimal_research_scenario}</span>
        </p>
        <TrajectorySvg scenarios={sim.scenarios ?? []} horizonWeeks={sim.horizon_weeks ?? 24} />
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', marginTop: '0.75rem', fontSize: '0.82rem' }}>
          {sim.scenarios?.map((s: { scenario_name: string; week_end_tumor_burden_pct: number; predicted_recist_category: string }, i: number) => (
            <span key={i}>
              <strong style={{ color: COLORS[i % COLORS.length] }}>●</strong>{' '}
              {s.scenario_name}: <strong>{s.week_end_tumor_burden_pct}%</strong> ({s.predicted_recist_category})
            </span>
          ))}
        </div>
        <p className="disclaimer">{sim.disclaimer}</p>
      </div>

      {hyp && (
        <div className="card">
          <h2>5.2 AI Hypothesis Generator (Cohort: {hyp.total_patients_analyzed} patients)</h2>
          <div className="grid-2">
            {hyp.hypotheses?.map((h: { statistical_signal: string; hypothesis_id: string; title: string; pattern_description: string; target_outcome: string; cohort_support_count: number; cohort_total_evaluated: number; outcome_rate_in_pattern_pct: number; baseline_outcome_rate_pct: number; enrichment_lift: number; suggested_validation_study: string }, i: number) => (
              <div key={i} className="card" style={{ marginBottom: 0, background: 'var(--surface-2)' }}>
                <div>
                  <span className={`badge ${h.statistical_signal}`}>{h.statistical_signal}</span>{' '}
                  <strong>{h.hypothesis_id}</strong>
                </div>
                <h3 style={{ margin: '0.4rem 0' }}>{h.title}</h3>
                <p style={{ fontSize: '0.85rem' }}>{h.pattern_description} → <strong>{h.target_outcome}</strong></p>
                <p style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
                  Support: {h.cohort_support_count}/{h.cohort_total_evaluated} · Rate: {h.outcome_rate_in_pattern_pct}% vs {h.baseline_outcome_rate_pct}% baseline (Lift {h.enrichment_lift}x)
                </p>
                <p style={{ fontSize: '0.82rem' }}><em>Validation: {h.suggested_validation_study}</em></p>
              </div>
            ))}
          </div>
          <p className="disclaimer">{hyp.disclaimer}</p>
        </div>
      )}

      {inv && (
        <div className="card">
          <h2>5.3 Future AI Inventions for Women</h2>
          <div className="grid-2">
            {inv.inventions?.map((item: { readiness_level: string; category: string; title: string; clinical_gap_addressed: string; personalized_patient_output: string; how_it_helps_women: string }, i: number) => (
              <div key={i} className="card" style={{ marginBottom: 0, background: 'var(--surface-2)' }}>
                <div>
                  <span className="badge warning">{item.readiness_level}</span>{' '}
                  <span className="badge">{item.category}</span>
                </div>
                <h3 style={{ margin: '0.4rem 0' }}>{item.title}</h3>
                <p style={{ fontSize: '0.84rem' }}><strong>Gap:</strong> {item.clinical_gap_addressed}</p>
                <p style={{ fontSize: '0.84rem', color: 'var(--accent-2)' }}><strong>Patient Signal:</strong> {item.personalized_patient_output}</p>
                <p style={{ fontSize: '0.82rem', color: 'var(--muted)' }}><strong>Impact for Women:</strong> {item.how_it_helps_women}</p>
              </div>
            ))}
          </div>
          <p className="disclaimer">{inv.disclaimer}</p>
        </div>
      )}
    </>
  )
}
