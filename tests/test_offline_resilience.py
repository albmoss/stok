from fastapi.testclient import TestClient

from backend import db, ksef, outbox
from backend.main import create_app


def test_power_loss_durability_backup_and_outbox_recovery(tmp_path):
    db_path = tmp_path / "stok_resilience.db"
    app = create_app(db_path=db_path, env_path=tmp_path / ".env")
    conn = db.connect(db_path)
    try:
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        sync = conn.execute("PRAGMA synchronous").fetchone()[0]
        assert str(mode).lower() == "wal"
        assert int(sync) == 2

        with db.transaction(conn):
            cur = conn.execute(
                "INSERT INTO event_outbox (shop_id, event_type, payload_json, summary, status, attempts, created_at) "
                "VALUES (NULL, 'power.test', '{}', 'Przerwane prądem', 'processing', 1, ?)",
                (db.now_iso(),),
            )
            ev_id = int(cur.lastrowid)

        recovered = outbox.recover_stuck_events(db_path)
        assert recovered >= 1
        outbox.drain_outbox(db_path)
        row = conn.execute("SELECT status FROM event_outbox WHERE id = ?", (ev_id,)).fetchone()
        assert row["status"] == "done"
    finally:
        conn.close()

    backups = list((tmp_path / "backups").glob("stok_resilience_*.db"))
    assert len(backups) == 1
    assert backups[0].stat().st_size > 0


def test_pos_offline_batch_sync_is_idempotent(tmp_path):
    app = create_app(db_path=tmp_path / "stok_pos_batch.db", env_path=tmp_path / ".env")
    with TestClient(app) as client:
        regs = client.get("/api/pos/registers").json()["items"]
        reg_id = regs[0]["id"]
        token = regs[0].get("webhook_token") or ""
        headers = {"X-POS-Token": token} if token else {}

        prod = client.get("/api/products?page_size=1").json()["items"][0]
        sku = prod["sku"]
        initial_stock = float(prod["stock_qty"])

        batch1 = {
            "receipts": [
                {
                    "fiscal_number": "PAR-OFFLINE-001",
                    "payment_method": "cash",
                    "items": [{"sku": sku, "qty": 2}],
                }
            ]
        }
        r1 = client.post(f"/api/pos/registers/{reg_id}/sync-batch", headers=headers, json=batch1)
        assert r1.status_code == 200
        assert r1.json()["imported"] == 1
        assert r1.json()["duplicates"] == 0

        batch2 = {
            "receipts": [
                {
                    "fiscal_number": "PAR-OFFLINE-001",
                    "payment_method": "cash",
                    "items": [{"sku": sku, "qty": 2}],
                },
                {
                    "fiscal_number": "PAR-OFFLINE-002",
                    "payment_method": "card",
                    "items": [{"sku": sku, "qty": 1}],
                },
            ]
        }
        r2 = client.post(f"/api/pos/registers/{reg_id}/sync-batch", headers=headers, json=batch2)
        assert r2.status_code == 200
        assert r2.json()["imported"] == 1
        assert r2.json()["duplicates"] == 1

        after_prod = client.get(f"/api/products/{prod['id']}").json()["item"]
        expected_stock = max(0.0, round(initial_stock - 3.0, 3))
        assert abs(float(after_prod["stock_qty"]) - expected_stock) < 0.01


def test_ksef_type2_offline_certificate_and_auto_fallback(tmp_path, monkeypatch):
    env_path = tmp_path / ".env"
    app = create_app(db_path=tmp_path / "stok_ksef_t2.db", env_path=env_path)
    monkeypatch.setenv("STOK_KSEF_NIP", "5260250274")
    monkeypatch.setenv("STOK_KSEF_TOKEN", "test_token_123456")

    with TestClient(app) as client:
        gen = client.post("/api/ksef/offline-cert/generate-test")
        assert gen.status_code == 200
        cert_info = gen.json()["offline_cert"]
        assert cert_info["configured"] is True
        assert cert_info["algorithm"] == "ECDSA P-256"
        assert cert_info["serial"]

        invs = client.get("/api/invoices?page_size=5").json()["items"]
        inv_id = invs[0]["id"]

        off_res = client.post(f"/api/invoices/{inv_id}/ksef-send", json={"offline_mode": True})
        assert off_res.status_code == 200
        qr = off_res.json()["qr"]
        assert qr["cert_signed"] is True
        assert "/certificate/Nip/" in qr["cert_qr_url"]
        assert "CERTYFIKAT" in qr["cert_qr_svg"]

        def fake_network_down(self, xml_text, offline_mode=False):
            return {"ok": False, "network_error": True, "error": "Brak internetu"}

        monkeypatch.setattr(ksef.KsefClient, "send_invoice_online", fake_network_down)
        inv2_id = invs[1]["id"]
        fallback = client.post(f"/api/invoices/{inv2_id}/ksef-send", json={"offline_mode": False})
        assert fallback.status_code == 200
        fb_body = fallback.json()
        assert fb_body["mode"] == "offline24"
        assert fb_body["auto_fallback"] is True
        assert fb_body["qr"]["cert_signed"] is True

        queue = client.get("/api/ksef/offline-queue").json()
        queued_ids = {it["id"] for it in queue["items"]}
        assert inv_id in queued_ids
        assert inv2_id in queued_ids

        del_res = client.delete("/api/ksef/offline-cert")
        assert del_res.status_code == 200
        assert del_res.json()["offline_cert"]["configured"] is False
        assert not list((tmp_path / "certs").glob("*.pem"))


