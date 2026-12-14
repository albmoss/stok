from backend import db, normalizer


def test_stock_ledger_invariants_and_order_receipt(client):
    prods = client.get("/api/products?page=1&page_size=20").json()["items"]
    target = next(p for p in prods if p["stock_qty"] >= 5 and p["supplier_id"] is not None)
    pid = target["id"]
    initial = target["stock_qty"]

    r = client.post("/api/receipts", json={"supplier_id": target["supplier_id"], "items": [{"product_id": pid, "qty": 10, "unit_cost": 4.25}]})
    assert r.status_code == 201
    after_pz = client.get(f"/api/products?q={target['sku']}").json()["items"][0]["stock_qty"]
    assert after_pz == initial + 10

    r = client.post("/api/sales", json={"payment_method": "card", "items": [{"product_id": pid, "qty": 3}]})
    assert r.status_code == 201
    after_sale = client.get(f"/api/products?q={target['sku']}").json()["items"][0]["stock_qty"]
    assert after_sale == initial + 7

    r_over = client.post("/api/sales", json={"payment_method": "cash", "items": [{"product_id": pid, "qty": after_sale + 50}]})
    assert r_over.status_code == 409

    order_resp = client.post(
        "/api/orders",
        json={
            "order_type": "supplier",
            "supplier_id": target["supplier_id"],
            "status": "sent",
            "items": [{"product_id": pid, "qty": 12, "unit_price": target["purchase_price"]}],
        },
    )
    assert order_resp.status_code == 201
    oid = order_resp.json()["item"]["id"]

    recv = client.patch(f"/api/orders/{oid}/status", json={"status": "received"})
    assert recv.status_code == 200
    assert recv.json()["item"]["status"] == "received"
    after_order = client.get(f"/api/products?q={target['sku']}").json()["items"][0]["stock_qty"]
    assert after_order == after_sale + 12

    revert = client.patch(f"/api/orders/{oid}/status", json={"status": "sent"})
    assert revert.status_code == 409


def test_atomic_fz_invoice_to_pz_and_return_restores_stock(client):
    invoices = client.get("/api/invoices?doc_type=purchase").json()["items"]
    unreceived = [inv for inv in invoices if inv["linked_receipt_id"] is None and inv["items"]]
    assert len(unreceived) >= 2
    fz = unreceived[0]
    first_item = next(it for it in fz["items"] if it["product_id"] is not None)
    pid = first_item["product_id"]

    before_prod = next(
        p for p in client.get("/api/products?page=1&page_size=200").json()["items"] if p["id"] == pid
    ) if False else None
    with db.connect(client.app.state.db_path) as c:
        before_row = c.execute("SELECT stock_qty, purchase_price FROM products WHERE id = ?", (pid,)).fetchone()
        before_stock = float(before_row["stock_qty"])

    res = client.post(f"/api/invoices/{fz['id']}/receive-pz")
    assert res.status_code == 200
    body = res.json()
    assert body["invoice"]["linked_receipt_id"] == body["receipt"]["id"]
    assert body["receipt"]["invoice_id"] == fz["id"]

    with db.connect(client.app.state.db_path) as c:
        after_row = c.execute("SELECT stock_qty, purchase_price FROM products WHERE id = ?", (pid,)).fetchone()
        assert float(after_row["stock_qty"]) == round(before_stock + float(first_item["qty"]), 3)
        assert float(after_row["purchase_price"]) == float(first_item["unit_price_net"])

    dup = client.post(f"/api/invoices/{fz['id']}/receive-pz")
    assert dup.status_code == 409

    ret_res = client.post(
        "/api/invoices",
        json={
            "doc_type": "return",
            "counterparty": "Klient Testowy",
            "items": [{"product_id": pid, "qty": 4, "unit_price_net": 5.0, "vat_rate": 23}],
        },
    )
    assert ret_res.status_code == 201
    with db.connect(client.app.state.db_path) as c:
        after_ret = float(c.execute("SELECT stock_qty FROM products WHERE id = ?", (pid,)).fetchone()["stock_qty"])
        assert after_ret == round(before_stock + float(first_item["qty"]) + 4.0, 3)


def test_refill_order_custom_and_default_and_pos_oversell_clamping(client):
    dash = client.get("/api/dashboard").json()
    refills = dash["supplier_refills"]
    assert len(refills) > 0
    first_refill = refills[0]
    first_line = first_refill["items"][0]

    custom_resp = client.post(
        "/api/orders/from-refill",
        json={
            "supplier_id": first_refill["supplier_id"],
            "status": "sent",
            "items": [{"product_id": first_line["product_id"], "qty": 25, "unit_price": first_line["unit_price"]}],
        },
    )
    assert custom_resp.status_code == 201
    order_data = custom_resp.json()
    assert order_data["order"]["status"] == "sent"
    assert order_data["order"]["items"][0]["qty"] == 25
    assert first_line["sku"] in order_data["email_body"]

    with db.connect(client.app.state.db_path) as c:
        prod = c.execute("SELECT id, sku, ean, plu, name, sell_price FROM products WHERE shop_id = ? AND stock_qty >= 2 LIMIT 1", (db.active_shop_id(c),)).fetchone()
        c.execute("UPDATE products SET stock_qty = 2 WHERE id = ?", (prod["id"],))
        csv_text = (
            "Nr_paragonu;Data_czas;Kasa;Kasjer;Platnosc;Kod_EAN;PLU;Nazwa;Ilosc;Cena_brutto;PTU\n"
            f"OVS/001;2026-12-14 12:00:00;KASA-01;Anna;Karta;{prod['ean']};{prod['plu']};{prod['name']};7;{prod['sell_price']};A\n"
        )
        commit_res = normalizer.commit(c, csv_text, filename="oversell.csv")
        assert commit_res["import_kind"] == "pos_sales"
        assert commit_res["receipts_imported"] == 1
        assert len(commit_res["stock_anomalies"]) == 1
        anomaly = commit_res["stock_anomalies"][0]
        assert anomaly["product_id"] == prod["id"]
        assert anomaly["available_qty"] == 2.0
        assert anomaly["requested_qty"] == 7.0
        assert anomaly["shortfall"] == 5.0
        final_stock = float(c.execute("SELECT stock_qty FROM products WHERE id = ?", (prod["id"],)).fetchone()["stock_qty"])
        assert final_stock == 0.0
