from datetime import date, timedelta

from backend import categorizer, db


def test_create_new_shop_default_register_and_scope(client):
    initial = client.get("/api/shops").json()
    initial_count = len(initial["shops"])

    created = client.post(
        "/api/shops",
        json={
            "name": "Kiosk Dworcowy",
            "kind": "retail",
            "description": "Nowy punkt testowy",
            "switch_to": True,
        },
    )
    assert created.status_code == 201
    body = created.json()
    shop = body["shop"]
    assert shop["name"] == "Kiosk Dworcowy"
    assert shop["kind"] == "retail"
    assert shop["description"] == "Nowy punkt testowy"
    assert shop["code"] == "kiosk_dworcowy"
    assert body["active_shop_id"] == shop["id"]
    assert body["selected_shop_ids"] == [shop["id"]]
    assert body["all_selected"] is False
    assert len(body["shops"]) == initial_count + 1

    regs = client.get("/api/pos/registers").json()["items"]
    assert len(regs) == 1
    assert regs[0]["code"] == "KASA-01"
    assert regs[0]["name"] == "Kasa 1"
    assert regs[0]["model"] == "Uniwersalna kasa POS"
    assert regs[0]["protocol"] == "CSV"

    prods = client.get("/api/products").json()
    assert prods["total"] == 0

    second = client.post(
        "/api/shops",
        json={
            "name": "Kiosk Dworcowy",
            "kind": "custom",
            "description": "Drugi punkt",
            "switch_to": False,
        },
    )
    assert second.status_code == 201
    second_body = second.json()
    assert second_body["shop"]["code"] == "kiosk_dworcowy-2"
    assert second_body["active_shop_id"] == shop["id"]
    assert second_body["selected_shop_ids"] == [shop["id"]]

    events = client.get("/api/events?limit=20").json()["items"]
    assert any(ev["event_type"] == "shop.created" for ev in events)


