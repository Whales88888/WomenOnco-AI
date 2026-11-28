// src/pages/Tier4Evolution.tsx
import React from 'react'
import { useTierData } from '../hooks/useTierData'
import { api } from '../services/api'
import { BarChart } from '../components/BarChart'
import { RiskBadge } from '../components/RiskBadge'

interface Props { patientId: number }

export const Tier4Evolution: React.FC<Props> = ({ patientId }) => {
  const { data: res } = useTierData(() => api.getResistance(patientId), [patientId])
  const { data: met } = useTierData(() => api.getMetastasis(patientId), [patientId])
  const { data: rec } = useTierData(() => api.getRecurrence(patientId), [patientId])
  const { data: evo } = useTierData(() => api.getTumorEvolution(patientId), [patientId])

  if (!res) return <div className="spinner">Loading evolution data…</div>

  return (
    <div className="grid-2">
      <div className="card">
        <h2>4.1 Treatment Resistance Predictor</h2>
        <p>Current/Last Regimen: <strong>{res.current_or_last_regimen}</strong></p>
        <p>Resistance Risk: <RiskBadge label={res.resistance_risk_tier} value={`${Math.round(res.resistance_probability * 100)}%`} /></p>
        <ul>{res.suspected_mechanisms?.map((m: string, i: number) => <li key={i}>{m}</li>)}</ul>
        <h3>Longitudinal Signals</h3>
        <ul>{res.longitudinal_signals?.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
      </div>

      {met && (
        <div className="card">
          <h2>4.2 Site-Specific Metastasis Risk</h2>
          <p>Overall Estimated Risk: <strong>{met.overall_metastatic_risk_pct}%</strong></p>
          <BarChart
            items={met.organ_risks?.map((o: { organ: string; risk_level: string; estimated_risk_pct: number }) => ({
              label: o.organ,
              badge: o.risk_level,
              badgeVariant: o.risk_level.toLowerCase(),
              value: o.estimated_risk_pct,
            })) ?? []}
          />
        </div>
      )}

      {rec && (
        <div className="card">
          <h2>4.3 Longitudinal Recurrence Risk</h2>
          <p>Category: <RiskBadge label={rec.risk_category} /></p>
          <ul>
            {rec.horizons?.map((h: { horizon_years: number; estimated_recurrence_risk_pct: number; recurrence_free_survival_pct: number }, i: number) => (
              <li key={i}>
                <strong>{h.horizon_years}-Year Recurrence Risk:</strong>{' '}
                {h.estimated_recurrence_risk_pct}% (RFS: {h.recurrence_free_survival_pct}%)
              </li>
            ))}
          </ul>
          <p><strong>Drivers:</strong> {rec.historical_drivers?.join(', ')}</p>
        </div>
      )}

      {evo && (
        <div className="card">
          <h2>4.4 Tumor Evolution Model</h2>
          <p><strong>Escape Pathway:</strong> {evo.dominant_escape_pathway}</p>
          {evo.evolution_trajectory?.map((n: { step: number; label: string; dominant_clone: string; selective_pressure: string; estimated_resistance_fraction: number }, i: number) => (
            <div key={i} className="timeline-item">
              <strong>Step {n.step}: {n.label}</strong> — Dominant: <em>{n.dominant_clone}</em>
              <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
                Pressure: {n.selective_pressure} · Resistant Fraction: {Math.round(n.estimated_resistance_fraction * 100)}%
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
