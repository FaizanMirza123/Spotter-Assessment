# Implementation Plan: Truck Route Safety Planner

This plan is written for an **implementing agent**. Read it fully before the first commit.
Every interpretation, constant, endpoint, field name and file path is decided here. **Do not
invent anything that is not in this document.** If reality contradicts the plan (an external
API field is missing, a package API changed, a test cannot pass as specified), **stop and report
the discrepancy** instead of improvising.

The original assignment is in [`assignment.md`](./assignment.md) (moved there in commit C01).

---

## 1. What we are building (plain terms)

A truck driver enters **origin, destination, departure date/time, load weight** and a
**checkpoint spacing (10 / 25 / 50 mi)**. The app:

1. Gets 3 distinct **truck** routes from HERE Routing v8.
2. Places checkpoints along each route at the chosen spacing.
3. Computes the truck's **ETA at each checkpoint** from HERE's per-span drive durations.
4. Looks up the **forecast for that place at that ETA** (Open-Meteo).
5. Classifies wind / rain / snow into Low → No Travel, applies **load rules** to wind, takes
   the worst as the checkpoint risk.
6. Ranks routes: fewest No-Travel miles → fewest Severe miles → fewest High miles → lowest
   average risk → shortest time. Explains *why* the winner won.
7. Shows routes (risk-coloured), checkpoints, ETAs, summaries on a MapLibre map, plus a
   **0–48 h corridor weather heatmap** with a time slider that also moves a truck marker along
   each route.

Grading weights: 40 % logic correctness, 40 % map/heatmap smoothness, 15 % code quality,
5 % docs. Correctness and clarity beat extra features.

---

## 2. Guardrails (non-negotiable)

### 2.1 Code quality
- **No comments** unless they explain a non-obvious *why* (e.g. citing a boundary decision
  `D-07`). No docstrings that restate a function name. No commented-out code.
- No `TODO`, `FIXME`, `print`, `console.log`, `debugger`, `# type: ignore`, `// @ts-ignore`,
  `eslint-disable`, `noqa` unless the plan explicitly says so.
- **One concern per file.** A file holds one cohesive concept. Soft limit ~200 lines per file,
  ~40 lines per function. If a file grows past that, split by concept, not by arbitrary size.
- Pure functions wherever possible. No module-level mutable state except the Django cache.
- Names are full words (`distance_m`, `eta_utc`), units are **suffixed** on every numeric
  variable/field that has a unit: `_m`, `_mi`, `_s`, `_mph`, `_in_hr`, `_lb`, `_kg`, `_deg`.
- Python: type hints on every function signature, `from __future__ import annotations`,
  frozen `@dataclass(frozen=True, slots=True)` for domain value objects.
- TypeScript: `strict` stays on. No `any`. No non-null assertions (`!`) except on
  `document.getElementById('root')` in `main.tsx`.

### 2.2 Architecture (dependency direction is enforced)
```
api (Django/DRF views, serializers)  ──►  services (use cases)  ──►  domain (pure Python)
                                             │
                                             └──►  integrations (HERE, Open-Meteo, HTTP)  ──►  domain
```
- `domain/` imports **nothing** from Django, DRF, httpx, `integrations/`, `services/` or `api/`.
  The only third-party import allowed in `domain/` is `shapely`, and only in `domain/simplify.py`.
- `integrations/` convert raw JSON → domain objects **inside the integration module**. No raw
  provider JSON leaves an integration module.
- `services/` orchestrate; they never parse provider JSON and never build HTTP responses.
- `api/` views are thin: validate with serializer → call one service → serialize result.
- No `datetime.now()` / `timezone.now()` below the `api/` layer. Views pass `now_utc` down.
- Frontend: components never call `fetch`. Network only in `src/api/*`, consumed via hooks in
  `src/hooks/*`. Pure logic lives in `src/domain/*` and is unit-tested.

### 2.3 Secrets
- The **only** secret is `HERE_API_KEY`. It lives **only** in the backend environment.
- The frontend never talks to HERE or Open-Meteo directly. All third-party calls go through the
  Django API. Frontend env contains only `VITE_API_BASE_URL`.
- `.env` files are git-ignored; `.env.example` files are committed with empty values.
- HTTP error messages and logs must **redact** `apiKey=...` (httpx exceptions include the URL).
- Final commit verification greps the built frontend bundle for `apiKey` / `hereapi` (§11).

### 2.4 Data honesty
- **Nothing dummy.** No hard-coded routes, fake weather, seeded demo data, or placeholder UI.
- Unit tests use **recorded real responses** (fixtures captured with real API calls by
  `backend/scripts/record_fixtures.py`, §10.2.3). The recorded files contain no secrets (the
  recorder asserts this).
- Pure-function unit tests may use small hand-built inputs (e.g. a 3-vertex line) via
  `tests/builders.py`; those are test inputs, not app data. Anything that represents a provider
  or backend response must be recorded, never hand-written.
- Missing data is shown as **Unknown** (grey), never silently replaced with zero.

### 2.5 Workflow
- Implement commits **in order**. Each commit leaves the repo green: backend `ruff check`,
  `ruff format --check`, `pytest`; frontend `npm run lint`, `npm run build`, `npm test`.
- Commit messages use Conventional Commits exactly as listed in §9.
- Add only the dependencies listed in §3. Need another one? Stop and report.
- Tests: implement exactly the cases in §10 for the files a commit touches (boundaries, edge
  cases, contracts). No tests that restate constants, check exports, or test framework behaviour.

---

## 3. Tech stack (pinned)

### 3.1 Backend (Python ≥ 3.11; local machine has 3.11.9)
| Package | Version spec | Purpose |
|---|---|---|
| Django | `>=5.2,<5.3` (LTS) | web framework (django-cors-headers is not yet certified for 6.1) |
| djangorestframework | `>=3.16,<3.19` | serializers, views, throttling |
| django-cors-headers | `>=4.9,<5` | CORS for the SPA |
| django-environ | `>=0.14,<0.15` | env-based settings |
| httpx | `>=0.28,<0.30` | HTTP client |
| flexpolyline | `==0.1.0` | decode HERE Flexible Polyline |
| shapely | `>=2.1,<2.3` | line simplification only |
| **dev:** pytest `>=9,<10`, pytest-django `>=4.14,<5`, respx `>=0.23,<0.24`, ruff `>=0.17,<0.18` | | |

Files: `backend/requirements.txt`, `backend/requirements-dev.txt` (`-r requirements.txt` + dev).

