// src/pages/Tier6Companion.tsx
import React, { useState } from 'react'
import { useTierData } from '../hooks/useTierData'
import { api } from '../services/api'
import { AuditTable } from '../components/AuditTable'

interface Props { patientId: number; role: string }

export const Tier6Companion: React.FC<Props> = ({ patientId, role }) => {
  const { data: comp } = useTierData(() => api.getCompanion(patientId), [patientId])
  const { data: mlRisk } = useTierData(() => api.getMlRisk(patientId), [patientId])
  const { data: logs } = useTierData(() => api.getAuditLogs(8), [patientId, role])

  const [chatAnswer, setChatAnswer] = useState<string | null>(null)

  if (!comp || !mlRisk) return <div className="spinner">Loading companion data…</div>

  async function handleExportFhir() {
    try {
      const bundle = await api.exportFhir(patientId)
      const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: 'application/json' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `womenonco-fhir-patient-${patientId}.json`
      a.click()
    } catch (e: unknown) {
      alert('FHIR export failed: ' + (e instanceof Error ? e.message : String(e)))
    }
  }

  async function handleTrainMl() {
    try {
      const res = await api.trainMl()
      alert(`ML Risk Model trained on ${res.trained_samples} patients (Brier: ${res.cohort_brier_score})`)
    } catch (e: unknown) {
      alert('ML train failed: ' + (e instanceof Error ? e.message : String(e)))
    }
  }

  async function handleCsvUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    try {
      const csv_text = await file.text()
      const res = await api.importCsv(csv_text)
      alert(`Imported ${res.imported_count} patients (skipped ${res.skipped_count}).`)
    } catch (err: unknown) {
      alert('CSV import failed: ' + (err instanceof Error ? err.message : String(err)))
    }
  }

  async function handleVideoCall() {
    try {
      const { room_url } = await api.getTeleRoom(patientId)
      window.open(room_url, '_blank')
    } catch {
      window.open(`/static/tele_demo.html?patient=${patientId}`, '_blank')
    }
  }

  async function handleChatAssistant() {
    const q = window.prompt('Câu hỏi cho trợ lý AI:')
    if (!q) return
    try {
      const { answer } = await api.askAssistant(patientId, q)
      setChatAnswer(answer)
    } catch (e: unknown) {
      alert('Assistant error: ' + (e instanceof Error ? e.message : String(e)))
    }
  }

  function handleDigitalTwin() {
    window.open(`/static/digital_twin.html?patient=${patientId}`, '_blank')
  }

  return (
    <>
      <div className="grid-2">
        {/* Patient companion card */}
        <div className="card">
          <h2>Patient-Facing Plain-Language Companion</h2>
          <p>{comp.plain_language_summary_vi}</p>
          <h3>Giải thích chỉ dấu sinh học dễ hiểu</h3>
          <ul>
            {comp.biomarker_explanations?.length
              ? comp.biomarker_explanations.map((b: { term: string; meaning_vi: string }, i: number) => (
                  <li key={i}><strong>{b.term}:</strong> {b.meaning_vi}</li>
                ))
              : <li>Chưa có xét nghiệm biomarker.</li>
            }
          </ul>
          <h3>Câu hỏi gợi ý cho lần khám tới</h3>
          <ul>
            {comp.questions_for_next_doctor_visit?.map((q: string, i: number) => (
              <li key={i}>{q}</li>
            ))}
          </ul>
        </div>

        {/* WHO Cascade + Actions */}
        <div className="card">
          <h2>WHO &lt;60-Day Care Cascade &amp; HL7 FHIR R4</h2>
          <p>
            Days from screen to treatment:{' '}
            <strong>{comp.who_60_day_cascade?.days_from_screen_to_treatment ?? 'N/A'}</strong> ·
            WHO &lt;60d Target:{' '}
            <span className={`badge ${comp.who_60_day_cascade?.who_60_day_target_met ? 'info' : 'warning'}`}>
              {comp.who_60_day_cascade?.who_60_day_target_met === null
                ? 'Pending'
                : comp.who_60_day_cascade?.who_60_day_target_met ? 'Met' : 'Delayed'}
            </span>
          </p>
          <ul>
            {comp.who_60_day_cascade?.steps?.map((s: { completed: boolean; step: string }, i: number) => (
              <li key={i}>{s.completed ? '✅' : '⏳'} {s.step}</li>
            ))}
          </ul>

          {/* Action Buttons */}
          <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.85rem', flexWrap: 'wrap' }}>
            <button className="btn-primary" onClick={handleExportFhir}>
              Export HL7 FHIR R4
            </button>
            <button className="btn-outline" onClick={handleTrainMl}>
              Train Cohort ML
            </button>
            <button className="btn-outline" onClick={handleVideoCall}>
              📹 Video Call
            </button>
            <button className="btn-outline" onClick={handleChatAssistant}>
              💬 Chat Assistant
            </button>
            <button className="btn-outline" onClick={handleDigitalTwin}>
              🧬 Digital Twin
            </button>
            <label className="btn-outline" style={{ margin: 0, display: 'inline-block', cursor: 'pointer' }}>
              📂 Import CSV
              <input type="file" accept=".csv" style={{ display: 'none' }} onChange={handleCsvUpload} />
            </label>
          </div>

          {/* Chat Answer Display */}
          {chatAnswer && (
            <div style={{
              marginTop: '0.85rem', padding: '0.75rem',
              background: 'var(--surface-2)', borderRadius: '8px',
              border: '1px solid var(--border)', fontSize: '0.88rem'
            }}>
              <strong style={{ color: 'var(--accent-2)' }}>💬 Trợ lý AI:</strong>
              <p style={{ margin: '0.3rem 0 0' }}>{chatAnswer}</p>
              <button
                style={{ marginTop: '0.5rem', fontSize: '0.75rem', background: 'none', border: 'none', color: 'var(--muted)', cursor: 'pointer' }}
                onClick={() => setChatAnswer(null)}
              >
                Đóng ✕
              </button>
            </div>
          )}

          {/* ML Risk + XAI */}
          <div style={{ marginTop: '0.85rem', paddingTop: '0.75rem', borderTop: '1px solid var(--border)' }}>
            <strong>Calibrated ML Progression Risk:</strong>{' '}
            <span className="badge warning">{Math.round(mlRisk.ml_progression_probability * 100)}%</span>
            <span style={{ fontSize: '0.8rem', color: 'var(--muted)', marginLeft: '0.5rem' }}>
              (Trained samples: {mlRisk.model_trained_samples}, Brier: {mlRisk.cohort_brier_score ?? 'baseline'})
            </span>
            {mlRisk.explanation?.top_factors && (
              <div style={{ marginTop: '0.4rem', fontSize: '0.82rem', color: 'var(--muted)' }}>
                <strong>XAI Top Factors:</strong> {mlRisk.explanation.top_factors.join(', ')}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Audit Trail */}
      <div className="card">
        <h2>Clinical Access &amp; Modification Audit Trail</h2>
        <AuditTable logs={logs ?? []} role={role} />
      </div>
    </>
  )
}
