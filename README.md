# EcoTrajet

EcoTrajet is a small multimodal routing service. It takes coordinates, matches nearby stations, calculates the road part with OSRM, computes the rail part with a NetworkX graph, and returns distance, duration and CO2 values.

## What is in the repo

- Next.js frontend for a simple dashboard and map
- FastAPI backend for routing and data checks
- OSRM for road routing
- NetworkX for the rail graph
- GeoPandas and Parquet for ADEME emission factors and station matching

## Runtime data

The backend expects these files to be present:

- `backend/data/ademe_base_empreinte.parquet`
- `backend/data/sncf_stations.geojson`
- `backend/data/sncf_stations_network.json`

They are produced by `backend/scripts/seed_data.py` (`make seed`, ~10 s) from public open data:

| Source | Used for |
|---|---|
| [SNCF GTFS](https://transport.data.gouv.fr/datasets/horaires-sncf) (TGV, Intercités, TER) | rail graph and stations |
| [ADEME Base Carbone](https://data.ademe.fr/datasets/base-carboner) | emission factors |

`--offline-demo` needs no network: it uses a committed Base Carbone excerpt (`backend/data/samples/`) and a hand-made graph of 9 hubs. The tests use the same demo data.

Emission factors, in g CO₂e per passenger.km:

| Mode | Base Carbone element | Factor |
|---|---|---|
| TGV (2022) | 43256 | 2.93 |
| Intercités (2022) | 43272 | 7.5 |
| TER (2022) | 43255 | 27.7 |
| Car, average (2023) | 43809 | 160 |

## API

### GET /health

Returns a JSON status object.

```bash
curl --noproxy "*" -sS http://127.0.0.1:8000/health | jq .
```

The normal response is:

```json
{
  "status": "healthy",
  "datasets_loaded": true,
  "version": "1.0.0"
}
```

If the data files are missing, the app returns a 503 response with a JSON payload instead of crashing.

### POST /api/v1/routing/multimodal

This route accepts a trip request and returns a multimodal itinerary.

```bash
curl --noproxy "*" -sS \
  -X POST http://127.0.0.1:8000/api/v1/routing/multimodal \
  -H 'Content-Type: application/json' \
  -d '{
    "origin": {"lat": 48.8566, "lon": 2.3522},
    "destination": {"lat": 45.7640, "lon": 4.8357}
  }'
```

The result contains route segments, totals, and metadata.

A train segment can carry `expected_late_share`: the share of late trains expected on that route this month. It is `null` for most station pairs (see [Late trains](#late-trains)).

### GET /api/v1/agent-tools/schema

This endpoint exposes the tool schema for an agent.

```bash
curl --noproxy "*" -sS http://127.0.0.1:8000/api/v1/agent-tools/schema
```

The schema describes the `calculate_multimodal_trip` function. Its parameters are generated from the `/api/v1/agent-tools/calculate-trip` request model (`origin` and `destination` addresses).

## Trip assistant

The assistant answers trip questions in plain language ("From Toulouse, which is fastest to reach: Montpellier or Bordeaux?"). A language model picks one of two tools, the tools call the API above, and the model is told to use only the figures they return. It has no data on bookings, prices or live timetables and declines those questions.

It works with any OpenAI-compatible chat completions API, hosted or local. With the backend running:

```bash
export LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=your_model   # and LLM_API_KEY if needed
PYTHONPATH=backend python -m app.assistant "How much CO2 for Paris to Lyon?"
```

The same tools are available to MCP clients over stdio:

```bash
PYTHONPATH=backend python -m app.assistant.mcp_server
```

Both read the backend address from `TRIP_API_URL` (default `http://127.0.0.1:8000`).

Measured on 2026-12-25 on 20 questions, three runs, with `claude-haiku-5-5`: right tool and arguments 20/20 in each run, right outcome 19, 18 and 19 out of 20, and 2 answers per run flagged for a number absent from the tool results. Read one by one, the flagged answers contained no wrong trip figure, but 6 of the 60 answers were in the wrong language. The model was called through a command line that emulates tool calling, on a small set of easy questions: see [the full results and their limits](backend/bench/ASSISTANT_RESULTS.md).

## Local setup

### Backend

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
python backend/scripts/seed_data.py --offline-demo
PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Use `--noproxy "*"` when a network proxy rewrites `localhost` calls.

### Frontend

```bash
npm install
npm run dev
```

### Docker

Compose runs a self-hosted OSRM on all of France. Build its graph once (download ~4.5 GB, preprocessing peaks above 11 GB RAM, so give WSL/Docker swap). The data lives in `OSRM_DATA_DIR` (default `~/.cache/eco-trajet/osrm`), never in the repo:

```bash
make osrm-download   # Geofabrik France extract, resumable, md5-checked, writes manifest.json
make osrm-data       # osrm-extract / partition / customize (MLD, car profile)
```

Set `OSRM_REGION=europe/france/rhone-alpes` for a smaller extract, and change the `osrm` service command to `rhone-alpes.osrm` to match.

OSRM keeps the France graph in RAM (~5.6 GB). To use less memory, set the `osrm` service command to `osrm-routed --algorithm mld --mmap /data/france.osrm` (slower queries).

```bash
make run
# or
docker compose up --build
```

## Data pipeline

The project keeps data local and explicit:

- ADEME factors are extracted from the official Base Carbone export (V23.6, per passenger.km; element ids in `ADEME_FACTORS`, `backend/scripts/seed_data.py`) and stored as Parquet. An element that is missing, not "Valide générique" or not per passenger.km fails the build.
- the rail graph is built from the SNCF GTFS: one edge per pair of consecutive stops of a rail trip (replacement coaches are dropped), with the median timetabled duration over all trips and the train type (TGV / Intercités / TER) that runs it most. It is stored as a NetworkX node-link JSON (~2,500 stations, ~4,000 edges).
- the stations of that graph are written as GeoJSON for the spatial index

This avoids a heavier database layer for the first version and keeps the routing pipeline readable.

## Late trains

SNCF publishes, per month, how many TGV and Intercités trains arrived late on each route. `backend/ml/` predicts that share for the next 3 months. It says nothing about one given train.

```bash
pip install -r backend/requirements-ml.txt
make delay-model   # download, train, compare with the current model, export
```

On the last 12 months (2025-10 to 2026-09), never used for training, gradient boosting has a mean error of 4.94 points against 5.55 for the route's past average, the best of three baselines. It covers 151 station pairs, mostly to and from Paris. Data, method, results and limits: [docs/delay-risk.md](docs/delay-risk.md).

The API only reads the exported file, and works without it.

## Engineering choices

Rail emissions are computed per edge with the factor of the train type that runs it, so a trip mixing TGV and TER legs is not priced as all-TGV.

The SNCF feed has no shapes, so edge distances are straight lines between consecutive stops. This underestimates rail distance by roughly 8–15% (Paris–Lyon: 391 km vs 427 km by rail).

The ADEME data is also local. The project turns the source values into a Parquet file so lookup stays cheap and does not depend on a remote service.

## Tests

The backend tests live under `backend/tests`.

```bash
PYTHONPATH=backend python -m pytest backend/tests
```

The frontend uses Jest and needs Node/npm installed in the environment.

## Limits

- This is not a full national railway model.
- Rail distances are straight lines between consecutive stops (see above).
- The rail path minimises distance, not travel time.
- The service is built for route calculation and carbon estimates rather than a full transport data warehouse.
