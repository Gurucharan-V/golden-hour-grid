# Golden Hour Grid

**PanIIT x CoERS IIT Madras Road Safety Hackathon 2027 — Theme 3: Emergency Care that Saves Crash Victims**

A planning map for authorities plus a multi-channel response system for bystanders (QR page, WhatsApp bot, offline page, SMS or missed call), joined in a feedback loop.

## Problem

In India, crash victims often die before reaching a trauma-capable hospital. Four gaps cause this:
1. **No trauma-desert map**: Nobody knows which highway stretches are >60 min from a trauma hospital
2. **Ambulances not placed by coverage**: Bases don't match actual need
3. **Bystander hesitation**: Police, payment, and liability fears
4. **Connectivity gaps**: Weak/no mobile data at crash sites; many have no suitable app

## Solution in One Line

A planning map for authorities plus a multi-channel response system for bystanders (QR page, WhatsApp bot, offline PWA, SMS/missed call), joined in a feedback loop.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                       │
│  ┌─────────────────────┐    ┌─────────────────────────────┐    │
│  │  Authority Dashboard │    │      QR Response PWA        │    │
│  │  (MapLibre GL)       │    │  (Service Worker, Offline)  │    │
│  └─────────────────────┘    └─────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Backend (FastAPI)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Dispatch Svc │  │ Placement    │  │ Simulation Svc       │  │
│  │ (Core)       │  │ Optimizer    │  │ (Monte Carlo)        │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ WhatsApp     │  │ SMS/Missed   │  │ Calibration Svc      │  │
│  │ Adapter      │  │ Call Adapter │  │ (Feedback Loop)      │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  PostgreSQL + PostGIS  │  OSRM (Routing)  │  Redis (Cache)     │
└─────────────────────────────────────────────────────────────────┘
```

## Core Features

### Layer A: Grid (Authority Planning Dashboard)
1. **Coverage Map** — Score every 1 km of NH-32 by drive time to nearest trauma hospital (color bands: <30, 30-60, >60 min)
2. **Trauma-Desert Ranking** — List stretches >60 min, weighted by traffic exposure and crash density
3. **Placement Optimiser** — Suggest N ambulance positions and M first-aid nodes (dhaba/fuel pump) maximizing km covered within 60 min (max-coverage / p-median)
4. **What-If Slider** — Show coverage before/after adding resources
5. **Hour-Aware Coverage** — Pick time of day and weather (night, monsoon, festival traffic)
6. **Lives-Saved Simulator** — Monte Carlo crash events, compare placements, report estimated lives saved with assumptions listed
7. **District Desert Report Card** — Shareable public score per district showing trauma-desert km
8. **Calibration Panel** — Compare estimated vs actual response times from scans

### Layer B: Multi-Channel Bystander Response
9. **Raksha QR Page** — Opens in browser, no app install. Languages: Tamil, Hindi, English
10. **WhatsApp Bot** — Bystander sends location pin or QR-linked message; bot replies with hospital, first-aid node, call-108 button, first-aid steps (mocked Cloud API + chat simulator)
11. **Offline & SMS Fallback** — PWA with service worker precaches corridor data; sticker prints missed-call number + SMS keyword; SMS/missed call with coarse location triggers same dispatch logic
12. **One-Tap Call to 108/112** — With simulated location sharing
13. **Smart Dispatch** — Recommends nearest *trauma-capable* hospital (not just nearest) and nearest first-aid node; shows simulated hospital pre-alert
14. **Emergency Card** — Blood group, allergies, emergency contact; encrypted, released only on scan
15. **Bystander Guide** — Voice/text steps (stop bleeding, don't move neck, keep warm); Good Samaritan protections note; cashless crash-treatment scheme note (marked "verify before citing")

### Layer C: Feedback Loop
16. **Scan Logs → Calibration** — Every scan logs channel, time, estimated/actual ambulance/hospital arrival; updates Grid's drive-time estimates; stretches that stay slow flagged as priority deserts

## Datasets (Open Data First, Simulated Labeled)

| Dataset | Source | Status |
|---------|--------|--------|
| Road network & amenities | OpenStreetMap / Overpass | Real |
| Hospitals & trauma capability | MoHFW, PM-JAY, data.gov.in | Mixed (labeled) |
| Crash data | MoRTH "Road Accidents in India" | Aggregated + simulated (labeled) |
| Traffic exposure (AADT) | NHAI counts / estimates | Estimated (labeled) |
| Population along corridor | WorldPop / GHSL | Real |
| Ambulance bases (108, NHAI) | GVK EMRI / NHAI | Simulated (labeled) |
| Mobile coverage | OpenCellID | Simulated (labeled) |
| Routing | OSRM on OSM Tamil Nadu extract | Real |

**Pilot Corridor**: NH-32 Chennai → Tiruchirappalli (~330 km)

## Novelty

- **Planning + Response Loop**: Most entries build either a crash alert OR a map, not both connected
- **Capability-Aware Routing**: Picks hospitals by trauma ability, not just distance
- **Dhaba/Pump First-Aid Nodes**: Uses existing highway businesses as missing first link
- **Self-Improving Map**: Real scan-to-arrival times recalibrate coverage estimates
- **Works on Any Channel**: QR, WhatsApp, offline PWA, SMS/missed call — works without victim smartphone, without bystander app install, without mobile data
- **Dead-Zone Awareness**: Grid marks weak data coverage; those stretches get SMS/offline path first
- **Measurable Result**: km of highway covered within 60 min, before/after, with lives-saved estimate

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for local frontend dev)
- Python 3.11+ (for local backend dev)

### Run with Docker Compose

```bash
# Clone and enter directory
cd golden-hour-grid

