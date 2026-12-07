import type { Category, State } from '../types'

// Node colours, tuned for a warm charcoal background. Category hues stay clearly different from each other.
export const CATEGORY_COLORS: Record<Category, string> = {
  building: '#6EA8FE', road: '#A8A29E', electricity: '#F2C94C', water: '#38BDF8',
  drainage: '#2DD4BF', transport: '#C79B6D', communication: '#F472B6', generic: '#9CA3AF',
}

export const STATE_COLORS: Record<State, string> = {
  operational: '#4ADE80', degraded: '#F2B63D', failed: '#F87171', maintenance: '#9D8DF1',
}

export const MARK_COLORS = {
  selected: '#F5F0E8', upstream: '#B8A4F5', downstream: '#EBA574', issue: '#F2B63D',
} as const
