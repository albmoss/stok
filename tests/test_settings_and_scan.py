import base64
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import categorizer, config, llm_providers, main, settings_store

ENV_KEYS = (
    "LLM_PROVIDER",
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_MODEL",
    "OPENAI_API_KEY",
    "OPENAI_MODEL",
    "CUSTOM_LLM_API_KEY",
    "CUSTOM_LLM_BASE_URL",
    "CUSTOM_LLM_MODEL",
    "LLM_API_KEY",
    "LLM_BASE_URL",
    "LLM_MODEL",
    "SMTP_HOST",
    "COURIER_API_KEY",
    "ACCOUNTING_API_KEY",
    "KSEF_TOKEN",
    "PAYMENT_API_KEY",
    "POS_WEBHOOK_SECRET",
)

FAKE_JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
FAKE_PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


@pytest.fixture
def clean_env(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def isolated_client(tmp_path, clean_env):
    db_file = tmp_path / "stok_settings.db"
    env_file = tmp_path / ".env"
    app = main.create_app(db_path=db_file, env_path=env_file)
    with TestClient(app) as tc:
        yield tc, env_file


def _mock_httpx_post(monkeypatch, handler):
    captured = []

    class DummyResponse:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self._payload = payload

        def json(self):
            return self._payload

        def raise_for_status(self):
            if self.status_code >= 400:
                req = httpx.Request("POST", "https://mock.local")
                resp = httpx.Response(self.status_code, json=self._payload, request=req)
                raise httpx.HTTPStatusError("mock error", request=req, response=resp)

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, url, headers=None, json=None):
            captured.append({"url": url, "headers": headers or {}, "json": json})
            status_code, payload = handler(url, headers or {}, json)
            return DummyResponse(status_code, payload)

    monkeypatch.setattr(httpx, "Client", DummyClient)
    return captured


