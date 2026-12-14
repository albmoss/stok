import json

import pytest
from fastapi.testclient import TestClient

from backend import main, settings_store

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
)

MESSY_CSV = "\n".join(
    [
        "SKU;Nazwa;EAN;Kategoria;Stan;Cena_zakupu;Cena_detal;JM",
        "SKU-OK1;Mleko 3,2% Łaciate 1L;5901234123457;Nabiał;20;3,10;4,50;szt",
        ";Jogurt Naturalny 400g;;;15;2,10;3,80;szt",
        "SKU-NONAME;;5901234123457;;8;4,00;6,50;szt",
        "SKU-CRYPT;ZX-9988 Bzium;;;12;5,00;9,90;szt",
        "SKU-AMB;X9;;Nabiał;5;1,00;2,50;szt",
        "SKU-NOPRICE;Woda Muszynianka 1,5L;;;30;1,80;0;szt",
        "SKU-NEG;Kawa Jacobs 500g;;;-7;18,00;;szt",
        "SKU-BADEAN;Chleb żytni 500g;5901234123458;;10;3,20;5,90;szt",
    ]
)


@pytest.fixture
def isolated_settings_client(tmp_path, monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    db_file = tmp_path / "stok_edge.db"
    env_file = tmp_path / ".env"
    app = main.create_app(db_path=db_file, env_path=env_file)
    with TestClient(app) as tc:
        yield tc, env_file


def test_messy_csv_preview_flags_all_review_issues(client):
    res = client.post(
        "/api/import/preview",
        json={"raw_text": MESSY_CSV, "filename": "messy_catalog.csv"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["import_kind"] == "catalog"
    assert body["review_count"] == 7
    assert len(body["review_items"]) == 7

    by_row = {item["row_index"]: item for item in body["review_items"]}
    assert 1 not in by_row

    for item in body["review_items"]:
        for key in (
            "row_index",
            "raw_name",
            "sku",
            "ean",
            "category",
            "stock_qty",
            "sell_price",
            "purchase_price",
            "unit",
            "issues",
            "suggested_sku",
            "suggested_category",
        ):
            assert key in item

    assert "missing_sku" in by_row[2]["issues"]
    assert by_row[2]["sku"] == ""
    assert by_row[2]["suggested_sku"] == "AUTO-0001"
    assert by_row[2]["suggested_category"] == "Nabiał"

    assert "missing_name" in by_row[3]["issues"]
    assert by_row[3]["raw_name"] == ""

    assert "unknown_category" in by_row[4]["issues"]
    assert by_row[4]["raw_name"] == "ZX-9988 Bzium"
    assert by_row[4]["category"] == "Bez kategorii"
    assert by_row[4]["suggested_category"] == ""

    assert "ambiguous_name" in by_row[5]["issues"]
    assert by_row[5]["raw_name"] == "X9"

    assert "missing_price" in by_row[6]["issues"]
    assert by_row[6]["sell_price"] == 0.0

    assert "negative_stock" in by_row[7]["issues"]
    assert "missing_price" in by_row[7]["issues"]
    assert by_row[7]["stock_qty"] == 0.0
    assert by_row[7]["sell_price"] is None

    assert "invalid_ean" in by_row[8]["issues"]
    assert by_row[8]["ean"] == "5901234123458"

    many_rows = ["SKU;Nazwa;Cena_detal"] + [f"SKU-{i};ZX-{i} Qwerty;0" for i in range(1, 106)]
    cap_res = client.post(
        "/api/import/preview",
        json={"raw_text": "\n".join(many_rows), "filename": "many_issues.csv"},
    )
    assert cap_res.status_code == 200
    cap_body = cap_res.json()
    assert cap_body["review_count"] == 105
    assert len(cap_body["review_items"]) == 100


def test_commit_with_row_overrides_and_auto_generate_sku(client):
    preview = client.post(
        "/api/import/preview",
        json={"raw_text": MESSY_CSV, "filename": "messy_catalog.csv"},
    ).json()

    commit_res = client.post(
        "/api/import/commit",
        json={
            "raw_text": MESSY_CSV,
            "filename": "messy_catalog.csv",
            "mapping": preview["suggested_mapping"],
            "delimiter": ";",
            "mode": "new_shop",
            "shop_name": "Sklep Po Korekcie",
            "auto_generate_sku": True,
            "row_overrides": {
                "3": {
                    "name": "Miód gryczany z pasieki 500g",
                    "category": "Delikatesy regionalne",
                    "sell_price": 34.90,
                },
                "5": {"skip": True},
                "6": {"sell_price": 3.49, "purchase_price": 1.95},
                "7": {"sell_price": 27.50, "stock_qty": 14},
            },
        },
    )
    assert commit_res.status_code == 200
    cdata = commit_res.json()
    assert cdata["imported_count"] == 7
    assert cdata["updated_count"] == 0
    assert cdata["skipped_count"] == 1
    assert cdata["review_resolved_count"] == 4

    prods = client.get("/api/products?page=1&page_size=50").json()["items"]
    by_sku = {p["sku"]: p for p in prods}

    assert "SKU-AMB" not in by_sku
    assert "SKU-OK1" in by_sku
    assert "IMP-00002" in by_sku
    assert by_sku["IMP-00002"]["name"] == "Jogurt Naturalny 400g"
    assert by_sku["IMP-00002"]["category"] == "Nabiał"

    rescued = by_sku["SKU-NONAME"]
    assert rescued["name"] == "Miód gryczany z pasieki 500g"
    assert rescued["category"] == "Delikatesy regionalne"
    assert rescued["sell_price"] == 34.9

    fixed_price = by_sku["SKU-NOPRICE"]
    assert fixed_price["sell_price"] == 3.49
    assert fixed_price["purchase_price"] == 1.95

    fixed_neg = by_sku["SKU-NEG"]
    assert fixed_neg["sell_price"] == 27.5
    assert fixed_neg["stock_qty"] == 14.0

    cats = client.get("/api/categories").json()["items"]
    assert any(c["name"] == "Delikatesy regionalne" for c in cats)

    no_sku_csv = "SKU;Nazwa;EAN;Stan;Cena_detal\n;Masło Extra 200g;;10;7,90\n"
    no_auto_res = client.post(
        "/api/import/commit",
        json={
            "raw_text": no_sku_csv,
            "filename": "no_sku.csv",
            "mode": "new_shop",
            "shop_name": "Sklep Bez Auto SKU",
            "auto_generate_sku": False,
        },
    )
    assert no_auto_res.status_code == 200
    no_auto = no_auto_res.json()
    assert no_auto["imported_count"] == 0
    assert no_auto["skipped_count"] == 1
    assert any("SKU" in w for w in no_auto["warnings"])


def test_quick_api_key_provider_autodetection(isolated_settings_client, monkeypatch):
    client, env_file = isolated_settings_client

    cases = [
        (
            "sk-" + "ant-test-key-1234567890",
            "anthropic",
            "",
            "claude-haiku-4-5",
            "Anthropic Claude",
            "ANTHROPIC_API_KEY",
        ),
        (
            "AI" + "zaSyTestKey1234567890",
            "gemini",
            "",
            "gemini-2.5-flash",
            "Google Gemini",
            "GEMINI_API_KEY",
        ),
        (
            "sk-" + "or-v1-test-key-1234567890",
            "custom",
            "https://openrouter.ai/api/v1",
            "google/gemini-2.5-flash",
            "OpenRouter",
            "CUSTOM_LLM_API_KEY",
        ),
        (
            "xai" + "-test-key-1234567890",
            "custom",
            "https://api.x.ai/v1",
            "grok-3-mini",
            "xAI / Grok",
            "CUSTOM_LLM_API_KEY",
        ),
        (
            "gsk" + "_test_key_1234567890",
            "custom",
            "https://api.groq.com/openai/v1",
            "llama-3.3-70b-versatile",
            "Groq",
            "CUSTOM_LLM_API_KEY",
        ),
        (
            "sk-" + "proj-test-key-1234567890",
            "openai",
            "",
            "gpt-4o-mini",
            "OpenAI",
            "OPENAI_API_KEY",
        ),
        (
            "http://127.0.0.1:11434/v1",
            "custom",
            "http://127.0.0.1:11434/v1",
            "llama3.2-vision",
            "Własny endpoint / Ollama",
            None,
        ),
    ]

    for raw_key, exp_provider, exp_base, exp_model, exp_label, env_var in cases:
        for key in ENV_KEYS:
            monkeypatch.delenv(key, raising=False)
        if env_file.exists():
            env_file.unlink()

        detected_pure = settings_store.detect_provider_from_key(raw_key)
        assert detected_pure == {
            "provider": exp_provider,
            "base_url": exp_base,
            "default_model": exp_model,
            "label": exp_label,
        }

        resp = client.put("/api/settings", json={"quick_api_key": raw_key})
        assert resp.status_code == 200
        data = resp.json()
        assert data["detected_provider"] == detected_pure
        assert data["llm_provider"] == "auto"
        assert data["active_provider"] == exp_provider
        assert data["active_model"] == exp_model
        assert data["keyless_mode"] is False
        assert data["providers"][exp_provider]["configured"] is True
        assert data["providers"][exp_provider]["model"] == exp_model

        env_text = env_file.read_text(encoding="utf-8")
        if env_var is not None:
            assert f"{env_var}={raw_key}" in env_text
            assert raw_key not in json.dumps(data)
        else:
            assert f"CUSTOM_LLM_BASE_URL={raw_key}" in env_text
            assert "CUSTOM_LLM_API_KEY=" not in env_text

    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    if env_file.exists():
        env_file.unlink()

    fallback_key = "tok-" + "custom-provider-9999"
    fb_pure = settings_store.detect_provider_from_key(fallback_key)
    assert fb_pure == {
        "provider": "custom",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "",
        "label": "Własny klucz",
    }

    fb_resp = client.put(
        "/api/settings",
        json={
            "quick_api_key": fallback_key,
            "quick_base_url": "https://api.deepseek.com/v1",
            "quick_model": "deepseek-chat",
        },
    )
    assert fb_resp.status_code == 200
    fb_data = fb_resp.json()
    assert fb_data["detected_provider"] == fb_pure
    assert fb_data["active_provider"] == "custom"
    assert fb_data["active_model"] == "deepseek-chat"
    assert fb_data["providers"]["custom"]["base_url"] == "https://api.deepseek.com/v1"
    assert fallback_key not in json.dumps(fb_data)


def test_auto_generated_sku_never_overwrites_existing_product_on_merge(client):
    shop_res = client.post("/api/shops", json={"name": "Sklep AutoSKU Test", "kind": "retail", "switch_to": True})
    assert shop_res.status_code == 201

    first_csv = "SKU;Nazwa;EAN;Stan;Cena_detal\n;Mleko UHT 1L;;15;4,20\n;Chleb Wiejski 500g;;8;5,50\n"
    r1 = client.post(
        "/api/import/commit",
        json={"raw_text": first_csv, "filename": "batch1.csv", "mode": "merge", "auto_generate_sku": True},
    )
    assert r1.status_code == 200
    assert r1.json()["imported_count"] == 2
    assert r1.json()["updated_count"] == 0

    second_csv = "SKU;Nazwa;EAN;Stan;Cena_detal\n;Kawa Mielona 250g;;20;18,90\n;Herbata Czarna 100g;;12;9,50\n"
    r2 = client.post(
        "/api/import/commit",
        json={"raw_text": second_csv, "filename": "batch2.csv", "mode": "merge", "auto_generate_sku": True},
    )
    assert r2.status_code == 200
    assert r2.json()["imported_count"] == 2
    assert r2.json()["updated_count"] == 0

    prods = client.get("/api/products?page=1&page_size=50").json()["items"]
    names = {p["name"] for p in prods}
    skus = {p["sku"] for p in prods}
    assert names == {"Mleko UHT 1L", "Chleb Wiejski 500g", "Kawa Mielona 250g", "Herbata Czarna 100g"}
    assert len(skus) == 4
    by_name = {p["name"]: p for p in prods}
    assert by_name["Mleko UHT 1L"]["stock_qty"] == 15.0
    assert by_name["Mleko UHT 1L"]["sell_price"] == 4.2
    assert by_name["Kawa Mielona 250g"]["stock_qty"] == 20.0
    assert by_name["Kawa Mielona 250g"]["sell_price"] == 18.9
