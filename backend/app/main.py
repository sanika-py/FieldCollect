import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import admin, auth, borrowers, dashboard, loans, reconciliation, recovery, transactions, verification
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
app.include_router(auth.router)
app.include_router(borrowers.router)
app.include_router(loans.router)
app.include_router(transactions.router)
app.include_router(verification.router)
app.include_router(reconciliation.router)
app.include_router(recovery.router)
app.include_router(dashboard.router)

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class _CORSMiddleware(BaseHTTPMiddleware):
    """Reflect the request Origin so browsers can use withCredentials=true from any origin."""

    async def dispatch(self, request: Request, call_next):
        origin = request.headers.get("origin")

        # Handle CORS preflight
        if request.method == "OPTIONS" and origin:
            resp = Response(status_code=200)
            resp.headers["Access-Control-Allow-Origin"] = origin
            resp.headers["Access-Control-Allow-Credentials"] = "true"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS, PATCH"
            resp.headers["Access-Control-Allow-Headers"] = "content-type, authorization, x-requested-with"
            resp.headers["Access-Control-Max-Age"] = "600"
            resp.headers["Vary"] = "Origin"
            return resp

        response = await call_next(request)

        if origin:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Vary"] = "Origin"

        return response


@app.middleware("http")
async def block_cross_site_writes(request: Request, call_next):
    site = request.headers.get("sec-fetch-site")
    # Allow same-origin and same-site (covers proxied preview environments); block only cross-site
    if request.method in UNSAFE_METHODS and site not in (None, "same-origin", "same-site"):
        return JSONResponse({"error": {"code": "CSRF_BLOCKED", "message": "Cross-site write requests are not allowed."}}, status_code=403)
    return await call_next(request)


app.add_middleware(_CORSMiddleware)
