from fastapi.testclient import TestClient

from backend.main import create_app


def _make_client(tmp_path):
    app = create_app(db_path=tmp_path / "stok_ext_api.db", env_path=tmp_path / ".env")
    return TestClient(app)


def test_external_api_blocked_on_localhost_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("STOK_HOST", "127.0.0.1")
    monkeypatch.delenv("STOK_EXTERNAL_API_ENABLED", raising=False)
    with _make_client(tmp_path) as client:
        info = client.get("/api/api-keys")
        assert info.status_code == 200
        body = info.json()
        assert body["status"]["available"] is False
        assert body["status"]["is_local"] is True
        assert body["status"]["bind_host"] == "127.0.0.1"

        created = client.post(
            "/api/api-keys",
            json={"name": "BI Raporty", "scopes": ["read:stock"]},
        )
        assert created.status_code == 201
        secret = created.json()["secret_key"]
        assert secret.startswith("stk_live_")

        ping = client.get("/api/v1/ping", headers={"Authorization": f"Bearer {secret}"})
        assert ping.status_code == 403
        assert "lokalnym" in ping.json()["detail"].lower()

        prods = client.get("/api/v1/products", headers={"X-API-Key": secret})
        assert prods.status_code == 403


def test_external_api_scopes_shop_isolation_and_revocation(tmp_path, monkeypatch):
    monkeypatch.setenv("STOK_HOST", "127.0.0.1")
    monkeypatch.setenv("STOK_EXTERNAL_API_ENABLED", "1")
    with _make_client(tmp_path) as client:
        status_res = client.get("/api/api-keys").json()
        assert status_res["status"]["available"] is True
        shops = status_res["shops"]
        assert len(shops) >= 2
        shop1_id = shops[0]["id"]
        shop2_id = shops[1]["id"]

        assert client.get("/api/v1/ping").status_code == 401
        assert client.get("/api/v1/ping", headers={"X-API-Key": "stk_live_wrong"}).status_code == 401

        created = client.post(
            "/api/api-keys",
            json={"name": "Sklep 1 Magazyn", "scopes": ["read:stock"], "shop_id": shop1_id},
        )
        assert created.status_code == 201
        key_id = created.json()["item"]["id"]
        secret = created.json()["secret_key"]
        headers = {"Authorization": f"Bearer {secret}"}

        ping = client.get("/api/v1/ping", headers=headers)
        assert ping.status_code == 200
        assert ping.json()["key_name"] == "Sklep 1 Magazyn"
        assert ping.json()["shop_id"] == shop1_id

        prods = client.get("/api/v1/products?page_size=5", headers=headers)
        assert prods.status_code == 200
        assert prods.json()["shop_ids"] == [shop1_id]
        assert len(prods.json()["items"]) > 0

        cross_shop = client.get(f"/api/v1/products?shop_id={shop2_id}", headers=headers)
        assert cross_shop.status_code == 403

        denied_sales = client.get("/api/v1/sales", headers=headers)
        assert denied_sales.status_code == 403

        patched = client.patch(f"/api/api-keys/{key_id}", json={"scopes": ["read:stock", "read:sales"]})
        assert patched.status_code == 200
        assert sorted(patched.json()["item"]["scopes"]) == ["read:sales", "read:stock"]

        allowed_sales = client.get("/api/v1/sales?page_size=5", headers=headers)
        assert allowed_sales.status_code == 200
        assert allowed_sales.json()["shop_ids"] == [shop1_id]

        listing = client.get("/api/api-keys").json()["items"]
        rec = next(item for item in listing if item["id"] == key_id)
        assert rec["request_count"] >= 3
        assert rec["last_used_at"] is not None

        revoked = client.post(f"/api/api-keys/{key_id}/revoke")
        assert revoked.status_code == 200
        assert revoked.json()["item"]["active"] is False

        after_revoke = client.get("/api/v1/ping", headers=headers)
        assert after_revoke.status_code == 401


def test_external_api_pos_write_and_public_host(tmp_path, monkeypatch):
    monkeypatch.setenv("STOK_HOST", "0.0.0.0")
    monkeypatch.delenv("STOK_EXTERNAL_API_ENABLED", raising=False)
    with _make_client(tmp_path) as client:
        status = client.get("/api/api-keys").json()["status"]
        assert status["available"] is True
        assert status["is_local"] is False

        created = client.post(
            "/api/api-keys",
            json={"name": "Kasa POS API", "scopes": ["read:stock", "write:pos"]},
        )
        secret = created.json()["secret_key"]
        headers = {"X-API-Key": secret}

        prods = client.get("/api/v1/products?page_size=1", headers=headers).json()["items"]
        sku = prods[0]["sku"]
        sale = client.post(
            "/api/v1/pos/receipt",
            headers=headers,
            json={
                "payment_method": "card",
                "receipt_format": "e_paragon",
                "items": [{"sku": sku, "qty": 1}],
            },
        )
        assert sale.status_code == 201
        assert sale.json()["sale_id"] > 0
