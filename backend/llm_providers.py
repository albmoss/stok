import base64
import json
import re
import time
from urllib.parse import urlparse

import httpx

from .config import (
    DEFAULT_ANTHROPIC_MODEL,
    DEFAULT_CUSTOM_BASE_URL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_OPENAI_MODEL,
    Settings,
    get_settings,
)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
OPENAI_API_BASE = "https://api.openai.com/v1"

PROVIDER_ORDER = ("gemini", "anthropic", "openai", "custom")
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0"})
DEFAULT_SYSTEM_PROMPT = "Return strictly valid JSON without markdown fences or commentary."


class LLMProviderError(RuntimeError):
    pass


def is_local_base_url(base_url: str) -> bool:
    cleaned = (base_url or "").strip()
    if not cleaned:
        return False
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower()
    return host in LOCAL_HOSTS or host.endswith(".local")


def provider_model(settings: Settings, provider: str) -> str:
    if provider == "gemini":
        return settings.gemini_model or DEFAULT_GEMINI_MODEL
    if provider == "anthropic":
        return settings.anthropic_model or DEFAULT_ANTHROPIC_MODEL
    if provider == "openai":
        return settings.openai_model or DEFAULT_OPENAI_MODEL
    if provider == "custom":
        return settings.custom_llm_model or ""
    return ""


def is_provider_configured(settings: Settings, provider: str) -> bool:
    if provider == "gemini":
        return bool(settings.gemini_api_key)
    if provider == "anthropic":
        return bool(settings.anthropic_api_key)
    if provider == "openai":
        return bool(settings.openai_api_key)
    if provider == "custom":
        base = (settings.custom_llm_base_url or "").strip()
        model = (settings.custom_llm_model or "").strip()
        if not base or not model:
            return False
        return bool(settings.custom_llm_api_key) or is_local_base_url(base)
    return False


def resolve_provider(settings: Settings) -> tuple[str, str]:
    mode = (settings.llm_provider or "none").strip().lower()
    if mode == "none":
        return ("none", "")
    if mode == "auto":
        for prov in PROVIDER_ORDER:
            if is_provider_configured(settings, prov):
                return (prov, provider_model(settings, prov))
        return ("none", "")
    if mode in PROVIDER_ORDER and is_provider_configured(settings, mode):
        return (mode, provider_model(settings, mode))
    return ("none", "")


def build_gemini_request(
    prompt: str,
    api_key: str,
    model: str,
    *,
    system_prompt: str | None = None,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
) -> tuple[str, dict[str, str], dict]:
    url = f"{GEMINI_API_BASE}/{model}:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    parts: list[dict] = [{"text": prompt}]
    if image_bytes is not None:
        encoded = base64.b64encode(image_bytes).decode("ascii")
        parts.append(
            {
                "inlineData": {
                    "mimeType": (mime_type or "image/jpeg").lower(),
                    "data": encoded,
                }
            }
        )
    body: dict = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json",
        },
    }
    if system_prompt:
        body["systemInstruction"] = {"parts": [{"text": system_prompt}]}
    return url, headers, body


def build_anthropic_request(
    prompt: str,
    api_key: str,
    model: str,
    *,
    system_prompt: str | None = None,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
    max_tokens: int = 4096,
) -> tuple[str, dict[str, str], dict]:
    headers = {
        "x-api-key": api_key,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }
    content: list[dict] = []
    if image_bytes is not None:
        encoded = base64.b64encode(image_bytes).decode("ascii")
        mt = (mime_type or "image/jpeg").lower()
        if mt == "application/pdf":
            content.append(
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": encoded,
                    },
                }
            )
        else:
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": mt,
                        "data": encoded,
                    },
                }
            )
    content.append({"type": "text", "text": prompt})
    body: dict = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "messages": [{"role": "user", "content": content}],
    }
    if system_prompt:
        body["system"] = system_prompt
    return ANTHROPIC_API_URL, headers, body


def build_openai_compatible_request(
    prompt: str,
    base_url: str,
    api_key: str,
    model: str,
    *,
    system_prompt: str | None = None,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
) -> tuple[str, dict[str, str], dict]:
    base = (base_url or OPENAI_API_BASE).strip().rstrip("/")
    url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    messages: list[dict] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    if image_bytes is not None:
        encoded = base64.b64encode(image_bytes).decode("ascii")
        mt = (mime_type or "image/jpeg").lower()
        user_content: str | list[dict] = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{encoded}"}},
        ]
    else:
        user_content = prompt
    messages.append({"role": "user", "content": user_content})
    body = {
        "model": model,
        "temperature": 0.0,
        "messages": messages,
    }
    return url, headers, body


def build_openai_request(
    prompt: str,
    api_key: str,
    model: str,
    *,
    system_prompt: str | None = None,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
) -> tuple[str, dict[str, str], dict]:
    return build_openai_compatible_request(
        prompt,
        OPENAI_API_BASE,
        api_key,
        model,
        system_prompt=system_prompt,
        image_bytes=image_bytes,
        mime_type=mime_type,
    )


def build_custom_request(
    prompt: str,
    base_url: str,
    api_key: str,
    model: str,
    *,
    system_prompt: str | None = None,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
) -> tuple[str, dict[str, str], dict]:
    return build_openai_compatible_request(
        prompt,
        base_url or DEFAULT_CUSTOM_BASE_URL,
        api_key,
        model,
        system_prompt=system_prompt,
        image_bytes=image_bytes,
        mime_type=mime_type,
    )


