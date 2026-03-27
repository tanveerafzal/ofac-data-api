from fastapi import APIRouter, Depends, BackgroundTasks
from app.core.security import require_api_key
from app.services.screening import screen_name
from app.services.ofac_ingest import run_full_ingest, get_last_ingest_status

# ── Screening ────────────────────────────────────────────────────────────────
screen_router = APIRouter(prefix="/screen", tags=["Screening"])

@screen_router.get("/{name}")
async def screen_by_name(
    name: str,
    _: str = Depends(require_api_key)
):
    """Quick name screen against OFAC lists. No verification record created."""
    result = screen_name(queried_name=name)
    return result

# ── Ingestion ─────────────────────────────────────────────────────────────────
ingest_router = APIRouter(prefix="/ingestion", tags=["Ingestion"])

@ingest_router.get("/status")
async def ingestion_status(_: str = Depends(require_api_key)):
    """Returns the last ingest run status for each OFAC list."""
    return get_last_ingest_status()

@ingest_router.post("/trigger")
async def trigger_ingest(
    background_tasks: BackgroundTasks,
    _: str = Depends(require_api_key)
):
    """Manually trigger a full OFAC re-ingest in the background."""
    background_tasks.add_task(run_full_ingest)
    return {"message": "OFAC ingest triggered in background. Check /ingestion/status for progress."}
