# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A local web service that ingests posts from public Telegram channels, embeds them with a multilingual sentence-transformer model, projects channel vectors to 2D with UMAP, and displays an interactive semantic map in a React frontend.

## Running the service

```bash
# First run — build images and start all services
docker compose up --build -d

# Apply DB migrations (required once after first start)
docker compose exec backend alembic upgrade head

# Sync channels from channels.yaml into DB
docker compose exec backend python -m app.workers.sync_channels

# Telethon interactive auth (one-time — prompts for phone + OTP)
docker compose exec -it backend python -c "
import asyncio
from telethon import TelegramClient
from app.core.config import settings
async def auth():
    async with TelegramClient(settings.telegram_session_name, settings.telegram_api_id, settings.telegram_api_hash) as c:
        print(await c.get_me())
asyncio.run(auth())
"
```

## Pipeline commands (run in order on fresh data)

```bash
docker compose exec backend python -m app.workers.ingest_posts
docker compose exec backend python -m app.workers.process_embeddings
docker compose exec backend python -m app.workers.build_channel_map
```

The frontend only works after `build_channel_map` has written `backend/data/channel_map.json`. Before that, `GET /api/channel-map` returns 503.

The scheduler worker runs the full pipeline automatically every 60 minutes. Stop it before running pipeline steps manually to avoid UniqueViolation races on `post_embeddings`.

## Frontend development (without Docker)

```bash
cd frontend && npm install && npm run dev   # proxies /api/* to http://localhost:8000
npm run build                               # production build (served by nginx in Docker)
```

## Changing the embedding model

1. Update `EMBEDDING_MODEL` (and related `EMBEDDING_TRUST_REMOTE_CODE`, `EMBEDDING_MAX_SEQ_LENGTH`) in `.env`
2. Stop the worker: `docker compose stop worker`
3. Clear old embeddings: `docker compose exec db psql -U postgres telegram_semantic_map -c "DELETE FROM post_embeddings;"`
4. If output dimension changed, write + apply an Alembic migration to alter the vector column
5. Restart: `docker compose up -d backend worker`
6. Re-run `process_embeddings` then `build_channel_map`

Validate no duplicate channels after editing `channels.yaml`:
```bash
docker compose exec backend python -m app.workers.validate_channels
```

Smoke-test the configured model:
```bash
docker compose exec backend python backend/scripts/smoke_test_embeddings.py
```

## Architecture

### Data flow

```
channels.yaml ──► sync_channels ──► DB:channels
Telegram API  ──► ingest_posts  ──► DB:posts
DB:posts      ──► process_embeddings ──► DB:post_embeddings (Vector 384-dim)
DB:post_embeddings ──► build_channel_map ──► backend/data/channel_map.json
channel_map.json ◄── GET /api/channel-map ◄── React frontend (Plotly scatter)
```

### Key backend services

**`services/ingestion.py`** — Incremental Telethon ingestion. First run: `reverse=False` (newest-first, up to `MAX_POSTS_PER_CHANNEL`). Subsequent runs: `reverse=True, min_id=last_telegram_message_id`.

**`services/embeddings.py`** — E5-family models (`intfloat/multilingual-e5-*`) automatically receive a `"passage: "` prefix. `trust_remote_code`, `normalize_embeddings`, and `max_seq_length` are driven by config. One embedding per post (unique constraint on `post_id`).

**`services/channel_map.py`** — Core pipeline: mean-pool up to `MAX_POSTS_PER_CHANNEL` embeddings per channel → normalize → UMAP with cosine distance → write JSON cache. `n_neighbors = max(2, min(15, n_channels // 2))` handles small datasets. Falls back to PCA if UMAP fails. Channels with fewer than 3 embeddings are skipped.

**`api/channel_map.py`** — `GET /api/channel-map` serves the JSON cache (503 if missing). `POST /api/admin/build-channel-map` triggers a rebuild (requires `x-admin-token` header matching `ADMIN_TOKEN` env var).

### Frontend

`pages/Home.tsx` fetches `/api/channel-map` on mount and renders:
- `ChannelMap.tsx` — Plotly scatter using `createPlotlyComponent(Plotly)` factory from `plotly.js-dist-min`. `dragmode: "pan"`, `scrollZoom: true`. `src/plotly-dist-min.d.ts` is a required TypeScript declaration shim (the package ships no types).
- `HelpModal.tsx` — `?` button modal explaining the methodology.
- Channel card overlay (bottom-right) on point click.

### Database

Five tables: `channels`, `posts` (unique on `channel_id + telegram_message_id`), `post_embeddings` (unique on `post_id`, `Vector(384)`), `channel_windows` and `map_points` (legacy, unused by current UI). The `vector` pg extension is created in migration `0001`.

### Config (`app/core/config.py`)

All settings via pydantic-settings from `.env`. Key fields:
- `EMBEDDING_MODEL` — default `ai-sage/Giga-Embeddings-instruct` (1024-dim, Russian-focused)
- `EMBEDDING_TRUST_REMOTE_CODE` — `true` for Giga-Embeddings and other custom-code models
- `EMBEDDING_NORMALIZE` — L2-normalise output (keep `true` for cosine similarity / UMAP cosine)
- `EMBEDDING_MAX_SEQ_LENGTH` — override tokeniser max input length (4096 for Giga-Embeddings)
- `MAX_POSTS_PER_CHANNEL` — default `200`
- `PROJECTION_METHOD` — `umap` or `pca`
- `CHANNEL_MAP_CACHE_PATH` — defaults to `backend/data/channel_map.json`
- `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_SESSION_NAME`
- `ADMIN_TOKEN` — required for admin API endpoints

### Docker Compose services

| Service    | Role |
|------------|------|
| `db`       | pgvector/pg16 — stores all data |
| `backend`  | FastAPI + uvicorn `--reload`, mounts `./backend:/app` for hot reload |
| `worker`   | APScheduler running the full pipeline every 60 min |
| `frontend` | nginx serving the Vite production build |

`backend` and `worker` share the `sessions` named volume for the Telethon session file. Channel list lives in `backend/config/channels.yaml` — edit there, then run `sync_channels`.
