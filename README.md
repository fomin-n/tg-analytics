# Telegram Semantic Map

A local MVP web application that collects posts from public Telegram channels, converts them into embeddings, projects channel embeddings into a 2D semantic map, and displays how channels move over time.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Docker Compose                       │
│                                                         │
│  ┌──────────┐   ┌──────────┐   ┌────────────────────┐  │
│  │ frontend │──▶│ backend  │──▶│   PostgreSQL        │  │
│  │ (nginx)  │   │ (FastAPI)│   │   + pgvector        │  │
│  └──────────┘   └──────────┘   └────────────────────┘  │
│                      │                                  │
│               ┌──────────────┐                          │
│               │    worker    │                          │
│               │ (scheduler)  │                          │
│               └──────────────┘                          │
└─────────────────────────────────────────────────────────┘

Pipeline flow (every 60 minutes):
  Telethon ingestion → sentence-transformers embeddings
  → mean-pooled channel-window embeddings
  → PCA 2D projection → FastAPI → React + ECharts
```

## Setup

### 1. Get Telegram API credentials

Go to https://my.telegram.org/apps and create an app.
You will receive an `api_id` and `api_hash`.

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your Telegram credentials:

```
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=your_api_hash_here
```

**Never commit `.env` to version control.**

### 3. Start with Docker Compose

```bash
docker compose up --build -d
```

This starts:
- `db` — PostgreSQL 16 with pgvector
- `backend` — FastAPI app on port 8000
- `worker` — scheduled pipeline runner (every 60 min)
- `frontend` — nginx on port 5173

### 4. Run database migrations

```bash
docker compose exec backend alembic upgrade head
```

### 5. Authorize Telethon (one-time)

Telethon requires an interactive sign-in the first time. Run:

```bash
docker compose exec -it worker python -c "
import asyncio
from telethon import TelegramClient
from app.core.config import settings
async def auth():
    async with TelegramClient(settings.telegram_session_name, settings.telegram_api_id, settings.telegram_api_hash) as c:
        await c.get_me()
asyncio.run(auth())
"
```

Follow the prompts (enter phone number + verification code). The session is saved in the `sessions` Docker volume.

### 6. Run the pipeline manually (first run)

Sync channels and ingest posts:

```bash
# Sync channels from channels.yaml → DB
docker compose exec backend python -m app.workers.sync_channels

# Ingest posts from Telegram (may take a few minutes)
docker compose exec backend python -m app.workers.ingest_posts

# Generate embeddings
docker compose exec backend python -m app.workers.process_embeddings

# Build channel time windows
docker compose exec backend python -m app.workers.build_windows

# Build 2D map projection
docker compose exec backend python -m app.workers.build_map
```

### 7. Open the UI

Visit http://localhost:5173

## Running migrations

```bash
# Apply all migrations
docker compose exec backend alembic upgrade head

# Create a new migration after model changes
docker compose exec backend alembic revision --autogenerate -m "description"
```

## Running the pipeline manually

Each step can be run independently:

```bash
# Sync channels config
docker compose exec backend python -m app.workers.sync_channels

# Ingest posts from Telegram
docker compose exec backend python -m app.workers.ingest_posts

# Compute embeddings for new posts
docker compose exec backend python -m app.workers.process_embeddings

# Build channel windows for today
docker compose exec backend python -m app.workers.build_windows

# Build windows for a date range
docker compose exec backend python -m app.workers.build_windows 2026-05-01 2026-05-19

# Rebuild 2D map from all windows
docker compose exec backend python -m app.workers.build_map
```

## Admin API endpoint

To trigger the full pipeline via HTTP (local dev only):

```bash
curl -X POST http://localhost:8000/api/admin/run-pipeline \
  -H "x-admin-token: change-me"
```

Set `ADMIN_TOKEN` in `.env` to a strong value.

## Frontend development (without Docker)

```bash
cd frontend
npm install
npm run dev
```

The dev server proxies `/api` to `http://localhost:8000`.

## Embedding model

The default model is **`ai-sage/Giga-Embeddings-instruct`** — a strong Russian-focused model with 1024-dimensional output.

Key properties:
- Requires `trust_remote_code=True` (set `EMBEDDING_TRUST_REMOTE_CODE=true` in `.env`).
- Supports up to 4096 input tokens (`EMBEDDING_MAX_SEQ_LENGTH=4096`).
- GPU strongly recommended for comfortable embedding throughput on 100+ channels.

