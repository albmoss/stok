import csv
import io
import json
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from . import db
from .config import get_settings

JPK_MAG_NS = "http://jpk.mf.gov.pl/wzor/2016/03/09/03093/"

DOC_TYPE_LABELS = {
    "purchase": "Zakup (FZ)",
    "sale": "Sprzedaż (FS)",
    "return": "Korekta (FK)",
}

STATUS_LABELS = {
    "paid": "Opłacona",
    "unpaid": "Nieopłacona",
    "overdue": "Przeterminowana",
    "refunded": "Skorygowana",
}

VAT_CHECK_LABELS = {
    "verified_account_ok": "OK (rachunek na Białej Liście)",
    "verified_account_mismatch": "Uwaga (rachunek spoza Białej Listy)",
    "active_vat": "Czynny podatnik VAT",
    "exempt_vat": "Zwolniony z VAT",
    "not_registered": "Niezarejestrowany",
    "error": "Błąd weryfikacji",
    "": "Niesprawdzona",
}


def resolve_date_range(date_from: str | None = None, date_to: str | None = None) -> tuple[str, str]:
    today = db.today()
    if date_to and str(date_to).strip():
        try:
            d_to = date.fromisoformat(str(date_to).strip()[:10])
        except ValueError as exc:
            raise db.InputError("Nieprawidłowa data końcowa (oczekiwano YYYY-MM-DD)") from exc
    else:
        d_to = today
    if date_from and str(date_from).strip():
        try:
            d_from = date.fromisoformat(str(date_from).strip()[:10])
        except ValueError as exc:
            raise db.InputError("Nieprawidłowa data początkowa (oczekiwano YYYY-MM-DD)") from exc
    else:
        d_from = d_to - timedelta(days=29)
    if d_from > d_to:
        raise db.InputError("Data początkowa nie może być późniejsza niż data końcowa")
    return d_from.isoformat(), d_to.isoformat()


def _next_day_iso(day_iso: str) -> str:
    return (date.fromisoformat(day_iso) + timedelta(days=1)).isoformat()


def _fmt_pl_money(value: float) -> str:
    return f"{round(float(value or 0.0), 2):.2f}".replace(".", ",")


def _parse_breakdown(raw_json: str | None) -> dict[int, tuple[float, float]]:
    result: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    try:
        rows = json.loads(raw_json or "[]")
    except (ValueError, TypeError):
        rows = []
    if isinstance(rows, list):
        for b in rows:
            if not isinstance(b, dict):
                continue
            rate = int(round(float(b.get("vat_rate", 0))))
            result[rate][0] += float(b.get("net", 0.0))
            result[rate][1] += float(b.get("vat", 0.0))
    return {r: (round(v[0], 2), round(v[1], 2)) for r, v in result.items()}