def test_dynamic_categories_crud_products_meta_and_categorizer(client, monkeypatch):
    cats_resp = client.get("/api/categories")
    assert cats_resp.status_code == 200
    cats = cats_resp.json()["items"]
    by_name = {c["name"]: c for c in cats}
    assert by_name["Nabiał"]["icon_key"] == "milk"
    assert by_name["Pieczywo"]["icon_key"] == "wheat"
    assert by_name["Chemia domowa"]["icon_key"] == "sparkles"
    assert by_name["Konserwy i sosy"]["icon_key"] == "jar"
    assert by_name["Mrożonki"]["icon_key"] == "snowflake"

    created = client.post(
        "/api/categories",
        json={"name": "Produkty regionalne", "icon_key": "sprout"},
    )
    assert created.status_code == 201
    custom_cat = created.json()["item"]
    assert custom_cat["name"] == "Produkty regionalne"
    assert custom_cat["icon_key"] == "sprout"
    assert custom_cat["product_count"] == 0

    dup = client.post("/api/categories", json={"name": "Produkty regionalne"})
    assert dup.status_code == 409

    prods = client.get("/api/products?page=1&page_size=10").json()
    assert "category_meta" in prods
    meta_by_name = {m["name"]: m for m in prods["category_meta"]}
    assert "Produkty regionalne" in meta_by_name
    assert meta_by_name["Produkty regionalne"]["icon_key"] == "sprout"
    assert meta_by_name["Produkty regionalne"]["count"] == 0
    assert "Produkty regionalne" in prods["categories"]

    prod_create = client.post(
        "/api/products",
        json={
            "sku": "CUST-CAT-01",
            "name": "Ceramika z Bolesławca",
            "category": "Rękodzieło",
            "purchase_price": 25.0,
            "sell_price": 45.0,
            "stock_qty": 5,
            "min_stock": 2,
        },
    )
    assert prod_create.status_code == 201
    p_item = prod_create.json()["item"]
    assert p_item["category"] == "Rękodzieło"

    cats_after_create = {c["name"]: c for c in client.get("/api/categories").json()["items"]}
    assert "Rękodzieło" in cats_after_create
    assert cats_after_create["Rękodzieło"]["icon_key"] == "tag"
    assert cats_after_create["Rękodzieło"]["product_count"] == 1

    upd = client.put(f"/api/products/{p_item['id']}", json={"category": "Kuchnia świata"})
    assert upd.status_code == 200
    assert "Kuchnia świata" in {c["name"] for c in client.get("/api/categories").json()["items"]}

    bulk = client.post(
        "/api/products/bulk-category",
        json={"product_ids": [p_item["id"]], "category": "Promocja tygodnia"},
    )
    assert bulk.status_code == 200
    assert "Promocja tygodnia" in {c["name"] for c in client.get("/api/categories").json()["items"]}

    csv_text = "SKU;Nazwa;Kategoria;Stan;Cena_zakupu;Cena_detal\nIMP-CUST-1;Miód wrzosowy pasieka;Produkty z pasieki;10;18,00;29,00\n"
    imp = client.post("/api/import/commit", json={"raw_text": csv_text, "filename": "custom.csv", "mode": "merge"})
    assert imp.status_code == 200
    assert "Produkty z pasieki" in {c["name"] for c in client.get("/api/categories").json()["items"]}

    with db.connect(client.app.state.db_path) as c:
        shop_id = db.active_shop_id(c)
        allowed = categorizer.load_allowed_categories(c, shop_id)
        assert "Produkty regionalne" in allowed
        ok, canonical, reason = categorizer.verify_llm_category(
            "Oscypek z Zakopanego 250g",
            "Produkty regionalne",
            allowed_categories=allowed,
        )
        assert ok is True
        assert canonical == "Produkty regionalne"
        assert reason == "ok"

        ok_dairy_custom, canonical_dc, _ = categorizer.verify_llm_category(
            "Mleko kozie z Podhala 1L",
            "Produkty regionalne",
            allowed_categories=allowed,
        )
        assert ok_dairy_custom is True
        assert canonical_dc == "Produkty regionalne"

        ok_unknown, _, reason_unknown = categorizer.verify_llm_category(
            "Produkt X",
            "NieistniejacaXYZ",
            allowed_categories=allowed,
        )
        assert ok_unknown is False
        assert reason_unknown == "category_not_in_taxonomy"

    client.post("/api/products/auto-categorize", json={"dry_run": False, "only_uncategorized": True})
    p_uncat = client.post(
        "/api/products",
        json={"sku": "LLM-CUST-1", "name": "Bunc z Podhala Qwerty", "category": "Bez kategorii"},
    ).json()["item"]

    seen_allowed: list[str] = []

    def fake_llm(items, allowed_categories, settings=None):
        seen_allowed.extend(allowed_categories)
        return [
            {
                "id": it["id"],
                "category": "Produkty regionalne",
                "subcategory": "Górskie",
                "pattern": "podhala",
            }
            for it in items
            if it["id"] == p_uncat["id"]
        ]

    monkeypatch.setattr(categorizer, "call_llm_batch", fake_llm)
    auto_res = client.post("/api/products/auto-categorize", json={"dry_run": False, "only_uncategorized": True}).json()
    assert "Produkty regionalne" in seen_allowed
    assert auto_res["verified_llm_count"] == 1
    assert client.get(f"/api/products/{p_uncat['id']}").json()["item"]["category"] == "Produkty regionalne"

    del_resp = client.delete(f"/api/categories/{custom_cat['id']}")
    assert del_resp.status_code == 200
    assert del_resp.json() == {"deleted": True, "id": custom_cat["id"]}
    assert client.get(f"/api/products/{p_uncat['id']}").json()["item"]["category"] == "Bez kategorii"
    assert "Produkty regionalne" not in {c["name"] for c in client.get("/api/categories").json()["items"]}

    all_shops = client.get("/api/shops").json()["shops"]
    client.post("/api/shops/scope", json={"shop_ids": [s["id"] for s in all_shops]})
    multi_cats = client.get("/api/categories").json()["items"]
    names = [c["name"] for c in multi_cats]
    assert len(names) == len(set(names))
    assert "Nabiał" in names
    assert "Elektronarzędzia" in names