def test_all_four_provider_builders_and_mocked_calls(clean_env, monkeypatch):
    b64_img = base64.b64encode(FAKE_JPEG).decode("ascii")
    b64_pdf = base64.b64encode(FAKE_PDF).decode("ascii")

    g_url, _, g_body = llm_providers.build_gemini_request(
        "Extract",
        "AIzaSyTestKey123456",
        "gemini-2.5-flash",
        image_bytes=FAKE_JPEG,
        mime_type="image/jpeg",
    )
    assert "generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=AIzaSyTestKey123456" in g_url
    assert g_body["contents"][0]["parts"][1]["inlineData"] == {"mimeType": "image/jpeg", "data": b64_img}

    a_url, a_headers, a_body = llm_providers.build_anthropic_request(
        "Extract image",
        "sk-ant-api03-secret9x2Q",
        "claude-haiku-4-5",
        image_bytes=FAKE_JPEG,
        mime_type="image/jpeg",
    )
    assert a_url == "https://api.anthropic.com/v1/messages"
    assert a_headers["x-api-key"] == "sk-ant-api03-secret9x2Q"
    assert a_headers["anthropic-version"] == "2023-06-01"
    assert a_body["messages"][0]["content"][0] == {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/jpeg", "data": b64_img},
    }

    _, _, a_pdf_body = llm_providers.build_anthropic_request(
        "Extract pdf",
        "sk-ant-api03-secret9x2Q",
        "claude-haiku-4-5",
        image_bytes=FAKE_PDF,
        mime_type="application/pdf",
    )
    assert a_pdf_body["messages"][0]["content"][0] == {
        "type": "document",
        "source": {"type": "base64", "media_type": "application/pdf", "data": b64_pdf},
    }

    o_url, o_headers, o_body = llm_providers.build_openai_request(
        "Extract",
        "sk-proj-openai-123456",
        "gpt-4o-mini",
        image_bytes=FAKE_JPEG,
        mime_type="image/jpeg",
    )
    assert o_url == "https://api.openai.com/v1/chat/completions"
    assert o_headers["Authorization"] == "Bearer sk-proj-openai-123456"
    assert o_body["messages"][0]["content"][1]["image_url"]["url"] == f"data:image/jpeg;base64,{b64_img}"

    or_url, or_headers, or_body = llm_providers.build_custom_request(
        "Hello",
        "https://openrouter.ai/api/v1",
        "sk-or-v1-abc123456",
        "google/gemini-2.5-flash",
    )
    assert or_url == "https://openrouter.ai/api/v1/chat/completions"
    assert or_headers["Authorization"] == "Bearer sk-or-v1-abc123456"
    assert or_body["model"] == "google/gemini-2.5-flash"

    ol_url, ol_headers, ol_body = llm_providers.build_custom_request(
        "Hello local",
        "http://127.0.0.1:11434/v1",
        "",
        "llama3.2-vision",
    )
    assert ol_url == "http://127.0.0.1:11434/v1/chat/completions"
    assert "Authorization" not in ol_headers
    assert ol_body["model"] == "llama3.2-vision"

    monkeypatch.setenv("LLM_PROVIDER", "custom")
    monkeypatch.setenv("CUSTOM_LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("CUSTOM_LLM_MODEL", "llama3.2-vision")
    ollama_cfg = config.get_settings()
    assert llm_providers.resolve_provider(ollama_cfg) == ("custom", "llama3.2-vision")

    def fake_handler(url, headers, payload):
        if "anthropic.com" in url:
            return 200, {"content": [{"type": "text", "text": '```json\n[{"id": 7, "category": "Wody i soki", "subcategory": "Bio", "pattern": "kombucha"}]\n```'}]}
        if "generativelanguage.googleapis.com" in url:
            return 200, {"candidates": [{"content": {"parts": [{"text": '{"ok": true, "provider": "gemini"}'}]}}]}
        return 200, {"choices": [{"message": {"content": '{"ok": true, "provider": "compat"}'}}]}

    captured = _mock_httpx_post(monkeypatch, fake_handler)

    out_ollama = llm_providers.generate_json("Ping", ollama_cfg)
    assert out_ollama == {"ok": True, "provider": "compat"}
    assert captured[-1]["url"] == "http://127.0.0.1:11434/v1/chat/completions"

    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-test9999")
    anth_cfg = config.get_settings()
    cat_out = categorizer.call_llm_batch(
        [{"id": 7, "name": "Kombucha Zyxel 330ml", "brand": "Zyxel", "manufacturer": ""}],
        sorted(categorizer.ALLOWED_CATEGORIES),
        settings=anth_cfg,
    )
    assert cat_out == [{"id": 7, "category": "Wody i soki", "subcategory": "Bio", "pattern": "kombucha"}]
    assert captured[-1]["headers"]["x-api-key"] == "sk-ant-api03-test9999"

    monkeypatch.setenv("LLM_PROVIDER", "auto")
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyGeminiKey4b1K")
    auto_cfg = config.get_settings()
    assert llm_providers.resolve_provider(auto_cfg) == ("gemini", "gemini-2.5-flash")
    out_gem = llm_providers.generate_json("Ping", auto_cfg)
    assert out_gem == {"ok": True, "provider": "gemini"}


def test_settings_api_env_persistence_masking_and_clear(isolated_client, monkeypatch):
    client, env_file = isolated_client
    env_file.write_text("STOK_PORT=8000\nUNRELATED_FLAG=keep_me\n", encoding="utf-8")

    initial = client.get("/api/settings")
    assert initial.status_code == 200
    body = initial.json()
    assert body["llm_provider"] == "none"
    assert body["active_provider"] == "none"
    assert body["active_model"] == ""
    assert body["keyless_mode"] is True
    assert body["system"]["env_file_exists"] is True
    assert body["providers"]["gemini"]["configured"] is False
    assert body["providers"]["gemini"]["masked_key"] == ""

    test_keyless = client.post("/api/settings/test-llm", json={})
    assert test_keyless.status_code == 200
    assert test_keyless.json()["ok"] is False
    assert test_keyless.json()["provider"] == "none"

    raw_gem = "AIza" + "SyLongGeminiSecretKey4b1K"
    raw_ant = "sk-" + "ant-api03-VerySecretKey9x2Q"
    saved = client.put(
        "/api/settings",
        json={
            "llm_provider": "auto",
            "gemini_api_key": raw_gem,
            "gemini_model": "gemini-2.5-flash",
            "anthropic_api_key": raw_ant,
            "anthropic_model": "claude-haiku-4-5",
            "custom_llm_base_url": "https://openrouter.ai/api/v1",
            "custom_llm_model": "google/gemini-2.5-flash",
        },
    )
    assert saved.status_code == 200
    sdata = saved.json()
    assert sdata["llm_provider"] == "auto"
    assert sdata["active_provider"] == "gemini"
    assert sdata["active_model"] == "gemini-2.5-flash"
    assert sdata["keyless_mode"] is False
    assert sdata["providers"]["gemini"]["configured"] is True
    assert sdata["providers"]["gemini"]["masked_key"] == "AIza...4b1K"
    assert sdata["providers"]["anthropic"]["configured"] is True
    assert sdata["providers"]["anthropic"]["masked_key"] == "sk-ant-...9x2Q"
    assert raw_gem not in json.dumps(sdata)
    assert raw_ant not in json.dumps(sdata)

    env_text = env_file.read_text(encoding="utf-8")
    assert "UNRELATED_FLAG=keep_me" in env_text
    assert f"GEMINI_API_KEY={raw_gem}" in env_text
    assert f"ANTHROPIC_API_KEY={raw_ant}" in env_text

    keep_existing = client.put(
        "/api/settings",
        json={"gemini_api_key": "", "anthropic_api_key": "   "},
    )
    assert keep_existing.status_code == 200
    assert keep_existing.json()["providers"]["gemini"]["masked_key"] == "AIza...4b1K"
    assert keep_existing.json()["providers"]["anthropic"]["masked_key"] == "sk-ant-...9x2Q"

    _mock_httpx_post(
        monkeypatch,
        lambda url, headers, payload: (
            200,
            {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]},
        ),
    )
    tested = client.post("/api/settings/test-llm", json={"provider": "gemini"})
    assert tested.status_code == 200
    assert tested.json()["ok"] is True
    assert tested.json()["provider"] == "gemini"
    assert tested.json()["latency_ms"] >= 0

    cleared_gem = client.put("/api/settings", json={"clear_keys": ["gemini"]})
    assert cleared_gem.status_code == 200
    cg = cleared_gem.json()
    assert cg["providers"]["gemini"]["configured"] is False
    assert cg["providers"]["gemini"]["masked_key"] == ""
    assert cg["active_provider"] == "anthropic"
    assert cg["active_model"] == "claude-haiku-4-5"
    assert "GEMINI_API_KEY=" not in env_file.read_text(encoding="utf-8")

    cleared_ant = client.put("/api/settings", json={"clear_keys": ["anthropic"]})
    assert cleared_ant.status_code == 200
    ca = cleared_ant.json()
    assert ca["active_provider"] == "none"
    assert ca["keyless_mode"] is True


