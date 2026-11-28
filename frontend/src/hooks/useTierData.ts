// src/hooks/useTierData.ts
// Custom hook – fetch data cho từng tier khi patientId thay đổi
import { useState, useEffect } from 'react'
import { api } from '../services/api'

export function useTierData<T>(
  fetcher: () => Promise<T>,
  deps: unknown[]
) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // Nếu deps đầu tiên (patientId) là null, bỏ qua
    if (deps[0] === null || deps[0] === undefined) return
    setLoading(true)
    setError(null)
    fetcher()
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  return { data, loading, error }
}
