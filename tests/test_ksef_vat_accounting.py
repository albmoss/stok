import io
import json
import xml.etree.ElementTree as ET
import zipfile
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import db, ksef, main, normalizer, vat_whitelist


def _mock_httpx_get(monkeypatch, handler):
    calls = []

    class DummyResponse:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self._payload = payload
            self.text = json.dumps(payload, ensure_ascii=False)

        def json(self):
            return self._payload

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url, params=None, headers=None):
            calls.append({"url": url, "params": params or {}, "headers": headers or {}})
            res = handler(url, params or {})
            if isinstance(res, Exception):
                raise res
            status_code, payload = res
            return DummyResponse(status_code, payload)

    monkeypatch.setattr(httpx, "Client", DummyClient)
    return calls


def test_fa3_xml_round_trip(client):
    prods = client.get("/api/products?page=1&page_size=20").json()["items"]
    p_vat5 = next(p for p in prods if abs(p["vat_rate"] - 5.0) < 0.01)
    prods_23 = client.get("/api/products?q=FuzeTea&page=1&page_size=10").json()["items"]
    p_vat23 = next((p for p in prods_23 if abs(p["vat_rate"] - 23.0) < 0.01), prods[-1])

    created = client.post(
        "/api/invoices",
        json={
            "doc_type": "sale",
            "counterparty": "Restauracja Pod Dębem Sp. z o.o.",
            "counterparty_nip": "5260250274",
            "issue_date": "2026-12-14",
            "sale_date": "2026-12-14",
            "due_date": "2026-12-28",
            "payment_method": "transfer",
            "bank_account": "PL61 1090 1014 0000 0712 1981 2874",
            "items": [
                {
                    "product_id": p_vat5["id"],
                    "raw_name": p_vat5["name"],
                    "ean": p_vat5["ean"] or "",
                    "qty": 10,
                    "unit": "szt",
                    "unit_price_net": 4.0,
                    "vat_rate": 5.0,
                },
                {
                    "product_id": p_vat23["id"],
                    "raw_name": p_vat23["name"],
                    "ean": p_vat23["ean"] or "",
                    "qty": 5,
                    "unit": "szt",
                    "unit_price_net": 10.0,
                    "vat_rate": 23.0,
                },
            ],
        },
    )
    assert created.status_code == 201
    inv = created.json()["item"]
    assert inv["total_net"] == 90.0
    assert inv["total_vat"] == 13.5
    assert inv["total_gross"] == 103.5

    xml_resp = client.get(f"/api/invoices/{inv['id']}/fa3-xml")
    assert xml_resp.status_code == 200
    assert "application/xml" in xml_resp.headers["content-type"]
    xml_text = xml_resp.text
    assert 'kodSystemowy="FA (3)"' in xml_text
    assert 'wersjaSchemy="1-0E"' in xml_text

    parsed = ksef.parse_fa3_xml(xml_text)
    assert parsed["doc_number"] == inv["doc_number"]
    assert parsed["issue_date"] == "2026-12-14"
    assert parsed["due_date"] == "2026-12-28"
    assert parsed["buyer"]["nip"] == "5260250274"
    assert parsed["buyer"]["name"] == "Restauracja Pod Dębem Sp. z o.o."
    assert parsed["bank_account"] == "61109010140000071219812874"
    assert parsed["total_net"] == 90.0
    assert parsed["total_vat"] == 13.5
    assert parsed["total_gross"] == 103.5
    assert len(parsed["items"]) == 2
    assert parsed["items"][0]["vat_rate"] == 5.0
    assert parsed["items"][0]["qty"] == 10.0
    assert parsed["items"][1]["vat_rate"] == 23.0
    assert parsed["items"][1]["qty"] == 5.0


