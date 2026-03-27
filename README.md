# TrustCredo — ID Verify Service

Identity verification + OFAC watchlist screening API built with FastAPI + Neon PostgreSQL.

## Project Structure

```
id-verify/
├── app/
│   ├── api/            # FastAPI route handlers
│   ├── core/           # Config, settings, security
│   ├── db/             # Database connection + schema
│   └── services/       # Business logic (OFAC ingest, screening)
├── scripts/            # One-time setup & utility scripts
├── tests/              # Pytest test suite
├── .env.example        # Environment variable template
├── requirements.txt    # Python dependencies
└── main.py             # App entrypoint
```

## Quick Start

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy env file and fill in your Neon DB URL
copy .env.example .env

# 4. Set up database schema
python scripts/setup_db.py

# 5. Ingest OFAC watchlist (first time)
python scripts/ingest_ofac.py

# 6. Run the API
uvicorn main:app --reload --port 8000
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/verify` | Run ID verification + watchlist screen |
| GET | `/screen/{name}` | Screen a name against OFAC lists |
| GET | `/ingestion/status` | Check last OFAC ingest run |
| POST | `/ingestion/trigger` | Manually trigger OFAC re-ingest |
| GET | `/health` | Health check |

## Environment Variables

See `.env.example` for all required variables.
