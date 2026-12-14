from backend import categorizer, db


def test_multi_shop_combined_scope_and_editing(client):
    shops_resp = client.get("/api/shops").json()
    assert len(shops_resp["shops"]) == 2
    assert shops_resp["all_selected"] is False
    assert shops_resp["selected_shop_ids"] == [shops_resp["active_shop_id"]]

    grocery = next(s for s in shops_resp["shops"] if s["code"] == "grocery_small")
    home = next(s for s in shops_resp["shops"] if s["code"] == "home_medium")

    scope_resp = client.post("/api/shops/scope", json={"shop_ids": [grocery["id"], home["id"]]})
    assert scope_resp.status_code == 200
    scope_data = scope_resp.json()
    assert scope_data["all_selected"] is True
    assert scope_data["selected_shop_ids"] == [grocery["id"], home["id"]]
    assert scope_data["active_shop_id"] == grocery["id"]

    prods = client.get("/api/products?page=1&page_size=25").json()
    assert prods["total"] == 1570
    assert all("shop_id" in p and "shop_name" in p for p in prods["items"])

    dash = client.get("/api/dashboard?days=14").json()
    assert dash["shop_count"] == 2
    assert dash["kpis"]["total_products"] == 1570
    assert len(dash["sales_by_day"]) == 14
    assert len(dash["pos_registers"]) == 4
    assert all("shop_id" in r and "shop_name" in r for r in dash["pos_registers"])
    assert all("shop_id" in rf and "shop_name" in rf for rf in dash["supplier_refills"])

    home_items = client.get("/api/products?q=Makita&page=1&page_size=10").json()["items"]
    home_prod = next(p for p in home_items if p["shop_id"] == home["id"])

    edit_resp = client.put(f"/api/products/{home_prod['id']}", json={"name": f"{home_prod['name']} PRO"})
    assert edit_resp.status_code == 200
    assert edit_resp.json()["item"]["shop_id"] == home["id"]
    assert edit_resp.json()["item"]["name"].endswith(" PRO")

    stock_resp = client.patch(f"/api/products/{home_prod['id']}/stock", json={"delta": 2, "reason": "Multi-shop test"})
    assert stock_resp.status_code == 200
    assert stock_resp.json()["item"]["stock_qty"] == home_prod["stock_qty"] + 2

    reg_resp = client.post(
        "/api/pos/registers",
        json={
            "shop_id": home["id"],
            "code": "KASA-99",
            "name": "Kasa Ogród Mobilna",
            "model": "Elzab K10 Online",
            "protocol": "Custom REST Webhook v2",
        },
    )
    assert reg_resp.status_code == 201
    assert reg_resp.json()["item"]["shop_id"] == home["id"]
    assert reg_resp.json()["item"]["protocol"] == "Custom REST Webhook v2"

    switch_resp = client.post("/api/shops/switch", json={"shop_id": grocery["id"]})
    assert switch_resp.status_code == 200
    assert switch_resp.json()["selected_shop_ids"] == [grocery["id"]]
    assert switch_resp.json()["all_selected"] is False

    blocked = client.put(f"/api/products/{home_prod['id']}", json={"name": "Should Fail"})
    assert blocked.status_code == 404


def test_product_multiple_suppliers_seeding_and_crud(client):
    shops = client.get("/api/shops").json()["shops"]
    for shop in shops:
        client.post("/api/shops/switch", json={"shop_id": shop["id"]})
        page = client.get("/api/products?page=1&page_size=200").json()["items"]
        multi_count = sum(1 for p in page if len(p["suppliers"]) >= 2)
        assert multi_count >= 40
        assert all(len(p["suppliers"]) >= 1 for p in page)

    sups = client.get("/api/suppliers").json()["items"]
    sup_a, sup_b, sup_c = sups[0], sups[1], sups[2]

    created = client.post(
        "/api/products",
        json={
            "sku": "MULTI-SUP-001",
            "name": "Produkt Wielodostawcowy Test",
            "category": "Nabiał",
            "purchase_price": 10.0,
            "sell_price": 15.0,
            "supplier_id": sup_a["id"],
            "suppliers": [
                {"supplier_id": sup_a["id"], "purchase_price": 10.0, "lead_time_days": 2, "is_primary": True},
                {"supplier_id": sup_b["id"], "purchase_price": 10.45, "lead_time_days": 3, "is_primary": False},
            ],
        },
    )
    assert created.status_code == 201
    prod = created.json()["item"]
    assert len(prod["suppliers"]) == 2
    assert prod["supplier_id"] == sup_a["id"]
    assert sum(1 for s in prod["suppliers"] if s["is_primary"]) == 1

    fetched = client.get(f"/api/products/{prod['id']}").json()["item"]
    assert {s["supplier_id"] for s in fetched["suppliers"]} == {sup_a["id"], sup_b["id"]}

    filtered_by_secondary = client.get(f"/api/products?supplier_id={sup_b['id']}&q=MULTI-SUP-001").json()
    assert filtered_by_secondary["total"] == 1

    added = client.post(
        f"/api/products/{prod['id']}/suppliers",
        json={"supplier_id": sup_c["id"], "purchase_price": 9.8, "lead_time_days": 1, "is_primary": True},
    )
    assert added.status_code == 200
    updated_prod = added.json()["item"]
    assert len(updated_prod["suppliers"]) == 3
    assert updated_prod["supplier_id"] == sup_c["id"]
    assert updated_prod["purchase_price"] == 9.8
    assert sum(1 for s in updated_prod["suppliers"] if s["is_primary"]) == 1

    removed = client.delete(f"/api/products/{prod['id']}/suppliers/{sup_b['id']}")
    assert removed.status_code == 200
    assert {s["supplier_id"] for s in removed.json()["item"]["suppliers"]} == {sup_a["id"], sup_c["id"]}


