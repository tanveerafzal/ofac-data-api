import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.security import require_api_key
from app.services.screening import screen_name, determine_risk
from app.db.connection import get_connection

router = APIRouter(prefix="/verify", tags=["Verification"])

class VerifyRequest(BaseModel):
    first_name:    str
    last_name:     str
    document_type: str | None = None   # passport | drivers_license | national_id

class VerifyResponse(BaseModel):
    verification_id: str
    status:          str
    overall_risk:    str
    watchlist:       dict
    message:         str

@router.post("", response_model=VerifyResponse)
async def verify_identity(
    payload: VerifyRequest,
    _: str = Depends(require_api_key)
):
    verification_id = f"vc_{uuid.uuid4().hex[:12]}"
    full_name       = f"{payload.first_name} {payload.last_name}"

    # ── Watchlist screening ────────────────────────────────────────────────
    watchlist_result = screen_name(
        queried_name=full_name,
        verification_id=verification_id,
    )
    risk = determine_risk(watchlist_result)

    # ── Persist verification record ────────────────────────────────────────
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("""
        INSERT INTO verifications
            (id, first_name, last_name, document_type, status, overall_risk)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        verification_id,
        payload.first_name,
        payload.last_name,
        payload.document_type,
        "review" if risk in ("REVIEW", "BLOCKED") else "passed",
        risk,
    ))
    conn.commit()
    cur.close()
    conn.close()

    # ── Build response ─────────────────────────────────────────────────────
    messages = {
        "LOW":     "Identity verified. No watchlist matches found.",
        "REVIEW":  "Possible watchlist match detected. Manual review required.",
        "BLOCKED": "High-confidence watchlist match. Transaction blocked.",
    }

    return VerifyResponse(
        verification_id=verification_id,
        status="review" if risk in ("REVIEW", "BLOCKED") else "passed",
        overall_risk=risk,
        watchlist=watchlist_result,
        message=messages[risk],
    )
