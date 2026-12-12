import type { RiskLevelName } from '../api/types.ts'

export type KnownRiskLevel = Exclude<RiskLevelName, 'unknown'>

export const KNOWN_RISK_LEVELS: readonly KnownRiskLevel[] = [
  'low',
  'moderate',
  'high',
  'severe',
  'no_travel',
]

export interface RiskLevelMeta {
  label: string
  color: string
}

export const RISK_META: Record<RiskLevelName, RiskLevelMeta> = {
  low: { label: 'Low', color: '#2e7d32' },
  moderate: { label: 'Moderate', color: '#f9a825' },
  high: { label: 'High', color: '#ef6c00' },
  severe: { label: 'Severe', color: '#c62828' },
  no_travel: { label: 'No Travel', color: '#6a1b9a' },
  unknown: { label: 'Unknown', color: '#9e9e9e' },
}

export interface UpperBound {
  limit: number
  inclusive: boolean
}

// Mirrors backend §5.2: lower bound inclusive, except "> 1.00" rain and "> 3.0" snow.
export const GUST_BOUNDS_MPH: readonly UpperBound[] = [
  { limit: 25, inclusive: false },
  { limit: 35, inclusive: false },
  { limit: 45, inclusive: false },
  { limit: 55, inclusive: false },
]

export const RAIN_BOUNDS_IN_HR: readonly UpperBound[] = [
  { limit: 0.1, inclusive: false },
  { limit: 0.25, inclusive: false },
  { limit: 0.5, inclusive: false },
  { limit: 1.0, inclusive: true },
]

export const SNOW_BOUNDS_IN_HR: readonly UpperBound[] = [
  { limit: 0.5, inclusive: false },
  { limit: 1.0, inclusive: false },
  { limit: 2.0, inclusive: false },
  { limit: 3.0, inclusive: true },
]
