// src/App.tsx
// Root component – Header, KPI strip, Tab navigation, Modal forms, Tier pages
import React, { useState, useEffect, useRef } from 'react'
import { api, setRole, CreatePatientPayload, BiomarkerPayload } from './services/api'
import { Tier1Foundation } from './pages/Tier1Foundation'
import { Tier2ClinicalAI } from './pages/Tier2ClinicalAI'
import { Tier3Precision } from './pages/Tier3Precision'
import { Tier4Evolution } from './pages/Tier4Evolution'
import { Tier5Frontier } from './pages/Tier5Frontier'
import { Tier6Companion } from './pages/Tier6Companion'

type TabId = 'tier1' | 'tier2' | 'tier3' | 'tier4' | 'tier5' | 'tier6'
const TABS: { id: TabId; label: string }[] = [
  { id: 'tier1', label: '1. Foundation' },
  { id: 'tier2', label: '2. Clinical AI' },
  { id: 'tier3', label: '3. Precision Oncology' },
  { id: 'tier4', label: '4. Cancer Evolution' },
  { id: 'tier5', label: '5. Frontier Research' },
  { id: 'tier6', label: '6. Patient Companion & FHIR' },
]

export default function App() {
  const [role, setRoleState] = useState('doctor')
  const [cancerFilter, setCancerFilter] = useState('')
  const [patients, setPatients] = useState<{ id: number; patient_code: string; full_name: string; cancer_type: string; age: number; latest_stage?: string }[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [cohort, setCohort] = useState<{ total_patients: number; high_risk_screenings: number; active_treatments: number } | null>(null)
  const [activeTab, setActiveTab] = useState<TabId>('tier1')

  // Modal refs
  const modalPatientRef = useRef<HTMLDialogElement>(null)
  const modalBiomarkerRef = useRef<HTMLDialogElement>(null)

  // Load on mount & filter change
  useEffect(() => {
    setRole(role)
    api.getCohortSummary().then(setCohort).catch(console.error)
    api.getPatients(cancerFilter || undefined)
      .then(list => {
        setPatients(list)
        if (list.length > 0 && selectedId === null) setSelectedId(list[0].id)
      })
      .catch(console.error)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cancerFilter])

  useEffect(() => {
    setRole(role)
  }, [role])

  async function handleCreatePatient(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const fd = new FormData(e.currentTarget)
    const symptoms = String(fd.get('symptoms') || '').split(',').map(s => s.trim()).filter(Boolean)
    try {
      const created = await api.createPatient({
        patient_code: String(fd.get('patient_code')),
        full_name: String(fd.get('full_name')),
        age: Number(fd.get('age')),
        cancer_type: String(fd.get('cancer_type')),
        symptoms,
      } as CreatePatientPayload)
      modalPatientRef.current?.close()
      e.currentTarget.reset()
      const list = await api.getPatients(cancerFilter || undefined)
      setPatients(list)
      setSelectedId(created.id)
      const s = await api.getCohortSummary()
      setCohort(s)
    } catch (err: unknown) {
      alert('Cannot create patient: ' + (err instanceof Error ? err.message : String(err)))
    }
  }

  async function handleAddBiomarker(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!selectedId) return
    const fd = new FormData(e.currentTarget)
    const ctdna = fd.get('ctdna_vaf_pct')
    try {
      await api.addBiomarker(selectedId, {
        event_date: String(fd.get('event_date')),
        er_status: String(fd.get('er_status') || '') || undefined,
        her2_status: String(fd.get('her2_status') || '') || undefined,
        ctdna_vaf_pct: ctdna ? Number(ctdna) : undefined,
        pik3ca_mut: fd.get('pik3ca_mut') === 'on',
        esr1_mut: fd.get('esr1_mut') === 'on',
      } as BiomarkerPayload)
      modalBiomarkerRef.current?.close()
      e.currentTarget.reset()
    } catch (err: unknown) {
      alert('Cannot save biomarker: ' + (err instanceof Error ? err.message : String(err)))
    }
  }

  const selectedPatient = patients.find(p => p.id === selectedId)

  return (
    <>
      {/* Header */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-badge">WO</div>
          <div>
            <h1>WomenOnco AI</h1>
            <p>Integrated Women's Cancer Intelligence &amp; Research Platform</p>
          </div>
        </div>
        <div className="controls">
          <select value={role} onChange={e => setRoleState(e.target.value)} aria-label="Clinical Role">
            <option value="doctor">Role: Doctor (Oncologist)</option>
            <option value="researcher">Role: Researcher</option>
            <option value="patient">Role: Patient Portal</option>
          </select>
          <select value={cancerFilter} onChange={e => setCancerFilter(e.target.value)} aria-label="Cancer Type Filter">
            <option value="">All Cancers</option>
            <option value="breast">Breast</option>
            <option value="cervical">Cervical</option>
            <option value="ovarian">Ovarian</option>
            <option value="endometrial">Endometrial</option>
          </select>
          <select
            value={selectedId ?? ''}
            onChange={e => setSelectedId(Number(e.target.value))}
            aria-label="Select patient"
          >
            {patients.map(p => (
              <option key={p.id} value={p.id}>
                {p.patient_code} — {p.full_name} ({p.cancer_type})
              </option>
            ))}
          </select>
          <button className="btn-primary" onClick={() => modalPatientRef.current?.showModal()}>
            + Add Patient
          </button>
          <button className="btn-outline" onClick={() => modalBiomarkerRef.current?.showModal()}>
            + Add Biomarker/ctDNA
          </button>
          <a href="/docs" target="_blank" className="btn-outline">OpenAPI Docs</a>
        </div>
      </header>

      {/* KPI Strip */}
      <section className="kpi-strip">
        <div className="kpi-card">
          <span className="kpi-label">Cohort Patients</span>
          <strong>{cohort?.total_patients ?? '—'}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">High-Risk Screens</span>
          <strong>{cohort?.high_risk_screenings ?? '—'}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Active Treatments</span>
          <strong>{cohort?.active_treatments ?? '—'}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Selected Patient</span>
          <strong>
            {selectedPatient
              ? `${selectedPatient.patient_code} (${selectedPatient.latest_stage ?? 'Screening'})`
              : '—'}
          </strong>
        </div>
      </section>

      {/* Tab Navigation */}
      <nav className="tier-tabs" role="tablist">
        {TABS.map(tab => (
          <button
            key={tab.id}
            className={`tab${activeTab === tab.id ? ' active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
            role="tab"
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {/* Main Content */}
      <main className="container">
        {selectedId ? (
          <>
            {activeTab === 'tier1' && <Tier1Foundation patientId={selectedId} />}
            {activeTab === 'tier2' && <Tier2ClinicalAI patientId={selectedId} />}
            {activeTab === 'tier3' && <Tier3Precision patientId={selectedId} />}
            {activeTab === 'tier4' && <Tier4Evolution patientId={selectedId} />}
            {activeTab === 'tier5' && <Tier5Frontier patientId={selectedId} />}
            {activeTab === 'tier6' && <Tier6Companion patientId={selectedId} role={role} />}
          </>
        ) : (
          <div className="spinner">Select a patient to begin.</div>
        )}
      </main>

      {/* Modal: Add Patient */}
      <dialog ref={modalPatientRef} className="modal">
        <form onSubmit={handleCreatePatient}>
          <h3>Add New Patient (Tier 1 Foundation)</h3>
          <label>Patient Code <input name="patient_code" required placeholder="e.g. WO-BR-009" /></label>
          <label>Full Name <input name="full_name" required placeholder="e.g. Nguyen Thi Hoa" /></label>
          <label>Age <input name="age" type="number" min={18} max={110} defaultValue={48} required /></label>
          <label>Cancer Type
            <select name="cancer_type">
              <option value="breast">Breast</option>
              <option value="cervical">Cervical</option>
              <option value="ovarian">Ovarian</option>
              <option value="endometrial">Endometrial</option>
            </select>
          </label>
          <label>Symptoms (comma-separated) <input name="symptoms" placeholder="e.g. Breast lump, fatigue" /></label>
          <div className="modal-actions">
            <button type="button" className="btn-outline" onClick={() => modalPatientRef.current?.close()}>Cancel</button>
            <button type="submit" className="btn-primary">Create Patient</button>
          </div>
        </form>
      </dialog>

      {/* Modal: Add Biomarker */}
      <dialog ref={modalBiomarkerRef} className="modal">
        <form onSubmit={handleAddBiomarker}>
          <h3>Add Longitudinal Biomarker / ctDNA Record</h3>
          <label>Event Date <input name="event_date" type="date" required /></label>
          <label>ER Status
            <select name="er_status">
              <option value="">--</option>
              <option value="Positive">Positive</option>
              <option value="Negative">Negative</option>
            </select>
          </label>
          <label>HER2 Status
            <select name="her2_status">
              <option value="">--</option>
              <option value="3+/Positive">3+/Positive</option>
              <option value="2+/ISH-">2+/ISH- (HER2-low)</option>
              <option value="1+">1+ (HER2-low)</option>
              <option value="Ultralow">Ultralow</option>
              <option value="0">0</option>
            </select>
          </label>
          <label>ctDNA VAF (%) <input name="ctdna_vaf_pct" type="number" step={0.1} min={0} placeholder="e.g. 2.8" /></label>
          <label className="chk"><input name="pik3ca_mut" type="checkbox" /> PIK3CA Mutation</label>
          <label className="chk"><input name="esr1_mut" type="checkbox" /> ESR1 Mutation (Acquired)</label>
          <div className="modal-actions">
            <button type="button" className="btn-outline" onClick={() => modalBiomarkerRef.current?.close()}>Cancel</button>
            <button type="submit" className="btn-primary">Save Biomarker</button>
          </div>
        </form>
      </dialog>

      {/* Footer */}
      <footer className="footer">
        <span>Decision-support &amp; research platform only. Does not replace physicians or clinical trials.</span>
      </footer>
    </>
  )
}
