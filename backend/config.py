import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
SAMPLES_DIR = ROOT_DIR / "data" / "samples"
DEFAULT_ENV_PATH = ROOT_DIR / ".env"

VALID_LLM_PROVIDERS = ("none", "auto", "gemini", "anthropic", "openai", "custom")
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_ANTHROPIC_MODEL = "claude-haiku-4-5"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_CUSTOM_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_CUSTOM_MODEL = ""


def resolve_env_path() -> Path:
    raw = os.environ.get("STOK_ENV_PATH", "").strip()
    if not raw:
        return DEFAULT_ENV_PATH
    path = Path(raw)
    return path if path.is_absolute() else ROOT_DIR / path


load_dotenv(resolve_env_path(), override=False)


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    db_path: Path
    outbox_poll_seconds: float
    llm_provider: str
    gemini_api_key: str
    gemini_model: str
    anthropic_api_key: str
    anthropic_model: str
    openai_api_key: str
    openai_model: str
    custom_llm_api_key: str
    custom_llm_base_url: str
    custom_llm_model: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    smtp_host: str
    courier_api_key: str
    ksef_api_url: str
    ksef_env: str
    ksef_nip: str
    ksef_token: str
    ksef_offline_cert_path: str
    ksef_offline_key_path: str
    ksef_offline_key_password: str
    ksef_offline_cert_serial: str
    accounting_api_key: str
    payment_api_key: str
    pos_webhook_secret: str
    external_api_enabled: bool = False
    admin_token: str = ""


def _env(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value is None:
        return default
    value = value.strip()
    return value if value else default


def _is_openai_url(url: str) -> bool:
    cleaned = (url or "").strip().lower()
    return not cleaned or "api.openai.com" in cleaned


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

    legacy_key = _env("LLM_API_KEY", "")
    legacy_base = _env("LLM_BASE_URL", "")
    legacy_model = _env("LLM_MODEL", "")

    gemini_api_key = _env("GEMINI_API_KEY", "")
    gemini_model = _env("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)

    anthropic_api_key = _env("ANTHROPIC_API_KEY", "")
    anthropic_model = _env("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL)

    openai_api_key = _env("OPENAI_API_KEY", "")
    openai_model_raw = os.environ.get("OPENAI_MODEL", "").strip()
    openai_model = openai_model_raw or DEFAULT_OPENAI_MODEL

    custom_llm_api_key = _env("CUSTOM_LLM_API_KEY", "")
    custom_base_raw = os.environ.get("CUSTOM_LLM_BASE_URL", "").strip()
    custom_llm_base_url = custom_base_raw or DEFAULT_CUSTOM_BASE_URL
    custom_llm_model = _env("CUSTOM_LLM_MODEL", DEFAULT_CUSTOM_MODEL)

    if legacy_key:
        if _is_openai_url(legacy_base):
            if not openai_api_key:
                openai_api_key = legacy_key
            if not openai_model_raw and legacy_model:
                openai_model = legacy_model
        else:
            if not custom_llm_api_key:
                custom_llm_api_key = legacy_key
            if not custom_base_raw and legacy_base:
                custom_llm_base_url = legacy_base
            if not custom_llm_model and legacy_model:
                custom_llm_model = legacy_model

    raw_provider = os.environ.get("LLM_PROVIDER")
    if raw_provider is not None and raw_provider.strip():
        cand = raw_provider.strip().lower()
        llm_provider = cand if cand in VALID_LLM_PROVIDERS else "none"
    else:
        has_any_key = bool(gemini_api_key or anthropic_api_key or openai_api_key or custom_llm_api_key)
        llm_provider = "auto" if has_any_key else "none"

    raw_ksef_env = _env("STOK_KSEF_ENV", "test").lower()
    ksef_env = raw_ksef_env if raw_ksef_env in ("test", "demo", "prod") else "test"
    ksef_nip = _env("STOK_KSEF_NIP", "")
    ksef_token = _env("STOK_KSEF_TOKEN", "") or _env("KSEF_TOKEN", "")
    ksef_offline_cert_path = _env("STOK_KSEF_OFFLINE_CERT_PATH", "")
    ksef_offline_key_path = _env("STOK_KSEF_OFFLINE_KEY_PATH", "")
    ksef_offline_key_password = _env("STOK_KSEF_OFFLINE_KEY_PASSWORD", "")
    ksef_offline_cert_serial = _env("STOK_KSEF_OFFLINE_CERT_SERIAL", "")

    raw_ext_api = _env("STOK_EXTERNAL_API_ENABLED", "").lower()
    external_api_enabled = raw_ext_api in ("1", "true", "yes", "on")

    return Settings(
        host=_env("STOK_HOST", "127.0.0.1"),
        port=port,
        db_path=db_path,
        outbox_poll_seconds=poll,
        llm_provider=llm_provider,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        anthropic_api_key=anthropic_api_key,
        anthropic_model=anthropic_model,
        openai_api_key=openai_api_key,
        openai_model=openai_model,
        custom_llm_api_key=custom_llm_api_key,
        custom_llm_base_url=custom_llm_base_url,
        custom_llm_model=custom_llm_model,
        llm_api_key=legacy_key,
        llm_base_url=legacy_base,
        llm_model=legacy_model or DEFAULT_OPENAI_MODEL,
        smtp_host=_env("SMTP_HOST", ""),
        courier_api_key=_env("COURIER_API_KEY", ""),
        ksef_api_url=_env("KSEF_API_URL", ""),
        ksef_env=ksef_env,
        ksef_nip=ksef_nip,
        ksef_token=ksef_token,
        ksef_offline_cert_path=ksef_offline_cert_path,
        ksef_offline_key_path=ksef_offline_key_path,
        ksef_offline_key_password=ksef_offline_key_password,
        ksef_offline_cert_serial=ksef_offline_cert_serial,
        accounting_api_key=_env("ACCOUNTING_API_KEY", ""),
        payment_api_key=_env("PAYMENT_API_KEY", ""),
        pos_webhook_secret=_env("POS_WEBHOOK_SECRET", ""),
        external_api_enabled=external_api_enabled,
        admin_token=_env("STOK_ADMIN_TOKEN", ""),
    )
