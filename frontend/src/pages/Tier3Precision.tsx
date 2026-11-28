// src/pages/Tier3Precision.tsx
import React from 'react'
import { useTierData } from '../hooks/useTierData'
import { api } from '../services/api'
import { BarChart } from '../components/BarChart'

interface Props { patientId: number }

export const Tier3Precision: React.FC<Props> = ({ patientId }) => {
  const { data: prof } = useTierData(() => api.getProfile(patientId), [patientId])
  const { data: trials } = useTierData(() => api.getClinicalTrials(patientId), [patientId])

  if (!prof) return <div className="spinner">Loading precision data…</div>

  return (
    <>
      <div className="card">
        <h2>Personalized Patient Cancer Profile — {prof.patient_code}</h2>
        <p>
          <strong>Subtype:</strong> {prof.molecular_subtype} ·{' '}
          <strong>Stage:</strong> {prof.stage} ·{' '}
          <strong>Tumor Burden Index:</strong> {prof.tumor_burden_index}/10
        </p>
        <p>
          <strong>Genomic Drivers:</strong>{' '}
          {prof.genomic_drivers?.map((d: string, i: number) => (
            <span key={i} className="badge" style={{ marginRight: '0.3rem' }}>{d}</span>
          ))}
        </p>
        <p>
          <strong>Actionable Biomarkers:</strong>{' '}
          {prof.actionable_biomarkers?.map((b: string, i: number) => (
            <span key={i} className="badge info" style={{ marginRight: '0.3rem' }}>{b}</span>
          ))}
        </p>
      </div>

      <div className="card">
        <h2>Predicted Drug / Regimen Response</h2>
        <BarChart
          items={prof.drug_predictions?.map((d: { regimen_name: string; match_tier: string; predicted_response_pct: number }) => ({
            label: d.regimen_name,
            badge: d.match_tier,
            value: d.predicted_response_pct,
          })) ?? []}
        />
        <p className="disclaimer">{prof.disclaimer}</p>
      </div>

      {trials && (
        <div className="card">
          <h2>Precision Clinical Trial Matcher ({trials.matched_trials_count} matches)</h2>
          <div className="grid-2">
            {trials.trials?.map((t: { trial_id: string; eligibility_status: string; match_score: number; title: string; target_mechanism: string; phase: string; patient_benefit: string }, i: number) => (
              <div key={i} className="card" style={{ marginBottom: 0, background: 'var(--surface-2)' }}>
                <div>
                  <span className={`badge ${t.eligibility_status === 'High Match' ? 'info' : 'warning'}`}>
                    {t.eligibility_status} ({Math.round(t.match_score * 100)}%)
                  </span>{' '}
                  <strong>{t.trial_id}</strong>
                </div>
                <h3 style={{ margin: '0.4rem 0' }}>{t.title}</h3>
                <p style={{ fontSize: '0.83rem' }}><strong>Mechanism:</strong> {t.target_mechanism} · <em>{t.phase}</em></p>
                <p style={{ fontSize: '0.83rem', color: 'var(--accent-2)' }}><strong>Patient Benefit:</strong> {t.patient_benefit}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  )
}
