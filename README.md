# Aerosync

A multi-agent flight-disruption operations platform. When a flight crosses the
**2-hour delay mark**, four agents run in sequence — **Maintenance → Scheduling →
Resource → Decision Support** — to resolve the disruption before it gets dragged
into a formal regulatory compensation claim, wherever that's operationally
possible.

This works for **any** flight in the database that crosses the threshold, not one
hardcoded case — see `backend/app/seed_data.py` for six varied seed flights,
three of which produce three genuinely different outcomes (full recovery,
partial recovery, and escalation) so the pipeline isn't just a scripted happy path.

## Tech stack

| Component | Choice |
|---|---|
| LLM | Llama 3.1 8B via Ollama (local inference) |
| LLM framework | LangChain (`langchain-ollama`) |
| Multi-agent orchestration | **LangGraph** — see "Why LangGraph" below |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector DB | ChromaDB (dev, embedded) → swappable to Milvus (scale) |
| Backend | FastAPI |
| Database | PostgreSQL (SQLAlchemy ORM) |
| Frontend | React (Vite) |

### Why LangGraph over CrewAI

This is a deterministic sequential pipeline with one genuine branch: if
Scheduling finds no recovery option, the case skips Resource entirely and goes
straight to Decision Support for an escalation summary. LangGraph's explicit
state machine (`backend/app/agents/graph.py`) models that branch directly with
`add_conditional_edges` — a cleaner fit than CrewAI's crew/task abstraction for
a pipeline this linear and rule-governed.

## What's real public data, and what isn't (read this)

Being upfront about this, since "publicly available data" was the brief:

