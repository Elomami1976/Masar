# Build Prompt: Masar (مسار) — AI Traffic Congestion Solver for Arab Cities

## Project Overview

Build **Masar**, an open-source web application that analyzes traffic congestion in a user-selected area of any Arab city and recommends the **top 3 infrastructure solutions** (e.g., road widening, overpass/bridge, tunnel, smart signals, one-way conversion, alternative route) — each with a location on the map, an estimated cost range, and a projected improvement percentage.

Repo name: `masar`. License: MIT. Fully bilingual UI: **Arabic (RTL, default)** and English.

## Core Design Principle (Data Roles)

- **GPS/historical traffic data is the PRIMARY congestion source.** Satellite imagery must NOT be used to measure congestion — a single satellite pass (e.g., Sentinel-2 at ~10:30 AM every ~5 days) can miss rush hours entirely and is statistically misleading.
- **Satellite imagery is used ONLY for static infrastructure analysis:** measuring actual road width / lane count (to fill OSM gaps), and detecting available empty land around a road segment to determine which solutions are physically feasible (e.g., don't recommend widening a road hemmed in by buildings).
- Optional future enhancement (not MVP): aggregate 10–15 satellite images of the same area over months and average vehicle density as a secondary statistical signal.

## User Flow

1. User types an Arab city name (Arabic or English) → geocode via **Nominatim** (OSM, free, supports Arabic) → map flies to the city.
2. User draws a **rectangle or polygon** over the congested area they want to solve (NOT the whole city) using **Leaflet Draw**. Limit area to ~25 km² max; show a friendly error if exceeded.
3. User clicks "Analyze Area" (حلّل المنطقة) → bounding box / polygon sent to backend.
4. Backend pipeline runs (see below), frontend shows progress states in Arabic/English.
5. Results render on the interactive map: congestion heat layer (green→red per road segment) + the top 3 recommended solutions as toggleable layers, each drawn at its exact location with a distinct color.
6. User can export an **Arabic PDF report** suitable for presenting to a municipality (summary, congestion map snapshot, the 3 solutions with cost and impact).

## Backend Pipeline (per analysis request)

Run steps in parallel where possible:

### 1. Road Network Extraction
- Use **osmnx** to pull the road network inside the polygon only: segments, lane counts, road class (motorway/primary/secondary/residential), intersections, traffic signals, roundabouts.
- Compute theoretical capacity per segment from lanes × road class.

### 2. Congestion Measurement (PRIMARY = GPS)
- Integrate a traffic data provider behind a clean interface (`TrafficProvider`), with pluggable implementations:
  - **TomTom Traffic API** (free tier) — real-time flow + historical typical speeds per segment.
  - **HERE Traffic API** (free tier) as alternative.
  - A `MockProvider` with realistic synthetic data for local dev and demos without API keys.
- For each road segment, fetch typical speed vs free-flow speed by hour-of-day and day-of-week → build a weekly congestion profile.
- Congestion index per segment = 1 − (typical_speed / free_flow_speed), aggregated for peak hours (identify morning/evening peaks automatically).
- Detect **bottlenecks**: segments/intersections where congestion index is highest and where upstream queuing propagates (high congestion + high centrality in the network graph — use osmnx/networkx betweenness on the subgraph).

### 3. Satellite Infrastructure Analysis (SECONDARY = physical feasibility)
- Fetch the latest **Sentinel-2** tile for the polygon (Copernicus Open Access / sentinelhub, free tier) — timing of capture does not matter for this role.
- From imagery (10m resolution) + OSM data:
  - Estimate actual road corridor width where OSM lane data is missing.
  - Classify surroundings of each bottleneck segment: built-up vs empty land vs water (simple NDVI/NDBI band-math classification is sufficient for MVP; no heavy ML required).
- Output a **feasibility mask** per bottleneck: `can_widen`, `can_build_overpass`, `can_add_parallel_road`, etc.

### 4. Recommendation Engine (the heart of the project)
- Rule-based core + LLM-assisted explanation:
  - Candidate solutions: road widening, overpass/bridge, tunnel, smart/adaptive signals, one-way conversion, roundabout redesign, new parallel/alternative route, bus lane.
  - For each bottleneck, filter candidates by the satellite feasibility mask, then score by expected impact vs cost.
  - **Impact estimation:** run a lightweight **SUMO** microsimulation of the extracted network (baseline vs modified network) to estimate % travel-time improvement. If SUMO is too heavy for a request, fall back to an analytical BPR (Bureau of Public Roads) volume-delay function estimate, and mark the result as "analytical estimate."
  - **Cost estimation:** rough ranges per solution type per km/unit, stored in a configurable JSON table (documented as approximate, region-adjustable).
- Return the **top 3 solutions ranked** by (impact ÷ cost) score, each with: type, exact geometry on the map, cost range, projected improvement %, and a short Arabic + English explanation generated from the rule outputs.

### 5. Results & Report
- JSON response: congestion heat data (GeoJSON per segment), bottlenecks, 3 solutions (GeoJSON + metadata).
- PDF export endpoint: Arabic RTL report (use a proper Arabic-capable PDF stack, e.g., WeasyPrint with an Arabic font like Noto Naskh; verify RTL shaping).

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, osmnx, networkx, geopandas, shapely, rasterio, sentinelhub (or direct Copernicus API), ultralytics (only if/when vehicle counting is added later), SUMO via `sumolib`/`traci` (optional dependency, graceful fallback).
- **Frontend:** Next.js 14+ (App Router), TypeScript, Leaflet + leaflet-draw + react-leaflet, Tailwind. Full RTL support with `dir="rtl"` default and i18n (next-intl) for ar/en.
- **Storage/queue:** Supabase (Postgres + storage) for saved analyses; long analyses run as background tasks (FastAPI BackgroundTasks or a simple job table polled by the frontend).
- **Deployment:** Dockerfile + docker-compose (backend, frontend). Backend deployable on any VPS; frontend on Vercel.

## API Design (minimum)

- `POST /api/analyze` → `{ polygon: GeoJSON, city: string }` → returns `{ job_id }`
- `GET /api/analyze/{job_id}` → status + results when ready
- `GET /api/geocode?q=` → proxied Nominatim (with proper User-Agent and rate limiting)
- `GET /api/report/{job_id}.pdf` → Arabic PDF

## Non-Functional Requirements

- All external providers behind interfaces with a **mock mode** so the entire app runs end-to-end with zero API keys (`MASAR_MOCK=1`).
- Cache OSM and satellite fetches per polygon hash to avoid repeated downloads.
- Rate-limit analysis requests; polygon size cap ~25 km².
- Clear `.env.example` documenting TomTom/HERE/Sentinel Hub keys (all optional).
- README in **both Arabic and English**, with architecture diagram, screenshots/GIF, honest "Limitations" section (approximate costs, analytical estimates, data coverage varies by city), and a demo walkthrough using a real Arab city area (e.g., a known congested district in Cairo or Riyadh).
- Tests: unit tests for congestion index math, feasibility mask logic, and recommendation ranking; one integration test running the full pipeline in mock mode.

## MVP Scope (Phase 1 — build this first)

1. City search + polygon drawing UI (ar/en, RTL).
2. OSM network extraction + congestion index using the **MockProvider** (realistic synthetic weekly profiles) and TomTom if a key is present.
3. Bottleneck detection.
4. Rule-based recommendation engine with **analytical (BPR) impact estimates** — no SUMO, no satellite yet. Feasibility defaults to "unknown" and is stated in the output.
5. Map results + top 3 solutions rendering.

## Phase 2

- Sentinel-2 feasibility analysis (the satellite role described above).
- SUMO simulation for impact estimates.
- PDF Arabic report export.
- Saved analyses via Supabase.

## Phase 3 (nice-to-have)

- Multi-image satellite density averaging as a secondary congestion signal.
- Public gallery of analyzed areas.
- CLI (`npx masar` or `pip install masar-traffic`) for headless analysis.

Build Phase 1 completely and working end-to-end in mock mode before touching Phase 2.