def get_accounting_summary(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    d_from, d_to = resolve_date_range(date_from, date_to)
    next_to = _next_day_iso(d_to)

    inv_rows = conn.execute(
        f"SELECT doc_type, total_net, total_vat, total_gross, vat_breakdown_json, ksef_status, vat_check_status "
        f"FROM invoices WHERE shop_id IN ({ph}) AND issue_date >= ? AND issue_date <= ?",
        [*params, d_from, d_to],
    ).fetchall()

    totals_by_type: dict[str, dict] = {
        "purchase": {"count": 0, "net": 0.0, "vat": 0.0, "gross": 0.0},
        "sale": {"count": 0, "net": 0.0, "vat": 0.0, "gross": 0.0},
        "return": {"count": 0, "net": 0.0, "vat": 0.0, "gross": 0.0},
    }
    vat_rates: dict[float, dict[str, float]] = defaultdict(
        lambda: {"purchase_net": 0.0, "purchase_vat": 0.0, "sale_net": 0.0, "sale_vat": 0.0}
    )
    ksef_counts = {"received": 0, "sent": 0, "offline24": 0}

    for r in inv_rows:
        dtype = r["doc_type"]
        bucket = totals_by_type.get(dtype)
        if bucket is not None:
            bucket["count"] += 1
            bucket["net"] += float(r["total_net"] or 0.0)
            bucket["vat"] += float(r["total_vat"] or 0.0)
            bucket["gross"] += float(r["total_gross"] or 0.0)
        kst = (r["ksef_status"] or "").strip()
        if kst in ksef_counts:
            ksef_counts[kst] += 1
        bd = _parse_breakdown(r["vat_breakdown_json"])
        for rate, (net_v, vat_v) in bd.items():
            if dtype == "purchase":
                vat_rates[float(rate)]["purchase_net"] += net_v
                vat_rates[float(rate)]["purchase_vat"] += vat_v
            elif dtype == "sale":
                vat_rates[float(rate)]["sale_net"] += net_v
                vat_rates[float(rate)]["sale_vat"] += vat_v

    for bucket in totals_by_type.values():
        bucket["net"] = round(bucket["net"], 2)
        bucket["vat"] = round(bucket["vat"], 2)
        bucket["gross"] = round(bucket["gross"], 2)

    pos_row = conn.execute(
        f"SELECT COUNT(DISTINCT s.id) AS cnt, "
        f"COUNT(DISTINCT CASE WHEN s.receipt_format = 'e_paragon' THEN s.id END) AS eparagon_cnt, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_gross "
        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id "
        f"WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? AND s.sold_at < ?",
        [*params, d_from, next_to],
    ).fetchone()
    pos_count = int(pos_row["cnt"] or 0)
    eparagon_count = int(pos_row["eparagon_cnt"] or 0)
    pos_gross = round(float(pos_row["total_gross"] or 0.0), 2)

    pz_row = conn.execute(
        f"SELECT COUNT(DISTINCT r.id) AS cnt, COALESCE(SUM(ri.qty * ri.unit_cost), 0) AS total_pln "
        f"FROM receipts r LEFT JOIN receipt_items ri ON ri.receipt_id = r.id "
        f"WHERE r.shop_id IN ({ph}) AND r.received_at >= ? AND r.received_at < ?",
        [*params, d_from, next_to],
    ).fetchone()
    pz_count = int(pz_row["cnt"] or 0)
    pz_total = round(float(pz_row["total_pln"] or 0.0), 2)

    vat_breakdown = [
        {
            "vat_rate": rate,
            "purchase_net": round(vals["purchase_net"], 2),
            "purchase_vat": round(vals["purchase_vat"], 2),
            "sale_net": round(vals["sale_net"], 2),
            "sale_vat": round(vals["sale_vat"], 2),
        }
        for rate, vals in sorted(vat_rates.items())
    ]

    return {
        "date_from": d_from,
        "date_to": d_to,
        "shop_ids": sids,
        "purchases": totals_by_type["purchase"],
        "sales_invoices": totals_by_type["sale"],
        "returns": totals_by_type["return"],
        "pos_receipts": {
            "count": pos_count,
            "eparagon_count": eparagon_count,
            "paper_count": max(0, pos_count - eparagon_count),
            "total_gross": pos_gross,
        },
        "pz_documents": {
            "count": pz_count,
            "total_pln": pz_total,
        },
        "ksef_counts": ksef_counts,
        "vat_breakdown": vat_breakdown,
    }


def _sub(parent: ET.Element, tag: str, text: str | None = None, attrib: dict | None = None) -> ET.Element:
    el = ET.SubElement(parent, tag, attrib or {})
    if text is not None:
        el.text = str(text)
    return el


def export_jpk_mag_xml(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    date_from: str | None = None,
    date_to: str | None = None,
) -> bytes:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    d_from, d_to = resolve_date_range(date_from, date_to)
    next_to = _next_day_iso(d_to)
    cfg = get_settings()

    first_shop = db.get_shop(conn, sids[0])
    nip = (first_shop["nip"] or cfg.ksef_nip or "0000000000").strip()
    shop_name = first_shop["name"] if len(sids) == 1 else f"{first_shop['name']} (+{len(sids) - 1})"

    root = ET.Element("JPK", {"xmlns": JPK_MAG_NS})
    nag = _sub(root, "Naglowek")
    _sub(nag, "KodFormularza", "JPK_MAG", {"kodSystemowy": "JPK_MAG (1)", "wersjaSchemy": "1-0"})
    _sub(nag, "WariantFormularza", "1")
    _sub(nag, "CelZlozenia", "1")
    _sub(nag, "DataWytworzeniaJPK", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    _sub(nag, "DataOd", d_from)
    _sub(nag, "DataDo", d_to)
    _sub(nag, "DomyslnyKodWaluty", "PLN")
    _sub(nag, "KodUrzedu", "1471")

    podmiot = _sub(root, "Podmiot1")
    ident = _sub(podmiot, "IdentyfikatorPodmiotu")
    _sub(ident, "NIP", nip)
    _sub(ident, "PelnaNazwa", shop_name)
    _sub(root, "Magazyn", shop_name)

    pz_headers = conn.execute(
        f"SELECT r.id, r.doc_number, r.received_at, COALESCE(s.name, 'Dostawca') AS supplier_name "
        f"FROM receipts r LEFT JOIN suppliers s ON s.id = r.supplier_id "
        f"WHERE r.shop_id IN ({ph}) AND r.received_at >= ? AND r.received_at < ? "
        f"ORDER BY r.received_at ASC, r.id ASC",
        [*params, d_from, next_to],
    ).fetchall()

    if pz_headers:
        pz_el = _sub(root, "PZ")
        pz_ids = [int(r["id"]) for r in pz_headers]
        pz_ph = ",".join("?" for _ in pz_ids)
        pz_items_rows = conn.execute(
            f"SELECT ri.receipt_id, p.sku, p.name, p.unit, ri.qty, ri.unit_cost "
            f"FROM receipt_items ri JOIN products p ON p.id = ri.product_id "
            f"WHERE ri.receipt_id IN ({pz_ph}) ORDER BY ri.id ASC",
            pz_ids,
        ).fetchall()
        pz_items_by_id: dict[int, list[sqlite3.Row]] = defaultdict(list)
        for row in pz_items_rows:
            pz_items_by_id[int(row["receipt_id"])].append(row)

        pz_total_sum = 0.0
        for rec in pz_headers:
            items = pz_items_by_id.get(int(rec["id"]), [])
            rec_val = round(sum(float(it["qty"]) * float(it["unit_cost"]) for it in items), 2)
            pz_total_sum += rec_val
            rec_date = str(rec["received_at"])[:10]
            wart = _sub(pz_el, "PZWartosc")
            _sub(wart, "NumerPZ", rec["doc_number"])
            _sub(wart, "DataPZ", rec_date)
            _sub(wart, "WartoscPZ", f"{rec_val:.2f}")
            _sub(wart, "DataOtrzymaniaPZ", rec_date)
            _sub(wart, "Dostawca", rec["supplier_name"])

        for rec in pz_headers:
            for it in pz_items_by_id.get(int(rec["id"]), []):
                line_val = round(float(it["qty"]) * float(it["unit_cost"]), 2)
                w = _sub(pz_el, "PZWiersz")
                _sub(w, "Numer2PZ", rec["doc_number"])
                _sub(w, "KodTowaruPZ", it["sku"])
                _sub(w, "NazwaTowaruPZ", it["name"])
                _sub(w, "IloscPrzyjetaPZ", f"{float(it['qty']):g}")
                _sub(w, "JednostkaMiaryPZ", it["unit"])
                _sub(w, "CenaJednPZ", f"{float(it['unit_cost']):.2f}")
                _sub(w, "WartoscPozycjiPZ", f"{line_val:.2f}")

        ctrl = _sub(pz_el, "PZCtrl")
        _sub(ctrl, "LiczbaPZ", str(len(pz_headers)))
        _sub(ctrl, "SumaPZ", f"{round(pz_total_sum, 2):.2f}")

    wz_headers = conn.execute(
        f"SELECT s.id, s.receipt_no, s.sold_at, COALESCE(pr.code, 'POS') AS register_code "
        f"FROM sales s LEFT JOIN pos_registers pr ON pr.id = s.register_id "
        f"WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? AND s.sold_at < ? "
        f"ORDER BY s.sold_at ASC, s.id ASC",
        [*params, d_from, next_to],
    ).fetchall()

    if wz_headers:
        wz_el = _sub(root, "WZ")
        wz_ids = [int(r["id"]) for r in wz_headers]
        wz_ph = ",".join("?" for _ in wz_ids)
        wz_items_rows = conn.execute(
            f"SELECT si.sale_id, p.sku, p.name, p.unit, si.qty, si.unit_price "
            f"FROM sale_items si JOIN products p ON p.id = si.product_id "
            f"WHERE si.sale_id IN ({wz_ph}) ORDER BY si.id ASC",
            wz_ids,
        ).fetchall()
        wz_items_by_id: dict[int, list[sqlite3.Row]] = defaultdict(list)
        for row in wz_items_rows:
            wz_items_by_id[int(row["sale_id"])].append(row)

        wz_total_sum = 0.0
        for sale in wz_headers:
            items = wz_items_by_id.get(int(sale["id"]), [])
            sale_val = round(sum(float(it["qty"]) * float(it["unit_price"]) for it in items), 2)
            wz_total_sum += sale_val
            sale_date = str(sale["sold_at"])[:10]
            wart = _sub(wz_el, "WZWartosc")
            _sub(wart, "NumerWZ", sale["receipt_no"])
            _sub(wart, "DataWZ", sale_date)
            _sub(wart, "WartoscWZ", f"{sale_val:.2f}")
            _sub(wart, "DataWydaniaWZ", sale_date)
            _sub(wart, "OdbiorcaWZ", f"Sprzedaż detaliczna ({sale['register_code']})")

        for sale in wz_headers:
            for it in wz_items_by_id.get(int(sale["id"]), []):
                line_val = round(float(it["qty"]) * float(it["unit_price"]), 2)
                w = _sub(wz_el, "WZWiersz")
                _sub(w, "Numer2WZ", sale["receipt_no"])
                _sub(w, "KodTowaruWZ", it["sku"])
                _sub(w, "NazwaTowaruWZ", it["name"])
                _sub(w, "IloscWydanaWZ", f"{float(it['qty']):g}")
                _sub(w, "JednostkaMiaryWZ", it["unit"])
                _sub(w, "CenaJednWZ", f"{float(it['unit_price']):.2f}")
                _sub(w, "WartoscPozycjiWZ", f"{line_val:.2f}")

        ctrl = _sub(wz_el, "WZCtrl")
        _sub(ctrl, "LiczbaWZ", str(len(wz_headers)))
        _sub(ctrl, "SumaWZ", f"{round(wz_total_sum, 2):.2f}")

    ET.indent(root, space="  ")
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
    return xml_str.encode("utf-8")


def export_vat_register_csv(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    date_from: str | None = None,
    date_to: str | None = None,
) -> bytes:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    d_from, d_to = resolve_date_range(date_from, date_to)

    rows = conn.execute(
        f"SELECT doc_type, doc_number, ksef_number, issue_date, due_date, counterparty, counterparty_nip, "
        f"total_net, total_vat, total_gross, vat_breakdown_json, status, vat_check_status "
        f"FROM invoices WHERE shop_id IN ({ph}) AND issue_date >= ? AND issue_date <= ? "
        f"ORDER BY issue_date ASC, id ASC",
        [*params, d_from, d_to],
    ).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    writer.writerow(
        [
            "Typ",
            "Numer",
            "KSeF",
            "Data wystawienia",
            "Termin płatności",
            "Kontrahent",
            "NIP",
            "Netto 5%",
            "VAT 5%",
            "Netto 8%",
            "VAT 8%",
            "Netto 23%",
            "VAT 23%",
            "Netto razem",
            "VAT razem",
            "Brutto razem",
            "Status",
            "Biała Lista",
        ]
    )

    for r in rows:
        bd = _parse_breakdown(r["vat_breakdown_json"])
        n5, v5 = bd.get(5, (0.0, 0.0))
        n8, v8 = bd.get(8, (0.0, 0.0))
        n23, v23 = bd.get(23, (0.0, 0.0))
        writer.writerow(
            [
                DOC_TYPE_LABELS.get(r["doc_type"], r["doc_type"]),
                r["doc_number"],
                r["ksef_number"] or "",
                r["issue_date"],
                r["due_date"] or "",
                r["counterparty"],
                r["counterparty_nip"] or "",
                _fmt_pl_money(n5),
                _fmt_pl_money(v5),
                _fmt_pl_money(n8),
                _fmt_pl_money(v8),
                _fmt_pl_money(n23),
                _fmt_pl_money(v23),
                _fmt_pl_money(r["total_net"]),
                _fmt_pl_money(r["total_vat"]),
                _fmt_pl_money(r["total_gross"]),
                STATUS_LABELS.get(r["status"], r["status"]),
                VAT_CHECK_LABELS.get(r["vat_check_status"] or "", r["vat_check_status"] or ""),
            ]
        )

    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def export_sales_daily_csv(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    date_from: str | None = None,
    date_to: str | None = None,
) -> bytes:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    d_from, d_to = resolve_date_range(date_from, date_to)
    next_to = _next_day_iso(d_to)

    rows = conn.execute(
        f"WITH sale_totals AS ("
        f"  SELECT s.id, SUBSTR(s.sold_at, 1, 10) AS day, COALESCE(pr.code, 'POS') AS register_code, "
        f"         s.payment_method, s.receipt_format, COALESCE(SUM(si.qty * si.unit_price), 0) AS gross "
        f"  FROM sales s "
        f"  LEFT JOIN pos_registers pr ON pr.id = s.register_id "
        f"  LEFT JOIN sale_items si ON si.sale_id = s.id "
        f"  WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? AND s.sold_at < ? "
        f"  GROUP BY s.id"
        f") "
        f"SELECT day, register_code, "
        f"COUNT(*) AS receipts_count, "
        f"SUM(CASE WHEN receipt_format = 'e_paragon' THEN 1 ELSE 0 END) AS eparagon_count, "
        f"COALESCE(SUM(CASE WHEN payment_method = 'cash' THEN gross ELSE 0 END), 0) AS cash_total, "
        f"COALESCE(SUM(CASE WHEN payment_method = 'card' THEN gross ELSE 0 END), 0) AS card_total, "
        f"COALESCE(SUM(CASE WHEN payment_method = 'blik' THEN gross ELSE 0 END), 0) AS blik_total, "
        f"COALESCE(SUM(gross), 0) AS gross_total "
        f"FROM sale_totals GROUP BY day, register_code ORDER BY day ASC, register_code ASC",
        [*params, d_from, next_to],
    ).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    writer.writerow(
        [
            "Data",
            "Kasa",
            "Liczba paragonów",
            "e-Paragony",
            "Gotówka",
            "Karta",
            "BLIK",
            "Razem brutto",
        ]
    )

    for r in rows:
        writer.writerow(
            [
                r["day"],
                r["register_code"],
                int(r["receipts_count"] or 0),
                int(r["eparagon_count"] or 0),
                _fmt_pl_money(r["cash_total"]),
                _fmt_pl_money(r["card_total"]),
                _fmt_pl_money(r["blik_total"]),
                _fmt_pl_money(r["gross_total"]),
            ]
        )

    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def export_accounting_zip(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    date_from: str | None = None,
    date_to: str | None = None,
) -> bytes:
    d_from, d_to = resolve_date_range(date_from, date_to)
    jpk_bytes = export_jpk_mag_xml(conn, shop_ids, d_from, d_to)
    vat_bytes = export_vat_register_csv(conn, shop_ids, d_from, d_to)
    pos_bytes = export_sales_daily_csv(conn, shop_ids, d_from, d_to)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"jpk_mag_{d_from}_{d_to}.xml", jpk_bytes)
        zf.writestr(f"rejestr_vat_{d_from}_{d_to}.csv", vat_bytes)
        zf.writestr(f"raport_pos_dzienny_{d_from}_{d_to}.csv", pos_bytes)
    return buf.getvalue()
