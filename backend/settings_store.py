import os
import re
import sqlite3
from pathlib import Path

from . import llm_providers, outbox
from .config import ROOT_DIR, Settings, get_settings

PROVIDER_KEY_ENV: dict[str, str] = {
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "custom": "CUSTOM_LLM_API_KEY",
    "ksef": "STOK_KSEF_TOKEN",
}

KSEF_ENV_URLS: dict[str, str] = {
    "test": "https://api-test.ksef.mf.gov.pl/api/v2",
    "demo": "https://api-demo.ksef.mf.gov.pl/api/v2",
    "prod": "https://api.ksef.mf.gov.pl/api/v2",
}

_ENV_LINE_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
_KNOWN_PREFIXES = ("sk-proj-", "sk-ant-", "sk-or-")


def detect_provider_from_key(raw: str) -> dict:
    value = (raw or "").strip()
    lower = value.lower()
    if lower.startswith("sk-ant-"):
        return {
            "provider": "anthropic",
            "base_url": "",
            "default_model": "claude-haiku-4-5",
            "label": "Anthropic Claude",
        }
    if value.startswith("AIza"):
        return {
            "provider": "gemini",
            "base_url": "",
            "default_model": "gemini-2.5-flash",
            "label": "Google Gemini",
        }
    if lower.startswith("sk-or-"):
        return {
            "provider": "custom",
            "base_url": "https://openrouter.ai/api/v1",
            "default_model": "google/gemini-2.5-flash",
            "label": "OpenRouter",
        }
    if lower.startswith("xai-"):
        return {
            "provider": "custom",
            "base_url": "https://api.x.ai/v1",
            "default_model": "grok-3-mini",
            "label": "xAI / Grok",
        }
    if lower.startswith("gsk_"):
        return {
            "provider": "custom",
            "base_url": "https://api.groq.com/openai/v1",
            "default_model": "llama-3.3-70b-versatile",
            "label": "Groq",
        }
    if lower.startswith("sk-"):
        return {
            "provider": "openai",
            "base_url": "",
            "default_model": "gpt-4o-mini",
            "label": "OpenAI",
        }
    if lower.startswith("http://") or lower.startswith("https://"):
        return {
            "provider": "custom",
            "base_url": value,
            "default_model": "llama3.2-vision",
            "label": "Własny endpoint / Ollama",
        }
    return {
        "provider": "custom",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "",
        "label": "Własny klucz",
    }


