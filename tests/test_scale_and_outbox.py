import time

from backend import db, outbox, samples


def test_real_scale_seeding_speed_and_sku_counts(tmp_path):
    p = tmp_path / "perf.db"
    t0 = time.perf_counter()
    conn = db.connect(p)
    try:
        db.init_schema(conn)
        samples.ensure_seeded(conn)
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.5, f"Seeding took {elapsed:.3f}s (expected < 1.5s)"

        shops = conn.execute("SELECT id, code FROM shops").fetchall()
        by_code = {r["code"]: r["id"] for r in shops}
        assert "grocery_small" in by_code and "home_medium" in by_code

        g_cnt = conn.execute("SELECT COUNT(*) FROM products WHERE shop_id = ?", (by_code["grocery_small"],)).fetchone()[0]
        h_cnt = conn.execute("SELECT COUNT(*) FROM products WHERE shop_id = ?", (by_code["home_medium"],)).fetchone()[0]
        assert g_cnt >= 500
        assert h_cnt >= 1000

        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "wal"
    finally:
        conn.close()


def test_fts5_search_pagination_dashboard_and_outbox(client):
    shops = client.get("/api/shops").json()["shops"]
    home_id = next(s["id"] for s in shops if s["code"] == "home_medium")
    grocery_id = next(s["id"] for s in shops if s["code"] == "grocery_small")

    dash = client.get("/api/dashboard").json()
    assert dash["kpis"]["total_products"] == 520
    assert dash["kpis"]["uncategorized_count"] == 14
    assert len(dash["category_health"]) >= 14
    assert len(dash["pos_registers"]) == 2
    assert len(dash["supplier_refills"]) >= 1
    assert "outbox_stats" in dash

    t0 = time.perf_counter()
    res_laciate = client.get("/api/products?q=laciate&page=1&page_size=25")
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert res_laciate.status_code == 200
    data = res_laciate.json()
    assert data["total"] >= 3
    assert all("łaciate" in p["name"].lower() or "łaciate" in p["brand"].lower() for p in data["items"])
    assert elapsed_ms < 200

    client.post("/api/shops/switch", json={"shop_id": home_id})
    page1 = client.get("/api/products?page=1&page_size=50&sort=name").json()
    page2 = client.get("/api/products?page=2&page_size=50&sort=name").json()
    assert page1["total"] == 1050
    assert page1["total_pages"] == 21
    assert len(page1["items"]) == 50
    assert len(page2["items"]) == 50
    assert {p["id"] for p in page1["items"]}.isdisjoint({p["id"] for p in page2["items"]})

    t1 = time.perf_counter()
    makita = client.get("/api/products?q=Makita&page=1&page_size=50").json()
    assert makita["total"] >= 10
    assert (time.perf_counter() - t1) * 1000 < 200

    sups = client.get("/api/suppliers").json()["items"]
    assert len(sups) == 12
    assert any(len(s["reps"]) >= 1 for s in sups)
    reps = client.get("/api/sales-reps").json()["items"]
    assert len(reps) == 14

    sales_page = client.get("/api/sales?days=30&page=1&page_size=25").json()
    assert sales_page["total"] >= 900
    assert len(sales_page["items"]) == 25
    assert sales_page["summary"]["total_pln"] > 0

    client.post("/api/shops/switch", json={"shop_id": grocery_id})
    prod = client.get("/api/products?page=1&page_size=5").json()["items"][0]
    client.patch(f"/api/products/{prod['id']}/stock", json={"delta": 3, "reason": "Test outbox"})

    deadline = time.perf_counter() + 2.5
    ev = None
    while time.perf_counter() < deadline:
        ev = client.get("/api/events?limit=20").json()
        if ev["stats"]["pending"] == 0 and any(it["event_type"] == "stock.adjusted" and it["status"] == "done" for it in ev["items"]):
            break
        time.sleep(0.05)
    assert ev is not None
    assert ev["stats"]["pending"] == 0
    assert ev["stats"]["failed"] == 0
    assert any(it["event_type"] == "stock.adjusted" and it["status"] == "done" for it in ev["items"])
