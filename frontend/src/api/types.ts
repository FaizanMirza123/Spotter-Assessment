export type RiskLevelName = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel' | 'unknown'

export type LngLat = [number, number]

export interface ApiErrorEnvelope {
  error: {
    code: string
    message: string
    details?: Record<string, unknown>
  }
}

export interface PlaceSuggestion {
  id: string
  label: string
  lat: number
  lng: number
}

export interface SuggestResponse {
  suggestions: PlaceSuggestion[]
}

export interface PlaceInput {
  label: string
  lat: number
  lng: number
}

export type CheckpointIntervalMi = 10 | 25 | 50

export interface PlanRequest {
  origin: PlaceInput
  destination: PlaceInput
  departure_time: string
  load_weight_lb: number
  checkpoint_interval_mi: CheckpointIntervalMi
}

export interface RiskSegmentDto {
  level: RiskLevelName
  start_mi: number
  end_mi: number
  coordinates: LngLat[]
}

export interface RouteSummaryDto {
  no_travel_mi: number
  severe_mi: number
  high_mi: number
  moderate_mi: number
  low_mi: number
  unknown_mi: number
  average_risk: number | null
  max_level: RiskLevelName
}

export interface CheckpointWeatherDto {
  wind_mph: number | null
  gust_mph: number | null
  rain_in_hr: number | null
  snow_in_hr: number | null
}

export interface CheckpointLevelsDto {
  wind: RiskLevelName
  rain: RiskLevelName
  snow: RiskLevelName
}

export type UnknownReason = 'beyond_forecast' | 'missing_data'

export type LoadRule = 'wind_45_54_over_30000_lb' | 'wind_35_44_over_40000_lb'

export interface CheckpointDto {
  index: number
  distance_mi: number
  owned_start_mi: number
  owned_end_mi: number
  lat: number
  lng: number
  eta: string
  forecast_time: string | null
  weather: CheckpointWeatherDto
  levels: CheckpointLevelsDto
  wind_metric: 'gust' | 'sustained' | null
  load_rule_applied: LoadRule | null
  risk_level: RiskLevelName
  drivers: Array<'wind' | 'rain' | 'snow'>
  unknown_reason: UnknownReason | null
}

export type PositionSample = [seconds: number, lng: number, lat: number]

export interface RouteDto {
  id: string
  label: string
  source: 'here' | 'detour'
  rank: number
  distance_mi: number
  duration_s: number
  arrival_time: string
  geometry: { type: 'LineString'; coordinates: LngLat[] }
  risk_segments: RiskSegmentDto[]
  position_samples: PositionSample[]
  summary: RouteSummaryDto
  checkpoints: CheckpointDto[]
}

export interface CorridorDto {
  cell_size_deg: number
  cells: LngLat[]
}

export interface PlanResponse {
  departure_time: string
  load_weight_lb: number
  checkpoint_interval_mi: CheckpointIntervalMi
  recommended_route_id: string
  recommendation_reason: string
  notices: string[]
  routes: RouteDto[]
  corridor: CorridorDto
}

export interface CorridorRequest {
  departure_time: string
  load_weight_lb: number
  cell_size_deg: number
  cells: LngLat[]
}

export interface CorridorCellDto {
  lng: number
  lat: number
  risk: RiskLevelName[]
  gust_mph: Array<number | null>
  rain_in_hr: Array<number | null>
  snow_in_hr: Array<number | null>
}

export interface CorridorResponse {
  frame_times: string[]
  cells: CorridorCellDto[]
}