### 3.2 Frontend (existing Vite 8 + React 19 + TS 6 scaffold)
| Package | Version spec | Purpose |
|---|---|---|
| maplibre-gl | `^6.22.0` | WebGL map |
| react-map-gl | `^8.1.3` | React bindings, import from `react-map-gl/maplibre` |
| @tanstack/react-query | `^5.108.0` | server state, request cancellation |
| **dev:** vitest `^5.1.2`, jsdom `^29.1.1` (31.x requires Node ≥ 22.22.2; 29.x supports the local Node 22.14), @testing-library/react `^16.3.3`, @testing-library/dom `^10.4.2`, @testing-library/user-event `^14.6.15`, @testing-library/jest-dom `^8.0.0` (its `/vitest` entry; peer `vitest >=5 <6`), @maplibre/maplibre-gl-style-spec `^27.0.0` (same major as maplibre-gl's own dependency; evaluates heatmap expressions in tests) | | unit + component tests (§10.3) |

Styling: **CSS Modules** (`*.module.css`) + `src/styles/tokens.css` (CSS variables). No UI kit.

### 3.3 External services
| Service | Used for | Key | Sign-up / docs |
|---|---|---|---|
| HERE Routing API v8 | truck routes, alternatives, spans | `HERE_API_KEY` | https://platform.here.com/sign-up · https://docs.here.com/routing/docs/routing-v8-truck-routing · OpenAPI: https://router.hereapi.com/v8/openapi |
| HERE Geocoding & Search v7 (Autosuggest) | origin/destination suggestions | same key | https://docs.here.com/geocoding-and-search/reference/get_autosuggest |
| Open-Meteo Forecast API | hourly wind, gusts, rain, showers, snowfall | none | https://open-meteo.com/en/docs · limits: https://open-meteo.com/en/terms |
| OpenFreeMap | vector basemap style | none | https://openfreemap.org/quick_start/ |

HERE API key steps (from HERE docs): sign in at platform.here.com → side menu **Access Manager**
→ **Apps** → **Register new app** → **Credentials** → **API Keys** → **Create API key**.

Open-Meteo free tier: < 600 calls/min, < 5,000/hour, < 10,000/day, non-commercial, **CC BY 4.0
attribution required**. A multi-location request counts **one call per location** (≤ 10
variables and ≤ 2 weeks each).

---

## 4. Decision log (every interpretation, fixed)

| ID | Topic | Decision |
|---|---|---|
| D-01 | Region | USA + Canada only. Imperial units in UI and API (mi, mph, in/hr, lb). |
| D-02 | Checkpoint spacing | User picks one of `10`, `25`, `50` mi. Default `25`. |
| D-03 | Wind metric | Classify on **gusts** (`wind_gusts_10m`). If gust is null but sustained is present, classify on sustained and set `wind_metric="sustained"`. Sustained is always displayed. |
| D-04 | Rain rate | `rain + showers` (in, preceding-hour sum ⇒ in/hr). `precipitation` is NOT used (it includes snow water equivalent). |
| D-05 | Snow rate | `snowfall` with `precipitation_unit=inch` ⇒ inches of snow per hour (verified live: unit `"inch"`). |
| D-06 | Hour matching | For a time `t` (UTC), use the hourly step whose timestamp is `ceil_to_hour(t)` (if `t` is exactly on the hour, use `t`). Open-Meteo precip & gust values are "preceding hour" aggregates, so the step ending at/after `t` covers `t`. |
| D-07 | Threshold boundaries | Lower bound inclusive, upper bound exclusive, except the Severe/No-Travel edge for rain and snow, where the table says "> 1.00" / "> 3.0" ⇒ 1.00 and 3.0 are **Severe**. Overlapping 0.25 (rain) is **High**. Full table §5.2. |
| D-08 | Load rules | Apply to the classified wind value (gust per D-03) only. §5.3. |
| D-09 | Checkpoint risk | `max(adjusted_wind_level, rain_level, snow_level)`. Any null variable ⇒ that variable's level is null; if **all** three are null ⇒ checkpoint level is `Unknown`. Otherwise max of the non-null levels. |
| D-10 | Checkpoint placement | At distances `0, I, 2I, …` along the route, plus the destination if `L − last > 0.1 mi`. |
| D-11 | Miles per checkpoint | Each checkpoint owns the stretch between the midpoints to its neighbours (first starts at 0, last ends at L). Sum of owned miles = route length exactly. |
| D-12 | Average risk | Distance-weighted mean of numeric level (Low 0 … No Travel 4) over **known** owned miles. All unknown ⇒ `null`, ranked as worst. |
| D-13 | Ranking | Lexicographic on: `no_travel_mi` ↑, `severe_mi` ↑, `high_mi` ↑, `average_risk` ↑, `duration_s` ↑, then HERE order. Miles compared rounded to 0.1, average to 0.01. No-Travel is added first because the brief omits it and it is strictly worse than Severe. |
| D-14 | Recommendation reason | Winner vs runner-up: name the first criterion that differs, with both values (§5.8). |
| D-15 | Three routes | `alternatives=3` from HERE, drop critical-notice routes, dedupe by overlap; if < 3 remain, add via-point detours (§5.9). If still < 3, return what exists plus a notice. Never fabricate. |
| D-16 | Truck weight sent to HERE | `vehicle[grossWeight]` = `vehicle[currentWeight]` = `round((load_lb + 35_000) / 2.20462262)` kg. `35,000 lb` = typical empty tractor-trailer tare (`TRACTOR_TRAILER_TARE_LB`). Documented in README. |
| D-17 | Load weight input | Integer `0 ≤ load_weight_lb ≤ 80_000`. |
| D-18 | Departure window | `now − 15 min ≤ departure ≤ now + 7 days`. Must include a timezone offset. The frontend sends the browser-local datetime converted to UTC ISO (`Z`). ETAs are displayed in the browser's timezone with a zone abbreviation. |
| D-19 | Forecast fetch window | Every Open-Meteo request uses `forecast_hours=240` (starts at the current hour, 10 days, counts as 1 call per location). ETAs outside the returned series ⇒ Unknown (`reason: "beyond_forecast"`). |
| D-20 | Weather location snapping | Coordinates are rounded to **0.1°** (≈ 11 km, comparable to model grid sizes 3–25 km) before fetching and caching. Checkpoint shows its true position; weather comes from the snapped point. |
| D-21 | Weather cache | Django cache (LocMem). Key `om:v1:{lat:.1f}:{lng:.1f}:{utc_hour_epoch}`; TTL 3600 s. The hour in the key forces a refresh every hour. |
| D-22 | Open-Meteo batching | ≤ 50 locations per request, ≤ 4 concurrent requests (`ThreadPoolExecutor`). |
| D-23 | Corridor grid | Cells whose centre is within **30 mi** of any route. Cell size = smallest of `[0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0]`° giving **≤ 250** cells. Cell centres are aligned to multiples of the cell size + size/2. |
| D-24 | Heatmap time axis | Slider `h ∈ [0, 48]` hours after departure, step 0.25 h. Frame for `h` = `ceil_to_hour(departure + h)`. 49 frames: `ceil_to_hour(departure) + k·1h`, `k = 0..48`. |
| D-25 | Heatmap layers | Default "Risk" (load-adjusted combined level, same rules as checkpoints). Toggle "Wind gust", "Rain", "Snow" (per-variable levels, wind **not** load-adjusted, legend says so). |
| D-26 | Truck marker | Position along each route at `departure + h`, linear between 1-mile position samples. Before 0 ⇒ origin; after arrival ⇒ destination with "Arrived" state. |
| D-27 | Checkpoints shown | Only for the **selected** route (default: recommended). Other routes drawn neutral grey; selected route drawn with risk-coloured segments. |
| D-28 | Throttling | DRF `ScopedRateThrottle`: `plan` 30/hour, `corridor` 30/hour, `suggest` 60/min per IP. |
| D-29 | No database | `DATABASES = {}`. No auth/admin/sessions apps. DRF auth classes empty. |
| D-30 | Hours-of-service | Mandatory driver rest breaks are **not** modelled; ETAs are continuous driving per HERE. Listed as a limitation in README. |
| D-31 | OpenAI | Not used. No requirement needs an LLM, and generated text would undermine deterministic, explainable recommendations. |
| D-32 | Repo layout | Rename `Spotter-Assessment/` → `frontend/`, `Spotter-Backend/` → `backend/`, `Prompt` → `docs/assignment.md`. |
| D-33 | API field casing | `snake_case` everywhere, including TS DTO types (no mapping layer). |
| D-34 | Hosting | Backend and frontend are two **Vercel Hobby** projects from the same repo and `main` branch: backend root `backend` with the Django preset (`https://spotter-assessment-ck7r.vercel.app`), frontend root `frontend` (`https://spotter-assessment-beta.vercel.app`). Render's free tier was tried first and dropped: Open-Meteo answered every forecast request from Render's shared outbound IP with 429 (other tenants had used up that IP's quota), while the same requests from Vercel succeed. |
| D-35 | Visual design | Follow the two most popular references for this niche (layout and interaction patterns only, no logos/branding): **Google Maps Directions** for the trip panel (408 px white left panel with shadow; origin hollow-circle / destination red-pin inputs joined by a dotted line; outlined fields; pill option chips; blue pill primary button; route cards with bold duration, grey distance, "via …" label, green "Recommended", blue left bar on the selected card; alternates drawn grey and clickable) and **Windy.com** for the weather map (bottom timeline bar with round play button, hour track with day labels and a time bubble above the thumb; layer picker on the right; colour-scale legend bottom-right). Light theme, Google palette (`#1a73e8` accent, `#202124` text, `#5f6368` secondary, `#dadce0` borders), system font stack starting with Roboto (no web-font download). Risk colours stay as §5.1. |

---

## 5. Domain rules (exact specification)

### 5.1 Risk levels
| Level | Ordinal | API value | Colour |
|---|---|---|---|
| Low | 0 | `"low"` | `#2e7d32` |
| Moderate | 1 | `"moderate"` | `#f9a825` |
| High | 2 | `"high"` | `#ef6c00` |
| Severe | 3 | `"severe"` | `#c62828` |
| No Travel | 4 | `"no_travel"` | `#6a1b9a` |
| Unknown | — | `"unknown"` | `#9e9e9e` |

### 5.2 Thresholds (g = gust mph, r = rain in/hr, s = snow in/hr)
| Level | Wind | Rain | Snow |
|---|---|---|---|
| Low | g < 25 | r < 0.10 | s < 0.5 |
| Moderate | 25 ≤ g < 35 | 0.10 ≤ r < 0.25 | 0.5 ≤ s < 1.0 |
| High | 35 ≤ g < 45 | 0.25 ≤ r < 0.50 | 1.0 ≤ s < 2.0 |
| Severe | 45 ≤ g < 55 | 0.50 ≤ r ≤ 1.00 | 2.0 ≤ s ≤ 3.0 |
| No Travel | g ≥ 55 | r > 1.00 | s > 3.0 |

Required boundary tests (input → level): wind 24.99→Low, 25→Moderate, 34.99→Moderate,
35→High, 44.99→High, 45→Severe, 54.99→Severe, 55→No Travel; rain 0.0999→Low, 0.10→Moderate,
0.25→High, 0.50→Severe, 1.00→Severe, 1.0001→No Travel; snow 0.49→Low, 0.5→Moderate,
1.0→High, 2.0→Severe, 3.0→Severe, 3.01→No Travel; `None`→`None` for each.

### 5.3 Load rules (W = load_weight_lb)
| Gust band | Condition | Result |
|---|---|---|
| g ≥ 55 | any W | No Travel |
| 45 ≤ g < 55 | W > 30,000 | No Travel (else Severe) |
| 35 ≤ g < 45 | W > 40,000 | Severe (else High) |
| g < 35 | any W | unchanged |

Required tests: (50, 30000)→Severe, (50, 30001)→No Travel, (40, 40000)→High,
(40, 40001)→Severe, (30, 80000)→Moderate, (60, 0)→No Travel. When a rule raises the level,
`load_rule_applied` is set to `"wind_45_54_over_30000_lb"` or `"wind_35_44_over_40000_lb"`.

`drivers`: tuple of variable names (`"wind"`, `"rain"`, `"snow"`) whose level equals the final
level (only when final level ≥ Moderate), used in the UI ("High: wind").

### 5.4 Checkpoints
- `L` = route length (m). `I` = interval (mi → m). Positions `d_k = k·I` for `k = 0..⌊L/I⌋`;
  append `L` if `L − d_last > 0.1 mi`.
- Owned interval: `start_0 = 0`, `end_last = L`, and for neighbours, boundary =
  `(d_{k} + d_{k+1}) / 2`.
- Each checkpoint: `index`, `distance_m`, `owned_start_m`, `owned_end_m`, `coordinate`,
  `eta_utc = departure_utc + time_at_distance(d_k)`.

### 5.5 Route timeline (ETA source of truth)
Built from HERE `sections[].polyline` + `sections[].spans[]` (`offset`, `length` m,
`duration` s):
1. Decode each section polyline (`flexpolyline.decode` → `(lat, lng)` tuples).
2. Concatenate sections; drop the first vertex of section `k>0` if it equals the last vertex of
   section `k−1`. Add `section[k].departure.time − section[k−1].arrival.time` (normally 0) to
   cumulative time at the join.
3. Span `j` covers vertices `offset_j … offset_{j+1}` (last span ends at the final vertex).
   Distribute `duration_j` across its vertex segments **proportionally to haversine segment
   length**. Zero-length span ⇒ all duration at its end vertex.
4. Arrays: `coordinates`, `cumulative_distance_m` (haversine), `cumulative_time_s`.
5. `time_at_distance(d)`: binary search + linear interpolation. `position_at_distance(d)`:
   same, linear in lat/lng. Clamp `d` to `[0, L]`.
6. Test: final `cumulative_time_s` equals Σ section `summary.duration` within 1 s on the
   recorded fixture.

### 5.6 Weather lookup
`WeatherSeries` per snapped location: `times_unix` (hourly) and arrays `wind_mph`, `gust_mph`,
`rain_in_hr` (= rain + showers; null if either is null), `snow_in_hr`.
`reading_at(series, t)`: index = `(ceil_to_hour(t) − times_unix[0]) / 3600`; out of range ⇒
`None` reading (Unknown, reason `"beyond_forecast"`).

### 5.7 Route summary
Sum owned miles per level → `no_travel_mi`, `severe_mi`, `high_mi`, `moderate_mi`, `low_mi`,
`unknown_mi`; `average_risk` (D-12); `max_level`.
**Risk segments**: for each checkpoint, the route sub-line over `[owned_start_m, owned_end_m]`
with its level → used for risk-coloured drawing.

### 5.8 Ranking & reason
Sort key per D-13. Reason templates (winner `W`, runner-up `R`; values formatted to 1 decimal
for miles, 2 for average, `Xh Ym` for durations):
- `"Fewest No-Travel miles: {W} vs {R} mi on {R.label}"`
- `"Fewest Severe miles: {W} vs {R} mi on {R.label}"`
- `"Fewest High miles: {W} vs {R} mi on {R.label}"`
- `"Lowest average risk: {W} vs {R} on {R.label}"` (a missing average is written `unknown`)
- `"Shortest travel time: {W} vs {R} on {R.label}"`
- All equal: `"Tied with {R.label} on every criterion; kept HERE's preferred route"`
- Only one route: `"Only available route"`
If the winner has `no_travel_mi > 0`, add notice
`"Every route has No-Travel conditions for this departure time. Consider a later departure."`

### 5.9 Three distinct routes
1. HERE call with `alternatives=3`. Drop any route with a section notice of
   `severity == "critical"` (record notice `"Skipped a HERE route that violates a truck restriction"`).
2. **Overlap**: sample each route every 0.5 mi; cell key = `(round(lat/0.01), round(lng/0.01))`.
   Dilate route A's cell set by its 8 neighbours. `overlap(B, A)` = share of B's cells in
   dilated A. B is a duplicate if `overlap(B, A) ≥ 0.9` for any kept A. Keep earlier routes.
3. Keep the first 3 distinct routes. If fewer than 3, try detours in this order until 3 or
   attempts exhausted: `(50 %, left)`, `(50 %, right)`, `(33 %, left)`, `(67 %, right)`.
   - Anchor = point on the **primary** route at that fraction of its length.
   - Bearing = initial bearing from the point at `fraction − 5 %` to `fraction + 5 %`.
   - Offset distance = `clamp(0.12 × primary_length, 8 mi, 100 mi)`; left = bearing − 90°,
     right = bearing + 90°; destination point via spherical formula.
   - HERE call with `via={lat},{lng}!passThrough=true`, `alternatives=0`.
   - Reject if length > 1.5 × primary length, has a critical notice, or is a duplicate.
4. If still < 3: notice `"Only 1 distinct truck route was found between these points."` (n = 1)
   or `"Only {n} distinct truck routes were found between these points."` (n = 2).
5. Route ids: `"route-1"`, `"route-2"`, `"route-3"` in final order (HERE routes first, then
   detours). Label: up to 2 `routeLabels[].name.value` joined by `" / "`, prefixed `"Via "`;
   no labels ⇒ `"Route {n}"`. `source`: `"here"` or `"detour"`.

### 5.10 Corridor grid
Sample all routes every 5 mi. For each candidate size (D-23), mark cells whose centre is within
30 mi (haversine) of any sample, scanning only the neighbouring cell window of each sample, and
always mark the cell that **contains** each sample (on grids coarser than ~0.6° every nearby
centre can be > 30 mi away, which would leave the route uncovered).
Choose the first size with ≤ 250 cells. Output sorted by `(lat, lng)`.

---

## 6. Final repository layout

```
/
├─ .editorconfig
├─ .gitignore
├─ README.md
├─ docs/
│  ├─ assignment.md
│  └─ IMPLEMENTATION_PLAN.md
├─ backend/
│  ├─ manage.py
│  ├─ requirements.txt
│  ├─ requirements-dev.txt
│  ├─ pyproject.toml              # ruff + pytest config only
│  ├─ .env.example
│  ├─ config/
│  │  ├─ __init__.py
│  │  ├─ settings.py
│  │  ├─ urls.py
│  │  └─ wsgi.py
│  ├─ domain/
│  │  ├─ __init__.py
│  │  ├─ units.py               # conversions, METERS_PER_MILE, LB_PER_KG, ceil_to_hour
│  │  ├─ geo.py                 # Coordinate, haversine, bearing, destination_point, cumulative distances, interpolation, slice_line
│  │  ├─ simplify.py            # shapely-based simplify_coordinates (only shapely user)
│  │  ├─ risk.py                # RiskLevel, thresholds, classify_*, apply_load_rules, RiskAssessment, assess_reading
│  │  ├─ weather.py             # WeatherSeries, WeatherReading, reading_at
│  │  ├─ timeline.py            # RouteTimeline, build_timeline, time_at_distance, position_at_distance, position_samples
│  │  ├─ routes.py              # RouteCandidate (source, labels, timeline, length, duration, notices)
│  │  ├─ checkpoints.py         # Checkpoint, place_checkpoints
│  │  ├─ summary.py             # RouteSummary, summarize, risk_segments
│  │  ├─ ranking.py             # rank_routes, recommendation_reason
│  │  ├─ similarity.py          # route_cells, overlap, is_duplicate
│  │  ├─ detours.py             # DetourCandidate, detour_points
│  │  └─ corridor.py            # CorridorGrid, build_corridor_grid
│  ├─ integrations/
│  │  ├─ __init__.py
│  │  ├─ errors.py              # UpstreamError, UpstreamRateLimited, UpstreamBadResponse, RouteNotFound
│  │  ├─ http.py                # shared httpx client factory, get_json with retry + key redaction
│  │  ├─ here_geocoding.py      # suggest_places
│  │  ├─ here_routing.py        # fetch_truck_routes, fetch_detour_route, parse_routes
│  │  └─ open_meteo.py          # fetch_series (batched, cached, snapped)
│  ├─ services/
│  │  ├─ __init__.py
│  │  ├─ route_options.py       # get_route_options (3 distinct routes)
│  │  ├─ trip_planner.py        # plan_trip use case → TripPlan
│  │  └─ corridor_weather.py    # corridor_weather use case → CorridorWeather
│  ├─ api/
│  │  ├─ __init__.py
│  │  ├─ apps.py
│  │  ├─ urls.py
│  │  ├─ exceptions.py          # DRF exception handler + error envelope
│  │  ├─ serializers/
│  │  │  ├─ __init__.py
│  │  │  ├─ geocoding.py
│  │  │  ├─ trips.py
│  │  │  └─ weather.py
│  │  └─ views/
│  │     ├─ __init__.py
│  │     ├─ health.py
│  │     ├─ geocoding.py
│  │     ├─ trips.py
│  │     └─ weather.py
│  ├─ scripts/
│  │  ├─ __init__.py
│  │  ├─ fixture_recorder.py    # captures httpx exchanges, writes fixtures, secret check
│  │  └─ record_fixtures.py     # one-off real API recorder for test fixtures (§10.2.3)
│  └─ tests/
│     ├─ settings.py            # test settings: env defaults, then config.settings (§10.2.1)
│     ├─ conftest.py            # network guard, cache reset, shared pytest fixtures (§10.2.2)
│     ├─ fixture_files.py       # load_fixture, recording metadata
│     ├─ recorded.py            # FakeRouting / serve_open_meteo built on recorded fixtures
│     ├─ builders.py            # tiny constructors for synthetic domain inputs
│     ├─ test_architecture.py   # enforces §2.2 import rules
│     ├─ fixtures/
│     │  ├─ recording.json      # metadata of the recording run (times, inputs)
│     │  ├─ here/               # recorded JSON
│     │  └─ open_meteo/         # recorded JSON
│     ├─ domain/
│     ├─ integrations/
│     ├─ services/
│     └─ api/
└─ frontend/
   ├─ index.html
   ├─ package.json
   ├─ vite.config.ts            # react plugin, /api dev proxy → http://localhost:8000, vitest config
   ├─ .env.example              # VITE_API_BASE_URL=
   └─ src/
      ├─ main.tsx
      ├─ test/
      │  ├─ setup.ts            # jest-dom matchers, cleanup, fetch reset
      │  ├─ renderWithQuery.tsx # render helper with a fresh QueryClient
      │  ├─ fetchStub.ts        # jsonResponse / errorResponse helpers for vi.stubGlobal('fetch')
      │  └─ fixtures/           # recorded backend responses (§10.3.3)
      ├─ app/
      │  ├─ App.tsx             # page composition + view state
      │  ├─ App.module.css
      │  └─ QueryProvider.tsx
      ├─ api/
      │  ├─ http.ts             # fetchJson, ApiError
      │  ├─ types.ts            # DTOs mirroring §7
      │  ├─ geocoding.ts
      │  ├─ trips.ts
      │  └─ weather.ts
      ├─ domain/
      │  ├─ risk.ts             # level metadata (label, colour, ordinal)
      │  ├─ format.ts           # miles, durations, local datetimes
      │  ├─ timeline.ts         # frameIndexAt, truckPositionAt
      │  ├─ heatmap.ts          # toHeatmapGeoJson, heatmapFillColor(variable, frame)
      │  └─ routeGeojson.ts     # routes/segments/checkpoints → GeoJSON, routeBounds
      ├─ hooks/
      │  ├─ useDebouncedValue.ts
      │  ├─ useLocationSuggestions.ts
      │  ├─ usePlanTrip.ts
      │  ├─ useCorridorWeather.ts
      │  └─ usePlayback.ts
      ├─ components/
      │  ├─ trip-form/          # TripForm, LocationInput, IntervalPicker (+ .module.css)
      │  ├─ routes/             # RouteList, RouteCard, RiskBar, RecommendationBanner
      │  ├─ map/                # TripMap, mapStyle.ts, RouteLayers, CheckpointLayer, CheckpointPopup (map wrapper), CheckpointDetails (pure DOM), HeatmapLayer, TruckLayer, MapLegend
      │  ├─ timeline/           # TimeSlider, HeatmapVariablePicker
      │  └─ feedback/           # ErrorMessage, LoadingOverlay
      └─ styles/
         ├─ tokens.css
         └─ global.css
```

---

## 7. API contract

All JSON is `snake_case`. Datetimes are ISO 8601 UTC with `Z`. Errors use one envelope:
```json
{ "error": { "code": "validation_error", "message": "Human readable", "details": { "field": ["msg"] } } }
```
| code | HTTP | When |
|---|---|---|
| `validation_error` | 400 | serializer failure (`details` = DRF errors) |
| `route_not_found` | 422 | HERE returned no usable route |
| `upstream_rate_limited` | 503 | HERE or Open-Meteo returned 429 |
| `upstream_unavailable` | 502 | timeout, 5xx, auth failure, malformed response |
| `throttled` | 429 | our own DRF throttle |

### 7.1 `GET /api/health`
`200 {"status": "ok"}`

### 7.2 `GET /api/geocode/suggest?q=<text>`
`q` trimmed, 3–120 chars. Response `200`:
```json
{ "suggestions": [ { "id": "here:af:street:…", "label": "Denver, CO, United States", "lat": 39.74, "lng": -104.99 } ] }
```
Max 6. Cached 24 h by lower-cased `q`.

### 7.3 `POST /api/trips/plan`
Request:
```json
{
  "origin": { "label": "Denver, CO, United States", "lat": 39.7392, "lng": -104.9903 },
  "destination": { "label": "Chicago, IL, United States", "lat": 41.8781, "lng": -87.6298 },
  "departure_time": "2026-12-13T15:00:00Z",
  "load_weight_lb": 42000,
  "checkpoint_interval_mi": 25
}
```
Validation: lat ∈ [-90, 90], lng ∈ [-180, 180], label 1–200 chars, D-17, D-18,
interval ∈ {10, 25, 50}, origin ≠ destination (> 1 mi apart).

Response `200`:
```json
{
  "departure_time": "2026-12-13T15:00:00Z",
  "load_weight_lb": 42000,
  "checkpoint_interval_mi": 25,
  "recommended_route_id": "route-2",
  "recommendation_reason": "Fewest Severe miles: 0.0 vs 37.5 mi on Via I-80",
  "notices": [],
  "routes": [
    {
      "id": "route-1",
      "label": "Via I-80 / I-76",
      "source": "here",
      "rank": 2,
      "distance_mi": 1003.4,
      "duration_s": 54120,
      "arrival_time": "2026-12-14T06:02:00Z",
      "geometry": { "type": "LineString", "coordinates": [[-104.99, 39.74]] },
      "risk_segments": [ { "level": "low", "start_mi": 0.0, "end_mi": 12.5, "coordinates": [[-104.99, 39.74]] } ],
      "position_samples": [[0, -104.99, 39.74]],
      "summary": {
        "no_travel_mi": 0.0, "severe_mi": 37.5, "high_mi": 50.0, "moderate_mi": 100.0,
        "low_mi": 815.9, "unknown_mi": 0.0, "average_risk": 0.31, "max_level": "severe"
      },
      "checkpoints": [
        {
          "index": 0,
          "distance_mi": 0.0,
          "owned_start_mi": 0.0,
          "owned_end_mi": 12.5,
          "lat": 39.7392, "lng": -104.9903,
          "eta": "2026-12-13T15:00:00Z",
          "forecast_time": "2026-12-13T15:00:00Z",
          "weather": { "wind_mph": 12.1, "gust_mph": 24.0, "rain_in_hr": 0.0, "snow_in_hr": 0.0 },
          "levels": { "wind": "low", "rain": "low", "snow": "low" },
          "wind_metric": "gust",
          "load_rule_applied": null,
          "risk_level": "low",
          "drivers": [],
          "unknown_reason": null
        }
      ]
    }
  ],
  "corridor": { "cell_size_deg": 0.25, "cells": [[-104.875, 39.625]] }
}
```
- `geometry` and `risk_segments[].coordinates` simplified with tolerance `0.0005°`.
- `position_samples`: `[seconds_since_departure, lng, lat]` every 1 mi + final point.
- `unknown_reason`: `null`, `"beyond_forecast"` (no forecast step for the ETA) or
  `"missing_data"` (a forecast step exists but wind, rain and snow are all null).
- `distance_mi` / `duration_s` come from the decoded timeline so they match the summed
  checkpoint miles exactly (HERE's own summary differs by < 0.5 %).
- Routes are returned in route-id order; `rank` is 1-based.

### 7.4 `POST /api/weather/corridor`
Request:
```json
{ "departure_time": "2026-12-13T15:00:00Z", "load_weight_lb": 42000, "cell_size_deg": 0.25, "cells": [[-104.875, 39.625]] }
```
Validation: D-17, D-18, `1 ≤ len(cells) ≤ 250`, valid lng/lat, `cell_size_deg` ∈ D-23 list.

Response `200`:
```json
{
  "frame_times": ["2026-12-13T15:00:00Z"],
  "cells": [
    { "lng": -104.875, "lat": 39.625,
      "risk": ["low"], "gust_mph": [24.0], "rain_in_hr": [0.0], "snow_in_hr": [0.0] }
  ]
}
```
Each array has exactly 49 entries (D-24). Values may be `null` / `"unknown"`.

---

## 8. Exact external requests

### 8.1 HERE truck routes
`GET https://router.hereapi.com/v8/routes`
| Param | Value |
|---|---|
| `transportMode` | `truck` |
| `origin` / `destination` | `{lat},{lng}` |
| `departureTime` | UTC RFC 3339, e.g. `2026-12-13T15:00:00Z` |
| `alternatives` | `3` (main call) / `0` (detour call) |
| `via` | detour only: `{lat},{lng}!passThrough=true` |
| `return` | `polyline,summary,routeLabels` |
| `spans` | `length,duration,maxSpeed` (HERE only splits spans where a requested *attribute* changes; with `length,duration` alone a route is a single span and every ETA would assume one flat average speed. `maxSpeed` splits at speed-limit changes: ~38 spans for Denver→Chicago, 12–75 mph, +5 KB; verified in C14) |
| `vehicle[grossWeight]`, `vehicle[currentWeight]` | kg per D-16 |
| `lang` | `en-US` |
| `apiKey` | `HERE_API_KEY` |

Fields consumed: `routes[].sections[].{departure.time, arrival.time, summary.length,
summary.duration, polyline, spans[].{offset,length,duration}, notices[].{code,title,severity}}`,
`routes[].routeLabels[].name.value`. Empty `routes` ⇒ `RouteNotFound` with the first notice title.
Note: `truck[...]` params are **deprecated**; use `vehicle[...]`.
If httpx's percent-encoding of `[`, `]`, `!` is rejected by HERE (verified in C14: it is
accepted), build the query string manually with those characters unescaped.

### 8.2 HERE autosuggest
`GET https://autosuggest.search.hereapi.com/v1/autosuggest`
`q`, `at=39.8283,-98.5795` (one of `at`/`in=circle`/`in=bbox` is required),
`in=countryCode:USA,CAN`, `limit=6`, `lang=en-US`, `apiKey`.
Keep items that have `position`; map `id`, `address.label` (fallback `title`), `position.lat/lng`.
If HERE rejects `at` combined with `in=countryCode` (verified while recording in C13: it is
accepted, HTTP 200), drop `in` and
filter results by `address.countryCode ∈ {"USA", "CAN"}`.

### 8.3 Open-Meteo
`GET https://api.open-meteo.com/v1/forecast`
`latitude=a,b,…`, `longitude=x,y,…`,
`hourly=wind_speed_10m,wind_gusts_10m,rain,showers,snowfall`, `wind_speed_unit=mph`,
`precipitation_unit=inch`, `timezone=GMT`, `timeformat=unixtime`, `forecast_hours=240`.
Response is a **list** for > 1 location, a single object for 1 location — normalise to a list.
Order matches the request order. Example verified live:
```
https://api.open-meteo.com/v1/forecast?latitude=39.74,41.88&longitude=-104.99,-87.63&hourly=wind_speed_10m,wind_gusts_10m,rain,showers,snowfall&wind_speed_unit=mph&precipitation_unit=inch&timezone=GMT&timeformat=unixtime&forecast_hours=3
```

### 8.4 HTTP policy (`integrations/http.py`)
- One module-level `httpx.Client` factory with `timeout=httpx.Timeout(10.0, connect=5.0)`.
- Retry once after 0.5 s on timeout / connect error / 5xx. No retry on 4xx.
- 429 ⇒ `UpstreamRateLimited(provider)`. 401/403/5xx/timeouts ⇒ `UpstreamError(provider)`.
  Non-JSON or schema mismatch ⇒ `UpstreamBadResponse(provider)`.
- Every exception message passes through `redact(url_or_text)` (in `integrations/errors.py`, so
  the error types can apply it themselves) which replaces
  `apiKey=[^&\s]+` with `apiKey=***`.

---

## 9. Commit plan (bottom-up)

Format per commit: **message**, scope, details, tests, verify.
**Tests:** each commit implements the §10 test cases for the files it creates or changes. The
short "Tests:" lines below are summaries; §10 is the source of truth for names, inputs and
expected values.
Backend verify = `cd backend; ruff check .; ruff format --check .; python -m pytest -q`.
Frontend verify = `cd frontend; npm run lint; npm run build; npm test`.

### Phase 0: Repository

**C01 `chore(repo): restructure into frontend and backend workspaces`**
- `git mv Spotter-Assessment frontend`, `git mv Spotter-Backend backend` (create `backend/`
  if empty), `git mv Prompt docs/assignment.md` (convert to Markdown headings/tables only; do
  not change wording).
- Root `.gitignore`: Python (`__pycache__/`, `.venv/`, `.pytest_cache/`, `.ruff_cache/`),
  Node (`node_modules/`, `dist/`), env (`.env`, `.env.*` but **not** `.env.example`), OS/IDE.
- Root `.editorconfig`: utf-8, LF, final newline, 2 spaces (ts/tsx/css/json/md), 4 spaces (py).
- Verify: `git status` shows renames; no files lost.

**C02 `chore(frontend): remove scaffold boilerplate and add vitest`**
- Delete `src/assets/*`, `public/icons.svg`, boilerplate in `App.tsx`, `App.css`, `index.css`.
- Create `src/styles/tokens.css` (colours from §5.1, spacing 4/8/12/16/24, radius, font stack,
  surface/text colours), `src/styles/global.css` (reset, `html, body, #root { height: 100% }`).
- `main.tsx` imports `global.css` and renders `<App />` which renders the app title only.
- `package.json`: add `"test": "vitest run"`; install the frontend dev test dependencies from
  §3.2 (all except `@maplibre/maplibre-gl-style-spec`, added in C23). `vite.config.ts`: import
  `defineConfig` from `vitest/config`; add the `test` block from §10.3.1 and
  `server.proxy: { '/api': 'http://localhost:8000' }`. Create `src/test/setup.ts` per §10.3.1
  (`renderWithQuery.tsx` and `fetchStub.ts` are created in C22, where react-query is installed
  and they are first used).
- `index.html` title: `Truck Route Safety Planner`.
- Verify: frontend verify (vitest exits 0 with "no test files" allowed via `--passWithNoTests`
  on this commit only; remove the flag in C23).

### Phase 1: Backend foundation

**C03 `chore(backend): scaffold Django API project without database`**
- `requirements*.txt` per §3.1. `pyproject.toml`: ruff (`line-length = 100`,
  `select = ["E","F","I","UP","B","SIM","DJ"]`), pytest per §10.2.1.
- `config/settings.py` via `environ.Env`: `DJANGO_SECRET_KEY` (required), `DJANGO_DEBUG`
  (default False), `DJANGO_ALLOWED_HOSTS` (list), `CORS_ALLOWED_ORIGINS` (list),
  `HERE_API_KEY` (required). `INSTALLED_APPS = ["corsheaders", "rest_framework", "api"]`.
  `MIDDLEWARE = [SecurityMiddleware, CorsMiddleware, GZipMiddleware, CommonMiddleware]`
  (Django keeps SecurityMiddleware first; django-cors-headers wants CorsMiddleware before any
  middleware that can generate responses).
  `DATABASES = {}`. Cache: `LocMemCache`. DRF: JSON renderer only, empty auth classes,
  `AllowAny`, `UNAUTHENTICATED_USER = None`, `EXCEPTION_HANDLER = "api.exceptions.handle_exception"`
  (create a minimal handler now, completed in C19), throttle rates per D-28.
  `LOGGING`: console handler, `INFO`.
- `config/urls.py` → `path("api/", include("api.urls"))`. `api/views/health.py` + route.
- `.env.example` with all variable names, empty values.
- `tests/settings.py`, `tests/conftest.py` (`http_mock`, `clear_cache`, `api_client`) per
  §10.2.1–10.2.2. `tests/test_architecture.py` per §10.2.4. Helpers are created with their first
  use: `tests/fixture_files.py` in C13, the `recording*` conftest fixtures and
  `tests/recorded.py` in C14, `tests/builders.py` in C05.
- Test: `GET /api/health` → 200 `{"status":"ok"}`; CORS cases in §10.2.4 `test_health.py`.
- Ref: https://django-environ.readthedocs.io/en/latest/ ·
  https://github.com/adamchainz/django-cors-headers ·
  https://www.django-rest-framework.org/api-guide/exceptions/#custom-exception-handling

### Phase 2: Domain (pure Python, fully unit-tested)

**C04 `feat(domain): add unit conversions and geodesic helpers`**
- `units.py`: `METERS_PER_MILE = 1609.344`, `LB_PER_KG = 2.20462262`,
  `meters_to_miles`, `miles_to_meters`, `lb_to_kg`, `ceil_to_hour(datetime) -> datetime`
  (UTC-aware only; raise `ValueError` on naive).
- `geo.py`: `Coordinate(lat, lng)`, `haversine_m(a, b)` (R = 6_371_008.8 m),
  `initial_bearing_deg(a, b)`, `destination_point(origin, bearing_deg, distance_m)`,
  `cumulative_distances_m(coords)`, `interpolate(coords, cum_m, d)`,
  `slice_line(coords, cum_m, start_m, end_m) -> tuple[Coordinate, ...]` (includes interpolated
  end points).
- `simplify.py`: `simplify_coordinates(coords, tolerance_deg=0.0005)` via
  `shapely.LineString(...).simplify(tolerance, preserve_topology=False)`; returns input
  unchanged if < 3 points.
- Tests: Denver→Chicago haversine = 1,477.7 km (± 0.1 km); `destination_point` round-trip with
  `haversine_m`; `ceil_to_hour` on exact hour and on :00:01; `slice_line` endpoints;
  interpolation clamps outside `[0, L]`.

**C05 `feat(domain): classify weather risk with load rules`**
- `risk.py`: `RiskLevel(IntEnum)` LOW..NO_TRAVEL; `api_value` property per §5.1;
  `classify_wind`, `classify_rain`, `classify_snow` (return `RiskLevel | None`);
  `apply_load_rules(wind_level, load_weight_lb) -> tuple[RiskLevel, str | None]` (takes the
  classified wind level: the 35–44 / 45–54 mph bands are exactly the High / Severe levels);
  `RiskAssessment` (`level`, `wind_level`, `rain_level`, `snow_level`, `wind_metric`,
  `load_rule_applied`, `drivers`); `assess_reading(reading, load_weight_lb) -> RiskAssessment`
  (needs `WeatherReading` → implement `weather.py` dataclasses in this commit too, without
  `reading_at`).
- Tests: every boundary in §5.2 and §5.3 (parametrised), D-09 null handling, `drivers`.

**C06 `feat(domain): build route timeline from HERE spans`**
- `weather.py`: add `WeatherSeries` and `reading_at` (D-06, §5.6).
- `timeline.py`: `SectionInput(coordinates, spans: tuple[SpanInput,...], departure_utc,
  arrival_utc)`, `SpanInput(offset, duration_s)`, `RouteTimeline(coordinates, cumulative_distance_m,
  cumulative_time_s)`, `build_timeline(sections)`, `time_at_distance`, `position_at_distance`,
  `position_samples(timeline, every_m) -> tuple[tuple[float, Coordinate], ...]` (includes final),
  `sample_coordinates(timeline, every_m)` (same distances, coordinates only; used by
  similarity and corridor). Sample distances are `k·every` while `k·every < L − 1 m`, then `L`
  (the 1 m tolerance stops float noise creating a near-duplicate final sample). A wait between
  sections is added to the times of every following vertex (the shared join vertex keeps the
  arrival time of the earlier section).
- Tests: synthetic 3-vertex line with 2 spans → exact proportional times; zero-length span;
  two sections joined without duplicate vertex; `reading_at` exact hour / :30 / beyond range.

**C07 `feat(domain): place checkpoints with owned distances`**
- `checkpoints.py`: `Checkpoint` and `place_checkpoints(timeline, interval_mi, departure_utc)`.
- Tests: L = 60 mi, I = 25 → positions 0/25/50/60, owned 0–12.5 / 12.5–37.5 / 37.5–55 /
  55–60, sum = L; L = 50.05 mi, I = 25 → no extra destination point (≤ 0.1 mi rule);
  L < I → checkpoints at 0 and L; ETAs come from `time_at_distance`.

**C08 `feat(domain): summarise route risk and build risk segments`**
- `routes.py`: `RouteCandidate(source, labels, timeline, length_m, duration_s, here_index)`.
- `summary.py`: `AssessedCheckpoint(checkpoint, reading, assessment, unknown_reason)`,
  `RouteSummary`, `summarize(assessed) -> RouteSummary`,
  `risk_segments(timeline, assessed) -> tuple[RiskSegment, ...]`.
- Tests: mixed levels → exact miles per level; unknowns excluded from average (D-12);
  all-unknown → `average_risk is None`, `max_level` unknown.

**C09 `feat(domain): rank routes and explain the recommendation`**
- `ranking.py`: `RankedRoute(route_key, label, summary, duration_s, here_order)`,
  `rank_routes(items) -> list[...]` (D-13 with rounding), `recommendation_reason(ranked)`
  (§5.8), `all_routes_no_travel_notice(ranked)`.
- Tests: one per criterion deciding (5), full tie → HERE order + tie message, single route,
  rounding (12.04 vs 12.01 severe miles tie → falls through to next criterion),
  `None` average ranks worst.

**C10 `feat(domain): detect duplicate routes and generate detour points`**
- `similarity.py`: `route_cells(timeline)`, `overlap(b_cells, a_cells_dilated)`,
  `is_duplicate(candidate, kept)`.
- `detours.py`: `DetourCandidate(fraction, side, via)`, `detour_points(primary_timeline)`
  (§5.9 order and offsets), `is_acceptable_detour_length(detour_length_m, primary_length_m)`
  (≤ 1.5×).
- Tests: identical lines → duplicate; parallel line 5 mi away → not duplicate; same road with
  sampling phase shift → duplicate; detour offset distance is clamped (short and long route);
  left/right are on opposite sides of the route bearing.

**C11 `feat(domain): build corridor grid around routes`**
- `corridor.py`: `CorridorGrid(cell_size_deg, centers)`, `build_corridor_grid(timelines)`.
- Tests: short route → 0.1° grid; very long route → grows until ≤ 250; every centre within
  30 mi of a route sample; centres aligned to `size·k + size/2`.

### Phase 3: Integrations

**C12 `feat(integrations): add resilient HTTP client with key redaction`**
- `errors.py`, `http.py` per §8.4.
- Tests (respx): retry on 502 then success; no retry on 400; 429 → `UpstreamRateLimited`;
  timeout message contains `apiKey=***` not the key.
- Ref: https://lundberg.github.io/respx/

**C13 `feat(integrations): add HERE autosuggest client`**
- Create `scripts/record_fixtures.py` with the `autosuggest` subcommand (§10.2.3) and run it.
  Confirm the `at` + `in` question in §8.2 and follow the stated fallback if needed.
- `here_geocoding.py`: `PlaceSuggestion(id, label, coordinate)`, `suggest_places(query, client, api_key)`.
- Tests: fixture → suggestions only with positions, labels from `address.label`; HTTP params
  exactly as §8.2.

**C14 `feat(integrations): add HERE truck routing client`**
- Add the `routes` subcommand to the recorder (§10.2.3) and run it. Also confirm §8.1 bracket
  encoding during this run.
- `here_routing.py`: `fetch_truck_routes(origin, destination, departure_utc, load_weight_lb, …)
  -> list[ParsedRoute]`, `fetch_detour_route(..., via) -> ParsedRoute | None`,
  `parse_routes(payload)`. `ParsedRoute(candidate: RouteCandidate, has_critical_notice: bool)`.
- Tests: fixture parses into timelines whose total time matches summaries (±1 s); labels
  extracted; critical-notice flag; empty `routes` → `RouteNotFound` with notice title;
  request params exactly as §8.1 (weight kg per D-16).

**C15 `feat(integrations): add batched, cached Open-Meteo client`**
- Add the `forecast` subcommand to the recorder (§10.2.3) and run it.
- `open_meteo.py`: `snap(coord) -> Coordinate` (D-20; round **half-up toward +∞**:
  `math.floor(x * 10 + 0.5) / 10`, not Python's banker's `round`), `fetch_series(coords, now_utc,
  client, cache) -> dict[Coordinate, WeatherSeries]` (keys = snapped coordinates), unique snapped
  coordinates **sorted by (lat, lng)** before chunking so requests are deterministic, chunking
  (D-22), caching (D-21), single-object normalisation.
- Tests: two-location fixture → two series with combined rain; 120 coords → 3 requests;
  second call served from cache (respx route called once); duplicate snapped coords requested
  once; `null` values preserved.

### Phase 4: Services

**C16 `feat(services): resolve three distinct truck route options`**
- `services/providers.py`: `RoutingProvider` (`fetch_truck_routes`, `fetch_detour_route`, client
  and key bound by the adapter) and `WeatherProvider` (`series_for(coordinates, now_utc)`, keyed
  by the **requested** coordinates) protocols. Adapters live next to their clients:
  `OpenMeteoWeather` (C17) and `HereRouting` (C20).
- `route_options.py`: `RouteOption(id, label, candidate)`,
  `RouteOptions(routes: tuple[RouteOption,...], notices: tuple[str,...])`,
  `get_route_options(origin, destination, departure_utc, load_weight_lb, routing) -> RouteOptions`.
  Detours are best-effort: an `UpstreamError` skips that detour, `UpstreamRateLimited` stops
  further detours. If every HERE route is restricted ⇒ `RouteNotFound`. A label already used by
  an earlier route gets ` (Route n)` appended.
- Tests: 3 distinct HERE routes → no detour calls; 1 critical + 1 duplicate → detours used in
  §5.9 order; detour longer than 1.5× rejected; still < 3 → notice text exact.

**C17 `feat(services): plan trip with checkpoint weather assessment`**
- `trip_planner.py`: `TripRequest`, `TripPlan`, `PlannedRoute`, `plan_trip(request, now_utc,
  routing, weather) -> TripPlan`: route options → checkpoints per route → **one** batched
  weather fetch for all checkpoints → assess → summarise → rank → corridor grid → position
  samples (1 mi) → simplified geometry/segments. `integrations/open_meteo.py` gains the
  `OpenMeteoWeather(client, cache)` adapter (`series_for`).
- Add the `trip` subcommand to the recorder (§10.2.3) and run it.
- Tests (fixtures + fixed `now_utc` matching recording time): every checkpoint has a reading
  or `beyond_forecast`; owned miles sum to route length; recommended route equals rank 1;
  weather fetched with deduplicated snapped coordinates in a single `fetch_series` call.

**C18 `feat(services): compute corridor weather frames`**
- `corridor_weather.py`: `CorridorRequest(departure_utc, load_weight_lb, cells)` (the cell size
  is validated by the API and not needed here), `CorridorCell`, `CorridorWeather(frame_times,
  cells)`, `frame_times(departure_utc)`,
  `corridor_weather(request, now_utc, weather)`: 49 frame times (D-24), per cell per frame:
  reading → combined level (load rules) + raw values.
- Extend the recorder's `trip` subcommand to also record the corridor map (§10.2.3) and re-run
  it (both maps must come from the same run so they share one `weather_recorded_at_utc`).
- Tests: 49 frames; frame 0 = `ceil_to_hour(departure)`; load weight changes risk for a
  45–54 mph gust cell; missing hour → `"unknown"`.

### Phase 5: HTTP API

**C19 `feat(api): add error envelope and place suggestions endpoint`**
- `exceptions.py`: map DRF `ValidationError`, `Throttled`, `RouteNotFound`,
  `UpstreamRateLimited`, `UpstreamError`, `UpstreamBadResponse` → §7 envelope; log upstream
  errors (redacted) at `WARNING`. Upstream failures return fixed friendly messages (never the
  upstream URL or text). Any other exception ⇒ `500 {"code": "internal_error"}` with a generic
  message (logged with traceback, never returned).
- Layout: `api/serializers/*` validate requests only; `api/presenters/*` build response JSON from
  domain/service results; `api/dependencies.py` holds the process-wide shared httpx client and
  builds the provider adapters.
- `serializers/geocoding.py`, `views/geocoding.py` (`throttle_scope = "suggest"`, 24 h cache),
  url `geocode/suggest`.
- Tests: `q` too short → 400 envelope; happy path with mocked integration; upstream 429 → 503.

**C20 `feat(api): add trip planning endpoint`**
- `serializers/fields.py`: `DepartureTimeField` (rejects naive datetimes, enforces D-18 against
  `context["now_utc"]`, returns UTC) and `load_weight_field()` (D-17), shared with C21.
- `serializers/trips.py`: request validation (§7.3) with `to_trip_request()`;
  `presenters/trip_plan.py` + `presenters/formatting.py` produce exactly the §7.3 shape (miles
  rounded to 0.1, average to 0.01, coordinates `[lng, lat]` rounded to 5 decimals, mph to 1 and
  inches to 3 decimals, seconds to integers).
- `views/trips.py` (`throttle_scope = "plan"`): reads `timezone.now()` once, builds dependencies
  via `api/dependencies.py` (`HereRouting` adapter added to `integrations/here_routing.py`) and
  calls `plan_trip`.
- Tests: each validation rule → 400 with field error; happy path (service patched with a
  `TripPlan` built from fixtures) → shape matches §7.3 keys exactly; `RouteNotFound` → 422.

**C21 `feat(api): add corridor weather endpoint`**
- `serializers/weather.py`, `views/weather.py` (`throttle_scope = "corridor"`), url
  `weather/corridor`.
- Tests: 251 cells → 400; bad `cell_size_deg` → 400; happy path → 49-length arrays.

### Phase 6: Frontend

**C22 `feat(frontend): add API client, DTO types and app shell`**
- Install `maplibre-gl`, `react-map-gl`, `@tanstack/react-query`. Create
  `src/test/renderWithQuery.tsx` and `src/test/fetchStub.ts` per §10.3.1.
- `api/http.ts`: `fetchJson<T>(path, init)` with base read **at call time** from
  `import.meta.env.VITE_API_BASE_URL ?? ''`, JSON headers, `AbortSignal` passthrough. Errors:
  fetch rejection → `ApiError('network_error')`; non-OK with §7 envelope →
  `ApiError(code, message, details, status)`; non-OK without envelope →
  `ApiError('unexpected_response', …, status)`; an `AbortError` is re-thrown unchanged.
- `api/types.ts`: DTOs exactly mirroring §7. `api/geocoding.ts`, `api/trips.ts`, `api/weather.ts`.
- `app/QueryProvider.tsx` (`retry: false` for mutations, `staleTime: 5 min` for suggestions).
- `app/App.tsx` layout per D-35: map fills the viewport; 408 px left panel; below 900 px the
  panel stacks above the map (max 55 vh). Placeholder-free: empty sections render nothing until
  data exists. `src/vite-env.d.ts` types `VITE_API_BASE_URL`.
- `.env.example`: `VITE_API_BASE_URL=`.
- `eslint.config.js`: `no-restricted-globals` for `fetch` in `src/components/**` and `src/hooks/**`.
- Record frontend fixtures from the local backend (§10.3.3).
- Ref: https://tanstack.com/query/latest/docs/framework/react/overview

**C23 `feat(frontend): add risk, formatting and timeline domain utilities`**
- `domain/risk.ts`, `domain/format.ts` (`formatMiles` via `Intl.NumberFormat('en-US')`,
  `formatDuration` → `"14h 02m"` (nearest minute), `formatOffset(hours)` → `"+1h 15m"`,
  `formatLocalDateTime` / `formatClock` / `formatDay` with explicit `Intl.DateTimeFormat`
  components (`weekday`, `month`, `day`, `hour`, `minute`, `timeZoneName: 'short'`);
  `dateStyle`/`timeStyle` cannot be combined with `timeZoneName` and throw a `TypeError`), `domain/timeline.ts`
  (`frameIndexAt(frameTimesMs, timeMs)` per D-24, `truckPositionAt(samples, secondsSinceDeparture)`
  per D-26 using binary search), `domain/heatmap.ts` (`toHeatmapGeoJson(cells, cellSizeDeg)`
  building square polygons with flat properties `r0..r48`, `g0..g48`, `p0..p48`, `s0..s48`;
  `heatmapFillColor(variable, frame)` returning a MapLibre expression: `match` on `r{f}` for
  risk, and `case` expressions on `g{f}`/`p{f}`/`s{f}` that mirror the §5.2 comparisons exactly
  (not `step`: it is lower-inclusive at every stop, so it cannot express "rain = 1.00 is
  Severe"); null → transparent via `coalesce`), `domain/routeGeojson.ts`.
- Flat keys are required because MapLibre/geojson-vt stringifies nested array properties.
- Tests: `frameIndexAt` exact hour / mid-hour / past end; `truckPositionAt` before start,
  between samples, after arrival; `heatmapFillColor` boundary values from §5.2 (install
  `@maplibre/maplibre-gl-style-spec` as a dev dependency and evaluate with its
  `expression.createExpression`); `formatDuration`.
- Remove `--passWithNoTests`.
- Ref: https://maplibre.org/maplibre-style-spec/expressions/

**C24 `feat(frontend): add trip form with location autosuggest`**
- `hooks/useDebouncedValue.ts` (250 ms), `hooks/useLocationSuggestions.ts` (query enabled when
  ≥ 3 chars, uses react-query `signal` to cancel stale requests).
- `LocationInput`: combobox ARIA pattern (`role="combobox"`, `aria-expanded`,
  `aria-activedescendant`, listbox options), ↑/↓/Enter/Escape. Typing after a selection clears it.
- `IntervalPicker`: segmented radio group 10 / 25 / 50, default 25.
- `TripForm` (D-35 Google Directions style): origin, destination, `datetime-local` (default = next
  full local hour), load (number, step 1000, 0–80,000, starts empty), interval; inline
  validation mirroring backend; submit disabled while pending (button text `"Planning…"`). The
  form is presentational (`pending`, `onSubmit(request)` props); `App` wires it to `usePlanTrip`
  (react-query mutation). Validation and request building live in `domain/tripValidation.ts`
  (distance check via `domain/geo.ts`). Empty/invalid departure ⇒
  `"Enter a departure date and time"`. Inline SVG icons live in `components/icons/Icons.tsx`.
  Exact validation messages: `"Pick a suggestion from the list"`,
  `"Load must be between 0 and 80,000 lb"`,
  `"Departure can't be more than 15 minutes in the past"`,
  `"Departure must be within the next 7 days"`,
  `"Origin and destination must be different places"`.

**C25 `feat(frontend): render base map`**
- `components/map/mapStyle.ts`: `OPENFREEMAP_STYLE = 'https://tiles.openfreemap.org/styles/positron'`
  (low-saturation basemap so risk colours dominate), layer id constants.
- `TripMap`: `react-map-gl/maplibre` `<Map>` created once, initial view CONUS
  (`longitude -98.58, latitude 39.83, zoom 3.6`), `NavigationControl`, `AttributionControl`
  with `customAttribution="Weather data by Open-Meteo.com (CC BY 4.0) · Routing © HERE"`.
  On new plan: `fitBounds(routeBounds, { padding: 60, duration: 800 })`.
  Find first `symbol` layer id after `onLoad` to use as `beforeId` for data layers (keeps labels on top).
- Worker setup (needed: Vite reported "Worker failed to load"): `components/map/mapLibrary.ts`
  imports the worker URL (`maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url`) and exports a
  lazy `import('maplibre-gl')` promise that calls `setWorkerUrl`; it is passed to `<Map mapLib>`
  so MapLibre stays in its own lazily loaded chunk (a static `setWorkerUrl` import would pull
  ~1.1 MB into the initial bundle). `build.chunkSizeWarningLimit = 1200` because that chunk alone
  is ~1.1 MB. Fit padding leaves room for the D-35 bottom timeline bar.
- Ref: https://visgl.github.io/react-map-gl/docs/get-started · https://openfreemap.org/quick_start/

**C26 `feat(frontend): show route options and recommendation`**
- `RouteLayers`: unselected routes → grey line with white casing; selected → `risk_segments`
  coloured by level, width 6. `interactiveLayerIds` for click-to-select; pointer cursor on hover.
- `RouteList` / `RouteCard` (memoised): label, rank, distance, duration, arrival (local),
  `RiskBar` (stacked bar of miles per level, widths ∝ miles, accessible text alternative),
  average risk; selected card highlighted; clicking selects route.
- `RecommendationBanner`: recommended label + `recommendation_reason` + `notices`.
- `EndpointMarkers` (D-35): Google-style origin ring and red destination pin (`<Marker>`, two DOM
  nodes only).
- Default selection = `recommended_route_id`. The selection is stored together with the plan
  object it belongs to, so a new plan falls back to its recommendation without an effect.

**C27 `feat(frontend): show checkpoints with weather popups`**
- `CheckpointLayer`: GeoJSON `circle` layer (not DOM markers), radius 5 (7 on hover via
  feature-state), colour by `risk_level`, white stroke; selected route only (D-27).
- `CheckpointDetails` (pure DOM, testable in jsdom): ETA (local), mile marker, gust / sustained
  mph, rain in/hr, snow in/hr, per-variable levels, final level, `load_rule_applied` text
  (`"Load > 30,000 lb raises 45–54 mph gusts to No Travel"` /
  `"Load > 40,000 lb raises 35–44 mph gusts to Severe"`), `wind_metric === 'sustained'` →
  `"(sustained; gust unavailable)"`, `unknown_reason === 'beyond_forecast'` →
  `"Forecast not available this far ahead"`.
- `CheckpointPopup`: react-map-gl `<Popup>` wrapper that renders `CheckpointDetails`; the open
  popup is stored with its plan and route id, so it disappears when either changes.
  `unknown_reason === 'missing_data'` → `"Forecast data missing for this hour"`. Hover enlarging
  uses `hooks/useFeatureHover.ts` (feature-state on the source promoted by `index`).

**C28 `feat(frontend): add corridor weather heatmap`**
- `useCorridorWeather`: fires after a plan succeeds with `plan.corridor`, keyed by plan
  departure + load + cells hash; `staleTime: Infinity`.
- `HeatmapLayer`: `useMemo` GeoJSON built **once per corridor response**. `fill` layer, opacity
  0.45, `fill-color` = `heatmapFillColor(variable, frame)`, inserted with `beforeId` below route
  layers. Changing the frame or variable must change **only** the paint property (react-map-gl
  diffs it into `setPaintProperty`); the source data must not be re-sent.
- `HeatmapVariablePicker` (Risk / Wind gust / Rain / Snow; D-35 Windy-style menu top-right of the
  map) and `MapLegend` (colour-scale bar bottom-left; labels from `domain/legend.ts` mirroring
  the assignment table; wind legend states "not load-adjusted"; risk legend names the load).
- Heatmap loading/error state shown as a small `MapStatus` pill at the top centre of the map,
  never blocking routes. `useCorridorWeather` uses react-query `skipToken` until a plan exists.
- The heatmap `<Layer>` uses `beforeId = route-alternates-casing` so it always sits beneath the
  routes even though it mounts after them (verified: layer index directly below the casing).
- Ref: https://maplibre.org/maplibre-gl-js/docs/API/classes/Map/#setpaintproperty

**C29 `feat(frontend): add forecast time slider with moving trucks`**
- `TimeSlider` (D-35 Windy-style bottom bar): range 0–48 h, step 0.25, round play/pause button
  (`aria-pressed`), hour track with local day labels, and a bubble above the thumb showing the
  actual time (`departure + h`) plus `+Xh Ym · forecast <covering hour>` (D-24). Keyboard:
  arrows ±15 min, PageUp/PageDown ±6 h, Home/End; handled in `onKeyDown` so behaviour does not
  depend on the browser's native range stepping.
- `usePlayback`: `requestAnimationFrame` loop, 1 simulated hour per 0.5 s, stops at 48; pressing
  play at 48 h restarts from 0. `App` resets playback in its submit handler (no effect).
- `TruckLayer`: one `symbol`/`circle` feature per route at `truckPositionAt`; selected route
  truck emphasised; tooltip "Arrived" after arrival.
- Performance rules: slider state lives in `App`; `RouteList`, `RouteLayers`, `CheckpointLayer`
  are `memo` and receive no slider props; only `HeatmapLayer` (paint) and `TruckLayer` (3-point
  source) update per tick. Measured in C29 (Denver→Chicago, 220 cells): over 12 simulated hours
  of playback the heatmap source `setData` ran **0** times and its paint changed 13 times (once
  per hour boundary); steady playback and slider dragging produced **no** long tasks > 50 ms.
- Overlay layout: timeline along the map bottom; legend above it on the left; MapLibre bottom
  controls raised above it. Below 900 px the layer menu becomes icon-only and the legend hides.

**C30 `feat(frontend): polish loading, errors, empty states and accessibility`**
- `LoadingOverlay` during planning (Google-style indeterminate progress bar under the form);
  `ErrorMessage` maps `ApiError.code` → friendly text via the pure `domain/apiErrorText.ts`
  (`route_not_found` also shows HERE's own explanation; validation errors list each field
  message with a readable field name). A one-line panel subtitle explains the app before the
  first search.
  (`route_not_found`, `upstream_rate_limited` "Weather/route provider is busy; retry in a
  minute", `upstream_unavailable`, `throttled`, `network_error`, `unexpected_response`,
  `validation_error` field messages).
- `aria-live="polite"` for status; visible focus styles; colour is never the only signal
  (levels also written as text).

### Phase 7: Documentation & delivery

**C31 `docs: write README`**
Sections: Overview · Live demo link (fill after deploy) · Screenshots · Architecture (Mermaid
diagram of §2.2) · How it works (ETA, sampling, risk, ranking) · **Interpretations table**
(copy D-03 … D-30) · Risk rules table (§5.2/5.3) · API reference (§7) · Local setup (backend
venv + `.env`, frontend `npm i`, run both) · Testing · Rate limits & caching math (e.g. 1,000-mi
trip at 10 mi spacing ≈ 3×100 checkpoints + ≤ 250 corridor cells, snapped and cached) ·
Limitations (HOS breaks D-30, 7-day horizon, Open-Meteo shared-IP limits on PaaS, US/CA only)
· Attribution (Open-Meteo CC BY 4.0, OpenStreetMap/OpenMapTiles/OpenFreeMap, HERE).

**C32 `chore(deploy): add hosting configuration`** (D-34; committed before C31 so the README
can carry the real service URL)
Production settings via env only; frontend `VITE_API_BASE_URL` set at build time; CORS origin =
deployed frontend URL. Note in README that Open-Meteo rate-limits per IP and hosted IPs are
shared (Open-Meteo terms), which the cache mitigates.
- `settings.py`: `SECURE_PROXY_SSL_HEADER`; `SECURE_HSTS_SECONDS` from env;
  `XFrameOptionsMiddleware`; `security.W003` (no cookies → no CSRF) and `security.W008` (the
  hosting edge redirects to HTTPS) silenced with the reason beside them.
- Frontend `useBackendWarmup` pings `/api/health` on page load so a cold backend starts while
  the user fills in the form.
- C32 first targeted Render (`render.yaml`, `gunicorn.conf.py`, `RENDER_EXTERNAL_HOSTNAME`).
  After the Open-Meteo 429s described in D-34, **C33 `chore(deploy): move backend hosting to
  Vercel`** removed that Render-only config and the `gunicorn` dependency. Vercel's Django
  preset needs no config file: it installs `requirements.txt` and serves
  `WSGI_APPLICATION` as one function.
- Backend Vercel project settings: root `backend`, preset Django, build/output/install
  overrides off; env `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`,
  `DJANGO_ALLOWED_HOSTS=spotter-assessment-ck7r.vercel.app` (host only),
  `CORS_ALLOWED_ORIGINS=https://spotter-assessment-beta.vercel.app` (full origin),
  `HERE_API_KEY`, `DJANGO_SECURE_HSTS_SECONDS=31536000`.
- Frontend Vercel project: root `frontend`, env
  `VITE_API_BASE_URL=https://spotter-assessment-ck7r.vercel.app` (scheme included, no trailing
  slash or `/api`; public by design, marked Config).
- **C34 `docs: document Vercel deployment`** updates README and this plan.

---

## 10. Test specification

### 10.1 Principles
- Test **behaviour, boundaries and contracts**. Do not test constants, re-exports, type
  hierarchies, trivial getters or framework behaviour. No snapshot tests.
- Names: Python `test_<unit>_<expected_behaviour>`; TS `it('<does something> when <condition>')`.
- **Deterministic:** no wall clock. Backend uses `recorded_now_utc` / explicit datetimes;
  frontend uses `vi.useFakeTimers()` + `vi.setSystemTime(...)`. No real network: backend has an
  autouse respx guard; frontend stubs `fetch`.
- Threshold tables are **parametrised** (`pytest.mark.parametrize` / `it.each`) with one row
  per boundary.
- Float comparisons always state their tolerance (`pytest.approx(x, abs=…)`, `toBeCloseTo(x, digits)`).
- Inputs: provider/backend responses come only from **recorded fixtures**; pure-function inputs
  may be built with `tests/builders.py`. A test may copy a recorded payload and change **one**
  field to create an edge case (for example, inject `severity: "critical"`), and must say which
  field in the test name.
- One behaviour per test. Arrange → act → assert, no logic (loops/ifs) in assertions except
  "for every item" checks over fixture data.

### 10.2 Backend

#### 10.2.1 Tooling
`backend/pyproject.toml`:
```toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "tests.settings"
testpaths = ["tests"]
addopts = "-ra --strict-markers"
```
`backend/tests/settings.py` (pytest-django imports settings **before** any conftest runs, so
env defaults must live here):
```python
import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-key")
os.environ.setdefault("HERE_API_KEY", "test-here-key")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:5173")

from config.settings import *  # noqa: E402, F403
```
This is the **only** permitted `noqa` in the codebase.

#### 10.2.2 Shared test infrastructure
`tests/conftest.py` fixtures:
| Fixture | Scope / autouse | Behaviour |
|---|---|---|
| `http_mock` | function, **autouse** | `with respx.mock(assert_all_mocked=True, assert_all_called=False) as router: yield router`. Any unmocked httpx request fails the test. |
| `clear_cache` | function, **autouse** | `django.core.cache.cache.clear()` before each test (also resets DRF throttle counters). |
| `no_retry_delay` | function, **autouse** | sets `integrations.http.RETRY_DELAY_S` to 0 so retry tests are instant |
| `api_client` | function | `rest_framework.test.APIClient()` |
| `recording` | session (added in C14) | parsed `tests/fixtures/recording.json` |
| `recorded_now_utc` | session (added in C17, when `weather_recorded_at_utc` is first recorded) | `recording["weather_recorded_at_utc"]` as aware datetime |
| `recorded_departure_utc` | session (added in C14) | `recording["departure_utc"]` as aware datetime |

`tests/fixture_files.py` (added in C13): `load_fixture(relative_path: str) -> Any` (reads
`tests/fixtures/<relative_path>` as JSON), `recorded_response(record) -> httpx.Response` (builds a
response from a recorded `{status_code, body}`; used for HERE and Open-Meteo records).

`tests/recorded.py` (grows with the commits that need it; created in C16, its first user):
- C16: `parsed_recorded_routes() -> list[ParsedRoute]`, `parsed_recorded_detours() ->
  list[ParsedRoute | None]` (recorded §5.9 order), `recorded_main_body()` /
  `recorded_detour_body(i)` (deep copies for one-field edits),
  `FakeRouting(main, detours)` answering detour calls in call order and recording
  `.calls` / `.detour_vias`.
- C17: `serve_open_meteo(router, mapping)` registers a respx side effect on
  `https://api.open-meteo.com/v1/forecast` that answers from a recorded map keyed by
  `"{latitude param}|{longitude param}"` and fails the test on unknown keys.
- C20: `serve_here(router)` serves the recorded main and detour HERE payloads (detours matched by
  the `via` param).

`tests/builders.py` (synthetic pure inputs only):
`line_along_equator(length_mi, vertices)`, `line_northbound(start, length_mi, vertices)`,
`constant_speed_timeline(coords, speed_mph)`, `reading(gust=None, wind=None, rain=None,
snow=None, at=...)`, `assessed(level, owned_mi)`, `ranked(label, no_travel=0, severe=0, high=0,
average=0.0, duration_s=0, here_order=0)`.

#### 10.2.3 Fixture recorder (`backend/scripts/record_fixtures.py`)
Run from `backend/` with a real key in `.env`: `python -m scripts.record_fixtures <subcommand>`.
Capture and writing live in `scripts/fixture_recorder.py` (`ExchangeRecorder`, `FixtureWriter`);
`scripts/record_fixtures.py` holds only the subcommands.
It uses the **production integration code** (httpx `event_hooks` capture every request and
response), writes HERE fixtures pretty-printed (2-space indent, sorted keys) and Open-Meteo maps
compact (single line, sorted keys; they are bulk numbers and ~3× smaller), removes `apiKey`
from stored request params, and finally **asserts the key string does not appear in any written
file**.

Recorded HERE file shape: `{"request": {"path": str, "params": {...}}, "status_code": int, "body": {...}}`.
Recorded Open-Meteo map shape: `{"<latitude>|<longitude>": {"status_code": int, "body": ...}}`.

| Subcommand (added in) | Writes |
|---|---|
| `autosuggest` (C13) | `here/autosuggest_denver.json` (`q=Denver`, §8.2) |
| `routes` (C14) | `recording.json` (`routes_recorded_at_utc`, `departure_utc` = tomorrow 15:00:00Z, origin Denver `39.7392,-104.9903`, destination Chicago `41.8781,-87.6298`, `load_weight_lb` 42000); `here/routes_denver_chicago.json` (§8.1 main call); `here/detours_denver_chicago.json` = list of `{fraction, side, via, record}` for **all 4** `detour_points(primary)` candidates; `here/routes_no_match.json` (origin `30.0,-140.0`, Pacific Ocean, destination Chicago). If HERE answers the no-match call with an HTTP error instead of an empty `routes` list, stop and report. |
| `forecast` (C15) | `open_meteo/forecast_two_locations.json` (`39.7,-105.0` and `41.9,-87.6`, `forecast_hours=240`); `open_meteo/forecast_single_location.json` (`39.7,-105.0`) |
| `trip` (C17, extended in C18) | Runs `plan_trip` (interval 25 mi) with `FakeRouting` over the recorded HERE data and the **real** Open-Meteo client → `open_meteo/trip_denver_chicago.json`. C18: then clears the cache, runs `corridor_weather` for the **first 50** corridor cells (one batch; keeps the fixture ~400 KB) → `open_meteo/corridor_denver_chicago.json`. Updates `recording.json` with `weather_recorded_at_utc`, `corridor_cell_size_deg` and those `corridor_cells` (`[lng, lat]`). |
| `all` | runs every subcommand in order |

README "Testing" documents how to re-record and that re-recording changes expected data, so
tests assert **invariants** over fixtures, not specific weather values.

#### 10.2.4 Backend test catalogue

**`tests/test_architecture.py`** (C03; parses source with `ast`, no imports executed)
- `test_domain_imports_only_stdlib_and_domain`: allowed = `sys.stdlib_module_names`,
  `__future__`, `domain`; `shapely` allowed only in `domain/simplify.py`.
- `test_integrations_do_not_import_services_or_api`
- `test_services_do_not_import_api_drf_or_django_http`: forbidden `api`, `rest_framework`,
  `django.http`.
- `test_no_wall_clock_below_api`: source of `domain/`, `integrations/`, `services/` contains
  none of `datetime.now(`, `datetime.utcnow(`, `timezone.now(`, `time.time(`.

**`tests/api/test_health.py`** (C03)
- `test_health_returns_ok` → 200 `{"status": "ok"}`
- `test_cors_preflight_allows_configured_origin`: `OPTIONS /api/trips/plan`, `Origin:
  http://localhost:5173`, `Access-Control-Request-Method: POST` → header
  `access-control-allow-origin == "http://localhost:5173"`.
- `test_cors_preflight_ignores_unknown_origin`: `Origin: https://evil.example` → header absent.

**`tests/domain/test_units.py`** (C04)
- `test_ceil_to_hour_keeps_exact_hour`: `15:00:00Z` → `15:00:00Z`
- `test_ceil_to_hour_rounds_partial_hour_up`: `15:00:01Z` → `16:00Z`; `23:30Z` → next day `00:00Z`
- `test_ceil_to_hour_rejects_naive_datetime` → `ValueError`
- `test_lb_to_kg_for_d16_example`: `round(lb_to_kg(42_000 + 35_000)) == 34_927`

**`tests/domain/test_geo.py`** (C04)
- `test_haversine_denver_to_chicago`: `1_477_706 m ± 100`
- `test_initial_bearing_due_east_on_equator`: `(0,0)→(0,1)` = `90.0 ± 1e-9`
- `test_destination_point_round_trip`: from Denver, bearing 73°, 100 km → haversine back
  `100_000 ± 0.5 m`, bearing back to the new point `73 ± 0.01`.
- `test_cumulative_distances_start_at_zero_and_increase`
- `test_interpolate_midpoint_of_segment`: `(0,0)–(0,1)` at half length → `(0, 0.5) ± 1e-9`
- `test_interpolate_clamps_outside_route`: `d = -5` → first vertex; `d = L + 5` → last
- `test_slice_line_adds_interpolated_endpoints`: line `(0,0),(0,1),(0,2)`, slice 25 %–75 % →
  `[(0,0.5), (0,1), (0,1.5)]` (± 1e-9)
- `test_slice_line_inside_one_segment_has_two_points`

**`tests/domain/test_simplify.py`** (C04)
- `test_simplify_drops_collinear_vertices`: `(0,0),(0,0.5),(0,1)` → endpoints only
- `test_simplify_keeps_lines_shorter_than_three_points`
- `test_simplify_keeps_real_corner`: `(0,0),(0,1),(1,1)` → 3 points

**`tests/domain/test_risk.py`** (C05)
- `test_classify_wind_boundaries`, `test_classify_rain_boundaries`,
  `test_classify_snow_boundaries`: parametrised with every row from §5.2's required list.
- `test_classify_missing_value_returns_none` (parametrised over the three classifiers)
- `test_apply_load_rules` parametrised over `(gust, load)` (the gust is classified first):
  `(50, 30_000) → SEVERE, None`;
  `(50, 30_001) → NO_TRAVEL, "wind_45_54_over_30000_lb"`; `(40, 40_000) → HIGH, None`;
  `(40, 40_001) → SEVERE, "wind_35_44_over_40000_lb"`; `(30, 80_000) → MODERATE, None`;
  `(60, 0) → NO_TRAVEL, None`.
- `test_assess_reading_takes_worst_variable`: gust 30, rain 0.30, snow 0 → HIGH, drivers `("rain",)`
- `test_assess_reading_lists_every_tied_driver`: gust 40, rain 0.30 → HIGH, drivers `("wind", "rain")`
- `test_assess_reading_low_has_no_drivers`
- `test_assess_reading_uses_sustained_wind_when_gust_missing`: gust None, wind 36 → wind HIGH,
  `wind_metric == "sustained"`
- `test_assess_reading_ignores_missing_variables`: rain None, gust 10, snow 1.2 → HIGH
- `test_assess_reading_all_missing_is_unknown`: `level is None`
- `test_assess_reading_applies_load_rule`: gust 50, 35,000 lb → NO_TRAVEL,
  `load_rule_applied == "wind_45_54_over_30000_lb"`, drivers `("wind",)`

**`tests/domain/test_weather.py`** (C06)
- `test_reading_at_exact_hour_uses_that_step`
- `test_reading_at_mid_hour_uses_following_step` (preceding-hour semantics, D-06)
- `test_reading_before_series_is_none`
- `test_reading_after_series_is_none`

**`tests/domain/test_timeline.py`** (C06)
- `test_span_duration_split_by_segment_length`: vertices `(0,0),(0,1),(0,3)`, one span 300 s →
  times `[0, 100, 300]` (± 1e-6)
- `test_each_span_keeps_its_own_duration`: same line, spans at offsets `[0, 1]` with `[100, 50]`
  s → `[0, 100, 150]`
- `test_zero_length_span_adds_time_at_its_end_vertex`
- `test_sections_join_without_duplicate_vertex`: vertex count = `a + b − 1`
- `test_wait_between_sections_is_added`: section B departs 300 s after A arrives → time jump of
  300 s at the join
- `test_time_at_distance_interpolates_and_clamps`
- `test_position_samples_include_destination`: 3-mi line, every 1 mi → 4 samples, last ==
  destination, times strictly increasing

**`tests/domain/test_checkpoints.py`** (C07)
- `test_checkpoints_at_interval_plus_destination`: L = 60 mi, I = 25 → distances `[0, 25, 50, 60]`,
  owned `[(0,12.5), (12.5,37.5), (37.5,55), (55,60)]` mi (± 1e-6)
- `test_destination_within_tenth_mile_not_duplicated`: L = 50.05, I = 25 → `[0, 25, 50]`, last
  owns up to 50.05
- `test_route_shorter_than_interval`: L = 7, I = 10 → `[0, 7]`, owned `(0,3.5), (3.5,7)`
- `test_owned_miles_sum_to_route_length`: parametrised I ∈ {10, 25, 50}, L = 123.4 mi → sum = L (± 1e-6 m)
- `test_eta_equals_departure_plus_drive_time`: 60 mph constant-speed line → checkpoint at 25 mi
  has ETA = departure + 25 min

**`tests/domain/test_summary.py`** (C08)
- `test_summary_adds_owned_miles_per_level`
- `test_average_risk_is_distance_weighted`: 10 mi Low + 30 mi Severe → `2.25`
- `test_average_risk_excludes_unknown_miles`: 10 Low + 10 Unknown + 10 High → average `1.0`,
  `unknown_mi == 10`
- `test_all_unknown_route_has_no_average`: `average_risk is None`, `max_level` unknown
- `test_risk_segments_are_contiguous_and_cover_route`: first start 0, last end L, each end ==
  next start, each segment ≥ 2 coordinates

**`tests/domain/test_ranking.py`** (C09; values built with `ranked(...)`)
- `test_no_travel_miles_decide_first`: A(no_travel 5, severe 0) vs B(no_travel 0, severe 100)
  → B wins; reason `"Fewest No-Travel miles: 0.0 vs 5.0 mi on A"`
- `test_severe_miles_decide_second`, `test_high_miles_decide_third`
- `test_average_risk_decides_fourth`: reason `"Lowest average risk: 0.31 vs 0.45 on B"`
- `test_duration_decides_last`: 50,520 s vs 54,600 s → `"Shortest travel time: 14h 02m vs 15h 10m on B"`
- `test_full_tie_keeps_here_order`: reason `"Tied with B on every criterion; kept HERE's preferred route"`
- `test_single_route_reason`: `"Only available route"`
- `test_near_equal_miles_round_to_a_tie`: severe 12.04 vs 12.01 → decided by high miles
- `test_unknown_average_ranks_worst`: `None` vs `3.9` → the 3.9 route wins
- `test_no_travel_notice_only_when_winner_has_no_travel_miles` (both cases)

**`tests/domain/test_similarity.py`** (C10)
- `test_identical_routes_are_duplicates`
- `test_same_road_with_different_vertices_is_duplicate`: same line, vertices shifted by 0.25 mi
- `test_parallel_route_five_miles_away_is_distinct`
- `test_route_sharing_eighty_percent_is_distinct`

**`tests/domain/test_detours.py`** (C10)
- `test_candidates_follow_documented_order`: `[(0.5,"left"), (0.5,"right"), (0.33,"left"), (0.67,"right")]`
- `test_offset_is_clamped_to_minimum`: 40-mi route → via is 8 mi from anchor (± 0.01 mi)
- `test_offset_is_clamped_to_maximum`: 1,000-mi route → 100 mi
- `test_offset_scales_with_route_length`: 300-mi route → 36 mi
- `test_left_and_right_are_on_opposite_sides`: northbound route on lng 0 → left via lng < 0,
  right via lng > 0
- `test_detour_length_limit`: 1.5× accepted, 1.5× + 1 m rejected

**`tests/domain/test_corridor.py`** (C11)
- `test_short_route_uses_finest_grid`: 20-mi line → 0.1°
- `test_long_route_grows_cells_until_within_limit`: 2,000-mi line → ≤ 250 cells, and the next
  smaller size gives > 250 (via `cells_for_size`, exposed for this purpose and used by
  `build_corridor_grid`)
- `test_every_cell_center_within_corridor_radius` (≤ 30 mi from the nearest 5-mi sample; 0.1° grid)
- `test_every_sample_lies_inside_a_selected_cell` (parametrised over every size; 2,000-mi route)
- `test_cell_centers_are_grid_aligned`: `(coord − size/2) / size` is an integer (± 1e-9)
- `test_cell_centers_sorted_and_unique`

**`tests/integrations/test_http.py`** (C12)
- `test_retries_once_on_502_then_succeeds`: side effects `[502, 200]` → result, 2 calls
- `test_gives_up_after_second_server_error` → `UpstreamError`, 2 calls
- `test_does_not_retry_client_error`: 400 → `UpstreamError`, 1 call
- `test_rate_limit_is_not_retried`: 429 → `UpstreamRateLimited`, 1 call
- `test_timeout_is_retried_then_raised`: `httpx.ConnectTimeout` twice → `UpstreamError`, 2 calls
- `test_non_json_body_raises_bad_response`
- `test_error_message_redacts_api_key`: URL with `apiKey=secret123` → message has `apiKey=***`,
  no `secret123`
- `test_redact_keeps_other_params`: `"a=1&apiKey=x&b=2"` → `"a=1&apiKey=***&b=2"`

**`tests/integrations/test_here_geocoding.py`** (C13)
- `test_suggest_sends_documented_params` (§8.2 exactly, `apiKey == "test-here-key"`)
- `test_suggest_maps_recorded_items`: count == recorded items having `position`; label ==
  `address.label`; lat/lng == `position`
- `test_suggest_skips_item_without_position` (recorded copy with `position` removed from item 0)
- `test_suggest_propagates_rate_limit`

**`tests/integrations/test_here_routing.py`** (C14)
- `test_truck_request_sends_documented_params`: §8.1 exactly; for 42,000 lb both
  `vehicle[grossWeight]` and `vehicle[currentWeight]` == `34927`; `departureTime` ends in `Z`.
- `test_detour_request_uses_pass_through_via`: `via == "{lat},{lng}!passThrough=true"`,
  `alternatives == 0`
- `test_detour_without_route_returns_none` (recorded no-match payload)
- `test_recorded_routes_time_matches_here_summary`: for every recorded route, timeline total
  time == Σ `summary.duration` (± 1 s)
- `test_recorded_routes_length_matches_here_summary`: haversine total within 0.5 % of Σ `summary.length`
- `test_parse_extracts_route_labels` (≤ 2, from `routeLabels[].name.value`)
- `test_parse_flags_injected_critical_notice`
- `test_no_match_raises_route_not_found_with_notice_title` (recorded `routes_no_match.json`)
- `test_naive_departure_is_rejected` → `ValueError`

**`tests/integrations/test_open_meteo.py`** (C15)
- `test_snap_rounds_half_up_to_tenth_degree`: `(39.7392, -104.9903)` → `(39.7, -105.0)`;
  `(39.75, -104.25)` → `(39.8, -104.2)`
- `test_fetch_sends_documented_params` (§8.3, coordinates joined with commas, 1 decimal)
- `test_fetch_parses_recorded_two_locations`: 2 series, hourly steps of 3,600 s,
  `rain_in_hr == rain + showers` element-wise (± 1e-9)
- `test_fetch_normalises_single_location_object`
- `test_rain_is_null_when_a_component_is_null` (recorded copy, one `showers` value set to null)
- `test_fetch_sends_fifty_locations_per_request`: 120 distinct snapped coords → 3 requests with
  50 / 50 / 20 locations (responses built by repeating the recorded single-location body)
- `test_fetch_requests_each_snapped_location_once`: `(39.71,-104.99)` and `(39.74,-105.01)` → one location
- `test_fetch_orders_locations_by_lat_lng`
- `test_repeat_fetch_is_served_from_cache`: same hour → 1 HTTP call total
- `test_cache_expires_with_the_utc_hour`: `now + 1 h` → second HTTP call

**`tests/services/test_route_options.py`** (C16; `FakeRouting` over recorded parsed routes)
- `test_three_distinct_routes_need_no_detours`: main = recorded main route + 2 recorded distinct
  detour routes → no detour calls
- `test_duplicate_alternative_is_removed`: main = `[r0, r0]`
- `test_critical_route_is_skipped_with_notice` (injected critical notice)
- `test_detours_requested_in_documented_order`: `.calls` order equals §5.9 until 3 routes exist
- `test_single_route_notice_wording`: no usable detours → `"Only 1 distinct truck route was found between these points."`
- `test_two_route_notice_wording` → `"Only 2 distinct truck routes were found between these points."`
- `test_ids_labels_and_sources`: `route-1..n`, `"Via A / B"` labels, `source` `here` then `detour`

**`tests/services/test_trip_planner.py`** (C17; recorded HERE via `FakeRouting`, Open-Meteo via
`serve_open_meteo` with the trip map, `now_utc = recorded_now_utc`, interval 25, 42,000 lb)
- `test_recommended_route_is_rank_one`
- `test_checkpoints_are_spaced_by_interval` (25 mi ± 0.01, except the destination)
- `test_owned_miles_sum_to_route_length` (± 0.01 mi per route)
- `test_every_checkpoint_has_reading_or_unknown_reason`
- `test_etas_start_at_departure_and_never_decrease`
- `test_weather_fetched_once_for_unique_snapped_points` (spy on `fetch_series`: 1 call,
  unique coordinates)
- `test_position_samples_end_at_route_duration` (± 1 s)
- `test_corridor_grid_respects_cell_limit` (≤ 250)
- `test_heavier_load_never_lowers_checkpoint_risk`: 20,000 lb vs 45,000 lb on the same
  recorded data → every checkpoint level (45k) ≥ level (20k)

**`tests/services/test_corridor_weather.py`** (C18)
- `test_frames_are_49_hours_from_ceil_departure` (recorded corridor map)
- `test_every_cell_has_49_values_per_variable` (recorded corridor map)
- `test_load_weight_changes_combined_risk`: fake weather provider returning a builder series
  with gust 50 everywhere → `"severe"` at 25,000 lb, `"no_travel"` at 35,000 lb
- `test_hours_beyond_series_are_unknown`: builder series shorter than 49 h → trailing
  `"unknown"` and `null` values

**`tests/api/test_geocoding_api.py`** (C19)
- `test_suggest_requires_three_characters` → 400, `code == "validation_error"`, `details.q`
- `test_suggest_returns_contract_shape`: each suggestion has exactly `{id, label, lat, lng}`
- `test_suggest_is_cached_case_insensitively`: `Denver` then `DENVER` → 1 upstream call
- `test_upstream_rate_limit_maps_to_503` (`upstream_rate_limited`)
- `test_suggest_throttle_returns_429_envelope`: patch
  `ScopedRateThrottle.THROTTLE_RATES` to `{"suggest": "2/min"}` → third call 429, `code == "throttled"`
- `test_upstream_error_never_leaks_api_key`: HERE 500 → `"test-here-key"` absent from response
  body and from `caplog.text`
- `test_unexpected_error_returns_generic_envelope`: exception inside the view → 500
  `internal_error`, exception text absent from the body

**`tests/api/test_trips_api.py`** (C20; `serve_here` + `serve_open_meteo`; patch
`api.views.trips.timezone.now` to return `recorded_now_utc`)
- `test_plan_matches_contract`: 200; top-level, route, summary and checkpoint key sets **exactly**
  equal §7.3; miles have ≤ 1 decimal; coordinates are `[lng, lat]` with ≤ 5 decimals
- `test_plan_rejects_invalid_input` parametrised → 400 with the named field in `details`:
  missing `origin`; `lat` 91; `lng` −181; `load_weight_lb` −1 and 80,001; interval 30; naive
  `departure_time`; origin == destination (`non_field_errors`)
- `test_departure_window_boundaries` (serializer directly, `context={"now_utc": …}`): now − 16
  min rejected, now − 15 min accepted, now + 7 days accepted, now + 7 days + 1 min rejected
- `test_plan_request_serializer_accepts_load_boundaries`: load 0 and 80,000
- `test_no_route_maps_to_422` (recorded no-match payload)
- `test_here_rate_limit_maps_to_503`
- `test_weather_outage_maps_to_502` (Open-Meteo 500 twice)
- `test_plan_throttle_returns_429` (`{"plan": "1/hour"}`)

**`tests/api/test_weather_api.py`** (C21)
- `test_corridor_matches_contract` (recorded corridor map): `frame_times` length 49, each cell
  array length 49, key sets exactly §7.4
- `test_corridor_rejects_more_than_250_cells`
- `test_corridor_rejects_unknown_cell_size` (`0.33`)
- `test_corridor_rejects_invalid_coordinates` (`[200, 10]`)

### 10.3 Frontend

#### 10.3.1 Tooling
`vite.config.ts` (keep the existing plugins; import `defineConfig` from `vitest/config`):
```ts
test: {
  environment: 'jsdom',
  setupFiles: ['./src/test/setup.ts'],
  include: ['src/**/*.test.{ts,tsx}'],
  env: { TZ: 'America/Chicago' },
  restoreMocks: true,
  unstubGlobals: true,
  unstubEnvs: true,
}
```
`src/test/setup.ts`:
```ts
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

afterEach(() => {
  cleanup()
})
```
- `src/test/renderWithQuery.tsx`: `renderWithQuery(ui)` wraps `ui` in a **new**
  `QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { retry: false } } })`.
- `src/test/fetchStub.ts`: `jsonResponse(body, status = 200)`, `stubFetch(handler)` →
  `vi.stubGlobal('fetch', vi.fn(handler))` and returns the mock.
- Debounce/timer tests: `vi.useFakeTimers({ shouldAdvanceTime: true })` and
  `userEvent.setup({ advanceTimers: vi.advanceTimersByTime })`.
- If `TZ` from `test.env` is not honoured (the TripForm UTC-conversion test fails by a whole
  number of hours), stop and report. Do not change the expected values.
- ESLint (C22): `no-restricted-globals` for `fetch` in `src/components/**` and `src/hooks/**`
  (network only via `src/api/*`).

#### 10.3.2 Not unit-tested (and why)
`TripMap`, `RouteLayers`, `CheckpointLayer`, `CheckpointPopup`, `HeatmapLayer`, `TruckLayer`,
`MapLegend` need WebGL, which jsdom lacks. All of their logic lives in `src/domain/*` (tested
below) and `CheckpointDetails` (tested). Rendering is covered by the manual checklist §11 step 5.

#### 10.3.3 Frontend fixtures (recorded in C22 from the local backend)
With the backend running (`python manage.py runserver`) and a real `HERE_API_KEY`:
1. `src/test/fixtures/plan-request.json`: Denver → Chicago (same coordinates as §10.2.3),
   `departure_time` = tomorrow 15:00:00Z, `load_weight_lb` 42000, `checkpoint_interval_mi` 50
   (keeps the file small).
2. `curl.exe -s -X POST http://localhost:8000/api/trips/plan -H "Content-Type: application/json" --data-binary "@src/test/fixtures/plan-request.json" -o src/test/fixtures/plan-denver-chicago.json`
3. Build `corridor-request.json` from the plan's `departure_time`, `load_weight_lb`,
   `corridor.cell_size_deg`, `corridor.cells` and POST it to `/api/weather/corridor` →
   `corridor-denver-chicago.json`.
4. `curl.exe -s "http://localhost:8000/api/geocode/suggest?q=Denver" -o src/test/fixtures/geocode-denver.json`
5. POST `plan-request.json` with `load_weight_lb` 90000 → `error-validation.json` (a real §7
   error envelope; record HTTP status 400 alongside the body as `{"status": 400, "body": …}`).
Tests import fixtures as JSON and cast once to the DTO type (`as PlanResponse`) in a single
helper `src/test/fixtures/index.ts`.

#### 10.3.4 Frontend test catalogue

**`src/api/http.test.ts`** (C22)
- `returns parsed JSON for 2xx`
- `prefixes VITE_API_BASE_URL read at call time` (`vi.stubEnv('VITE_API_BASE_URL', 'https://api.example')`
  → fetch URL `https://api.example/api/health`)
- `throws ApiError with envelope fields for a recorded validation error` (`error-validation.json`:
  `code`, `message`, `details`, `status === 400`)
- `throws network_error when fetch rejects`
- `throws unexpected_response for a non-envelope error body` (502, `text/html`)
- `rethrows AbortError unchanged`

**`src/domain/format.test.ts`** (C23)
- `formatDuration` table: `0 → "0h 00m"`, `59 → "0h 01m"` (nearest minute), `3599 → "1h 00m"`,
  `50520 → "14h 02m"`
- `formatMiles` table (en-US): `0.04 → "0.0 mi"`, `1003.45 → "1,003.5 mi"`
- `formatOffset` table: `0 → "+0h 00m"`, `1.25 → "+1h 15m"`, `48 → "+48h 00m"`

**`src/domain/timeline.test.ts`** (C23; frames = 49 hourly ms values starting at `F0`)
- `frameIndexAt` table: `F0 − 40 min → 0`, `F0 → 0`, `F0 + 1 min → 1`, `F0 + 60 min → 1`,
  `after last → 48`
- `truckPositionAt` before departure → first sample, `arrived: false`
- `truckPositionAt` halfway between samples → linear midpoint (`toBeCloseTo(…, 9)`)
- `truckPositionAt` at and after the final sample → last sample, `arrived: true`
- `truckPositionAt` with two samples sharing a timestamp → no `NaN`

**`src/domain/heatmap.test.ts`** (C23)
- `toHeatmapGeoJson` builds one closed square per cell: centre `(-100.125, 40.125)`, size 0.25 →
  ring corners at ±0.125, 5 positions, first == last
- `toHeatmapGeoJson` flattens arrays into `r0..r48`, `g0..g48`, `p0..p48`, `s0..s48` and keeps `null`
- `heatmapFillColor` evaluated with `createExpression(expr, 'fill-color', colorPropertySpec).value.evaluate({ zoom: 0 }, feature)`
  (style-spec v27 signature: the second argument is the property key)
  from `@maplibre/maplibre-gl-style-spec`, compared to `Color.parse(<§5.1 hex>)`:
  - gust table: `24.99 → low`, `25 → moderate`, `55 → no_travel`
  - rain table: `0.25 → high`, `1.00 → severe`, `1.0001 → no_travel`
  - snow table: `3.0 → severe`, `3.01 → no_travel`
  - risk: `"severe" → severe`, `"unknown" → #9e9e9e`
  - `null` variable value → fully transparent
  - uses the requested frame: properties `{g2: 60, g3: 10}`, frame 3 → low

**`src/domain/routeGeojson.test.ts`** (C23; `plan-denver-chicago.json`)
- one route feature per route with `route_id` and `selected` flags
- risk-segment features for the selected route equal its `risk_segments` count, each with `level`
- checkpoint features equal the selected route's checkpoint count, carrying `risk_level` and `index`
- `routeBounds` contains every coordinate of every route

**`src/components/trip-form/LocationInput.test.tsx`** (C24; fetch stubbed with `geocode-denver.json`)
- `does not request suggestions for fewer than 3 characters` (type `De`, advance 300 ms → 0 calls)
- `requests once after the 250 ms debounce` (type `Denv` quickly → 1 call to `/api/geocode/suggest?q=Denv`)
- `selects a suggestion with ArrowDown and Enter` → `onChange` receives `{label, lat, lng}` of
  option 1; `aria-expanded="false"` afterwards
- `moves aria-activedescendant with the highlighted option`
- `closes without selecting on Escape`
- `clears the selection when the user types again` → `onChange(null)`

**`src/components/trip-form/TripForm.test.tsx`** (C24; system time `2026-12-12T12:10:00Z`,
TZ America/Chicago, fetch stubbed with `geocode-denver.json` for both inputs, then the
destination picks option 2)
- `defaults to the next full local hour and 25-mile spacing` (`2026-12-12T07:00` local, 25 checked)
- `requires picking a suggestion` (typed text, no selection → `"Pick a suggestion from the list"`)
- `rejects load outside 0–80,000 lb` (`80001` → `"Load must be between 0 and 80,000 lb"`)
- `rejects departures more than 15 minutes in the past`
- `rejects identical origin and destination`
- `submits the exact API payload`: departure `2026-12-13T08:00` local → `departure_time ===
  "2026-12-13T14:00:00.000Z"`, numeric load, chosen interval, selected labels/coords
- `disables submit and shows "Planning…" while pending`

**`src/components/routes/RouteList.test.tsx`** (C26; plan fixture)
- `renders one card per route with rank, distance, duration`
- `marks only the recommended route with a "Recommended" badge`
- `calls onSelect with the route id on click` and the selected card has `aria-pressed="true"`

**`src/components/routes/RiskBar.test.tsx`** (C26)
- `sizes segments proportionally`: 25 mi Severe + 75 mi Low → widths `25%` / `75%`
- `omits levels with zero miles`
- `exposes a text alternative`: `"Severe 25.0 mi, Low 75.0 mi"`

**`src/components/routes/RecommendationBanner.test.tsx`** (C26)
- `shows the recommended label and the reason verbatim`
- `lists notices when present and renders no list when empty`

**`src/components/map/CheckpointDetails.test.tsx`** (C27; checkpoint taken from the plan
fixture, one field changed per test)
- `shows ETA, mile marker and weather values with units`
- `explains the 30,000 lb load rule` / `explains the 40,000 lb load rule` (exact texts from C27)
- `notes sustained wind when gust is unavailable`
- `explains beyond-forecast unknowns`

**`src/components/timeline/TimeSlider.test.tsx`** (C29)
- `ArrowRight advances 15 minutes` → `onChange(0.25)`, label `"+0h 15m"`
- `End jumps to 48 hours`
- `play button toggles aria-pressed and calls onTogglePlay`

**`src/hooks/usePlayback.test.ts`** (C29; `vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'performance', 'Date'] })`)
- `advances one simulated hour per 500 ms while playing`
- `stops at 48 hours and reports not playing`
- `does not advance while paused`

**`src/components/feedback/ErrorMessage.test.tsx`** (C30)
- table over codes → texts: `route_not_found`, `upstream_rate_limited`
  (`"Weather/route provider is busy; retry in a minute"`), `upstream_unavailable`, `throttled`,
  `network_error`, `unexpected_response`
- `lists field messages for validation_error` (recorded `error-validation.json`)
- `announces errors politely` (`role="status"` / `aria-live="polite"`)

---

## 11. Final verification checklist (run before declaring done)
1. Backend verify and frontend verify both green.
2. `git grep -n -E "TODO|FIXME|console\.log|print\(|ts-ignore|type: ignore|eslint-disable"`
   → no matches in source.
3. `npm run build` then search `frontend/dist` for `apiKey` and `hereapi` → no matches.
4. `git log --oneline` shows C01…C34 in order (C32 before C31, see C32), one concern each.
5. Manual run (both servers): Denver, CO → Chicago, IL, tomorrow 08:00, 42,000 lb, 25 mi:
   3 routes (or a notice explaining fewer), recommended badge + reason, checkpoints with
   popups, heatmap visible, slider drag stays smooth (no source re-upload: verify in Chrome
   Performance panel that dragging produces no long tasks > 50 ms), trucks move.
6. Change load to 25,000 lb and re-plan: any 45–54 mph gust checkpoints drop from No Travel to
   Severe.

## 12. References
- HERE Routing v8 truck routing: https://docs.here.com/routing/docs/routing-v8-truck-routing
- HERE Routing v8 OpenAPI: https://router.hereapi.com/v8/openapi
- HERE Routing v8 get started (API key steps): https://docs.here.com/routing/docs/routing-v8-get-started
- HERE Autosuggest reference: https://docs.here.com/geocoding-and-search/reference/get_autosuggest
- Flexible Polyline (Python): https://github.com/heremaps/flexible-polyline/tree/master/python
- Open-Meteo Forecast API: https://open-meteo.com/en/docs · Terms: https://open-meteo.com/en/terms
- OpenFreeMap quick start: https://openfreemap.org/quick_start/
- react-map-gl: https://visgl.github.io/react-map-gl/docs/get-started
- MapLibre expressions: https://maplibre.org/maplibre-style-spec/expressions/
- TanStack Query: https://tanstack.com/query/latest/docs/framework/react/overview
- DRF exceptions: https://www.django-rest-framework.org/api-guide/exceptions/#custom-exception-handling
- Django cache framework: https://docs.djangoproject.com/en/5.2/topics/cache/
- django-environ: https://django-environ.readthedocs.io/en/latest/
- respx: https://lundberg.github.io/respx/
- shapely simplify: https://shapely.readthedocs.io/en/stable/reference/shapely.simplify.html
- Vitest: https://vitest.dev/guide/ · config: https://vitest.dev/config/ · fake timers: https://vitest.dev/guide/mocking/timers
- React Testing Library: https://github.com/testing-library/react-testing-library
- user-event: https://github.com/testing-library/user-event
- jest-dom (use the `/vitest` entry): https://github.com/testing-library/jest-dom
- pytest-django: https://pytest-django.readthedocs.io/en/latest/
- Ruff: https://docs.astral.sh/ruff/
