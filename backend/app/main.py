from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.logging import setup_logging
from app.api.channels import router as channels_router
from app.api.map import router as map_router
from app.api.admin import router as admin_router
from app.api.channel_map import router as channel_map_router

setup_logging()

app = FastAPI(title="Telegram Semantic Map", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(channels_router)
app.include_router(map_router)
app.include_router(admin_router)
app.include_router(channel_map_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