### Switching to a different model

1. Update `.env` (`EMBEDDING_MODEL`, `EMBEDDING_TRUST_REMOTE_CODE`, `EMBEDDING_MAX_SEQ_LENGTH`).
2. Stop the worker: `docker compose stop worker`
3. Clear old embeddings: `docker compose exec db psql -U postgres telegram_semantic_map -c "DELETE FROM post_embeddings;"`
4. If the new model uses a different output dimension, write an Alembic migration to alter the vector column and apply it: `docker compose exec backend alembic upgrade head`
5. Restart: `docker compose up -d backend worker`
6. Re-embed: `docker compose exec backend python -m app.workers.process_embeddings`
7. Rebuild map: `docker compose exec backend python -m app.workers.build_channel_map`

To revert to the lightweight multilingual baseline (384-dim, no GPU needed):
```
EMBEDDING_MODEL=intfloat/multilingual-e5-small
EMBEDDING_TRUST_REMOTE_CODE=false
EMBEDDING_MAX_SEQ_LENGTH=512
```
Then apply migration 0002 in reverse (`alembic downgrade 0001`) and re-embed.

Other good alternatives: `BAAI/bge-m3` (1024-dim, multilingual), `intfloat/multilingual-e5-base` (768-dim).

### Smoke-testing the model

```bash
docker compose exec backend python backend/scripts/smoke_test_embeddings.py
```

## Adding or changing channels

Edit `backend/config/channels.yaml`, then run:

```bash
docker compose exec backend python -m app.workers.sync_channels
```

To validate there are no duplicate channels after editing:

```bash
docker compose exec backend python -m app.workers.validate_channels
```

## Optional: LLM summaries

Set in `.env`:

```
LLM_PROVIDER=openai
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

Summaries are generated automatically during the next pipeline run.

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI route handlers
│   │   ├── core/         # Config, logging
│   │   ├── db/           # SQLAlchemy engine, base
│   │   ├── models/       # ORM models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   │   ├── channel_config.py   # Load channels.yaml
│   │   │   ├── channel_sync.py     # Upsert channels to DB
│   │   │   ├── ingestion.py        # Telethon ingestion
│   │   │   ├── embeddings.py       # sentence-transformers
│   │   │   ├── windows.py          # Channel-window aggregation
│   │   │   ├── projection.py       # PCA 2D projection
│   │   │   └── summaries.py        # Optional LLM summaries
│   │   ├── workers/      # CLI entry points + scheduler
│   │   └── main.py       # FastAPI app
│   ├── config/
│   │   └── channels.yaml
│   ├── alembic/
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── api/          # Axios API client
│       ├── components/   # Sidebar, SemanticMap, ChannelPanel
│       ├── pages/        # Home page
│       └── types/        # TypeScript interfaces
├── docker-compose.yml
├── .env.example
└── README.md
```

## Known limitations

- Supports public channels only (no private groups).
- Text content only — media, stickers, and polls are skipped.
- Simple mean pooling for channel-window embeddings (no weighting by recency or engagement).
- PCA projection (linear). UMAP would give better nonlinear separation but adds instability.
- The projection is refitted globally whenever `build_map` runs, so x/y scales may shift between runs. For a production version, use a fixed UMAP transform.
- Telethon requires an interactive authorization step on first use.
- No authentication on the frontend.

## Next steps (not implemented)

- UMAP with a stable frozen `transform()` for time comparison
- HDBSCAN cluster labels on the map
- Entity extraction and topic labeling per window
- Forward/repost network graph between channels
- Channel comparison side-by-side view
- Anomaly detection for sudden semantic shifts
- Representative post selection (TF-IDF centroid proximity)
- Multi-provider LLM support (Anthropic, local Ollama)
- Authentication / multi-user
- Production deployment (Kubernetes, managed DB, CDN)

## Important notice

This project collects data from public Telegram channels for research and demonstration purposes. Before any public deployment:
- Review Telegram's Terms of Service regarding automated access.
- Consider applicable data protection laws (GDPR, etc.).
- Obtain appropriate consent or confirm public data exemptions apply.
- Do not redistribute collected post content without verifying rights.