def mask_key(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 6:
        return "*" * len(cleaned)
    if len(cleaned) <= 10:
        return f"{cleaned[:2]}...{cleaned[-2:]}"
    for prefix in _KNOWN_PREFIXES:
        if cleaned.startswith(prefix) and len(cleaned) >= len(prefix) + 6:
            return f"{cleaned[:len(prefix)]}...{cleaned[-4:]}"
    return f"{cleaned[:4]}...{cleaned[-4:]}"


def _format_env_value(value: str) -> str:
    sanitized = value.replace("\r", "").replace("\n", "").strip()
    if not sanitized:
        return ""
    if any(ch in sanitized for ch in (" ", "\t", "#", '"', "'")):
        escaped = sanitized.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return sanitized


def update_env_file(
    env_path: Path,
    updates: dict[str, str],
    clear_keys: list[str] | set[str] | None = None,
) -> None:
    keys_to_delete: set[str] = set()
    for item in clear_keys or ():
        name = str(item).strip()
        if not name:
            continue
        mapped = PROVIDER_KEY_ENV.get(name.lower())
        if mapped:
            keys_to_delete.add(mapped)
        else:
            keys_to_delete.add(name)

    clean_updates: dict[str, str] = {}
    for k, v in updates.items():
        if v is None:
            keys_to_delete.add(k)
        else:
            clean_updates[k] = str(v).replace("\r", "").replace("\n", "").strip()
            keys_to_delete.discard(k)

    existing_lines: list[str] = []
    if env_path.is_file():
        existing_lines = env_path.read_text(encoding="utf-8").splitlines()

    written_keys: set[str] = set()
    out_lines: list[str] = []
    for line in existing_lines:
        match = _ENV_LINE_RE.match(line)
        if not match:
            out_lines.append(line)
            continue
        key = match.group(1)
        if key in keys_to_delete:
            continue
        if key in clean_updates:
            if key not in written_keys:
                out_lines.append(f"{key}={_format_env_value(clean_updates[key])}")
                written_keys.add(key)
            continue
        out_lines.append(line)

    for key, val in clean_updates.items():
        if key not in written_keys:
            out_lines.append(f"{key}={_format_env_value(val)}")
            written_keys.add(key)

    env_path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(out_lines)
    if content and not content.endswith("\n"):
        content += "\n"
    env_path.write_text(content, encoding="utf-8")

    for key in keys_to_delete:
        os.environ.pop(key, None)
    for key, val in clean_updates.items():
        os.environ[key] = val


def apply_settings_update(env_path: Path, payload: dict) -> Settings:
    updates: dict[str, str] = {}
    clear_env_keys: set[str] = set()

    raw_clear = payload.get("clear_keys") or []
    legacy_base = os.environ.get("LLM_BASE_URL", "").strip().lower()
    legacy_is_openai = not legacy_base or "api.openai.com" in legacy_base

    for item in raw_clear:
        prov = str(item).strip().lower()
        if prov == "ksef":
            clear_env_keys.add("STOK_KSEF_TOKEN")
            clear_env_keys.add("KSEF_TOKEN")
        elif prov in PROVIDER_KEY_ENV:
            clear_env_keys.add(PROVIDER_KEY_ENV[prov])
            if prov == "openai" and legacy_is_openai:
                clear_env_keys.add("LLM_API_KEY")
            elif prov == "custom" and not legacy_is_openai:
                clear_env_keys.add("LLM_API_KEY")

    if payload.get("llm_provider") is not None:
        updates["LLM_PROVIDER"] = str(payload["llm_provider"]).strip().lower()

    quick_raw = str(payload.get("quick_api_key") or "").strip()
    if quick_raw:
        detected = detect_provider_from_key(quick_raw)
        prov = detected["provider"]
        quick_model = str(payload.get("quick_model") or "").strip()
        quick_base_url = str(payload.get("quick_base_url") or "").strip()
        is_url = quick_raw.lower().startswith(("http://", "https://"))

        if prov == "gemini":
            updates["GEMINI_API_KEY"] = quick_raw
            clear_env_keys.discard("GEMINI_API_KEY")
            updates["GEMINI_MODEL"] = quick_model or detected["default_model"]
        elif prov == "anthropic":
            updates["ANTHROPIC_API_KEY"] = quick_raw
            clear_env_keys.discard("ANTHROPIC_API_KEY")
            updates["ANTHROPIC_MODEL"] = quick_model or detected["default_model"]
        elif prov == "openai":
            updates["OPENAI_API_KEY"] = quick_raw
            clear_env_keys.discard("OPENAI_API_KEY")
            updates["OPENAI_MODEL"] = quick_model or detected["default_model"]
        else:
            if is_url:
                clear_env_keys.add("CUSTOM_LLM_API_KEY")
            else:
                updates["CUSTOM_LLM_API_KEY"] = quick_raw
                clear_env_keys.discard("CUSTOM_LLM_API_KEY")
            updates["CUSTOM_LLM_BASE_URL"] = quick_base_url or detected["base_url"]
            updates["CUSTOM_LLM_MODEL"] = quick_model or detected["default_model"]

        if payload.get("llm_provider") is None and get_settings().llm_provider == "none":
            updates["LLM_PROVIDER"] = "auto"

    key_field_map = (
        ("gemini_api_key", "GEMINI_API_KEY"),
        ("anthropic_api_key", "ANTHROPIC_API_KEY"),
        ("openai_api_key", "OPENAI_API_KEY"),
        ("custom_llm_api_key", "CUSTOM_LLM_API_KEY"),
    )
    for field_name, env_name in key_field_map:
        raw_val = payload.get(field_name)
        if raw_val is not None and str(raw_val).strip():
            updates[env_name] = str(raw_val).strip()
            clear_env_keys.discard(env_name)

    text_field_map = (
        ("gemini_model", "GEMINI_MODEL", False),
        ("anthropic_model", "ANTHROPIC_MODEL", False),
        ("openai_model", "OPENAI_MODEL", False),
        ("custom_llm_base_url", "CUSTOM_LLM_BASE_URL", False),
        ("custom_llm_model", "CUSTOM_LLM_MODEL", True),
        ("ksef_nip", "STOK_KSEF_NIP", True),
    )
    for field_name, env_name, allow_empty in text_field_map:
        raw_val = payload.get(field_name)
        if raw_val is None:
            continue
        cleaned = str(raw_val).strip()
        if field_name == "ksef_nip":
            cleaned = re.sub(r"\D", "", cleaned)
        if cleaned or allow_empty:
            updates[env_name] = cleaned

    if payload.get("ksef_env") is not None:
        env_val = str(payload["ksef_env"]).strip().lower()
        if env_val in KSEF_ENV_URLS:
            updates["STOK_KSEF_ENV"] = env_val

    raw_ksef_token = payload.get("ksef_token")
    if raw_ksef_token is not None and str(raw_ksef_token).strip():
        updates["STOK_KSEF_TOKEN"] = str(raw_ksef_token).strip()
        clear_env_keys.discard("STOK_KSEF_TOKEN")
        clear_env_keys.discard("KSEF_TOKEN")

    if updates or clear_env_keys:
        update_env_file(env_path, updates, clear_env_keys)

    return get_settings()


def _display_db_path(db_path: Path) -> str:
    try:
        return db_path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
    except ValueError:
        return db_path.as_posix()


def get_settings_payload(
    conn: sqlite3.Connection,
    db_path: Path,
    env_path: Path,
    settings: Settings | None = None,
) -> dict:
    from . import ksef

    cfg = settings or get_settings()
    active_provider, active_model = llm_providers.resolve_provider(cfg)
    db_size_kb = int(round(db_path.stat().st_size / 1024)) if db_path.is_file() else 0
    offline_row = conn.execute("SELECT COUNT(*) AS cnt FROM invoices WHERE ksef_status = 'offline24'").fetchone()
    offline_pending = int(offline_row["cnt"] or 0) if offline_row else 0

    return {
        "llm_provider": cfg.llm_provider,
        "active_provider": active_provider,
        "active_model": active_model,
        "keyless_mode": active_provider == "none",
        "providers": {
            "gemini": {
                "configured": llm_providers.is_provider_configured(cfg, "gemini"),
                "masked_key": mask_key(cfg.gemini_api_key),
                "model": cfg.gemini_model,
            },
            "anthropic": {
                "configured": llm_providers.is_provider_configured(cfg, "anthropic"),
                "masked_key": mask_key(cfg.anthropic_api_key),
                "model": cfg.anthropic_model,
            },
            "openai": {
                "configured": llm_providers.is_provider_configured(cfg, "openai"),
                "masked_key": mask_key(cfg.openai_api_key),
                "model": cfg.openai_model,
            },
            "custom": {
                "configured": llm_providers.is_provider_configured(cfg, "custom"),
                "masked_key": mask_key(cfg.custom_llm_api_key),
                "base_url": cfg.custom_llm_base_url,
                "model": cfg.custom_llm_model,
            },
        },
        "ksef": {
            "env": cfg.ksef_env,
            "nip": cfg.ksef_nip,
            "configured": bool(cfg.ksef_token and cfg.ksef_nip),
            "has_token": bool(cfg.ksef_token),
            "masked_token": mask_key(cfg.ksef_token),
            "api_url": KSEF_ENV_URLS.get(cfg.ksef_env, KSEF_ENV_URLS["test"]),
            "offline_cert": ksef.offline_certificate_status(cfg),
            "offline_pending_count": offline_pending,
        },
        "integrations": {
            "smtp_configured": bool(cfg.smtp_host),
            "courier_configured": bool(cfg.courier_api_key),
            "accounting_configured": bool(cfg.accounting_api_key or cfg.ksef_token),
            "ksef_configured": bool(cfg.ksef_token and cfg.ksef_nip),
            "payment_configured": bool(cfg.payment_api_key or cfg.pos_webhook_secret),
        },
        "system": {
            "db_path": _display_db_path(db_path),
            "db_size_kb": db_size_kb,
            "env_file_exists": env_path.is_file(),
            "outbox": outbox.outbox_stats(conn),
        },
    }
