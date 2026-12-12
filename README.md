# Truck Route Safety Planner

A React + Django web app that helps a truck driver choose the safest route between two places.
It compares up to three truck routes using the **forecast weather the truck will meet at each
point along the way**, the **load weight**, and **travel time**, then recommends one and explains
why.

- Frontend: React 19 + TypeScript + Vite, MapLibre GL via `react-map-gl`, TanStack Query
- Backend: Django 5.2 + Django REST Framework (no database)
- Data: HERE Routing v8 (truck mode) and Autosuggest, Open-Meteo forecasts, OpenFreeMap tiles

## Live demo

| Part | URL |
|---|---|
| Frontend | https://spotter-assessment-beta.vercel.app |
| Backend API | https://spotter-assessment-ck7r.vercel.app/api/health |

Both run on Vercel's free Hobby plan. The backend is a serverless function that starts cold
after idle time, so the first request can take a few seconds; the frontend pings
`/api/health` as soon as it loads to start it early.

## What it does

1. Enter origin and destination (US/Canada suggestions), departure time, load weight and how
   often to check the weather (every 10, 25 or 50 miles).
2. The backend asks HERE for **truck** routes (weight-aware), keeps up to three distinct ones and
   adds detours through side points if HERE returns fewer.
3. Checkpoints are placed along each route. Each gets an **ETA** from HERE's own drive time for
   each stretch of road, and the forecast is read **for that place at that hour**.
4. Wind, rain and snow are classified with the assignment's thresholds; the load rules raise
   wind risk for heavy trucks; the worst variable is the checkpoint's risk.
5. Routes are ranked: fewest No-Travel miles, then Severe miles, High miles, average risk and
   finally travel time. The first criterion that separates the winner from the runner-up is
   shown as the reason.
6. The map shows the routes (selected one coloured by risk), checkpoints with weather popups, a
   weather heatmap around the corridor and a 0–48 h slider that plays the forecast forward
   while trucks move along each route.

The UI follows Google Maps' directions panel for the trip and Windy.com's timeline, layer menu
and legend for the weather map.

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[React UI] --> APIClient[src/api]
  end
  APIClient -->|JSON| Views
  subgraph Django
    Views[api: views, serializers, presenters] --> Services[services: route options, trip planner, corridor weather]
    Services --> Domain[domain: pure rules, geometry, ranking]
    Services --> Integrations[integrations: HERE, Open-Meteo, HTTP]
    Integrations --> Domain
  end
  Integrations --> HERE[(HERE Routing + Autosuggest)]
  Integrations --> OpenMeteo[(Open-Meteo)]
  UI --> Tiles[(OpenFreeMap tiles)]
```

- `backend/domain` has no Django or HTTP imports (enforced by a test), so every rule is a plain,
  unit-tested function.
- `backend/integrations` turn provider JSON into domain objects; nothing else sees raw JSON.
- `backend/services` orchestrate one use case each; `backend/api` only validates, calls one
  service and shapes the response.
- The HERE key lives only in the backend environment. The browser talks only to this API.
  Upstream URLs and messages never reach users, and request logs never contain the key.
- `frontend/src/domain` holds the pure frontend logic (formatting, heatmap colour expressions,
  truck positions, validation); components never call `fetch` (lint rule).

## How the numbers are produced

| Topic | Rule |
|---|---|
| ETA | HERE route spans (`length`, `duration`, split at speed-limit changes via `maxSpeed`) give drive time per stretch; time is spread along each stretch by distance. |
| Forecast hour | An ETA uses the hourly step that ends at or after it, because Open-Meteo's precipitation and gusts are totals/maxima over the preceding hour. |
| Wind | Classified on **gusts**; if a gust value is missing, sustained wind is used and labelled. |
| Rain | `rain + showers` (in/hr). `precipitation` is not used because it includes snow water. |
| Snow | `snowfall` in inches per hour. |
| Weather location | Rounded to 0.1° (about 7 mi) before fetching, so nearby checkpoints share one request. |
| Miles per checkpoint | Each checkpoint covers the road halfway to its neighbours, so risk miles add up to the route length exactly. |
| Average risk | Distance-weighted mean of Low 0 … No Travel 4 over checkpoints with known weather. |
| Truck weight sent to HERE | load + 35,000 lb (typical empty tractor-trailer), converted to kg. |
| Departure window | From 15 minutes ago to 7 days ahead (forecast horizon). |
| Unknown | No forecast step for the ETA (`beyond_forecast`) or all values missing (`missing_data`); shown grey, never treated as safe. |

### Risk thresholds

Lower bounds inclusive. Where the assignment's ranges overlap or use `>`, 0.25 in/hr rain is
High, and exactly 1.00 in/hr rain / 3.0 in/hr snow are Severe.

| Level | Wind gust (mph) | Rain (in/hr) | Snow (in/hr) |
|---|---|---|---|
| Low | < 25 | < 0.10 | < 0.5 |
| Moderate | 25–34 | 0.10–0.24 | 0.5–0.9 |
| High | 35–44 | 0.25–0.49 | 1.0–1.9 |
| Severe | 45–54 | 0.50–1.00 | 2.0–3.0 |
| No Travel | ≥ 55 | > 1.00 | > 3.0 |

Load rules: gusts ≥ 55 mph are No Travel for any load; 45–54 mph with more than 30,000 lb is No
Travel; 35–44 mph with more than 40,000 lb is Severe.

### Ranking

1. Fewest No-Travel miles (added because the brief does not mention it and it is worse than
   Severe)
2. Fewest Severe miles
3. Fewest High miles
4. Lowest average risk
5. Shortest travel time

Miles are compared to 0.1 mi and average risk to 0.01, so rounding noise never decides.

## API

All responses are JSON in `snake_case`; errors share one shape:
`{"error": {"code": "...", "message": "...", "details": {...}}}`.

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Liveness check |
| `GET /api/geocode/suggest?q=Denver` | Up to 6 place suggestions (cached 24 h) |
| `POST /api/trips/plan` | Routes, checkpoints, summaries, recommendation and corridor cells |
| `POST /api/weather/corridor` | 49 hourly heatmap frames for the corridor cells |

| Error code | HTTP |
|---|---|
| `validation_error` | 400 |
| `route_not_found` | 422 |
| `throttled` | 429 |
| `upstream_unavailable` | 502 |
| `upstream_rate_limited` | 503 |
| `internal_error` | 500 |

The full request/response contract is in [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md#7-api-contract).

## Run locally

Requirements: Python 3.11+, Node 22.13+, a free HERE API key
(platform.here.com → Access Manager → Apps → Register new app → API Keys).

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # then fill in the values below
.\.venv\Scripts\python.exe manage.py runserver 8000
```