def test_three_stage_categorizer_verifier_blocks_contradictions(client, monkeypatch):
    ok, cat, reason = categorizer.verify_llm_category("Kombucha Zyxel 330ml", "Wody i soki")
    assert ok is True
    assert cat == "Wody i soki"
    assert reason == "ok"

    ok_bad_cat, _, reason_bad_cat = categorizer.verify_llm_category("Kombucha Zyxel 330ml", "Kosmos")
    assert ok_bad_cat is False
    assert reason_bad_cat == "category_not_in_taxonomy"

    ok_food, _, reason_food = categorizer.verify_llm_category("Mleko 3,2% 1L", "Chemia domowa")
    assert ok_food is False
    assert reason_food == "food_assigned_to_non_food"

    ok_bread, _, reason_bread = categorizer.verify_llm_category("Chleb wiejski 500g", "Elektronarzędzia")
    assert ok_bread is False
    assert reason_bread == "food_assigned_to_non_food"

    ok_tool, _, reason_tool = categorizer.verify_llm_category("Wiertarka udarowa 900W", "Nabiał")
    assert ok_tool is False
    assert reason_tool == "non_food_assigned_to_food"

    client.post("/api/products/auto-categorize", json={"dry_run": False, "only_uncategorized": True})

    p_valid = client.post(
        "/api/products",
        json={"sku": "LLM-VAL-1", "name": "Kombucha Qwerty 330ml", "brand": "QwertyBio", "category": "Bez kategorii"},
    ).json()["item"]
    p_contra = client.post(
        "/api/products",
        json={"sku": "LLM-BAD-1", "name": "Serowy Dip Qwerty 200g", "brand": "QwertyDip", "category": "Bez kategorii"},
    ).json()["item"]
    p_halluc = client.post(
        "/api/products",
        json={"sku": "LLM-BAD-2", "name": "Zyxel Flux 400", "brand": "ZyxelCo", "category": "Bez kategorii"},
    ).json()["item"]

    def fake_llm_batch(items, allowed_categories, settings=None):
        out = []
        for it in items:
            if it["id"] == p_valid["id"]:
                out.append({"id": it["id"], "category": "Wody i soki", "subcategory": "Napoje bio", "pattern": "kombucha"})
            elif it["id"] == p_contra["id"]:
                out.append({"id": it["id"], "category": "Chemia domowa", "subcategory": "", "pattern": "serowy"})
            elif it["id"] == p_halluc["id"]:
                out.append({"id": it["id"], "category": "Kategoria Nieistniejaca", "subcategory": "", "pattern": "zyxel"})
        return out

    monkeypatch.setattr(categorizer, "call_llm_batch", fake_llm_batch)

    res = client.post("/api/products/auto-categorize", json={"dry_run": False, "only_uncategorized": True})
    assert res.status_code == 200
    body = res.json()
    assert body["verified_llm_count"] == 1
    assert body["rejected_llm_count"] == 2
    assert body["method_counts"]["llm_verified"] == 1

    valid_after = client.get(f"/api/products/{p_valid['id']}").json()["item"]
    contra_after = client.get(f"/api/products/{p_contra['id']}").json()["item"]
    halluc_after = client.get(f"/api/products/{p_halluc['id']}").json()["item"]
    assert valid_after["category"] == "Wody i soki"
    assert contra_after["category"] == "Bez kategorii"
    assert halluc_after["category"] == "Bez kategorii"

    with db.connect(client.app.state.db_path) as c:
        rule = c.execute(
            "SELECT category FROM category_rules WHERE pattern = 'kombucha' AND shop_id = ?",
            (p_valid["shop_id"],),
        ).fetchone()
        assert rule is not None
        assert rule["category"] == "Wody i soki"