# Start all services
docker-compose up -d

# Services:
# - PostgreSQL/PostGIS: localhost:5432
# - OSRM: localhost:5000
# - Backend API: localhost:8000 (docs at /docs)
# - Dashboard: localhost:3000
# - QR PWA: localhost:3001
```

### Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Configure DATABASE_URL, OSRM_URL, etc.
uvicorn main:app --reload
```

**Dashboard:**
```bash
cd frontend/dashboard
npm install
npm run dev
```

**QR PWA:**
```bash
cd frontend/qr-pwa
npm install
npm run dev
```

## API Endpoints

### Planning (Dashboard)
- `GET /api/v1/grid/{corridor_id}/coverage` — Coverage statistics
- `GET /api/v1/grid/{corridor_id}/trauma-deserts` — Ranked desert stretches
- `POST /api/v1/placement/run` — Run placement optimization
- `POST /api/v1/simulation/run` — Run Monte Carlo simulation
- `POST /api/v1/calibration/{corridor_id}/run` — Run calibration
- `POST /api/v1/district-reports/{corridor_id}/generate` — Generate district report cards

### Response (All Channels)
- `POST /api/v1/dispatch` — Core dispatch (used by QR, WhatsApp, SMS)
- `POST /api/v1/scan-logs` — Log scan from any channel
- `POST /api/v1/emergency-cards/create` — Create encrypted emergency card
- `POST /api/v1/emergency-cards/access` — Access emergency card
- `POST /api/v1/whatsapp/webhook` — WhatsApp webhook
- `POST /api/v1/sms/incoming` — Incoming SMS
- `POST /api/v1/sms/missed-call` — Missed call handler

## Demo Script (2 Minutes)

1. **Coverage Map** — Show NH-32 with red trauma-desert stretches and dead-zone overlay
2. **Optimizer** — Run placement, show coverage rising from X% to Y% within 60 min; switch to night/monsoon
3. **QR Scan** — Scan simulated crash QR → shows dispatch choice + hospital pre-alert
4. **WhatsApp** — Demo chat simulator with location pin → same dispatch
5. **Offline** — Enable airplane mode → cached page loads → SMS fallback → reply received
6. **Calibration** — Show panel updating → lives-saved estimate → district report card

## Data Sources & Limitations

> **All simulated data is clearly labeled on screen. No claim of real-world accuracy beyond the pilot corridor.**

- **Hospitals**: MoHFW directory, PM-JAY empanelled list, data.gov.in — some trauma capability fields simulated
- **First-Aid Nodes**: OSM (fuel stations, restaurants), NHAI toll plazas — many simulated for coverage
- **Ambulance Bases**: GVK EMRI 108 public info limited — simulated bases labeled
- **Crash Density**: MoRTH annual tables (state/highway level) — point data (iRAD) restricted; simulated density layer
- **Traffic (AADT)**: NHAI published counts where available; otherwise documented estimates
- **Mobile Coverage**: OpenCellID + simulated dead zones for demo
- **Routing**: OSRM on OSM Tamil Nadu extract — drive times are estimates, not real-time

## Visual Theme

White, black, and blue only (`#FFFFFF`, `#000000`, `#0066CC` + semantic colors for coverage bands).

## Project Structure

```
golden-hour-grid/
├── docker-compose.yml
├── infra/
│   └── init-db.sql
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   └── app/
│       ├── core/           # config, database
│       ├── models/         # SQLAlchemy models
│       ├── schemas/        # Pydantic schemas
│       ├── services/       # Business logic
│       └── api/v1/         # FastAPI routes
├── frontend/
│   ├── dashboard/          # Authority dashboard (Next.js + MapLibre)
│   └── qr-pwa/             # Bystander QR page (Next.js PWA)
└── docs/
    └── presentation.md     # 8-slide deck content
```

## License

Prototype for PanIIT x CoERS IIT Madras Road Safety Hackathon 2027.

## Team

Built for Theme 3: Emergency Care that Saves Crash Victims.