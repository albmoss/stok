import socket
import threading
import xml.etree.ElementTree as ET


def test_plu_exports_posnet_novitus_kasiarz(client):
    for fmt, expected_token in (
        ("posnet_csv", "PLU;NazwaFiskalna;EAN;PTU;CenaBrutto"),
        ("subiekt_kasiarz_csv", "PLU;Nazwa;NazwaFiskalna;EAN;SKU;StawkaVAT;PTU"),
        ("novitus_xml", "<plu_list>"),
    ):
        r = client.get(f"/api/pos/plu-export?format={fmt}")
        assert r.status_code == 200
        body = r.text
        assert expected_token in body
        if fmt == "novitus_xml":
            root = ET.fromstring(r.content)
            assert len(root.findall(".//plu")) >= 50


def test_pos_register_lan_tcp_and_webhook_and_folder(client, tmp_path):
    regs = client.get("/api/pos/registers").json()["items"]
    reg_id = regs[0]["id"]
    prods = client.get("/api/products?sort=stock_desc&page_size=5").json()["items"]
    prod = prods[0]
    before_stock = float(prod["stock_qty"])
    assert before_stock >= 5

    received = []
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    srv.listen(1)

    def serve_once():
        srv.settimeout(3.0)
        try:
            c, _ = srv.accept()
            data = c.recv(256)
            received.append(data)
            c.sendall(b"\x02!sdev\tOK#0000\x03")
            c.close()
        except OSError:
            pass
        finally:
            srv.close()

    t = threading.Thread(target=serve_once, daemon=True)
    t.start()

    upd = client.put(
        f"/api/pos/registers/{reg_id}",
        json={"connection_type": "lan_tcp", "endpoint": f"127.0.0.1:{port}", "protocol": "Posnet"},
    )
    assert upd.status_code == 200
    assert upd.json()["item"]["endpoint"] == f"127.0.0.1:{port}"

    test_res = client.post(f"/api/pos/registers/{reg_id}/test")
    t.join(timeout=3.0)
    assert test_res.status_code == 200
    assert test_res.json()["ok"] is True
    assert len(received) == 1 and received[0].startswith(b"\x02!sdev")

    token = upd.json()["item"]["webhook_token"]
    bad = client.post(
        f"/api/pos/registers/{reg_id}/webhook",
        headers={"X-POS-Token": "wrong"},
        json={"payment_method": "blik", "items": [{"sku": prod["sku"], "qty": 1}]},
    )
    assert bad.status_code == 401

    wh = client.post(
        f"/api/pos/registers/{reg_id}/webhook",
        headers={"X-POS-Token": token},
        json={
            "payment_method": "blik",
            "receipt_format": "e_paragon",
            "eparagon_kid": "KID-99887766",
            "items": [{"sku": prod["sku"], "qty": 2}],
        },
    )
    assert wh.status_code == 200
    assert wh.json()["matched_count"] == 1

    after_prod = client.get(f"/api/products?q={prod['sku']}").json()["items"][0]
    assert float(after_prod["stock_qty"]) == before_stock - 2.0

    watch_dir = tmp_path / "pos_drop"
    watch_dir.mkdir()
    sample_csv = watch_dir / "raport_kasa.csv"
    sample_csv.write_text(
        f"Data;Paragon;EAN;Nazwa;Ilosc;Cena;Platnosc\n2026-12-14 10:15:00;PAR-DROP-1;{prod['ean']};{prod['name']};1;{prod['sell_price']};karta\n",
        encoding="utf-8",
    )
    client.put(
        f"/api/pos/registers/{reg_id}",
        json={"connection_type": "folder_watch", "watch_folder": str(watch_dir)},
    )
    poll = client.post(f"/api/pos/registers/{reg_id}/poll-folder")
    assert poll.status_code == 200
    assert poll.json()["processed_files"] == 1
    assert not sample_csv.exists()
    assert len(list((watch_dir / "processed").glob("*.csv"))) == 1
