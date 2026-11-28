// src/hooks/usePatient.ts
// Custom hook – quản lý state bệnh nhân và cohort KPI
import { useState, useCallback } from 'react'
import { api, Patient, CohortSummary } from '../services/api'

export function usePatient() {
  const [patients, setPatients] = useState<Patient[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [cohortSummary, setCohortSummary] = useState<CohortSummary | null>(null)
  const [loading, setLoading] = useState(false)

  const loadSummary = useCallback(async () => {
    const s = await api.getCohortSummary()
    setCohortSummary(s)
  }, [])

  const loadPatients = useCallback(async (cancerType?: string) => {
    setLoading(true)
    try {
      const list = await api.getPatients(cancerType)
      setPatients(list)
      if (list.length > 0 && selectedId === null) {
        setSelectedId(list[0].id)
      }
    } finally {
      setLoading(false)
    }
  }, [selectedId])

  return { patients, selectedId, setSelectedId, cohortSummary, loading, loadSummary, loadPatients }
}
