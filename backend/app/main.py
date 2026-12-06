import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.api import admin
from app.core.config import APP_VERSION, CORS_ORIGINS
from app.core.database import client, db, db_state
from app.core.errors import install_error_handlers
from app.core.indexes import ensure_indexes

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

@asynccontextmanager
async def lifespan(_: FastAPI):
    await ensure_indexes(db)
    yield
    client.close()


app = FastAPI(title="FieldCollect API", version=APP_VERSION, lifespan=lifespan)

api_router = APIRouter(prefix="/api")


@api_router.get("/health")
async def health():
    state = await db_state()
    return {"status": "ok" if state == "connected" else "degraded", "db": state, "version": APP_VERSION}


install_error_handlers(app)
app.include_router(api_router)
app.include_router(admin.router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