def build_provider_request(
    provider: str,
    prompt: str,
    settings: Settings,
    *,
    system_prompt: str | None = None,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
) -> tuple[str, dict[str, str], dict]:
    if provider == "gemini":
        return build_gemini_request(
            prompt,
            settings.gemini_api_key,
            provider_model(settings, "gemini"),
            system_prompt=system_prompt,
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
    if provider == "anthropic":
        return build_anthropic_request(
            prompt,
            settings.anthropic_api_key,
            provider_model(settings, "anthropic"),
            system_prompt=system_prompt,
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
    if provider == "openai":
        return build_openai_request(
            prompt,
            settings.openai_api_key,
            provider_model(settings, "openai"),
            system_prompt=system_prompt,
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
    if provider == "custom":
        return build_custom_request(
            prompt,
            settings.custom_llm_base_url,
            settings.custom_llm_api_key,
            provider_model(settings, "custom"),
            system_prompt=system_prompt,
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
    raise LLMProviderError(f"Nieznany dostawca LLM: {provider}")


def extract_response_text(provider: str, data: dict) -> str:
    if not isinstance(data, dict):
        return ""
    if provider == "gemini":
        candidates = data.get("candidates") or []
        if not candidates or not isinstance(candidates[0], dict):
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
    if provider == "anthropic":
        blocks = data.get("content") or []
        return "".join(
            str(b.get("text") or "")
            for b in blocks
            if isinstance(b, dict) and b.get("type") == "text"
        )
    choices = data.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return ""
    content = (choices[0].get("message") or {}).get("content")
    if isinstance(content, list):
        return "".join(str(p.get("text") or "") for p in content if isinstance(p, dict))
    return str(content or "")


def extract_json(raw_text: str) -> dict | list | None:
    text = (raw_text or "").strip()
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, (dict, list)):
            return parsed
    except ValueError:
        pass
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(text):
        if ch in "{[":
            try:
                parsed, _ = decoder.raw_decode(text, idx)
                if isinstance(parsed, (dict, list)):
                    return parsed
            except ValueError:
                continue
    return None


def _safe_http_error(resp: httpx.Response) -> str:
    detail = ""
    try:
        payload = resp.json()
        if isinstance(payload, dict):
            err = payload.get("error")
            if isinstance(err, dict):
                detail = str(err.get("message") or err.get("type") or "")
            elif isinstance(err, str):
                detail = err
            elif payload.get("message"):
                detail = str(payload.get("message"))
    except ValueError:
        detail = ""
    detail = detail.strip().replace("\n", " ")[:180]
    if detail:
        return f"HTTP {resp.status_code}: {detail}"
    return f"HTTP {resp.status_code}"


def generate_json(
    prompt: str,
    settings: Settings | None = None,
    *,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
    system_prompt: str | None = DEFAULT_SYSTEM_PROMPT,
    provider: str | None = None,
    timeout: float = 30.0,
) -> dict | list | None:
    cfg = settings or get_settings()
    if provider is not None:
        target_provider = provider.strip().lower()
        if target_provider not in PROVIDER_ORDER or not is_provider_configured(cfg, target_provider):
            return None
    else:
        target_provider, _ = resolve_provider(cfg)
        if target_provider == "none":
            return None

    url, headers, body = build_provider_request(
        target_provider,
        prompt,
        cfg,
        system_prompt=system_prompt,
        image_bytes=image_bytes,
        mime_type=mime_type,
    )
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as exc:
        raise LLMProviderError(_safe_http_error(exc.response)) from exc
    except httpx.TimeoutException as exc:
        raise LLMProviderError("Przekroczono limit czasu połączenia z dostawcą LLM.") from exc
    except httpx.RequestError as exc:
        raise LLMProviderError("Nie udało się połączyć z serwerem dostawcy LLM.") from exc
    except ValueError as exc:
        raise LLMProviderError("Odpowiedź serwera LLM nie jest poprawnym JSON.") from exc

    raw_text = extract_response_text(target_provider, data)
    parsed = extract_json(raw_text)
    if parsed is None:
        raise LLMProviderError("Model nie zwrócił poprawnego obiektu JSON.")
    return parsed


def test_connection(
    settings: Settings | None = None,
    provider: str | None = None,
    timeout: float = 15.0,
) -> dict:
    cfg = settings or get_settings()
    requested = (provider or "").strip().lower()
    if requested and requested not in ("auto", "none"):
        target_provider = requested
        model = provider_model(cfg, target_provider)
        if target_provider not in PROVIDER_ORDER:
            return {
                "ok": False,
                "provider": target_provider,
                "model": "",
                "latency_ms": 0,
                "message": f"Nieobsługiwany dostawca: {target_provider}.",
            }
        if not is_provider_configured(cfg, target_provider):
            return {
                "ok": False,
                "provider": target_provider,
                "model": model,
                "latency_ms": 0,
                "message": f"Uzupełnij klucz API lub model dla dostawcy {target_provider}.",
            }
    else:
        target_provider, model = resolve_provider(cfg)
        if target_provider == "none":
            return {
                "ok": False,
                "provider": "none",
                "model": "",
                "latency_ms": 0,
                "message": "Brak aktywnego dostawcy LLM. Dodaj klucz API w Ustawieniach.",
            }

    t0 = time.perf_counter()
    try:
        result = generate_json(
            'Return JSON object: {"ok": true}',
            cfg,
            provider=target_provider,
            timeout=timeout,
        )
    except LLMProviderError as exc:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": False,
            "provider": target_provider,
            "model": model,
            "latency_ms": latency_ms,
            "message": str(exc),
        }

    latency_ms = int((time.perf_counter() - t0) * 1000)
    if result is None:
        return {
            "ok": False,
            "provider": target_provider,
            "model": model,
            "latency_ms": latency_ms,
            "message": "Brak odpowiedzi od modelu.",
        }
    return {
        "ok": True,
        "provider": target_provider,
        "model": model,
        "latency_ms": latency_ms,
        "message": f"Połączenie z {target_provider} ({model}) działa poprawnie.",
    }