def test_order_origin_and_confirmable_partial_pz_order_and_invoice(client):
    orders = client.get("/api/orders").json()["items"]
    assert len(orders) >= 3
    assert all(o["origin"] in ("refill", "manual", "customer", "import") for o in orders)
    assert all("shop_id" in o and "shop_name" in o and "supplier_nip" in o for o in orders)

    prods = client.get("/api/products?page=1&page_size=20").json()["items"]
    target = next(p for p in prods if p["supplier_id"] is not None)
    pid = target["id"]
    stock_before = target["stock_qty"]

    created_order = client.post(
        "/api/orders",
        json={
            "order_type": "supplier",
            "origin": "manual",
            "supplier_id": target["supplier_id"],
            "status": "sent",
            "items": [{"product_id": pid, "qty": 20, "unit_price": 5.0}],
        },
    ).json()["item"]
    assert created_order["origin"] == "manual"

    partial_recv = client.patch(
        f"/api/orders/{created_order['id']}/status",
        json={
            "status": "received",
            "received_items": [{"product_id": pid, "qty": 14, "unit_cost": 5.25}],
        },
    )
    assert partial_recv.status_code == 200
    assert partial_recv.json()["item"]["status"] == "received"

    after_order = client.get(f"/api/products/{pid}").json()["item"]
    assert after_order["stock_qty"] == round(stock_before + 14.0, 3)

    invs = client.get("/api/invoices?doc_type=purchase").json()["items"]
    unreceived = next(inv for inv in invs if inv["linked_receipt_id"] is None and inv["items"])
    inv_line = next(it for it in unreceived["items"] if it["product_id"] is not None)
    inv_pid = inv_line["product_id"]
    before_inv_stock = client.get(f"/api/products/{inv_pid}").json()["item"]["stock_qty"]

    pz_resp = client.post(
        f"/api/invoices/{unreceived['id']}/receive-pz",
        json={"items": [{"product_id": inv_pid, "qty": 7, "unit_cost": 6.4}]},
    )
    assert pz_resp.status_code == 200
    pz_body = pz_resp.json()
    assert pz_body["receipt"]["items"][0]["qty"] == 7.0
    assert pz_body["receipt"]["items"][0]["unit_cost"] == 6.4

    after_inv_prod = client.get(f"/api/products/{inv_pid}").json()["item"]
    assert after_inv_prod["stock_qty"] == round(before_inv_stock + 7.0, 3)
    assert after_inv_prod["purchase_price"] == 6.4


def test_paginated_receipts_invoices_and_flexible_sales_window(client):
    rec_page = client.get("/api/receipts?page=1&page_size=3").json()
    assert rec_page["total"] >= 8
    assert rec_page["page"] == 1
    assert rec_page["page_size"] == 3
    assert rec_page["total_pages"] >= 3
    assert len(rec_page["items"]) == 3
    assert all("shop_id" in r and "shop_name" in r for r in rec_page["items"])

    first_doc = rec_page["items"][0]["doc_number"]
    rec_search = client.get(f"/api/receipts?q={first_doc}&page=1&page_size=10").json()
    assert rec_search["total"] >= 1
    assert any(r["doc_number"] == first_doc for r in rec_search["items"])

    inv_page = client.get("/api/invoices?doc_type=all&page=1&page_size=4").json()
    assert inv_page["total"] >= 10
    assert inv_page["total_pages"] >= 3
    assert len(inv_page["items"]) == 4
    assert "summary" in inv_page
    assert inv_page["summary"]["total_count"] == inv_page["total"]
    assert inv_page["summary"]["unpaid_count"] >= 1
    assert inv_page["summary"]["overdue_count"] >= 1
    assert inv_page["summary"]["unpaid_gross_pln"] > 0

    sample_inv = inv_page["items"][0]
    inv_search = client.get(f"/api/invoices?q={sample_inv['counterparty'][:6]}&page=1&page_size=25").json()
    assert inv_search["total"] >= 1
    assert any(i["id"] == sample_inv["id"] for i in inv_search["items"])

    sales_90 = client.get("/api/sales?days=90&payment_method=card&page=1&page_size=10").json()
    assert len(sales_90["sales_by_day"]) == 90
    assert len(sales_90["items"]) == 10
    assert all(s["payment_method"] == "card" for s in sales_90["items"])
    assert all("shop_id" in s and "shop_name" in s for s in sales_90["items"])

    sales_q = client.get("/api/sales?days=30&q=Anna&page=1&page_size=10").json()
    assert sales_q["total"] >= 1
    assert all("anna" in s["cashier_name"].lower() or any("anna" in it["product_name"].lower() for it in s["items"]) for s in sales_q["items"])
