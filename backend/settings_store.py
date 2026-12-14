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
}

_ENV_LINE_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
_KNOWN_PREFIXES = ("sk-proj-", "sk-ant-", "sk-or-")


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
        if prov in PROVIDER_KEY_ENV:
            clear_env_keys.add(PROVIDER_KEY_ENV[prov])
            if prov == "openai" and legacy_is_openai:
                clear_env_keys.add("LLM_API_KEY")
            elif prov == "custom" and not legacy_is_openai:
                clear_env_keys.add("LLM_API_KEY")

    if payload.get("llm_provider") is not None:
        updates["LLM_PROVIDER"] = str(payload["llm_provider"]).strip().lower()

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
    )
    for field_name, env_name, allow_empty in text_field_map:
        raw_val = payload.get(field_name)
        if raw_val is None:
            continue
        cleaned = str(raw_val).strip()
        if cleaned or allow_empty:
            updates[env_name] = cleaned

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
    cfg = settings or get_settings()
    active_provider, active_model = llm_providers.resolve_provider(cfg)
    db_size_kb = int(round(db_path.stat().st_size / 1024)) if db_path.is_file() else 0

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
        "integrations": {
            "smtp_configured": bool(cfg.smtp_host),
            "courier_configured": bool(cfg.courier_api_key),
            "accounting_configured": bool(cfg.accounting_api_key or cfg.ksef_token),
            "payment_configured": bool(cfg.payment_api_key or cfg.pos_webhook_secret),
        },
        "system": {
            "db_path": _display_db_path(db_path),
            "db_size_kb": db_size_kb,
            "env_file_exists": env_path.is_file(),
            "outbox": outbox.outbox_stats(conn),
        },
    }
