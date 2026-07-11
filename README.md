# Masar (مسار) — AI Traffic Congestion Solver for Arab Cities

![Masar banner](docs/banner.png)

[![CI](https://github.com/Elomami1976/Masar/actions/workflows/ci.yml/badge.svg)](https://github.com/Elomami1976/Masar/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Masar** is an open-source web application that analyzes traffic congestion in user-selected areas of Arab cities and recommends the top 3 infrastructure solutions — each with a location on the map, estimated cost range, and projected improvement percentage.

> **Read this in [Arabic](README.ar.md)**

---

## Features (Phase 1 — MVP)

- ✅ **City Search** — Search for any Arab city in Arabic or English via Nominatim
- ✅ **Area Selection** — Draw a rectangle or polygon over the congested area (max 25 km²)
- ✅ **Road Network Extraction** — Pull road network data from OpenStreetMap using osmnx
- ✅ **Congestion Measurement** — Mock traffic provider with realistic weekly congestion patterns
- ✅ **Bottleneck Detection** — Identify high-congestion, high-centrality road segments
- ✅ **Recommendation Engine** — Rule-based scoring of 7 solution types with BPR analytical estimates
- ✅ **Interactive Map** — Visualize congestion heat map and solution layers
- ✅ **Bilingual UI** — Arabic (RTL, default) and English
- ✅ **Mock Mode** — Run end-to-end with zero API keys (`MASAR_MOCK=1`)

## Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Python 3.11+, FastAPI, osmnx, networkx, geopandas, shapely |
| **Frontend** | Next.js 14+, TypeScript, Leaflet, Tailwind CSS |
| **Geocoding** | Nominatim (OSM, free, supports Arabic) |
| **Traffic Data** | MockProvider (built-in) / TomTom / HERE (pluggable) |
| **Deployment** | Docker, docker-compose |

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- npm or yarn

### Backend

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.example .env

# Run the server (mock mode by default)
python -m app.main
# Or: uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.

### Frontend

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The app will be available at `http://localhost:3000`.

### Docker

```bash
# Build and run both services
docker-compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/geocode?q=Cairo` | Geocode a city name |
| `POST` | `/api/analyze` | Start a new analysis |
| `GET` | `/api/analyze/{job_id}` | Get analysis results |

### POST /api/analyze

```json
{
  "polygon": { "type": "Polygon", "coordinates": [...] },
  "city": "Cairo, Egypt"
}
```

Response:
```json
{
  "job_id": "uuid-here",
  "status": "pending"
}
```

## Architecture

```
┌─────────────┐     ┌─────────────────────────────────────┐
│  Frontend   │     │            Backend                   │
│  (Next.js)  │────▶│  (FastAPI)                          │
│             │     │                                      │
│  - City     │     │  /api/geocode  → Nominatim           │
│    Search   │     │  /api/analyze  → Pipeline:           │
│  - Map      │     │    1. Road Network (osmnx)           │
│    (Leaflet)│     │    2. Congestion (TrafficProvider)   │
│  - Results  │     │    3. Bottlenecks (networkx)         │
│    Panel    │     │    4. Recommendations (BPR)          │
└─────────────┘     └─────────────────────────────────────┘
```

## Configuration

All configuration is via environment variables (see `backend/.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `MASAR_MOCK` | `1` | Run in mock mode (no API keys needed) |
| `TOMTOM_API_KEY` | — | TomTom Traffic API key |
| `HERE_API_KEY` | — | HERE Traffic API key |
| `MAX_AREA_KM2` | `25.0` | Maximum polygon area in km² |

## Project Structure

```
masar/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI application
│   │   ├── config.py        # Configuration
│   │   ├── models.py        # Pydantic schemas
│   │   ├── traffic.py       # Traffic providers (Mock, TomTom, HERE)
│   │   ├── road_network.py  # OSM road extraction
│   │   ├── congestion.py    # Congestion measurement
│   │   ├── bottlenecks.py   # Bottleneck detection
│   │   ├── recommendations.py # Recommendation engine
│   │   └── geocode.py       # Nominatim geocoding
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   └── globals.css
│   │   ├── components/
│   │   │   ├── CitySearch.tsx
│   │   │   ├── MapView.tsx
│   │   │   └── ResultsPanel.tsx
│   │   ├── hooks/
│   │   │   └── useTranslation.ts
│   │   └── i18n/
│   │       ├── ar.json
│   │       └── en.json
│   ├── package.json
│   └── tsconfig.json
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Limitations

- **Cost estimates are approximate** — based on regional averages, not detailed engineering studies
- **Impact estimates are analytical** — uses BPR volume-delay function, not microsimulation (SUMO planned for Phase 2)
- **No satellite imagery yet** — feasibility defaults to "unknown" (Phase 2)
- **Data coverage varies by city** — OSM data quality differs across Arab cities
- **Mock traffic data** — realistic but not real; replace with TomTom/HERE for production use

## Roadmap

### Phase 1 (Current) ✅
- City search + polygon drawing UI
- OSM network extraction + congestion index (MockProvider)
- Bottleneck detection
- Rule-based recommendation engine (BPR estimates)
- Map results + top 3 solutions rendering

### Phase 2 🔜
- Sentinel-2 satellite feasibility analysis
- SUMO microsimulation for impact estimates
- Arabic PDF report export
- Saved analyses via Supabase

### Phase 3
- Multi-image satellite density averaging
- Public gallery of analyzed areas
- CLI tool (`npx masar` / `pip install masar-traffic`)

## License

MIT — see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.