| Data | Source | Real? |
|---|---|---|
| Airport reference data (name, coordinates, ICAO codes) | [OurAirports](https://github.com/davidmegginson/ourairports-data) | **Real**, pulled directly from their public CSV (`backend/data/airports_seed.json`) |
| Regulatory thresholds (UK261/EU261, US DOT tarmac rule) | Regulation (EC) 261/2004, 14 CFR 259.4 | **Real**, paraphrased into `backend/app/data_sources/regulations.py` for embedding |
| BTS delay-cause taxonomy | US Bureau of Transportation Statistics, 14 CFR 234.4 | **Real** |
| Live aircraft position | [OpenSky Network](https://opensky-network.org) | **Real, working client** (`backend/app/data_sources/opensky.py`) — but it only gives ADS-B position data, not schedules or delays; there is no free public API for those |
| Flight schedules, delay minutes, fault descriptions | — | **Simulated** — no free public API provides live commercial delay data; a real deployment would plug in a licensed feed (FlightAware AeroAPI, OAG) here |
| Spare aircraft / parts inventory / engineer roster | — | **Simulated, but DB-backed** (`models.Engineer`, `models.PartInventory`, `models.SpareAircraft`) — this is proprietary airline/MRO data (Sabre, AIMS, AMOS/TRAX, etc.); there's no public source for it, and there shouldn't be. Two independent recovery paths are modeled: **swap** (spare aircraft) and **repair-in-place** (qualified engineer + in-stock part, matched by fault keyword) — Scheduling picks whichever resolves faster. Add more engineers/parts/spares via `POST /resources/*` (or the **Resources** tab in the UI) and every subsequent run picks it up immediately — no code change or restart needed |

The agent reasoning (MEL dispatch logic, regulatory interpretation, crew duty
concepts) is real domain knowledge; the specific flights on the ops board are a
realistic simulation, generalized across six different aircraft/routes/outcomes
rather than one scripted case.

## Architecture

```
frontend/ (React + Vite)
  └── calls → backend/ (FastAPI)
                ├── routers/flights.py      GET  /flights, /flights/{id}, POST /flights (add a new flight)
                ├── routers/aerosync.py     POST /aerosync/run/{flight_id}  ← triggers the graph
                ├── routers/data.py         GET  /data/airports, /data/opensky/{icao24}
                ├── routers/dashboard.py    GET  /dashboard/stats  ← KPIs, charts, recent cases across ALL runs
                ├── routers/resources.py    GET/POST /resources/engineers, /parts, /spare-aircraft
                ├── agents/graph.py         LangGraph state machine (4 nodes + 1 conditional edge)
                ├── agents/{maintenance,scheduling,resource,decision}_agent.py
                ├── agents/vectorstore.py   Chroma + all-MiniLM-L6-v2, swappable to Milvus
                ├── agents/recovery_options.py   simulated spare-aircraft pool (see honesty table)
                ├── data_sources/opensky.py       real OpenSky client
                ├── data_sources/ourairports.py   real airport reference loader
                ├── data_sources/regulations.py   real regulation summaries (RAG corpus)
                ├── models.py / database.py       PostgreSQL via SQLAlchemy
                └── seed_data.py                  6 flights, 3 distinct outcomes
```

## Setup

### Option A — Docker Compose (recommended)

```bash
docker compose up -d
docker compose exec ollama ollama pull llama3.1:8b   # first run only, ~4.7GB
docker compose exec backend python -m app.seed_data
```

Then open http://localhost:5173. The API is at http://localhost:8000/docs
(FastAPI's auto-generated Swagger UI).

### Option B — run locally

```bash
# 1. Ollama
ollama serve &
ollama pull llama3.1:8b

# 2. Postgres — point DATABASE_URL at any Postgres instance, e.g.:
docker run -d -p 5432:5432 -e POSTGRES_USER=aerosync -e POSTGRES_PASSWORD=aerosync -e POSTGRES_DB=aerosync postgres:16-alpine

# 3. Backend
cd backend
cp .env.example .env      # adjust DATABASE_URL if needed
pip install -r requirements.txt
python -m app.seed_data
uvicorn app.main:app --reload

# 4. Frontend
cd frontend
npm install
npm run dev
```

## Testing

```bash
cd backend
pip install pytest
pytest tests/ -v
```

These tests monkeypatch the LLM and embedding-retrieval calls to fast,
deterministic fakes, so they verify the **orchestration logic** — routing,
the conditional escalation branch, distance-band math, compensation
calculations, DB persistence — without needing Ollama or internet access to
the embedding model. They cover three distinct real flights with three
distinct outcomes (see `backend/tests/test_pipeline.py`), not one hardcoded
happy path.

To smoke-test the **real** LLM + embedding stack once Ollama is running:

```bash
curl -X POST http://localhost:8000/aerosync/run/1
```

(assuming flight id 1 is MA287 after seeding — check `GET /flights` for actual ids).

> **Note on how this was built:** in the sandbox used to build this, importing
> `langchain_ollama` triggers a native-extension crash (`transformers`/`tokenizers`
> hitting a restriction specific to that sandbox) — not something expected on a
> normal machine or in the Docker setup above. To work around it, `llm.py` and
> `vectorstore.py` import their heavy dependencies lazily inside functions rather
> than at module load time, and the automated tests mock those functions out
> entirely. The orchestration logic itself (routing, business rules, API
> contracts) was fully verified; the actual Llama 3.1 8B / MiniLM inference
> calls were not run end-to-end in that sandbox and should be smoke-tested in
> your own environment with the curl command above.

## Extending this

- **More flights**: add entries to `FLIGHTS` in `backend/app/seed_data.py`, or build a real ingestion endpoint against a licensed schedule/status feed.
- **Milvus instead of Chroma**: set `VECTOR_BACKEND=milvus` and `MILVUS_URI` in `.env`, `pip install langchain-milvus pymilvus` — `vectorstore.py` already branches on this.
- **Real fleet/crew data**: replace `agents/recovery_options.py`'s in-memory pool with a call into your airline's actual ops/fleet-management API.
- **More regulatory jurisdictions**: add entries to `data_sources/regulations.py` — they're embedded automatically on next startup.
#   A e r o s y n c  
 