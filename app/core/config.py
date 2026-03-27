from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    neon_database_url: str

    # App
    app_env: str = "development"
    app_secret_key: str = "change-me"
    api_key: str = "dev-key"

    # OFAC
    ofac_sdn_url: str = "https://www.treasury.gov/ofac/downloads/sdn.xml"
    ofac_consolidated_url: str = "https://www.treasury.gov/ofac/downloads/consolidated/consolidated.xml"
    ofac_ingest_schedule_hour: int = 6

    # Screening
    watchlist_match_threshold: int = 85

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
