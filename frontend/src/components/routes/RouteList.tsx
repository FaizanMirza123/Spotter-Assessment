import { memo } from 'react'
import type { RouteDto } from '../../api/types.ts'
import { RouteCard } from './RouteCard.tsx'

interface RouteListProps {
  routes: readonly RouteDto[]
  recommendedId: string
  selectedId: string | null
  onSelect: (routeId: string) => void
}

export const RouteList = memo(function RouteList({
  routes,
  recommendedId,
  selectedId,
  onSelect,
}: RouteListProps) {
  return (
    <section aria-labelledby="route-options-heading">
      <h2 id="route-options-heading" className="visually-hidden">
        Route options
      </h2>
      {routes.map((route) => (
        <RouteCard
          key={route.id}
          route={route}
          recommended={route.id === recommendedId}
          selected={route.id === selectedId}
          onSelect={onSelect}
        />
      ))}
    </section>
  )
})
