import type { Health } from '../api/client'

export interface StatusView {
  tone: 'ok' | 'warn' | 'down' | 'checking'
  text: string
}

/** What the top bar says about the backend. It only ever reports what the /health call returned. */
export function statusView(health: Health | 'error' | null): StatusView {
  if (health === null) return { tone: 'checking', text: 'Checking backend' }
  if (health === 'error') return { tone: 'down', text: 'Backend offline' }
  const db = health.database === 'connected' ? 'database connected' : 'database problem'
  return { tone: health.status === 'ok' && health.database === 'connected' ? 'ok' : 'warn', text: `Backend online · ${db} · model ${health.model_version}` }
}
