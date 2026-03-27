from datetime import datetime, timezone
from rapidfuzz import fuzz
from app.db.connection import get_connection
from app.core.config import settings

LISTS_SCREENED = ["OFAC_SDN", "OFAC_CONSOLIDATED"]

def screen_name(queried_name: str, verification_id: str | None = None) -> dict:
    """
    Screen a name against the OFAC SDN + Consolidated watchlists.
    Returns structured result with match details and audit trail.
    """
    conn = get_connection()
    cur  = conn.cursor()

    cur.execute("""
        SELECT
            e.uid,
            e.last_name,
            e.first_name,
            e.entry_type,
            e.list_source,
            ARRAY_AGG(DISTINCT p.program)
                FILTER (WHERE p.program IS NOT NULL)       AS programs,
            ARRAY_AGG(DISTINCT CONCAT_WS(' ', a.first_name, a.last_name))
                FILTER (WHERE a.last_name IS NOT NULL)     AS aliases
        FROM watchlist_entries e
        LEFT JOIN watchlist_programs p ON p.entry_uid = e.uid
        LEFT JOIN watchlist_aliases  a ON a.entry_uid = e.uid
        WHERE e.is_active = TRUE
        GROUP BY e.uid, e.last_name, e.first_name, e.entry_type, e.list_source
    """)

    rows      = cur.fetchall()
    threshold = settings.watchlist_match_threshold
    q         = queried_name.strip().lower()
    best      = None
    best_score = 0

    for row in rows:
        uid        = row["uid"]
        last_name  = row["last_name"]
        first_name = row["first_name"] or ""
        full_name  = f"{first_name} {last_name}".strip().lower()
        aliases    = row["aliases"] or []

        candidates = [last_name.lower(), full_name] + [a.lower() for a in aliases if a]

        for candidate in candidates:
            score = fuzz.token_sort_ratio(q, candidate)
            if score > best_score:
                best_score = score
                best = {
                    "uid":         uid,
                    "matched_name": f"{first_name} {last_name}".strip(),
                    "entry_type":  row["entry_type"],
                    "list_source": row["list_source"],
                    "programs":    row["programs"] or [],
                    "match_score": score,
                }

    match_found = best_score >= threshold

    # Audit log
    cur.execute("""
        INSERT INTO screening_log
            (verification_id, queried_name, match_found, match_uid,
             match_score, matched_name, lists_screened, screened_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        verification_id,
        queried_name,
        match_found,
        best["uid"]          if match_found else None,
        best["match_score"]  if match_found else 0,
        best["matched_name"] if match_found else None,
        LISTS_SCREENED,
        datetime.now(timezone.utc),
    ))
    conn.commit()
    cur.close()
    conn.close()

    return {
        "queried_name":   queried_name,
        "match_found":    match_found,
        "match_score":    best["match_score"] if match_found else 0,
        "match_detail":   best if match_found else None,
        "lists_screened": LISTS_SCREENED,
        "screened_at":    datetime.now(timezone.utc).isoformat(),
    }

def determine_risk(watchlist_result: dict) -> str:
    """Map watchlist result to a TrustCredo risk level."""
    if not watchlist_result["match_found"]:
        return "LOW"
    score = watchlist_result["match_score"]
    if score >= 95:
        return "BLOCKED"
    return "REVIEW"
