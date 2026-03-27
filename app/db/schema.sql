-- TrustCredo ID Verify — full schema
-- Run via: python scripts/setup_db.py

-- ── Watchlist ───────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS watchlist_entries (
    uid             TEXT PRIMARY KEY,
    entry_type      TEXT NOT NULL,          -- Individual / Entity / Vessel / Aircraft
    last_name       TEXT NOT NULL,
    first_name      TEXT,
    title           TEXT,
    remarks         TEXT,
    list_source     TEXT NOT NULL,          -- SDN | CONSOLIDATED
    is_active       BOOLEAN DEFAULT TRUE,
    ingested_at     TIMESTAMPTZ DEFAULT NOW(),
    last_updated    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS watchlist_aliases (
    id          SERIAL PRIMARY KEY,
    entry_uid   TEXT REFERENCES watchlist_entries(uid) ON DELETE CASCADE,
    alias_type  TEXT,
    last_name   TEXT NOT NULL,
    first_name  TEXT
);

CREATE TABLE IF NOT EXISTS watchlist_programs (
    id          SERIAL PRIMARY KEY,
    entry_uid   TEXT REFERENCES watchlist_entries(uid) ON DELETE CASCADE,
    program     TEXT NOT NULL
);

-- ── Verifications ───────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS verifications (
    id                  TEXT PRIMARY KEY,           -- e.g. vc_abc123
    first_name          TEXT NOT NULL,
    last_name           TEXT NOT NULL,
    document_type       TEXT,
    status              TEXT DEFAULT 'pending',     -- pending | passed | failed | review
    overall_risk        TEXT DEFAULT 'UNKNOWN',     -- LOW | REVIEW | BLOCKED
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    completed_at        TIMESTAMPTZ
);

-- ── Screening Audit Log ─────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS screening_log (
    id              SERIAL PRIMARY KEY,
    verification_id TEXT REFERENCES verifications(id),
    queried_name    TEXT NOT NULL,
    match_found     BOOLEAN NOT NULL,
    match_uid       TEXT,
    match_score     INT,
    matched_name    TEXT,
    lists_screened  TEXT[],
    screened_at     TIMESTAMPTZ DEFAULT NOW()
);

-- ── Ingestion Log ───────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS ingestion_log (
    id              SERIAL PRIMARY KEY,
    list_source     TEXT NOT NULL,
    entries_loaded  INT,
    status          TEXT,               -- success | failed
    error_message   TEXT,
    ran_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ── Indexes ─────────────────────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_entries_lastname    ON watchlist_entries(lower(last_name));
CREATE INDEX IF NOT EXISTS idx_entries_active      ON watchlist_entries(is_active);
CREATE INDEX IF NOT EXISTS idx_aliases_lastname    ON watchlist_aliases(lower(last_name));
CREATE INDEX IF NOT EXISTS idx_screening_verif_id  ON screening_log(verification_id);
CREATE INDEX IF NOT EXISTS idx_verifications_risk  ON verifications(overall_risk);