`backend/.env`:

```
DJANGO_SECRET_KEY=<any long random string>
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173
HERE_API_KEY=<your HERE key>
```

```powershell
# Frontend (second terminal)
cd frontend
npm install
npx vite
```

Open http://localhost:5173. In development Vite proxies `/api` to `localhost:8000`, so
`VITE_API_BASE_URL` can stay empty.

## Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pytest -q

cd ..\frontend
npm run lint
npm run build
npm test
```

- Backend: 211 tests covering every threshold boundary, load rule, ETA calculation, checkpoint
  placement, ranking criterion, duplicate/detour logic, HTTP retries, API contracts and error
  handling. A test also enforces the layer import rules.
- Frontend: 86 tests covering the API client, formatting, timeline maths, heatmap colours
  (evaluated with MapLibre's own expression engine), the location combobox, form validation,
  route cards, checkpoint details, the time slider and playback.
- Tests never call real APIs. Fixtures are **real recorded responses** from HERE and
  Open-Meteo (Denver → Chicago). To re-record them with your key:
  `python -m scripts.record_fixtures all` (from `backend/`). The recorder refuses to keep any
  file that contains the key. Re-recording changes the weather, so tests check invariants
  rather than specific values.

## Deployment

Two Vercel projects import this repository's `main` branch.

**Backend**: root directory `backend`, framework preset **Django**, with the Build, Output and
Install overrides left off. Vercel finds `manage.py`, installs `requirements.txt` and serves
`config.wsgi.application` as one function, so no config file is needed. Environment variables:

| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY` | long random string |
| `DJANGO_DEBUG` | `false` |
| `DJANGO_ALLOWED_HOSTS` | the backend's own host, without scheme: `spotter-assessment-ck7r.vercel.app` |
| `CORS_ALLOWED_ORIGINS` | the frontend origin, with scheme: `https://spotter-assessment-beta.vercel.app` |
| `HERE_API_KEY` | HERE key (only ever set here) |
| `DJANGO_SECURE_HSTS_SECONDS` | `31536000` |

**Frontend**: root directory `frontend`, preset Vite (build `npm run build`, output `dist`)
and `VITE_API_BASE_URL=https://spotter-assessment-ck7r.vercel.app` (scheme included, no
trailing slash or `/api`). Vite inlines it at build time, so redeploy after changing it. It is
public by design; nothing secret uses a `VITE_` prefix.

Environment variable changes apply only to new deployments, so redeploy after editing them.

Render's free tier was tried first and dropped. Open-Meteo rejected every forecast request from
Render's shared outbound IP with 429 (other apps had used up that IP's quota), while the
same requests from Vercel succeed.

## Rate limits and caching

- A 1,000-mile trip at 10-mile spacing is about 300 checkpoints across three routes. After
  rounding to 0.1° and removing duplicates this is ~100–150 weather points, sent as 2–3
  batched Open-Meteo requests. The corridor heatmap adds up to 250 more points.
- Forecasts are cached per location for the current UTC hour, place suggestions for 24 hours.
- Our API is throttled per IP: 30 plans/hour, 30 corridor requests/hour, 60 suggestions/minute.
- Open-Meteo's free tier limits requests per IP. Hosted platforms share outbound IPs between
  many apps, so a busy shared IP can still be refused; the API then answers
  `upstream_rate_limited` (503) and the cache reduces repeat calls.

## Limitations

- Mandatory driver rest breaks (hours-of-service) are not modelled; ETAs assume continuous
  driving.
- Forecasts are used up to 7 days ahead; later ETAs are Unknown.
- US and Canada only (place suggestions are limited to those countries).
- The heatmap uses square cells (up to 250 per trip), so it is coarser than a weather site.
- The cache and rate-limit counters are in memory, so each serverless instance keeps its own
  and a cold start begins empty.

## Attribution

- Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0)
- Routing and place search by [HERE](https://www.here.com/)
- Map tiles by [OpenFreeMap](https://openfreemap.org/), © [OpenMapTiles](https://www.openmaptiles.org/), data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors

## Project documents

- [docs/assignment.md](docs/assignment.md): the original brief
- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md): decisions, rules, API contract,
  commit plan and test specification
