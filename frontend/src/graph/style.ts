import type { Category, State } from '../types'

// Node colours, tuned for a light background. Category hues stay clearly different from each other.
export const CATEGORY_COLORS: Record<Category, string> = {
  building: '#2563EB', road: '#78716C', electricity: '#CA8A04', water: '#0284C7',
  drainage: '#0D9488', transport: '#9333EA', communication: '#DB2777', generic: '#737373',
}

export const STATE_COLORS: Record<State, string> = {
  operational: '#16A34A', degraded: '#D97706', failed: '#DC2626', maintenance: '#6366F1',
}

export const MARK_COLORS = {
  selected: '#1C1917', upstream: '#4F46E5', downstream: '#0F766E', issue: '#D97706',
} as const