def test_webhook_auth_bypass_v1_validation_and_real_challenge_outage(tmp_path, monkeypatch):
    import httpx

    monkeypatch.setenv("STOK_HOST", "0.0.0.0")
    monkeypatch.setenv("STOK_KSEF_NIP", "5260250274")
    monkeypatch.setenv("STOK_KSEF_TOKEN", "test_token_123456")

    app = create_app(db_path=tmp_path / "stok_sec_audit.db", env_path=tmp_path / ".env")
    with TestClient(app) as client:
        regs = client.get("/api/pos/registers").json()["items"]
        reg_id = regs[0]["id"]
        put_res = client.put(f"/api/pos/registers/{reg_id}", json={"regenerate_token": True})
        assert put_res.status_code == 200
        assert put_res.json()["item"]["webhook_token"]

        prod = client.get("/api/products?page_size=1").json()["items"][0]
        unauth = client.post(
            f"/api/pos/registers/{reg_id}/webhook",
            json={"payment_method": "card", "items": [{"sku": prod["sku"], "qty": 1}]},
        )
        assert unauth.status_code == 401

        bad_date = client.get("/api/vat/nip/5260250274?date=not-a-date")
        assert bad_date.status_code == 400

        key_res = client.post(
            "/api/api-keys",
            json={"name": "POS Key", "scopes": ["write:pos"], "shop_id": prod["shop_id"]},
        )
        secret = key_res.json()["secret_key"]
        headers = {"X-API-Key": secret}

        bad_sku = client.post(
            "/api/v1/pos/receipt",
            headers=headers,
            json={"payment_method": "card", "items": [{"sku": "NONEXISTENT-999", "qty": 1}]},
        )
        assert bad_sku.status_code == 400

        bad_ts = client.post(
            "/api/v1/pos/receipt",
            headers=headers,
            json={"payment_method": "card", "sold_at": "invalid-ts", "items": [{"sku": prod["sku"], "qty": 1}]},
        )
        assert bad_ts.status_code == 422

        ok1 = client.post(
            "/api/v1/pos/receipt",
            headers=headers,
            json={"fiscal_number": "V1-DEDUP-1", "payment_method": "card", "items": [{"sku": prod["sku"], "qty": 1}]},
        )
        assert ok1.status_code == 201
        ok2 = client.post(
            "/api/v1/pos/receipt",
            headers=headers,
            json={"fiscal_number": "V1-DEDUP-1", "payment_method": "card", "items": [{"sku": prod["sku"], "qty": 1}]},
        )
        assert ok2.status_code == 200
        assert ok2.json()["duplicate"] is True

        orig_post = httpx.Client.post

        def fake_post_down(self, url, *args, **kwargs):
            if "ksef.mf.gov.pl" in str(url):
                raise httpx.ConnectError("Network unreachable")
            return orig_post(self, url, *args, **kwargs)

        monkeypatch.setattr(httpx.Client, "post", fake_post_down)
        inv = client.get("/api/invoices?page_size=1").json()["items"][0]
        fb = client.post(f"/api/invoices/{inv['id']}/ksef-send", json={"offline_mode": False})
        assert fb.status_code == 200
        assert fb.json()["mode"] == "offline24"
        assert fb.json()["auto_fallback"] is True

        pair1 = ksef.generate_test_offline_certificate("5260250274", dest_dir=tmp_path / "p1")
        pair2 = ksef.generate_test_offline_certificate("5260250274", dest_dir=tmp_path / "p2")
        mismatch = client.post(
            "/api/ksef/offline-cert/upload",
            files={
                "cert_file": ("cert.pem", open(pair1["cert_path"], "rb").read(), "application/x-pem-file"),
                "key_file": ("key.pem", open(pair2["key_path"], "rb").read(), "application/x-pem-file"),
            },
        )
        assert mismatch.status_code == 400