def test_document_scan_keyless_vision_matching_and_sample(isolated_client, monkeypatch):
    client, _ = isolated_client

    keyless_res = client.post(
        "/api/documents/scan",
        files={"file": ("faktura.jpg", FAKE_JPEG, "image/jpeg")},
        data={"doc_kind": "invoice"},
    )
    assert keyless_res.status_code == 200
    kbody = keyless_res.json()
    assert kbody["mode"] == "keyless"
    assert kbody["provider"] == "none"
    assert kbody["requires_api_key"] is True
    assert kbody["filename"] == "faktura.jpg"
    assert kbody["extracted"] is None
    assert "Tryb bez klucza" in kbody["message"]

    bad_ext = client.post(
        "/api/documents/scan",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
        data={"doc_kind": "invoice"},
    )
    assert bad_ext.status_code == 400

    for kind in ("invoice", "receipt", "order"):
        sample_res = client.post("/api/documents/scan-sample", json={"doc_kind": kind})
        assert sample_res.status_code == 200
        sbody = sample_res.json()
        assert sbody["mode"] == "simulation"
        assert sbody["requires_api_key"] is False
        assert sbody["extracted"]["doc_kind"] == kind
        assert sbody["extracted"]["supplier_id"] is not None
        assert len(sbody["extracted"]["items"]) >= 3
        assert all(it["product_id"] is not None for it in sbody["extracted"]["items"])

    sups = client.get("/api/suppliers").json()["items"]
    target_sup = next(s for s in sups if s.get("nip"))
    prods = client.get("/api/products?page=1&page_size=50").json()["items"]
    ean_prod = next(p for p in prods if p.get("ean"))
    name_prod = next(p for p in prods if p["id"] != ean_prod["id"])

    client.put(
        "/api/settings",
        json={
            "llm_provider": "anthropic",
            "anthropic_api_key": "sk-" + "ant-api03-VisionTest4444",
            "anthropic_model": "claude-haiku-4-5",
        },
    )

    vision_payload = {
        "doc_kind": "invoice",
        "doc_type": "purchase",
        "doc_number": "FV/2026/12/9911",
        "counterparty": "Nieznana Skrocona Nazwa",
        "counterparty_nip": target_sup["nip"],
        "issue_date": "14.12.2026",
        "due_date": "2026-12-28",
        "payment_method": "przelew",
        "items": [
            {
                "raw_name": "Pozycja po kodzie EAN",
                "ean": ean_prod["ean"],
                "qty": 12,
                "unit": "szt",
                "unit_price_net": 4.5,
                "vat_rate": 5,
            },
            {
                "raw_name": name_prod["name"],
                "ean": "",
                "qty": 6,
                "unit": name_prod["unit"],
                "unit_price_net": 3.2,
                "vat_rate": 8,
            },
            {
                "raw_name": "Produkt Kosmiczny Qwerty 999ml",
                "ean": "",
                "qty": -3,
                "unit": "szt",
                "unit_price_net": 12.0,
                "vat_rate": 17,
            },
        ],
    }

    captured = _mock_httpx_post(
        monkeypatch,
        lambda url, headers, payload: (
            200,
            {"content": [{"type": "text", "text": json.dumps(vision_payload, ensure_ascii=False)}]},
        ),
    )

    scan_res = client.post(
        "/api/documents/scan",
        files={"file": ("skan_fv.pdf", FAKE_PDF, "application/pdf")},
        data={"doc_kind": "auto"},
    )
    assert scan_res.status_code == 200
    vbody = scan_res.json()
    assert vbody["mode"] == "vision_llm"
    assert vbody["provider"] == "anthropic"
    assert vbody["model"] == "claude-haiku-4-5"
    assert vbody["requires_api_key"] is False
    assert captured[-1]["json"]["messages"][0]["content"][0]["type"] == "document"

    ext = vbody["extracted"]
    assert ext["doc_kind"] == "invoice"
    assert ext["doc_number"] == "FV/2026/12/9911"
    assert ext["issue_date"] == "2026-12-14"
    assert ext["due_date"] == "2026-12-28"
    assert ext["payment_method"] == "transfer"
    assert ext["supplier_id"] == target_sup["id"]

    it0, it1, it2 = ext["items"]
    assert it0["product_id"] == ean_prod["id"]
    assert it0["match_confidence"] == 1.0
    assert it0["vat_rate"] == 5.0

    assert it1["product_id"] == name_prod["id"]
    assert it1["match_confidence"] >= 0.95
    assert it1["vat_rate"] == 8.0

    assert it2["product_id"] is None
    assert it2["match_confidence"] == 0.0
    assert it2["qty"] == 1.0
    assert it2["vat_rate"] == 23.0
    assert len(ext["warnings"]) >= 3


def test_mask_key_variants():
    assert settings_store.mask_key("") == ""
    assert settings_store.mask_key("123456") == "******"
    assert settings_store.mask_key("sk-ant-api03-abcdefgh9x2Q") == "sk-ant-...9x2Q"
    assert settings_store.mask_key("AIzaSyABCDEFG4b1K") == "AIza...4b1K"
    assert settings_store.mask_key("sk-proj-1234567890abcd") == "sk-proj-...abcd"
