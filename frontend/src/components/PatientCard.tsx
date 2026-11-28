// src/components/PatientCard.tsx
// Thẻ hiển thị thông tin tóm tắt bệnh nhân
import React from 'react'
import { Patient } from '../services/api'
import { RiskBadge } from './RiskBadge'

interface Props {
  patient: Patient
  selected: boolean
  onSelect: (id: number) => void
}

export const PatientCard: React.FC<Props> = ({ patient, selected, onSelect }) => (
  <div
    className="card"
    style={{
      cursor: 'pointer',
      borderColor: selected ? 'var(--accent)' : undefined,
      marginBottom: 0,
    }}
    onClick={() => onSelect(patient.id)}
  >
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <div>
        <strong style={{ color: 'var(--accent-2)' }}>{patient.patient_code}</strong>
        <p style={{ margin: '0.2rem 0 0', fontSize: '0.85rem', color: 'var(--muted)' }}>
          {patient.full_name}
        </p>
      </div>
      <RiskBadge label={patient.cancer_type.toUpperCase()} />
    </div>
    <p style={{ margin: '0.5rem 0 0', fontSize: '0.82rem', color: 'var(--muted)' }}>
      Age {patient.age}
      {patient.latest_stage ? ` · Stage ${patient.latest_stage}` : ''}
    </p>
  </div>
)
