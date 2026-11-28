// src/components/AuditTable.tsx
// Bảng hiển thị audit logs (chỉ dành cho doctor/researcher)
import React from 'react'
import { AuditLog } from '../services/api'
import { RiskBadge } from './RiskBadge'

interface Props {
  logs: AuditLog[]
  role: string
}

export const AuditTable: React.FC<Props> = ({ logs, role }) => {
  if (role === 'patient') {
    return <p style={{ color: 'var(--muted)' }}>Audit logs are restricted to Doctor / Researcher roles.</p>
  }
  if (logs.length === 0) {
    return <p style={{ color: 'var(--muted)' }}>No audit events recorded yet.</p>
  }
  return (
    <table className="audit-table">
      <thead>
        <tr>
          <th>Time</th>
          <th>Actor</th>
          <th>Action</th>
          <th>Resource</th>
          <th>Details</th>
        </tr>
      </thead>
      <tbody>
        {logs.map(l => (
          <tr key={l.id}>
            <td>{l.timestamp.slice(0, 19)}</td>
            <td>{l.actor_username} ({l.actor_role})</td>
            <td><RiskBadge label={l.action} /></td>
            <td>{l.resource_type}#{l.resource_id}</td>
            <td>{l.details}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