def test_sales_day_drilldown_and_sales_day_filter(client):
    regs = client.get("/api/pos/registers").json()["items"]
    reg1 = regs[0]["id"]
    reg2 = regs[-1]["id"]

    prods = client.get("/api/products?sort=stock_desc&page=1&page_size=20").json()["items"]
    available = [p for p in prods if p["stock_qty"] >= 10]
    p1, p2 = available[0], available[1]

    target_day = (date.today() - timedelta(days=45)).isoformat()
    s1 = client.post(
        "/api/sales",
        json={
            "payment_method": "card",
            "register_id": reg1,
            "cashier_name": "Jan Tester",
            "sold_at": f"{target_day}T10:15:00",
            "items": [
                {"product_id": p1["id"], "qty": 3, "unit_price": 10.0},
                {"product_id": p2["id"], "qty": 2, "unit_price": 5.0},
            ],
        },
    )
    assert s1.status_code == 201
    s2 = client.post(
        "/api/sales",
        json={
            "payment_method": "blik",
            "register_id": reg2,
            "cashier_name": "Ewa Tester",
            "sold_at": f"{target_day}T15:40:00",
            "items": [{"product_id": p1["id"], "qty": 2, "unit_price": 10.0}],
        },
    )
    assert s2.status_code == 201

    drill = client.get(f"/api/sales/day?date={target_day}&register_id=")
    assert drill.status_code == 200
    d_body = drill.json()
    assert d_body["date"] == target_day
    assert d_body["receipts_count"] == 2
    assert d_body["total_pln"] == 60.0
    assert d_body["units_sold"] == 7.0
    assert d_body["avg_basket_pln"] == 30.0
    pay_map = {p["method"]: p for p in d_body["payment_breakdown"]}
    assert pay_map["card"] == {"method": "card", "count": 1, "total_pln": 40.0}
    assert pay_map["blik"] == {"method": "blik", "count": 1, "total_pln": 20.0}
    assert d_body["top_products"][0]["product_id"] == p1["id"]
    assert d_body["top_products"][0]["qty"] == 5.0
    assert d_body["top_products"][0]["revenue_pln"] == 50.0
    assert d_body["top_products"][1]["product_id"] == p2["id"]
    assert d_body["top_products"][1]["revenue_pln"] == 10.0

    drill_reg1 = client.get(f"/api/sales/day?date={target_day}&register_id={reg1}").json()
    assert drill_reg1["receipts_count"] == 1
    assert drill_reg1["total_pln"] == 40.0

    bad = client.get("/api/sales/day?date=2026-99-99")
    assert bad.status_code == 400

    filtered = client.get(f"/api/sales?days=30&day={target_day}")
    assert filtered.status_code == 200
    f_body = filtered.json()
    assert f_body["total"] == 2
    assert f_body["summary"]["count"] == 2
    assert f_body["summary"]["total_pln"] == 60.0
    assert all(it["sold_at"].startswith(target_day) for it in f_body["items"])


def test_dashboard_refill_explanation_metadata(client):
    dash = client.get("/api/dashboard?days=7").json()
    refills = dash["supplier_refills"]
    assert len(refills) >= 1
    for card in refills:
        assert card["cover_rule"]
        assert "\u2014" not in card["cover_rule"]
        assert "\u2013" not in card["cover_rule"]
        for it in card["items"]:
            assert isinstance(it["avg_daily"], (int, float))
            assert it["reason"]
            assert "\u2014" not in it["reason"]
            assert "\u2013" not in it["reason"]