def test_ksef_sample_import_dedup_and_receive_pz(client):
    before_prod = client.get("/api/products?q=ZR-0001&page=1&page_size=5").json()["items"][0]
    stock_before = before_prod["stock_qty"]

    imp1 = client.post("/api/ksef/import-sample")
    assert imp1.status_code == 200
    b1 = imp1.json()
    assert b1["duplicate"] is False
    assert b1["total_items"] == 5
    assert b1["matched_items"] == 5
    inv = b1["invoice"]
    assert inv["doc_type"] == "purchase"
    assert inv["doc_number"] == "FV/MLK/2026/12/0841"
    assert inv["ksef_status"] == "received"
    assert inv["ksef_number"] == ksef.SAMPLE_FA3_KSEF_NUMBER
    assert inv["has_ksef_xml"] is True
    assert inv["supplier_id"] is not None
    assert inv["total_gross"] == 290.22

    imp2 = client.post("/api/ksef/import-sample")
    assert imp2.status_code == 200
    b2 = imp2.json()
    assert b2["duplicate"] is True
    assert b2["invoice"]["id"] == inv["id"]

    pz = client.post(f"/api/invoices/{inv['id']}/receive-pz", json={})
    assert pz.status_code == 200
    pz_body = pz.json()
    assert pz_body["invoice"]["linked_receipt_id"] == pz_body["receipt"]["id"]
    assert len(pz_body["receipt"]["items"]) == 5

    after_prod = client.get(f"/api/products/{before_prod['id']}").json()["item"]
    assert after_prod["stock_qty"] == pytest.approx(stock_before + 24.0, rel=1e-4)

    xml_bytes = ksef.sample_fa3_path().read_bytes()
    prev = client.post(
        "/api/import/preview",
        files={"file": ("faktura_fa3.xml", xml_bytes, "application/xml")},
    )
    assert prev.status_code == 200
    assert prev.json()["import_kind"] == "ksef_fa3"
    assert prev.json()["row_count"] == 5

    up = client.post(
        "/api/ksef/import-xml",
        files={"file": ("faktura_fa3.xml", xml_bytes, "application/xml")},
        data={"ksef_number": "7180002345-20261214-CUSTOM-01", "doc_type": "purchase"},
    )
    assert up.status_code == 200
    assert up.json()["duplicate"] is False
    assert up.json()["invoice"]["ksef_number"] == "7180002345-20261214-CUSTOM-01"


def test_ksef_offline24_send_deadline_and_settings(tmp_path, monkeypatch):
    for key in ("STOK_KSEF_ENV", "STOK_KSEF_NIP", "STOK_KSEF_TOKEN", "KSEF_TOKEN"):
        monkeypatch.delenv(key, raising=False)

    assert ksef.next_polish_business_day(date(2026, 12, 11)) == date(2026, 12, 14)
    assert ksef.next_polish_business_day(date(2026, 12, 23)) == date(2026, 12, 28)

    db_file = tmp_path / "ksef_test.db"
    env_file = tmp_path / ".env"
    app = main.create_app(db_path=db_file, env_path=env_file)
    with TestClient(app) as tc:
        created = tc.post(
            "/api/invoices",
            json={
                "doc_type": "sale",
                "counterparty": "Sklep Partnerski Sp. j.",
                "counterparty_nip": "5260250274",
                "issue_date": "2026-12-14",
                "total_net": 200.0,
                "vat_rate": 23.0,
            },
        ).json()["item"]

        keyless_send = tc.post(f"/api/invoices/{created['id']}/ksef-send", json={"offline_mode": False})
        assert keyless_send.status_code == 200
        ks_body = keyless_send.json()
        assert ks_body["ok"] is False
        assert ks_body["requires_token"] is True
        assert ks_body["invoice"]["has_ksef_xml"] is True

        off_send = tc.post(f"/api/invoices/{created['id']}/ksef-send", json={"offline_mode": True})
        assert off_send.status_code == 200
        off_body = off_send.json()
        assert off_body["ok"] is True
        assert off_body["mode"] == "offline24"
        assert off_body["ksef_status"] == "offline24"
        assert off_body["invoice"]["ksef_status"] == "offline24"
        qr = off_body["qr"]
        assert qr["verification_url"].startswith("https://qr-test.ksef.mf.gov.pl/invoice/")
        assert qr["submit_deadline"] == "2026-12-15"
        assert "<svg" in qr["qr_svg"]
        assert len(qr["invoice_hash_sha256"]) == 64

        raw_token = "ksef-test-token-secret-998877"
        saved = tc.put(
            "/api/settings",
            json={
                "ksef_env": "demo",
                "ksef_nip": "526-025-02-74",
                "ksef_token": raw_token,
            },
        )
        assert saved.status_code == 200
        sbody = saved.json()
        assert sbody["ksef"]["env"] == "demo"
        assert sbody["ksef"]["nip"] == "5260250274"
        assert sbody["ksef"]["configured"] is True
        assert sbody["ksef"]["masked_token"] == "ksef...8877"
        assert raw_token not in json.dumps(sbody)
        assert f"STOK_KSEF_TOKEN={raw_token}" in env_file.read_text(encoding="utf-8")

        st = tc.get("/api/ksef/status").json()
        assert st["env"] == "demo"
        assert st["configured"] is True

        cleared = tc.put("/api/settings", json={"clear_keys": ["ksef"]}).json()
        assert cleared["ksef"]["configured"] is False
        assert cleared["ksef"]["masked_token"] == ""
        assert "STOK_KSEF_TOKEN=" not in env_file.read_text(encoding="utf-8")


