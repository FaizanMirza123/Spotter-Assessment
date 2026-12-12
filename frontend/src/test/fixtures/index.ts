import type {
  ApiErrorEnvelope,
  CorridorResponse,
  PlanRequest,
  PlanResponse,
  SuggestResponse,
} from '../../api/types.ts'
import corridorJson from './corridor-denver-chicago.json'
import errorValidationJson from './error-validation.json'
import geocodeJson from './geocode-denver.json'
import planJson from './plan-denver-chicago.json'
import planRequestJson from './plan-request.json'

export const planFixture = planJson as unknown as PlanResponse
export const planRequestFixture = planRequestJson as unknown as PlanRequest
export const corridorFixture = corridorJson as unknown as CorridorResponse
export const geocodeFixture = geocodeJson as SuggestResponse
export const validationErrorFixture = errorValidationJson as {
  status: number
  body: ApiErrorEnvelope
}
