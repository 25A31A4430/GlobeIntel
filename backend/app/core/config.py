import os

from dotenv import load_dotenv

load_dotenv()


def _csv_env(name: str, default: str) -> list[str]:
    return [value.strip() for value in os.getenv(name, default).split(",") if value.strip()]


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./globeintel.db")
FRED_API_KEY = os.getenv("FRED_API_KEY", "").strip()
INGESTION_API_TOKEN = os.getenv("INGESTION_API_TOKEN", "").strip()
JWT_SECRET = os.getenv("JWT_SECRET", "local-development-secret-change-before-deploy")
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
if APP_ENV == "production" and (
    JWT_SECRET == "local-development-secret-change-before-deploy" or len(JWT_SECRET) < 32
):
    raise ValueError("Set a unique JWT_SECRET with at least 32 characters in production.")
ECONOMIC_CORS_ORIGINS = _csv_env(
    "ECONOMIC_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
DATA_SCHEDULER_ENABLED = os.getenv("DATA_SCHEDULER_ENABLED", "true").lower() in {"1", "true", "yes"}
ECONOMIC_HTTP_TIMEOUT_SECONDS = float(os.getenv("ECONOMIC_HTTP_TIMEOUT_SECONDS", "20"))
