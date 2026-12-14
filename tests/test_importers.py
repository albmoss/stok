from backend import db, samples


def test_all_five_sample_files_preview_and_commit(client):
    sample_list = client.get("/api/import/sample-files").json()["files"]
    keys = {f["key"] for f in sample_list}
    assert keys == {
        "pcmarket_spozywczy",
        "subiekt_dom_ogrod",
        "subiekt_gt_towary",
        "kasa_paragony_dzienne",
        "jpk_mag_przyklad",
    }

    p_csv = client.post("/api/import/preview-sample", json={"key": "pcmarket_spozywczy"}).json()
    assert p_csv["import_kind"] == "catalog"
    assert p_csv["detected_format"] == "csv"
    assert p_csv["detected_encoding"] == "cp1250"
    assert p_csv["detected_delimiter"] == ";"
    assert p_csv["row_count"] == 520
    assert p_csv["auto_categorized_count"] > 400
    assert any("podsumowania" in w.lower() for w in p_csv["warnings"])
    c_csv = client.post(
        "/api/import/commit",
        json={
            "raw_text": p_csv["raw_text"],
            "filename": p_csv["filename"],
            "mapping": p_csv["suggested_mapping"],
            "delimiter": p_csv["detected_delimiter"],
            "encoding": p_csv["detected_encoding"],
            "mode": "new_shop",
            "shop_name": "Import PC-Market Test",
            "save_profile_name": "PC-Market Profil",
        },
    )
    assert c_csv.status_code == 200
    assert c_csv.json()["imported_count"] == 520
    profiles = client.get("/api/import/profiles").json()["items"]
    assert any(pr["name"] == "PC-Market Profil" for pr in profiles)

    p_json = client.post("/api/import/preview-sample", json={"key": "subiekt_dom_ogrod"}).json()
    assert p_json["import_kind"] == "catalog"
    assert p_json["detected_format"] == "json"
    assert p_json["row_count"] == 600
    assert p_json["auto_categorized_count"] >= 20
    assert "brand" in p_json["suggested_mapping"]
    c_json = client.post(
        "/api/import/commit",
        json={
            "raw_text": p_json["raw_text"],
            "filename": p_json["filename"],
            "mapping": p_json["suggested_mapping"],
            "mode": "new_shop",
            "shop_name": "Import Subiekt JSON",
        },
    )
    assert c_json.status_code == 200
    assert c_json.json()["imported_count"] == 600

    p_epp = client.post("/api/import/preview-sample", json={"key": "subiekt_gt_towary"}).json()
    assert p_epp["import_kind"] == "catalog"
    assert p_epp["detected_format"] == "epp"
    assert p_epp["row_count"] == 120
    c_epp = client.post(
        "/api/import/commit",
        json={
            "raw_text": p_epp["raw_text"],
            "filename": p_epp["filename"],
            "mapping": p_epp["suggested_mapping"],
            "mode": "new_shop",
            "shop_name": "Import Subiekt EPP",
        },
    )
    assert c_epp.status_code == 200
    assert c_epp.json()["imported_count"] == 120

    shops = client.get("/api/shops").json()["shops"]
    grocery_id = next(s["id"] for s in shops if s["code"] == "grocery_small")
    client.post("/api/shops/switch", json={"shop_id": grocery_id})

    p_pos = client.post("/api/import/preview-sample", json={"key": "kasa_paragony_dzienne"}).json()
    assert p_pos["import_kind"] == "pos_sales"
    assert p_pos["row_count"] >= 84
    assert any("wagowym kodem EAN" in w for w in p_pos["warnings"])
    c_pos = client.post(
        "/api/import/commit",
        json={
            "raw_text": p_pos["raw_text"],
            "filename": p_pos["filename"],
            "import_kind": "pos_sales",
            "mapping": p_pos["suggested_mapping"],
            "delimiter": p_pos["detected_delimiter"],
        },
    )
    assert c_pos.status_code == 200
    pos_body = c_pos.json()
    assert pos_body["receipts_imported"] >= 20
    assert pos_body["lines_matched"] >= 84
    assert len(pos_body["unmatched_codes"]) == 1
    assert pos_body["unmatched_codes"][0]["ean"] == "5909999888771"
    assert pos_body["total_pln"] > 100

    p_jpk = client.post("/api/import/preview-sample", json={"key": "jpk_mag_przyklad"}).json()
    assert p_jpk["import_kind"] == "jpk_mag"
    assert p_jpk["detected_format"] == "xml"
    assert p_jpk["row_count"] >= 7

    with db.connect(client.app.state.db_path) as c:
        first_pz_sku = next(r["sku"] for r in p_jpk["normalized_rows"] if r["doc_type"] == "PZ")
        before_pz_qty = float(
            c.execute("SELECT stock_qty FROM products WHERE shop_id = ? AND sku = ?", (grocery_id, first_pz_sku)).fetchone()["stock_qty"]
        )

    c_jpk = client.post(
        "/api/import/commit",
        json={"raw_text": p_jpk["raw_text"], "filename": p_jpk["filename"], "import_kind": "jpk_mag"},
    )
    assert c_jpk.status_code == 200
    jpk_body = c_jpk.json()
    assert jpk_body["pz_imported"] == 1
    assert jpk_body["wz_imported"] == 1
    assert jpk_body["rw_imported"] == 1
    assert jpk_body["lines_matched"] >= 7

    with db.connect(client.app.state.db_path) as c:
        after_pz_qty = float(
            c.execute("SELECT stock_qty FROM products WHERE shop_id = ? AND sku = ?", (grocery_id, first_pz_sku)).fetchone()["stock_qty"]
        )
        assert after_pz_qty == before_pz_qty + 10.0
