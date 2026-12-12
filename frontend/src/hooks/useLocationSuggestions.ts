import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { suggestPlaces } from '../api/geocoding.ts'
import type { PlaceSuggestion } from '../api/types.ts'

export const MIN_QUERY_LENGTH = 3
const FIVE_MINUTES_MS = 5 * 60 * 1000
const NO_SUGGESTIONS: PlaceSuggestion[] = []

export function useLocationSuggestions(query: string): PlaceSuggestion[] {
  const trimmed = query.trim()
  const enabled = trimmed.length >= MIN_QUERY_LENGTH
  const { data } = useQuery({
    queryKey: ['place-suggestions', trimmed.toLowerCase()],
    queryFn: ({ signal }) => suggestPlaces(trimmed, signal),
    enabled,
    staleTime: FIVE_MINUTES_MS,
    placeholderData: keepPreviousData,
  })
  return enabled && data ? data.suggestions : NO_SUGGESTIONS
}
