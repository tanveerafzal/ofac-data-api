import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from psycopg2.extras import execute_values
from app.db.connection import get_connection
from app.core.config import settings

OFAC_URLS = {
    "SDN":          settings.ofac_sdn_url,
    "CONSOLIDATED": settings.ofac_consolidated_url,
}

KNOWN_NAMESPACES = [
    "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/XML",
    "http://tempuri.org/sdnList.xsd",
]

def _detect_ns(root) -> str:
    """Detect the namespace from the root element tag."""
    tag = root.tag
    if tag.startswith("{"):
        return tag[1:tag.index("}")]
    return ""

def _find(el, tag, ns=""):
    """Find child element with or without namespace."""
    if ns:
        found = el.find(f"{{{ns}}}{tag}")
        if found is not None:
            return found
    return el.find(tag)

def _text(el, tag, ns="") -> str | None:
    child = _find(el, tag, ns)
    return child.text.strip() if child is not None and child.text else None

def _findall(el, tag, ns=""):
    if ns:
        found = el.findall(f"{{{ns}}}{tag}")
        if found:
            return found
    return el.findall(tag)

def ingest_list(list_source: str, xml_url: str) -> dict:
    print(f"[{datetime.now()}] ⬇  Downloading {list_source} from OFAC...")
    try:
        r = requests.get(xml_url, timeout=90)
        r.raise_for_status()
    except Exception as e:
        _log_ingest(list_source, 0, "failed", str(e))
        raise

    root = ET.fromstring(r.content)
    ns = _detect_ns(root)

    entries = _findall(root, "sdnEntry", ns)
    if not entries:
        # Try deeper search
        for known_ns in KNOWN_NAMESPACES:
            entries = root.findall(f".//{{{known_ns}}}sdnEntry")
            if entries:
                ns = known_ns
                break

    # ── Parse all entries in memory first ──────────────────────────────────
    entry_rows = []
    alias_rows = []
    program_rows = []

    for entry in entries:
        uid       = _text(entry, "uid", ns)
        last_name = _text(entry, "lastName", ns)
        if not uid or not last_name:
            continue

        entry_rows.append((
            uid, _text(entry, "sdnType", ns), last_name,
            _text(entry, "firstName", ns), _text(entry, "title", ns),
            _text(entry, "remarks", ns), list_source,
        ))

        aka_list = _find(entry, "akaList", ns)
        if aka_list is not None:
            for aka in _findall(aka_list, "aka", ns):
                aka_last = _text(aka, "lastName", ns)
                if aka_last:
                    alias_rows.append((uid, _text(aka, "type", ns), aka_last, _text(aka, "firstName", ns)))

        prog_list = _find(entry, "programList", ns)
        if prog_list is not None:
            for prog in _findall(prog_list, "program", ns):
                if prog.text:
                    program_rows.append((uid, prog.text.strip()))

    # ── Bulk insert ─────────────────────────────────────────────────────
    conn = get_connection()
    cur  = conn.cursor()
    count = len(entry_rows)

    if entry_rows:
        # Upsert entries in batches
        now = datetime.now()
        execute_values(cur, """
            INSERT INTO watchlist_entries
                (uid, entry_type, last_name, first_name, title, remarks, list_source, is_active, last_updated)
            VALUES %s
            ON CONFLICT (uid) DO UPDATE SET
                last_name    = EXCLUDED.last_name,
                first_name   = EXCLUDED.first_name,
                title        = EXCLUDED.title,
                remarks      = EXCLUDED.remarks,
                is_active    = TRUE,
                last_updated = EXCLUDED.last_updated
        """, [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], True, now) for r in entry_rows],
            page_size=500)

        # Clear old aliases/programs for all uids, then bulk insert new ones
        uids = [r[0] for r in entry_rows]
        cur.execute("DELETE FROM watchlist_aliases WHERE entry_uid = ANY(%s)", (uids,))
        cur.execute("DELETE FROM watchlist_programs WHERE entry_uid = ANY(%s)", (uids,))

        if alias_rows:
            execute_values(cur, """
                INSERT INTO watchlist_aliases (entry_uid, alias_type, last_name, first_name)
                VALUES %s
            """, alias_rows, page_size=500)

        if program_rows:
            execute_values(cur, """
                INSERT INTO watchlist_programs (entry_uid, program)
                VALUES %s
            """, program_rows, page_size=500)

    conn.commit()
    cur.close()
    conn.close()

    _log_ingest(list_source, count, "success")
    print(f"[{datetime.now()}] ✅ {list_source}: {count} entries loaded.")
    return {"list_source": list_source, "entries_loaded": count, "status": "success"}

def run_full_ingest() -> list[dict]:
    results = []
    for source, url in OFAC_URLS.items():
        try:
            results.append(ingest_list(source, url))
        except Exception as e:
            results.append({"list_source": source, "status": "failed", "error": str(e)})
    return results

def get_last_ingest_status() -> list:
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("""
        SELECT DISTINCT ON (list_source)
            list_source, entries_loaded, status, error_message, ran_at
        FROM ingestion_log
        ORDER BY list_source, ran_at DESC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(r) for r in rows]

def _log_ingest(list_source, count, status, error=None):
    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("""
            INSERT INTO ingestion_log (list_source, entries_loaded, status, error_message)
            VALUES (%s, %s, %s, %s)
        """, (list_source, count, status, error))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass  # don't let logging failure break ingestion
