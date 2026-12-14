import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
SAMPLES_DIR = ROOT_DIR / "data" / "samples"

load_dotenv(ROOT_DIR / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    db_path: Path
    outbox_poll_seconds: float
    gemini_api_key: str
    gemini_model: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    smtp_host: str
    ksef_api_url: str
    ksef_token: str
    accounting_api_key: str
    pos_webhook_secret: str


def _env(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value is None:
        return default
    value = value.strip()
    return value if value else default


def get_settings() -> Settings:
    db_path = Path(_env("STOK_DB_PATH", "data/stok.db"))
    if not db_path.is_absolute():
        db_path = ROOT_DIR / db_path
    try:
        port = int(_env("STOK_PORT", "8000"))
    except ValueError:
        port = 8000
    try:
        poll = float(_env("STOK_OUTBOX_POLL_SECONDS", "0.5"))
    except ValueError:
        poll = 0.5
    poll = max(0.05, min(poll, 30.0))
    return Settings(
        host=_env("STOK_HOST", "127.0.0.1"),
        port=port,
        db_path=db_path,
        outbox_poll_seconds=poll,
        gemini_api_key=_env("GEMINI_API_KEY", ""),
        gemini_model=_env("GEMINI_MODEL", "gemini-2.5-flash"),
        llm_api_key=_env("LLM_API_KEY", ""),
        llm_base_url=_env("LLM_BASE_URL", ""),
        llm_model=_env("LLM_MODEL", "gpt-6-luna"),
        smtp_host=_env("SMTP_HOST", ""),
        ksef_api_url=_env("KSEF_API_URL", ""),
        ksef_token=_env("KSEF_TOKEN", ""),
        accounting_api_key=_env("ACCOUNTING_API_KEY", ""),
        pos_webhook_secret=_env("POS_WEBHOOK_SECRET", ""),
    )
