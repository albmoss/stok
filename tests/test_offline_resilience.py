from fastapi.testclient import TestClient

from backend import db, ksef, outbox
from backend.main import create_app


def test_power_loss_durability_backup_and_outbox_recovery(tmp_path):
    db_path = tmp_path / "stok_resilience.db"
    app = create_app(db_path=db_path, env_path=tmp_path / ".env")
    with TestClient(app):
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
