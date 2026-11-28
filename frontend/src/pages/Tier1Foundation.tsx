// src/pages/Tier1Foundation.tsx
import React from 'react'
import { useTierData } from '../hooks/useTierData'
import { api } from '../services/api'

interface Props { patientId: number }

export const Tier1Foundation: React.FC<Props> = ({ patientId }) => {
  const { data: detail, loading: l1 } = useTierData(() => api.getPatient(patientId), [patientId])
  const { data: timeline } = useTierData(() => api.getTimeline(patientId), [patientId])
  const { data: kb } = useTierData(() => api.getKnowledgeBase(), [patientId])

  if (l1 || !detail) return <div className="spinner">Loading foundation data…</div>

  const guideline = (kb ?? []).find((g: { cancer_type: string }) => g.cancer_type === detail.cancer_type)

  return (
    <>
      <div className="grid-2">
        <div className="card">
          <h2>Patient Foundation Record — {detail.full_name}</h2>
          <p>
            <span className="badge">{detail.cancer_type.toUpperCase()}</span>{' '}
            Age {detail.age} · BMI {detail.bmi ?? 'N/A'} · {detail.ethnicity ?? '—'}
          </p>
          <p><strong>Symptoms:</strong> {(detail.symptoms ?? []).join(', ') || 'None'}</p>
          <p><strong>Reproductive History:</strong> {JSON.stringify(detail.menstrual_reproductive_history)}</p>
          <p><strong>Family History:</strong> {JSON.stringify(detail.family_history)}</p>
        </div>
        <div className="card">
          <h2>Cancer Knowledge Base — {guideline?.display_name ?? detail.cancer_type}</h2>
          <p>{guideline?.epidemiology_note}</p>
          <p><strong>Gold Standard:</strong> {guideline?.diagnostic_gold_standard}</p>
          <ul>
            {(guideline?.who_guideline_highlights ?? []).map((h: string, i: number) => (
              <li key={i}>{h}</li>
            ))}
          </ul>
        </div>
      </div>

      {timeline && (
        <div className="card">
          <h2>Unified Longitudinal Patient Timeline ({timeline.total_events} events)</h2>
          {timeline.events.map((ev, i: number) => (
            <div key={i} className={`timeline-item ${ev.severity}`}>
              <div>
                <strong>{ev.event_date}</strong> ·{' '}
                <span className={`badge ${ev.severity}`}>{ev.domain}</span> ·{' '}
                <strong>{ev.title}</strong>
              </div>
              <div>{ev.summary}</div>
            </div>
          ))}
        </div>
      )}
    </>
  )
}