def test_vat_whitelist_validation_cache_and_verify_invoice(client, monkeypatch):
    ok_valid, clean, _ = vat_whitelist.validate_nip("PL 526-025-02-74")
    assert ok_valid is True
    assert clean == "5260250274"

    ok_bad_sum, _, _ = vat_whitelist.validate_nip("5260250275")
    assert ok_bad_sum is False

    ok_short, _, _ = vat_whitelist.validate_nip("12345")
    assert ok_short is False

    bad_resp = client.get("/api/vat/nip/12345")
    assert bad_resp.status_code == 200
    assert bad_resp.json()["ok"] is False
    assert bad_resp.json()["valid_nip"] is False

    def fake_mf(url, params):
        if "/search/nip/" in url:
            return 200, {
                "result": {
                    "subject": {
                        "name": "MINISTERSTWO FINANSÓW",
                        "nip": "5260250274",
                        "statusVat": "Czynny",
                        "regon": "000002217",
                        "krs": None,
                        "residenceAddress": "ŚWIĘTOKRZYSKA 12, 00-916 WARSZAWA",
                        "workingAddress": None,
                        "accountNumbers": ["59101010100075912222000000"],
                        "hasVirtualAccounts": True,
                    },
                    "requestDateTime": "14-12-2026 17:00:00",
                    "requestId": "REQ-WL-001",
                }
            }
        if "/check/nip/" in url:
            assigned = "TAK" if "59101010100075912222000000" in url else "NIE"
            return 200, {
                "result": {
                    "accountAssigned": assigned,
                    "requestDateTime": "14-12-2026 17:00:05",
                    "requestId": "REQ-ACC-002",
                }
            }
        return 404, {"message": "Not found"}

    calls = _mock_httpx_get(monkeypatch, fake_mf)

    r1 = client.get("/api/vat/nip/5260250274").json()
    assert r1["ok"] is True
    assert r1["found"] is True
    assert r1["cached"] is False
    assert r1["status_vat"] == "Czynny"
    assert r1["name"] == "MINISTERSTWO FINANSÓW"
    assert r1["request_id"] == "REQ-WL-001"
    assert len(calls) == 1

    r2 = client.get("/api/vat/nip/5260250274").json()
    assert r2["ok"] is True
    assert r2["cached"] is True
    assert len(calls) == 1

    r3 = client.get("/api/vat/nip/5260250274?refresh=true").json()
    assert r3["ok"] is True
    assert r3["cached"] is False
    assert len(calls) == 2

    sup = client.post(
        "/api/suppliers",
        json={
            "name": "Dostawca MF Test",
            "nip": "5260250274",
            "bank_account": "PL 59 1010 1010 0075 9122 2200 0000",
        },
    )
    assert sup.status_code == 201
    sup_id = sup.json()["item"]["id"]

    inv = client.post(
        "/api/invoices",
        json={
            "doc_type": "purchase",
            "counterparty": "Dostawca MF Test",
            "counterparty_nip": "5260250274",
            "supplier_id": sup_id,
            "bank_account": "PL 59 1010 1010 0075 9122 2200 0000",
            "total_net": 100.0,
            "vat_rate": 23.0,
        },
    ).json()["item"]

    ver = client.post(f"/api/invoices/{inv['id']}/verify-vat", json={})
    assert ver.status_code == 200
    vbody = ver.json()
    assert vbody["ok"] is True
    assert vbody["vat_check_status"] == "verified_account_ok"
    assert vbody["vat_request_id"] == "REQ-ACC-002"
    assert vbody["invoice"]["vat_check_status"] == "verified_account_ok"
    assert vbody["invoice"]["vat_request_id"] == "REQ-ACC-002"

    sups = client.get("/api/suppliers").json()["items"]
    updated_sup = next(s for s in sups if s["id"] == sup_id)
    assert updated_sup["vat_status"] == "Czynny"
    assert updated_sup["vat_request_id"] == "REQ-ACC-002"
    assert "WARSZAWA" in updated_sup["address"]

    chk = client.get(
        f"/api/vat/check-account?nip=5260250274&account=PL11101010100075912222000000&invoice_id={inv['id']}"
    ).json()
    assert chk["ok"] is True
    assert chk["assigned"] is False
    assert chk["vat_check_status"] == "verified_account_mismatch"
    assert chk["invoice"]["vat_check_status"] == "verified_account_mismatch"

    _mock_httpx_get(monkeypatch, lambda url, params: httpx.ConnectError("offline"))
    offline_res = client.get("/api/vat/nip/5260250274?refresh=true").json()
    assert offline_res["ok"] is False
    assert offline_res["offline"] is True


