import type { KnownRiskLevel } from './risk.ts'
import type { HeatmapVariable } from './heatmap.ts'

export interface LegendEntry {
  level: KnownRiskLevel
  label: string
}

export interface Legend {
  title: string
  note: string
  entries: LegendEntry[]
}

function entries(labels: [string, string, string, string, string]): LegendEntry[] {
  const levels: KnownRiskLevel[] = ['low', 'moderate', 'high', 'severe', 'no_travel']
  return levels.map((level, index) => ({ level, label: labels[index] }))
}

export function legendFor(variable: HeatmapVariable, loadWeightLb: number): Legend {
  switch (variable) {
    case 'risk':
      return {
        title: 'Combined risk',
        note: `Worst of wind, rain and snow with load rules for ${loadWeightLb.toLocaleString('en-US')} lb`,
        entries: entries(['Low', 'Moderate', 'High', 'Severe', 'No Travel']),
      }
    case 'gust':
      return {
        title: 'Wind gusts (mph)',
        note: 'Gust thresholds only; not load-adjusted',
        entries: entries(['< 25', '25–34', '35–44', '45–54', '≥ 55']),
      }
    case 'rain':
      return {
        title: 'Rain (in/hr)',
        note: 'Rain and showers in the preceding hour',
        entries: entries(['< 0.10', '0.10–0.25', '0.25–0.50', '0.50–1.00', '> 1.00']),
      }
    case 'snow':
      return {
        title: 'Snow (in/hr)',
        note: 'Snowfall in the preceding hour',
        entries: entries(['< 0.5', '0.5–1.0', '1.0–2.0', '2.0–3.0', '> 3.0']),
      }
  }
}
