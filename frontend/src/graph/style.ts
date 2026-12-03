import type { Category, State } from '../types'

// Node colours. Category hues stay clearly different from each other so the graph can be read at a glance.
export const CATEGORY_COLORS: Record<Category, string> = {
  building: '#5B9BD5', road: '#9AA5B1', electricity: '#F2C94C', water: '#38BDF8',
  drainage: '#2DD4BF', transport: '#B08968', communication: '#E879A6', generic: '#A3A3A3',
}

export const STATE_COLORS: Record<State, string> = {
  operational: '#4ADE80', degraded: '#FB923C', failed: '#F04438', maintenance: '#7FA6C9',
}

export const MARK_COLORS = {
  selected: '#FFFFFF', upstream: '#7FA6C9', downstream: '#FFC107', issue: '#FB923C',
} as const
