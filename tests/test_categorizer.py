from backend import categorizer, db


def test_erp_shorthands_taxonomy_rules_and_similarity(client):
    assert categorizer.categorize_text("Produkt X", raw_category="NAB").category == "Nabiał"
    assert categorizer.categorize_text("Produkt Y", raw_category="CHEM.GOSP").category == "Chemia domowa"
    assert categorizer.categorize_text("Produkt Z", raw_category="NAPOJE GAZ.").category == "Napoje gazowane"
    assert categorizer.categorize_text("Produkt W", raw_category="ELEKTRO").category == "Elektronarzędzia"
    assert categorizer.categorize_text("Produkt O", raw_category="OGR").category == "Ogród i nawadnianie"

    assert categorizer.categorize_text("Jogurt naturalny Piątnica 400g").category == "Nabiał"
    assert categorizer.categorize_text("Wiertarko-wkrętarka Makita 18V").category == "Elektronarzędzia"
    assert categorizer.categorize_text("Klej do płytek Atlas C2TE 25kg").category == "Chemia budowlana"

    with db.connect(client.app.state.db_path) as c:
        shop_id = db.active_shop_id(c)
        db.save_category_rule(c, shop_id, "ekopaczka", "Pieczywo", "Bio", match_type="contains", priority=10)
        rules = categorizer.load_shop_rules(c, shop_id)
        r = categorizer.categorize_text("Ekopaczka rzemieślnicza 500g", rules=rules)
        assert r.category == "Pieczywo"
        assert r.method == "rules"

        sim_index = {
            "specjalny": [({"specjalny", "smak", "zielony"}, "Konserwy i sosy", "Sosy")],
            "smak": [({"specjalny", "smak", "zielony"}, "Konserwy i sosy", "Sosy")],
        }
        sim_res = categorizer.categorize_text("Specjalny smak nowosc", shop_index=sim_index)
        assert sim_res.category == "Konserwy i sosy"
        assert sim_res.method == "similarity"


def test_auto_categorize_and_bulk_category_endpoints(client):
    before = client.get("/api/products?stock_filter=uncategorized").json()
    assert before["total"] == 14

    dry = client.post("/api/products/auto-categorize", json={"dry_run": True, "only_uncategorized": True}).json()
    assert dry["categorized_count"] >= 12
    assert client.get("/api/products?stock_filter=uncategorized").json()["total"] == 14

    applied = client.post("/api/products/auto-categorize", json={"dry_run": False, "only_uncategorized": True}).json()
    assert applied["categorized_count"] == dry["categorized_count"]
    after_uncat = client.get("/api/products?stock_filter=uncategorized").json()["total"]
    assert after_uncat <= 2

    prods = client.get("/api/products?page=1&page_size=5").json()["items"]
    pids = [p["id"] for p in prods[:3]]
    bulk = client.post("/api/products/bulk-category", json={"product_ids": pids, "category": "Mrożonki", "subcategory": "Test"})
    assert bulk.status_code == 200
    assert bulk.json()["updated_count"] == 3
    with db.connect(client.app.state.db_path) as c:
        rows = c.execute(f"SELECT category FROM products WHERE id IN ({','.join('?' for _ in pids)})", pids).fetchall()
        assert all(r["category"] == "Mrożonki" for r in rows)