def test_eparagon_sale_and_accounting_exports(client):
    prods = client.get("/api/products?sort=stock_desc&page=1&page_size=10").json()["items"]
    prod = next(p for p in prods if p["stock_qty"] >= 5)
    today_iso = date.today().isoformat()

    sale_resp = client.post(
        "/api/sales",
        json={
            "payment_method": "blik",
            "receipt_format": "e_paragon",
            "eparagon_kid": "KID-123456",
            "fiscal_number": "FISC-EP-2026-01",
            "sold_at": f"{today_iso}T11:22:00",
            "items": [{"product_id": prod["id"], "qty": 2, "unit_price": 12.5}],
        },
    )
    assert sale_resp.status_code == 201
    sale = sale_resp.json()["item"]
    assert sale["receipt_format"] == "e_paragon"
    assert sale["eparagon_kid"] == "KID-123456"
    assert sale["fiscal_number"] == "FISC-EP-2026-01"

    sales_list = client.get(f"/api/sales?days=7&day={today_iso}").json()
    assert sales_list["summary"]["eparagon_count"] >= 1
    found_sale = next(s for s in sales_list["items"] if s["id"] == sale["id"])
    assert found_sale["receipt_format"] == "e_paragon"
    assert found_sale["eparagon_kid"] == "KID-123456"

    pos_csv = (
        "Nr_paragonu;Data_czas;Kasa;Kasjer;Platnosc;Typ_paragonu;KID;SKU;Nazwa;Ilosc;Cena_brutto\n"
        f"PAR-EP-99;{today_iso} 12:00:00;KASA-01;Anna;BLIK;e_paragon;KID-CSV-88;{prod['sku']};{prod['name']};1;12,50\n"
    )
    pos_imp = client.post("/api/import/commit", json={"raw_text": pos_csv, "filename": "eparagon.csv"})
    assert pos_imp.status_code == 200
    assert pos_imp.json()["receipts_imported"] == 1

    summary = client.get(f"/api/accounting/summary?date_from=2026-01-01&date_to={today_iso}")
    assert summary.status_code == 200
    sdata = summary.json()
    assert sdata["purchases"]["count"] >= 1
    assert sdata["pos_receipts"]["count"] >= 2
    assert sdata["pos_receipts"]["eparagon_count"] >= 2
    assert sdata["pz_documents"]["count"] >= 1
    assert isinstance(sdata["vat_breakdown"], list)

    jpk_resp = client.get(f"/api/accounting/export?format=jpk_mag&date_from=2026-01-01&date_to={today_iso}")
    assert jpk_resp.status_code == 200
    assert "application/xml" in jpk_resp.headers["content-type"]
    jpk_root = ET.fromstring(jpk_resp.content)
    assert jpk_root.tag.endswith("JPK")
    parsed_back = normalizer.parse_jpk_mag(jpk_resp.text)
    assert parsed_back.import_kind == "jpk_mag"
    assert len(parsed_back.rows) >= 2

    vat_resp = client.get(f"/api/accounting/export?format=vat_csv&date_from=2026-01-01&date_to={today_iso}")
    assert vat_resp.status_code == 200
    assert vat_resp.content.startswith(b"\xef\xbb\xbf")
    vat_lines = vat_resp.content.decode("utf-8-sig").splitlines()
    assert vat_lines[0] == (
        "Typ;Numer;KSeF;Data wystawienia;Termin płatności;Kontrahent;NIP;"
        "Netto 5%;VAT 5%;Netto 8%;VAT 8%;Netto 23%;VAT 23%;"
        "Netto razem;VAT razem;Brutto razem;Status;Biała Lista"
    )
    assert len(vat_lines) >= 2

    sales_csv_resp = client.get(f"/api/accounting/export?format=sales_csv&date_from={today_iso}&date_to={today_iso}")
    assert sales_csv_resp.status_code == 200
    assert sales_csv_resp.content.startswith(b"\xef\xbb\xbf")
    sales_lines = sales_csv_resp.content.decode("utf-8-sig").splitlines()
    assert sales_lines[0] == "Data;Kasa;Liczba paragonów;e-Paragony;Gotówka;Karta;BLIK;Razem brutto"
    assert len(sales_lines) >= 2
    assert any(line.startswith(today_iso) for line in sales_lines[1:])

    zip_resp = client.get(f"/api/accounting/export?format=zip&date_from=2026-01-01&date_to={today_iso}")
    assert zip_resp.status_code == 200
    assert "application/zip" in zip_resp.headers["content-type"]
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        names = sorted(zf.namelist())
        assert len(names) == 3
        assert any(n.startswith("jpk_mag_") and n.endswith(".xml") for n in names)
        assert any(n.startswith("rejestr_vat_") and n.endswith(".csv") for n in names)
        assert any(n.startswith("raport_pos_dzienny_") and n.endswith(".csv") for n in names)
        for name in names:
            assert len(zf.read(name)) > 20
