import os


class Settings:
    APP_NAME: str = "JobIntel API"
    VERSION: str = "1.0.0"
    CORS_ORIGINS: list[str] = os.getenv("JOBINTEL_CORS_ORIGINS", "http://localhost:5173").split(",")
    AUTO_INGEST_HOURS: int = int(os.getenv("JOBINTEL_AUTO_INGEST_HOURS", "6"))
    ENABLE_SCHEDULER: bool = os.getenv("JOBINTEL_ENABLE_SCHEDULER", "false").lower() == "true"


settings = Settings()
