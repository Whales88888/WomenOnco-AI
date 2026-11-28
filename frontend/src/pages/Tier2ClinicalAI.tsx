// src/pages/Tier2ClinicalAI.tsx
import React from 'react'
import { useTierData } from '../hooks/useTierData'
import { api } from '../services/api'
import { RiskBadge } from '../components/RiskBadge'

interface Props { patientId: number }

export const Tier2ClinicalAI: React.FC<Props> = ({ patientId }) => {
  const { data: ed } = useTierData(() => api.getEarlyDetection(patientId), [patientId])
  const { data: dx } = useTierData(() => api.getDiagnosis(patientId), [patientId])
  const { data: st } = useTierData(() => api.getStaging(patientId), [patientId])
  const { data: tx } = useTierData(() => api.getTreatment(patientId), [patientId])
  const { data: alerts } = useTierData(() => api.getCohortAlerts(), [patientId])

  if (!ed) return <div className="spinner">Loading clinical AI data…</div>

  return (
    <>
      {alerts && (
        <div className="card">
          <h2>Hospital Safety-Net: Live Cohort Alerts ({alerts.total_alerts} active · {alerts.critical_count} critical)</h2>
          <ul>
            {alerts.alerts.slice(0, 6).map((a, i) => (
              <li key={i}>
                <RiskBadge label={a.severity} /> <strong>{a.patient_code} ({a.category}):</strong> {a.message}
              </li>
            ))}
            {alerts.alerts.length === 0 && <li>No active safety-net alerts.</li>}
          </ul>
        </div>
      )}

      <div className="grid-2">
        {ed && (
          <div className="card">
            <h2>2.1 Early Detection &amp; Screening Triage</h2>
            <p>
              Risk Tier: <RiskBadge label={ed.risk_tier} value={`${Math.round(ed.risk_score * 100)}%`} />
              {ed.screening_gap_detected && <RiskBadge label="Follow-up Gap Detected" variant="critical" />}
            </p>
            <ul>{ed.key_findings?.map((f: string, i: number) => <li key={i}>{f}</li>)}</ul>
            <h3>Recommended Next Steps</h3>
            <ul>{ed.recommended_next_steps?.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
          </div>
        )}

        {dx && (
          <div className="card">
            <h2>2.2 Diagnosis Support (Multi-Modal)</h2>
            <p><strong>Impression:</strong> {dx.suspected_diagnosis} ({dx.molecular_subtype_impression})</p>
            <p>Confidence: <strong>{Math.round(dx.diagnostic_confidence * 100)}%</strong> · Biopsy: <strong>{dx.biopsy_confirmed ? 'Yes' : 'No'}</strong></p>
            <ul>
              {Object.entries(dx.synthesized_evidence ?? {}).flatMap(([k, arr]) =>
                (arr as string[]).map((v, i) => <li key={`${k}-${i}`}><strong>{k}:</strong> {v}</li>)
              )}
            </ul>
            <p className="disclaimer">{dx.disclaimer}</p>
          </div>
        )}

        {st && (
          <div className="card">
            <h2>2.3 Staging Support ({st.staging_system})</h2>
            <p><strong>Overall Stage:</strong> <RiskBadge label={st.overall_stage} variant="warning" /></p>
            <p>{st.computed_tnm ? `TNM: ${st.computed_tnm}` : `FIGO: ${st.computed_figo ?? '—'}`}</p>
            <ul>{st.rationale?.map((r: string, i: number) => <li key={i}>{r}</li>)}</ul>
          </div>
        )}

        {tx && (
          <div className="card">
            <h2>2.4 Treatment Management Options</h2>
            <p>Subtype: <strong>{tx.molecular_subtype}</strong> · Stage: <strong>{tx.stage}</strong></p>
            <ul>
              {tx.recommended_options?.map((o: { priority: string; modality: string; regimen: string; intent: string }, i: number) => (
                <li key={i}>
                  <span className="badge">{o.priority}</span> <strong>{o.modality}:</strong> {o.regimen} <em>({o.intent})</em>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </>
  )
}
