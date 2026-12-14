# Golden Hour Grid — 8-Slide Deck

**PanIIT x CoERS IIT Madras Road Safety Hackathon 2027**
**Theme 3: Emergency Care that Saves Crash Victims**

---

## Slide 1: Title

**Golden Hour Grid**
*Trauma Desert Mapping + Multi-Channel Emergency Response*

**Pilot:** NH-32 Chennai → Tiruchirappalli (330 km)
**Hackathon:** PanIIT x CoERS IIT Madras 2027
**Theme:** Emergency Care that Saves Crash Victims

**Team:** [Team Name]
**Date:** 2026

---

## Slide 2: The Problem — Four Gaps That Kill

| Gap | Reality |
|-----|---------|
| **1. No trauma-desert map** | Nobody knows which highway stretches are >60 min from a trauma-capable hospital |
| **2. Ambulances misplaced** | 108 bases and NHAI toll-plaza ambulances don't match actual coverage need |
| **3. Bystander hesitation** | Fear of police harassment, payment demands, legal liability |
| **4. Connectivity dead zones** | Weak/no mobile data at crash sites; victims/bystanders often have no app |

**Result:** In India, ~50% of crash victims die before reaching definitive trauma care. The "Golden Hour" is lost in the "Golden Desert."

---

## Slide 3: Solution — One Loop, Three Layers

```
┌─────────────────────────────────────────────────────────────┐
│  LAYER A: GRID (Authority Dashboard)                        │
│  • Coverage map (1km cells, color bands)                    │
│  • Trauma-desert ranking (traffic × crash weight)           │
│  • Placement optimizer (max-coverage / p-median)            │
│  • What-if slider, hour/weather aware, lives-saved sim      │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │ Scan logs + actual times
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  LAYER B: MULTI-CHANNEL RESPONSE (Bystander)                │
│  • Raksha QR Page (PWA, no install, 3 languages)            │
│  • WhatsApp Bot (location pin → hospital + first aid)       │
│  • Offline PWA + SMS/Missed Call fallback                   │
│  • Smart dispatch: trauma-capable hospital + first-aid node │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  LAYER C: FEEDBACK LOOP                                     │
│  • Every scan logs: channel, time, est/actual arrival       │
│  • Calibration job updates drive-time matrix                │
│  • Persistently slow stretches → priority deserts           │
└─────────────────────────────────────────────────────────────┘
```

---

## Slide 4: Layer A — Grid Dashboard (Live Demo)

**Coverage Map** — Every 1 km scored by drive time to nearest *trauma-capable* hospital:
- 🟢 <30 min (Good)
- 🟠 30–60 min (Acceptable)
- 🔴 >60 min (Trauma Desert)

**Trauma-Desert Ranking** — Stretches >60 min, weighted by:
- Traffic exposure (AADT)
- Crash density (MoRTH aggregates + simulated layer)

**Placement Optimizer** — Counts existing assets first (108 bases, NHAI toll ambulances, patrol vehicles), then suggests *new* ambulances + dhaba/fuel-pump first-aid nodes only where gaps remain.

**What-If Slider** — Instant before/after coverage comparison.
**Hour/Weather Aware** — Recompute for night, monsoon, festival traffic.
**Lives-Saved Simulator** — Monte Carlo (10k iterations), all assumptions on screen.
**District Report Cards** — Shareable public scorecards per district.

---

## Slide 5: Layer B — Multi-Channel Response (Live Demo)

| Channel | How It Works | Works Without |
|---------|--------------|---------------|
| **QR Page (PWA)** | Scan sticker → GPS → nearest trauma hospital + first-aid node + 108/112 buttons + first-aid steps | App install, victim smartphone |
| **WhatsApp Bot** | Send location pin to one number → reply in your language with hospital, node, call button, steps | App install, mobile data (low bandwidth) |
| **Offline PWA** | First visit caches hospital list, nodes, steps, numbers → loads without data | Mobile data |
| **SMS / Missed Call** | Sticker prints missed-call # + SMS keyword "HELP <landmark> KM<marker>" → SMS reply with nearest help | Smartphone, mobile data, app |

**All channels call the SAME dispatch service** — capability-aware routing (trauma-capable hospital preferred over merely nearest).

**Smart Dispatch Output:**
- Nearest trauma hospital (with blood bank, CT, specialists flags)
- Nearest first-aid node (dhaba/pump/toll with kit + trained staff)
- Estimated ambulance & hospital arrival times
- Simulated hospital pre-alert
- Good Samaritan law note + Cashless scheme note ("verify before citing")

---

## Slide 6: Layer C — Feedback Loop That Improves Itself

**Every scan from ANY channel logs:**
- Channel type (QR / WhatsApp / SMS / Missed Call / Offline Queue)
- Scan timestamp, location, accuracy
- Estimated ambulance arrival, estimated hospital arrival
- Actual ambulance arrival, actual hospital arrival (when available)

**Nightly Calibration Job:**
1. Groups scan logs by route, hour, weather
2. Computes: `error = actual − estimated`
3. Creates calibration points in DB
4. Flags stretches where `error ≥ 5 min` consistently (≥3 samples)

**Result:** Grid's drive-time estimates self-correct. Persistently slow stretches become priority deserts for next placement round.

---

## Slide 7: Novelty & Measurable Impact

| Innovation | Why It Matters |
|------------|----------------|
| **Planning + Response Loop** | Most entries do one or the other; we close the loop |
| **Capability-Aware Routing** | Picks trauma-capable hospital, not just nearest |
| **Dhaba/Pump First-Aid Nodes** | Uses existing 24×7 highway businesses as missing first link |
| **Self-Improving Map** | Real scan-to-arrival times recalibrate coverage |
| **Works on Any Channel** | QR, WhatsApp, Offline PWA, SMS, Missed Call — no app, no data, no victim phone needed |
| **Dead-Zone Awareness** | Grid marks weak coverage; those stretches get SMS/offline path first |

**Measurable Outputs (Pilot NH-32):**
- **Coverage within 60 min:** X% → Y% after optimization
- **Trauma-desert km reduced:** Z km
- **Estimated lives saved/year:** N (Monte Carlo, 95% CI shown, all assumptions listed)
- **District report cards:** 7 districts graded A–F

---

## Slide 8: Tech Stack, Data & Next Steps

**Tech Stack:**
- Frontend: Next.js 14 + MapLibre GL (Dashboard), Next.js PWA + Service Worker (QR)
- Backend: FastAPI (Python 3.11), PostgreSQL + PostGIS, OSRM (self-hosted), Redis
- Optimization: PuLP (ILP for max-coverage), NumPy (Monte Carlo)
- Deployment: Docker Compose, free-tier hosting ready

**Data Sources (Labeled On-Screen):**
- Real: OSM roads/amenities, MoHFW/PM-JAY hospitals, OSRM routing, WorldPop
- Simulated (clearly marked): Crash density points, many ambulance bases, first-aid nodes, mobile dead zones, traffic AADT estimates

**Next Steps:**
1. Integrate real iRAD crash data (when accessible)
2. Partner with NHAI for toll-plaza ambulance telemetry
3. Pilot with Tamil Nadu 108 (GVK EMRI) for actual response-time feeds
4. Expand to NH-44, NH-48, other Golden Quadrilateral corridors
5. Add hospital bed/OT availability API for real-time dispatch

**Golden Hour Grid** — Because the first 60 minutes decide the rest of a life.