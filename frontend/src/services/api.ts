// ============================================================
// API Service – Tất cả các lời gọi API tới FastAPI backend
// Base URL sẽ được proxy qua Vite trong dev, dùng env var khi production
// ============================================================

const BASE = import.meta.env.VITE_API_URL ?? '/api/v1'

let currentRole = 'doctor'

export function setRole(role: string) {
  currentRole = role
}

export async function fetchJson<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = {
    ...(options.headers ?? {}),
    'X-Clinical-Role': currentRole,
  }
  const res = await fetch(`${BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`HTTP ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

// ---- Foundation ------------------------------------------------
export const api = {
  // Cohort
  getCohortSummary: () =>
    fetchJson<CohortSummary>('/foundation/cohort/summary'),

  getPatients: (cancerType?: string) =>
    fetchJson<Patient[]>(
      cancerType ? `/foundation/patients?cancer_type=${cancerType}` : '/foundation/patients'
    ),

  createPatient: (data: CreatePatientPayload) =>
    fetchJson<Patient>('/foundation/patients', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),

  getPatient: (id: number) =>
    fetchJson<PatientDetail>(`/foundation/patients/${id}`),

  getTimeline: (id: number) =>
    fetchJson<Timeline>(`/foundation/patients/${id}/timeline`),

  getKnowledgeBase: () =>
    fetchJson<Guideline[]>('/foundation/knowledge-base'),

  addBiomarker: (id: number, data: BiomarkerPayload) =>
    fetchJson(`/foundation/patients/${id}/biomarkers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),

  importCsv: (csvText: string) =>
    fetchJson<{ imported_count: number; skipped_count: number }>(
      '/foundation/patients/import-csv',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ csv_text: csvText }),
      }
    ),

  // ---- Clinical AI -----------------------------------------------
  getEarlyDetection: (id: number) =>
    fetchJson(`/clinical-ai/patients/${id}/early-detection`),
  getDiagnosis: (id: number) =>
    fetchJson(`/clinical-ai/patients/${id}/diagnosis-support`),
  getStaging: (id: number) =>
    fetchJson(`/clinical-ai/patients/${id}/staging-support`),
  getTreatment: (id: number) =>
    fetchJson(`/clinical-ai/patients/${id}/treatment-management`),
  getCohortAlerts: () =>
    fetchJson<CohortAlerts>('/clinical-ai/alerts/cohort'),

  // ---- Precision -------------------------------------------------
  getProfile: (id: number) =>
    fetchJson(`/precision/patients/${id}/profile`),
  getClinicalTrials: (id: number) =>
    fetchJson(`/precision/patients/${id}/clinical-trials`),

  // ---- Evolution -------------------------------------------------
  getResistance: (id: number) =>
    fetchJson(`/evolution/patients/${id}/resistance`),
  getMetastasis: (id: number) =>
    fetchJson(`/evolution/patients/${id}/metastasis`),
  getRecurrence: (id: number) =>
    fetchJson(`/evolution/patients/${id}/recurrence`),
  getTumorEvolution: (id: number) =>
    fetchJson(`/evolution/patients/${id}/tumor-evolution`),

  // ---- Frontier --------------------------------------------------
  simulate: (id: number) =>
    fetchJson(`/frontier/patients/${id}/simulate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ weeks: 24 }),
    }),
  getHypotheses: () => fetchJson('/frontier/hypotheses'),
  getFutureInventions: (id: number) =>
    fetchJson(`/frontier/patients/${id}/future-inventions`),
  trainMl: () =>
    fetchJson('/frontier/ml/train', { method: 'POST' }),
  getMlRisk: (id: number) =>
    fetchJson<MlRisk>(`/frontier/ml/patients/${id}/risk`),

  // ---- Companion / Ops ------------------------------------------
  getCompanion: (id: number) =>
    fetchJson(`/companion/patients/${id}`),
  exportFhir: (id: number) =>
    fetchJson(`/interop/fhir/patients/${id}`),
  getAuditLogs: (limit = 8) =>
    fetchJson<AuditLog[]>(`/audit/logs?limit=${limit}`),

  // ---- New Features ---------------------------------------------
  getTeleRoom: (id: number) =>
    fetchJson<{ room_url: string }>(`/tele/room/${id}`),
  askAssistant: (patientId: number, question: string) =>
    fetchJson<{ answer: string }>('/assistant/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id: patientId, question }),
    }),
  getDicomStudies: (id: number) =>
    fetchJson<DicomStudy[]>(`/dicom/patient/${id}`),
  getDigitalTwin: (id: number) =>
    fetchJson<DigitalTwinSim>(`/digital-twin/simulate/${id}`),
}

// ================================================================
// Types (đơn giản – thêm field khi cần)
// ================================================================
export interface Patient {
  id: number
  patient_code: string
  full_name: string
  cancer_type: string
  age: number
  latest_stage?: string
}

export interface PatientDetail extends Patient {
  bmi?: number
  ethnicity?: string
  symptoms?: string[]
  menstrual_reproductive_history?: Record<string, unknown>
  family_history?: Record<string, unknown>
}

export interface CohortSummary {
  total_patients: number
  high_risk_screenings: number
  active_treatments: number
}

export interface CohortAlerts {
  total_alerts: number
  critical_count: number
  alerts: { severity: string; patient_code: string; category: string; message: string }[]
}

export interface Timeline {
  total_events: number
  events: TimelineEvent[]
}

export interface TimelineEvent {
  event_date: string
  domain: string
  severity: string
  title: string
  summary: string
}

export interface Guideline {
  cancer_type: string
  display_name: string
  epidemiology_note?: string
  diagnostic_gold_standard?: string
  who_guideline_highlights?: string[]
}

export interface MlRisk {
  ml_progression_probability: number
  model_trained_samples: number
  cohort_brier_score?: number
  explanation?: { top_factors?: string[] }
}

export interface AuditLog {
  id: number
  timestamp: string
  actor_username: string
  actor_role: string
  action: string
  resource_type: string
  resource_id: string | number
  details: string
}

export interface DicomStudy {
  study_id: string
  description: string
  date: string
}

export interface DigitalTwinSim {
  patient_id: number
  projected_tumor_burden: { week: number; burden_pct: number }[]
  recommended_intervention: string
}

export interface CreatePatientPayload {
  patient_code: string
  full_name: string
  age: number
  cancer_type: string
  symptoms: string[]
}

export interface BiomarkerPayload {
  event_date: string
  er_status?: string
  her2_status?: string
  ctdna_vaf_pct?: number
  pik3ca_mut?: boolean
  esr1_mut?: boolean
}
