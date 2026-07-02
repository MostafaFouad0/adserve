# AdServe

A lightweight ad-serving backend. It lets advertisers create campaigns, upload creatives, and serve targeted ads to publishers in real time — while tracking impressions and budget spend asynchronously in the background.

## Features

- **Campaign management** — create campaigns with budgets, targeting rules, and creatives; activate, pause, or complete them.
- **Real-time ad serving** — match a publisher's request (country, device, interests) against active campaigns using Redis-backed targeting sets, with budget enforcement on every request.
- **Creative uploads** — upload image creatives to S3-compatible storage and get back a public URL.
- **Async impression tracking** — every served ad is published as an event to Kafka and consumed into Postgres, keeping the hot serving path fast while impressions are durably recorded.

## Architecture

```
                 ┌─────────────┐
  Client ───────▶│   FastAPI   │
                 └──────┬──────┘
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
   ┌─────────┐     ┌─────────┐     ┌─────────┐
   │  Redis  │     │  Kafka  │     │   S3    │
   │(targeting│    │(events) │     │(creatives)
   │ + budget)│    └────┬────┘     └─────────┘
   └─────────┘          │
                         ▼
                  ┌─────────────┐
                  │  Postgres   │
                  │ (campaigns, │
                  │ impressions)│
                  └─────────────┘
```

- **FastAPI** serves the HTTP API.
- **Redis** holds active-campaign targeting data (`targeting:{country}:{device}:{interest}` sets) and per-campaign spend counters, so ad serving never has to hit Postgres on the hot path.
- **Kafka** (via [FastStream](https://faststream.airt.ai/)) decouples ad serving from impression persistence — serving an ad publishes an event, a separate consumer writes it to the database.
- **Postgres** is the system of record for campaigns and impressions.
- **S3-compatible storage** (Supabase Storage / MinIO) stores creative files.

## API

| Method | Path              | Description                                              |
|--------|-------------------|-----------------------------------------------------------|
| POST   | `/campaigns/`     | Create a new campaign                                     |
| PATCH  | `/campaigns/status` | Change a campaign's status (`active` / `paused` / `completed`) |
| POST   | `/ads/serve`      | Serve a targeted ad to a publisher                         |
| POST   | `/creatives/upload` | Upload a creative file, returns its storage key and public URL |

### Serving an ad

`POST /ads/serve` accepts the publisher ID and the viewer's context (country, device, interests), looks up matching active campaigns in Redis, checks the campaign's budget, and returns a creative to display — while asynchronously recording the impression for cost tracking.

## Data model

- **Campaign** — `advertiser_id`, `name`, `status` (`draft` / `active` / `paused` / `completed`), `budget`, `daily_budget`, `targets` (countries, devices, interests), `creatives`, `start_date`, `end_date`.
- **Impression** — `campaign_id`, `publisher_id`, `country`, `device`, `interests`, `cost`, `served_at`.

## Getting started

### Prerequisites

- Python 3.13
- [uv](https://docs.astral.sh/uv/) (used to run the app)
- Docker (for Postgres, Redis, Kafka, and MinIO)

### 1. Configure environment

Create a `.env` file with:

```
DATABASE_URL=
REDIS_URL=
KAFKA_BOOTSTRAP_SERVERS=
S3_ENDPOINT_URL=
S3_ACCESS_KEY=
S3_SECRET_KEY=
S3_BUCKET_NAME=
APP_ENV=
DEBUG=
```

### 2. Start everything

```bash
./run.sh
```

This starts the Docker services (Postgres, pgAdmin, Redis, Zookeeper, Kafka, and MinIO), runs database migrations, and starts the API with `uvicorn` in reload mode.

The API will be available at `http://localhost:8000`.

## Running tests

```bash
pytest
```

Tests use `pytest-asyncio` and `httpx.AsyncClient` against the FastAPI app directly, with the database, Redis, S3, and Kafka dependencies mocked — no live infrastructure required.
