from fastapi import FastAPI
from app.api.verify import router as verify_router
from app.api.watchlist import screen_router, ingest_router

app = FastAPI(
    title="TrustCredo ID Verify API",
    description="Identity verification + OFAC watchlist screening",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(verify_router)
app.include_router(screen_router)
app.include_router(ingest_router)

# ── Health ───────────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "service": "TrustCredo ID Verify"}
