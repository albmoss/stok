import base64
import hashlib
import os
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, padding as sym_padding, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding as asym_padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.x509.oid import NameOID

from . import db, queries, settings_store, vat_whitelist
from .config import ROOT_DIR, SAMPLES_DIR, get_settings
from .textutil import fold, parse_number

KSEF_BASE_URLS: dict[str, str] = {
    "test": "https://api-test.ksef.mf.gov.pl/api/v2",
    "demo": "https://api-demo.ksef.mf.gov.pl/api/v2",
    "prod": "https://api.ksef.mf.gov.pl/api/v2",
}

KSEF_QR_BASE_URLS: dict[str, str] = {
    "test": "https://qr-test.ksef.mf.gov.pl",
    "demo": "https://qr-demo.ksef.mf.gov.pl",
    "prod": "https://qr.ksef.mf.gov.pl",
}

FA3_NS = "http://crd.gov.pl/wzor/2025/06/25/13775/"
FA3_SYSTEM_CODE = "FA (3)"
FA3_SCHEMA_VERSION = "1-0E"

SAMPLE_FA3_FILENAME = "ksef_fa3_zakup.xml"
SAMPLE_FA3_KSEF_NUMBER = "7180002345-20261214-A1B2C3D4E5F6-91"

PAYMENT_CODE_TO_METHOD: dict[str, str] = {
    "1": "cash",
    "2": "card",
    "3": "transfer",
    "4": "transfer",
    "5": "transfer",
    "6": "transfer",
    "7": "blik",
}

METHOD_TO_PAYMENT_CODE: dict[str, str] = {
    "cash": "1",
    "card": "2",
    "transfer": "6",
    "blik": "7",
}

FIXED_PL_HOLIDAYS = (
    (1, 1),
    (1, 6),
    (5, 1),
    (5, 3),
    (8, 15),
    (11, 1),
    (11, 11),
    (12, 24),
    (12, 25),
    (12, 26),
)


def _easter_sunday(year: int) -> date:
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month = (h + ell - 7 * m + 114) // 31
    day = ((h + ell - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _polish_holidays(year: int) -> set[date]:
    holidays = {date(year, m, d) for m, d in FIXED_PL_HOLIDAYS}
    easter = _easter_sunday(year)
    holidays.add(easter)
    holidays.add(easter + timedelta(days=1))
    holidays.add(easter + timedelta(days=49))
    holidays.add(easter + timedelta(days=60))
    return holidays


def next_polish_business_day(from_date: date | None = None) -> date:
    ref = from_date or db.today()
    candidate = ref + timedelta(days=1)
    cache: dict[int, set[date]] = {}
    while True:
        if candidate.year not in cache:
            cache[candidate.year] = _polish_holidays(candidate.year)
        if candidate.weekday() < 5 and candidate not in cache[candidate.year]:
            return candidate
        candidate += timedelta(days=1)


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _find_child(elem: ET.Element | None, *names: str) -> ET.Element | None:
    if elem is None:
        return None
    wanted = {n.lower() for n in names}
    for ch in elem:
        if _strip_ns(ch.tag).lower() in wanted:
            return ch
    return None


def _find_children(elem: ET.Element | None, name: str) -> list[ET.Element]:
    if elem is None:
        return []
    target = name.lower()
    return [ch for ch in elem if _strip_ns(ch.tag).lower() == target]


def _child_text(elem: ET.Element | None, *names: str) -> str:
    found = _find_child(elem, *names)
    if found is not None and found.text:
        return found.text.strip()
    return ""


def _parse_vat_code(raw: str) -> tuple[float, str]:
    clean = (raw or "").strip()
    upper = clean.upper()
    if upper in ("ZW", "NP", "OO", "0", "0 KR", "0 WDT", "0 EX"):
        return 0.0, clean or "0"
    num = parse_number(clean.replace("%", ""))
    if num is None or num < 0 or num > 100:
        return 23.0, clean or "23"
    return round(float(num), 2), clean or str(int(round(num)))


def _format_vat_code(rate: float) -> str:
    r = round(float(rate or 0.0), 2)
    if abs(r - round(r)) < 1e-6:
        return str(int(round(r)))
    return f"{r:.2f}"


def _parse_party(elem: ET.Element | None) -> dict:
    if elem is None:
        return {"nip": "", "name": "", "address": ""}
    ident = _find_child(elem, "DaneIdentyfikacyjne")
    nip = vat_whitelist.normalize_nip(_child_text(ident, "NIP"))
    name = _child_text(ident, "Nazwa")
    if not name:
        first = _child_text(ident, "ImiePierwsze")
        last = _child_text(ident, "Nazwisko")
        name = " ".join(part for part in (first, last) if part)
    addr_el = _find_child(elem, "Adres")
    addr_parts = [
        _child_text(addr_el, "AdresL1"),
        _child_text(addr_el, "AdresL2"),
    ]
    address = ", ".join(p for p in addr_parts if p)
    return {"nip": nip, "name": name, "address": address}


def _is_probable_ean(value: str) -> bool:
    digits = re.sub(r"\D", "", value or "")
    return len(digits) in (8, 12, 13, 14)


def parse_fa3_xml(xml_text: str) -> dict:
    cleaned = (xml_text or "").lstrip("\ufeff \r\n\t")
    if not cleaned:
        raise db.InputError("Plik XML FA(3) jest pusty")
    try:
        root = ET.fromstring(cleaned)
    except ET.ParseError as exc:
        raise db.InputError(f"Niepoprawny plik XML FA(3): {exc}") from exc

    if _strip_ns(root.tag) != "Faktura":
        raise db.InputError("Plik XML nie jest fakturą KSeF (brak głównego elementu Faktura)")

    header = _find_child(root, "Naglowek")
    kod_el = _find_child(header, "KodFormularza")
    system_code = kod_el.attrib.get("kodSystemowy", FA3_SYSTEM_CODE) if kod_el is not None else FA3_SYSTEM_CODE
    schema_version = kod_el.attrib.get("wersjaSchemy", FA3_SCHEMA_VERSION) if kod_el is not None else FA3_SCHEMA_VERSION

    seller = _parse_party(_find_child(root, "Podmiot1"))
    buyer = _parse_party(_find_child(root, "Podmiot2"))

    fa = _find_child(root, "Fa")
    if fa is None:
        raise db.InputError("Brak sekcji Fa w fakturze KSeF")

    currency = _child_text(fa, "KodWaluty") or "PLN"
    issue_date = _child_text(fa, "P_1")[:10] or db.today().isoformat()
    doc_number = _child_text(fa, "P_2")
    sale_date = _child_text(fa, "P_6")[:10] or issue_date
    invoice_kind = _child_text(fa, "RodzajFaktury") or "VAT"
    p15_val = parse_number(_child_text(fa, "P_15"))

    platnosc = _find_child(fa, "Platnosc")
    due_date = ""
    payment_method = "transfer"
    bank_account = ""
    if platnosc is not None:
        termin_el = _find_child(platnosc, "TerminPlatnosci")
        if termin_el is not None:
            due_date = _child_text(termin_el, "Termin")[:10]
        if not due_date:
            due_date = _child_text(platnosc, "DataZaplaty")[:10]
        forma_raw = _child_text(platnosc, "FormaPlatnosci")
        payment_method = PAYMENT_CODE_TO_METHOD.get(forma_raw, "transfer")
        rb_el = _find_child(platnosc, "RachunekBankowy")
        if rb_el is not None:
            bank_account = vat_whitelist.normalize_bank_account(_child_text(rb_el, "NrRB"))

    if not due_date:
        try:
            due_date = (date.fromisoformat(issue_date) + timedelta(days=14)).isoformat()
        except ValueError:
            due_date = issue_date

    items: list[dict] = []
    for idx, row_el in enumerate(_find_children(fa, "FaWiersz"), start=1):
        line_no_raw = _child_text(row_el, "NrWierszaFa")
        line_no = int(line_no_raw) if line_no_raw.isdigit() else idx
        raw_name = _child_text(row_el, "P_7") or f"Pozycja {line_no}"
        unit = _child_text(row_el, "P_8A") or "szt"
        qty_raw = parse_number(_child_text(row_el, "P_8B"))
        qty = round(float(qty_raw), 3) if qty_raw is not None and qty_raw > 0 else 1.0
        vat_rate, vat_code = _parse_vat_code(_child_text(row_el, "P_12"))
        p9a = parse_number(_child_text(row_el, "P_9A"))
        p9b = parse_number(_child_text(row_el, "P_9B"))
        p11 = parse_number(_child_text(row_el, "P_11"))
        p11a = parse_number(_child_text(row_el, "P_11A"))

        if p9a is not None:
            unit_price_net = round(float(p9a), 2)
        elif p11 is not None and qty > 0:
            unit_price_net = round(float(p11) / qty, 2)
        elif p9b is not None:
            unit_price_net = round(float(p9b) / (1.0 + vat_rate / 100.0), 2)
        elif p11a is not None and qty > 0:
            unit_price_net = round((float(p11a) / qty) / (1.0 + vat_rate / 100.0), 2)
        else:
            unit_price_net = 0.0

        net_total = round(float(p11), 2) if p11 is not None else round(qty * unit_price_net, 2)
        vat_amount = round(net_total * vat_rate / 100.0, 2)
        gross_total = round(float(p11a), 2) if p11a is not None else round(net_total + vat_amount, 2)

        gtin = _child_text(row_el, "GTIN")
        indeks = _child_text(row_el, "Indeks")
        ean = re.sub(r"\D", "", gtin) if gtin else (re.sub(r"\D", "", indeks) if _is_probable_ean(indeks) else "")
        sku = indeks if indeks and not _is_probable_ean(indeks) else ""

        items.append(
            {
                "line_no": line_no,
                "raw_name": raw_name,
                "ean": ean,
                "sku": sku,
                "unit": unit,
                "qty": qty,
                "unit_price_net": unit_price_net,
                "vat_rate": vat_rate,
                "vat_code": vat_code,
                "net_total": net_total,
                "vat_total": vat_amount,
                "gross_total": gross_total,
            }
        )

    if items:
        buckets: dict[float, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0])
        for it in items:
            rate = it["vat_rate"]
            buckets[rate][0] += it["net_total"]
            buckets[rate][1] += it["vat_total"]
            buckets[rate][2] += it["gross_total"]
        vat_breakdown = [
            {
                "vat_rate": rate,
                "net": round(vals[0], 2),
                "vat": round(vals[1], 2),
                "gross": round(vals[2], 2),
            }
            for rate, vals in sorted(buckets.items())
        ]
        total_net = round(sum(b["net"] for b in vat_breakdown), 2)
        total_vat = round(sum(b["vat"] for b in vat_breakdown), 2)
        total_gross = round(float(p15_val), 2) if p15_val is not None else round(sum(b["gross"] for b in vat_breakdown), 2)
    else:
        summary_pairs = (
            (23.0, "P_13_1", "P_14_1"),
            (8.0, "P_13_2", "P_14_2"),
            (5.0, "P_13_3", "P_14_3"),
            (0.0, "P_13_6_1", ""),
            (0.0, "P_13_7", ""),
        )
        vat_breakdown = []
        for rate, net_tag, vat_tag in summary_pairs:
            n_val = parse_number(_child_text(fa, net_tag))
            if n_val is None or abs(n_val) < 1e-9:
                continue
            v_val = parse_number(_child_text(fa, vat_tag)) if vat_tag else 0.0
            v_num = round(float(v_val or 0.0), 2)
            n_num = round(float(n_val), 2)
            vat_breakdown.append(
                {
                    "vat_rate": rate,
                    "net": n_num,
                    "vat": v_num,
                    "gross": round(n_num + v_num, 2),
                }
            )
        total_net = round(sum(b["net"] for b in vat_breakdown), 2)
        total_vat = round(sum(b["vat"] for b in vat_breakdown), 2)
        total_gross = round(float(p15_val), 2) if p15_val is not None else round(total_net + total_vat, 2)

    return {
        "system_code": system_code,
        "schema_version": schema_version,
        "seller": seller,
        "buyer": buyer,
        "doc_number": doc_number,
        "issue_date": issue_date,
        "sale_date": sale_date,
        "due_date": due_date,
        "currency": currency,
        "invoice_kind": invoice_kind,
        "payment_method": payment_method,
        "bank_account": bank_account,
        "total_net": total_net,
        "total_vat": total_vat,
        "total_gross": total_gross,
        "vat_breakdown": vat_breakdown,
        "items": items,
    }


def _sub(parent: ET.Element, tag: str, text: str | None = None, attrib: dict | None = None) -> ET.Element:
    el = ET.SubElement(parent, tag, attrib or {})
    if text is not None:
        el.text = str(text)
    return el


def _append_party(parent: ET.Element, tag: str, nip: str, name: str, address: str = "", is_buyer: bool = False) -> None:
    party = _sub(parent, tag)
    ident = _sub(party, "DaneIdentyfikacyjne")
    clean_nip = vat_whitelist.normalize_nip(nip)
    if clean_nip:
        _sub(ident, "NIP", clean_nip)
    elif is_buyer:
        _sub(ident, "BrakID", "1")
    else:
        _sub(ident, "NIP", "0000000000")
    _sub(ident, "Nazwa", (name or "Kontrahent").strip())
    if address and address.strip():
        addr = _sub(party, "Adres")
        _sub(addr, "KodKraju", "PL")
        _sub(addr, "AdresL1", address.strip()[:512])
    if is_buyer:
        _sub(party, "JST", "2")
        _sub(party, "GV", "2")


def build_fa3_xml(invoice_dict: dict, shop_dict: dict) -> str:
    cfg = get_settings()
    shop_nip = vat_whitelist.normalize_nip(shop_dict.get("nip") or cfg.ksef_nip)
    shop_name = (shop_dict.get("name") or "Sklep").strip()
    counterparty = (invoice_dict.get("counterparty") or "Kontrahent").strip()
    counterparty_nip = vat_whitelist.normalize_nip(invoice_dict.get("counterparty_nip"))
    doc_type = invoice_dict.get("doc_type") or "sale"

    if doc_type == "purchase":
        seller_nip, seller_name = counterparty_nip or "0000000000", counterparty
        buyer_nip, buyer_name = shop_nip, shop_name
    else:
        seller_nip, seller_name = shop_nip or "0000000000", shop_name
        buyer_nip, buyer_name = counterparty_nip, counterparty

    root = ET.Element("Faktura", {"xmlns": FA3_NS})

    naglowek = _sub(root, "Naglowek")
    _sub(
        naglowek,
        "KodFormularza",
        "FA",
        {"kodSystemowy": FA3_SYSTEM_CODE, "wersjaSchemy": FA3_SCHEMA_VERSION},
    )
    _sub(naglowek, "WariantFormularza", "3")
    created_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _sub(naglowek, "DataWytworzeniaFa", created_utc)
    _sub(naglowek, "SystemInfo", "Stok")

    _append_party(root, "Podmiot1", seller_nip, seller_name, is_buyer=False)
    _append_party(root, "Podmiot2", buyer_nip, buyer_name, is_buyer=True)

    fa = _sub(root, "Fa")
    _sub(fa, "KodWaluty", "PLN")
    issue_date = str(invoice_dict.get("issue_date") or db.today().isoformat())[:10]
    sale_date = str(invoice_dict.get("sale_date") or issue_date)[:10]
    doc_number = str(invoice_dict.get("doc_number") or "FV/1")
    _sub(fa, "P_1", issue_date)
    _sub(fa, "P_2", doc_number)
    _sub(fa, "P_6", sale_date)

    items = list(invoice_dict.get("items") or [])
    breakdown = list(invoice_dict.get("vat_breakdown") or [])
    if not breakdown and items:
        _, _, _, breakdown = db._compute_vat_breakdown(items)

    rate_sums: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for b in breakdown:
        r_int = int(round(float(b.get("vat_rate", 23))))
        rate_sums[r_int][0] += float(b.get("net", 0.0))
        rate_sums[r_int][1] += float(b.get("vat", 0.0))

    if 23 in rate_sums or 22 in rate_sums:
        net23 = round(rate_sums[23][0] + rate_sums[22][0], 2)
        vat23 = round(rate_sums[23][1] + rate_sums[22][1], 2)
        _sub(fa, "P_13_1", f"{net23:.2f}")
        _sub(fa, "P_14_1", f"{vat23:.2f}")
    if 8 in rate_sums or 7 in rate_sums:
        net8 = round(rate_sums[8][0] + rate_sums[7][0], 2)
        vat8 = round(rate_sums[8][1] + rate_sums[7][1], 2)
        _sub(fa, "P_13_2", f"{net8:.2f}")
        _sub(fa, "P_14_2", f"{vat8:.2f}")
    if 5 in rate_sums:
        _sub(fa, "P_13_3", f"{round(rate_sums[5][0], 2):.2f}")
        _sub(fa, "P_14_3", f"{round(rate_sums[5][1], 2):.2f}")
    if 0 in rate_sums:
        _sub(fa, "P_13_6_1", f"{round(rate_sums[0][0], 2):.2f}")

    total_gross = round(float(invoice_dict.get("total_gross", 0.0)), 2)
    _sub(fa, "P_15", f"{total_gross:.2f}")

    adn = _sub(fa, "Adnotacje")
    _sub(adn, "P_16", "2")
    _sub(adn, "P_17", "2")
    _sub(adn, "P_18", "2")
    _sub(adn, "P_18A", "2")
    zwol = _sub(adn, "Zwolnienie")
    _sub(zwol, "P_19N", "1")
    nst = _sub(adn, "NoweSrodkiTransportu")
    _sub(nst, "P_22N", "1")
    _sub(adn, "P_23", "2")
    pm = _sub(adn, "PMarzy")
    _sub(pm, "P_PMarzyN", "1")

    rodzaj = "KOR" if doc_type == "return" else "VAT"
    _sub(fa, "RodzajFaktury", rodzaj)

    for idx, it in enumerate(items, start=1):
        w = _sub(fa, "FaWiersz")
        _sub(w, "NrWierszaFa", str(idx))
        name = (it.get("raw_name") or it.get("product_name") or f"Pozycja {idx}").strip()
        _sub(w, "P_7", name)
        if it.get("sku"):
            _sub(w, "Indeks", str(it["sku"]).strip())
        if it.get("ean"):
            _sub(w, "GTIN", str(it["ean"]).strip())
        unit = (it.get("unit") or "szt").strip()
        qty = float(it.get("qty", 1.0))
        unit_net = float(it.get("unit_price_net", 0.0))
        net_line = float(it.get("net_total") if it.get("net_total") is not None else round(qty * unit_net, 2))
        vat_rate = float(it.get("vat_rate", 23.0))
        _sub(w, "P_8A", unit)
        _sub(w, "P_8B", f"{qty:g}")
        _sub(w, "P_9A", f"{unit_net:.2f}")
        _sub(w, "P_11", f"{net_line:.2f}")
        _sub(w, "P_12", _format_vat_code(vat_rate))

    due_date = str(invoice_dict.get("due_date") or issue_date)[:10]
    pay_method = str(invoice_dict.get("payment_method") or "transfer").lower()
    bank_acc = vat_whitelist.normalize_bank_account(invoice_dict.get("bank_account"))

    plat = _sub(fa, "Platnosc")
    tp = _sub(plat, "TerminPlatnosci")
    _sub(tp, "Termin", due_date)
    _sub(plat, "FormaPlatnosci", METHOD_TO_PAYMENT_CODE.get(pay_method, "6"))
    if bank_acc:
        rb = _sub(plat, "RachunekBankowy")
        _sub(rb, "NrRB", bank_acc)

    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def _build_qr_svg(payload_digest: bytes, label: str = "OFFLINE") -> str:
    size = 21
    cell = 6
    margin = 12
    total_w = size * cell + margin * 2
    total_h = total_w + 18
    rects: list[str] = [f'<rect width="{total_w}" height="{total_h}" fill="#ffffff"/>']

    def draw_finder(ox: int, oy: int) -> None:
        for r in range(7):
            for c in range(7):
                border = r in (0, 6) or c in (0, 6)
                inner = 2 <= r <= 4 and 2 <= c <= 4
                if border or inner:
                    x = margin + (ox + c) * cell
                    y = margin + (oy + r) * cell
                    rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#111827"/>')

    draw_finder(0, 0)
    draw_finder(size - 7, 0)
    draw_finder(0, size - 7)

    bits: list[int] = []
    expanded = payload_digest + hashlib.sha256(payload_digest).digest()
    for byte in expanded:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)

    bit_idx = 0
    for r in range(size):
        for c in range(size):
            in_tl = r < 8 and c < 8
            in_tr = r < 8 and c >= size - 8
            in_bl = r >= size - 8 and c < 8
            if in_tl or in_tr or in_bl:
                continue
            if bits[bit_idx % len(bits)]:
                x = margin + c * cell
                y = margin + r * cell
                rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#111827"/>')
            bit_idx += 1

    safe_label = re.sub(r"[^A-Za-z0-9 _-]", "", label or "OFFLINE")
    rects.append(
        f'<text x="{total_w // 2}" y="{total_w + 11}" text-anchor="middle" '
        f'font-family="monospace" font-size="11" font-weight="700" fill="#111827">{safe_label}</text>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" '
        f'width="{total_w}" height="{total_h}" role="img" aria-label="Kod QR KSeF {safe_label}">'
        + "".join(rects)
        + "</svg>"
    )


def _resolve_cert_path(raw: str) -> Path | None:
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    p = Path(cleaned)
    return p if p.is_absolute() else (ROOT_DIR / p)


def _load_offline_cert_bundle(cfg=None) -> tuple[x509.Certificate, object, str] | None:
    settings = cfg or get_settings()
    cert_path = _resolve_cert_path(settings.ksef_offline_cert_path)
    key_path = _resolve_cert_path(settings.ksef_offline_key_path)
    if not cert_path or not key_path or not cert_path.is_file() or not key_path.is_file():
        return None
    cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
    password = settings.ksef_offline_key_password.encode("utf-8") if settings.ksef_offline_key_password else None
    private_key = serialization.load_pem_private_key(key_path.read_bytes(), password=password)
    serial_hex = (settings.ksef_offline_cert_serial or "").strip() or format(cert.serial_number, "X")
    return cert, private_key, serial_hex


def offline_certificate_status(cfg=None) -> dict:
    settings = cfg or get_settings()
    cert_path = _resolve_cert_path(settings.ksef_offline_cert_path)
    key_path = _resolve_cert_path(settings.ksef_offline_key_path)
    if not cert_path or not key_path:
        return {
            "configured": False,
            "serial": "",
            "valid_until": "",
            "algorithm": "",
            "subject": "",
            "error": "",
        }
    try:
        bundle = _load_offline_cert_bundle(settings)
        if bundle is None:
            return {
                "configured": False,
                "serial": "",
                "valid_until": "",
                "algorithm": "",
                "subject": "",
                "error": "Nie znaleziono plików certyfikatu Typ 2",
            }
        cert, private_key, serial_hex = bundle
        algo = "ECDSA P-256" if isinstance(private_key, ec.EllipticCurvePrivateKey) else (
            "RSA-PSS" if isinstance(private_key, rsa.RSAPrivateKey) else type(private_key).__name__
        )
        valid_until = cert.not_valid_after_utc.date().isoformat()
        return {
            "configured": True,
            "serial": serial_hex,
            "valid_until": valid_until,
            "algorithm": algo,
            "subject": cert.subject.rfc4514_string(),
            "error": "",
        }
    except Exception as exc:
        return {
            "configured": False,
            "serial": "",
            "valid_until": "",
            "algorithm": "",
            "subject": "",
            "error": f"Błąd odczytu certyfikatu offline: {exc}",
        }


def generate_test_offline_certificate(nip: str, dest_dir: Path | None = None) -> dict:
    clean_nip = vat_whitelist.normalize_nip(nip) or "5260250274"
    target_dir = dest_dir or (ROOT_DIR / "data" / "certs")
    target_dir.mkdir(parents=True, exist_ok=True)
    private_key = ec.generate_private_key(ec.SECP256R1())
    now_utc = datetime.now(timezone.utc)
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "PL"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Stok KSeF Offline Typ 2 (TEST)"),
        x509.NameAttribute(NameOID.COMMON_NAME, f"KSeF-Offline-NIP-{clean_nip}"),
    ])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now_utc - timedelta(minutes=5))
        .not_valid_after(now_utc + timedelta(days=730))
        .sign(private_key, hashes.SHA256())
    )
    cert_path = target_dir / "ksef_offline_type2_cert.pem"
    key_path = target_dir / "ksef_offline_type2_key.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    serial_hex = format(cert.serial_number, "X")
    return {
        "cert_path": str(cert_path),
        "key_path": str(key_path),
        "serial": serial_hex,
        "valid_until": cert.not_valid_after_utc.date().isoformat(),
        "algorithm": "ECDSA P-256",
    }


def save_uploaded_offline_certificate(
    cert_pem: bytes,
    key_pem: bytes,
    password: str = "",
    dest_dir: Path | None = None,
) -> dict:
    try:
        cert = x509.load_pem_x509_certificate(cert_pem)
    except Exception as exc:
        raise db.InputError(f"Nieprawidłowy plik certyfikatu PEM: {exc}") from exc
    pwd_bytes = password.encode("utf-8") if password else None
    try:
        private_key = serialization.load_pem_private_key(key_pem, password=pwd_bytes)
    except Exception as exc:
        raise db.InputError(f"Nieprawidłowy klucz prywatny PEM lub hasło: {exc}") from exc
    if not isinstance(private_key, (ec.EllipticCurvePrivateKey, rsa.RSAPrivateKey)):
        raise db.InputError("KSeF Typ 2 wymaga klucza ECDSA lub RSA")
    cert_pub = cert.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    key_pub = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    if cert_pub != key_pub:
        raise db.InputError("Klucz prywatny nie pasuje do wgranego certyfikatu PEM")
    target_dir = dest_dir or (ROOT_DIR / "data" / "certs")
    target_dir.mkdir(parents=True, exist_ok=True)
    cert_path = target_dir / "ksef_offline_type2_cert.pem"
    key_path = target_dir / "ksef_offline_type2_key.pem"
    cert_path.write_bytes(cert_pem)
    key_path.write_bytes(key_pem)
    serial_hex = format(cert.serial_number, "X")
    return {
        "cert_path": str(cert_path),
        "key_path": str(key_path),
        "serial": serial_hex,
        "valid_until": cert.not_valid_after_utc.date().isoformat(),
        "algorithm": "ECDSA P-256" if isinstance(private_key, ec.EllipticCurvePrivateKey) else "RSA-PSS",
    }


def _sign_certificate_qr(
    qr_base: str,
    seller_nip: str,
    invoice_hash_b64url: str,
    cfg=None,
) -> dict:
    try:
        bundle = _load_offline_cert_bundle(cfg)
    except Exception:
        bundle = None
    if bundle is None:
        return {
            "cert_signed": False,
            "cert_serial": "",
            "cert_qr_url": "",
            "cert_qr_svg": "",
            "cert_valid_until": "",
        }
    cert, private_key, serial_hex = bundle
    host_only = qr_base.replace("https://", "").replace("http://", "").rstrip("/")
    path_to_sign = f"{host_only}/certificate/Nip/{seller_nip}/{seller_nip}/{serial_hex}/{invoice_hash_b64url}"
    data_bytes = path_to_sign.encode("utf-8")
    if isinstance(private_key, ec.EllipticCurvePrivateKey):
        der_sig = private_key.sign(data_bytes, ec.ECDSA(hashes.SHA256()))
        r_int, s_int = decode_dss_signature(der_sig)
        coord_size = (private_key.curve.key_size + 7) // 8
        sig = r_int.to_bytes(coord_size, "big") + s_int.to_bytes(coord_size, "big")
    elif isinstance(private_key, rsa.RSAPrivateKey):
        sig = private_key.sign(
            data_bytes,
            asym_padding.PSS(mgf=asym_padding.MGF1(hashes.SHA256()), salt_length=32),
            hashes.SHA256(),
        )
    else:
        return {"cert_signed": False, "cert_serial": "", "cert_qr_url": "", "cert_qr_svg": "", "cert_valid_until": ""}
    sig_b64url = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    cert_url = f"{qr_base}/certificate/Nip/{seller_nip}/{seller_nip}/{serial_hex}/{invoice_hash_b64url}/{sig_b64url}"
    cert_digest = hashlib.sha256(cert_url.encode("utf-8")).digest()
    return {
        "cert_signed": True,
        "cert_serial": serial_hex,
        "cert_qr_url": cert_url,
        "cert_qr_svg": _build_qr_svg(cert_digest, "CERTYFIKAT"),
        "cert_valid_until": cert.not_valid_after_utc.date().isoformat(),
    }


def build_offline24_qr(
    invoice_dict: dict,
    seller_nip: str,
    env: str = "test",
    xml_text: str | None = None,
) -> dict:
    clean_env = env if env in KSEF_QR_BASE_URLS else "test"
    clean_nip = vat_whitelist.normalize_nip(seller_nip) or "0000000000"
    issue_iso = str(invoice_dict.get("issue_date") or db.today().isoformat())[:10]
    try:
        issue_d = date.fromisoformat(issue_iso)
    except ValueError:
        issue_d = db.today()
        issue_iso = issue_d.isoformat()

    raw_bytes = (xml_text or build_fa3_xml(invoice_dict, {"name": "Sklep", "nip": clean_nip})).encode("utf-8")
    digest = hashlib.sha256(raw_bytes).digest()
    sha256_hex = digest.hex()
    sha256_b64url = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")

    date_pl = issue_d.strftime("%d-%m-%Y")
    qr_base = KSEF_QR_BASE_URLS[clean_env]
    verification_url = f"{qr_base}/invoice/{clean_nip}/{date_pl}/{sha256_b64url}"
    deadline = next_polish_business_day(issue_d).isoformat()
    cert_qr = _sign_certificate_qr(qr_base, clean_nip, sha256_b64url)

    return {
        "mode": "offline24",
        "label": "OFFLINE",
        "env": clean_env,
        "seller_nip": clean_nip,
        "issue_date": issue_iso,
        "submit_deadline": deadline,
        "invoice_hash_sha256": sha256_hex,
        "invoice_hash_b64url": sha256_b64url,
        "verification_url": verification_url,
        "qr_svg": _build_qr_svg(digest, "OFFLINE"),
        **cert_qr,
    }


def _match_shop_product(conn: sqlite3.Connection, shop_id: int, item: dict, catalog_cache: list[sqlite3.Row]) -> int | None:
    ean = (item.get("ean") or "").strip()
    sku = (item.get("sku") or "").strip().upper()
    folded_name = fold(item.get("raw_name") or "").strip()

    if ean:
        for p in catalog_cache:
            if p["ean"] and str(p["ean"]).strip() == ean:
                return int(p["id"])
    if sku:
        for p in catalog_cache:
            if p["sku"] and str(p["sku"]).strip().upper() == sku:
                return int(p["id"])
    if folded_name:
        for p in catalog_cache:
            if fold(p["name"]).strip() == folded_name:
                return int(p["id"])

        best_id: int | None = None
        best_score = 0.0
        item_tokens = {t for t in folded_name.split() if len(t) >= 2}
        for p in catalog_cache:
            p_fold = fold(p["name"]).strip()
            ratio = SequenceMatcher(None, folded_name, p_fold).ratio()
            p_tokens = {t for t in p_fold.split() if len(t) >= 2}
            overlap = len(item_tokens & p_tokens) / max(1, len(item_tokens)) if item_tokens else 0.0
            score = ratio * 0.65 + overlap * 0.35
            if score > best_score:
                best_score = score
                best_id = int(p["id"])
        if best_id is not None and best_score >= 0.72:
            return best_id
    return None


def import_fa3_to_db(
    conn: sqlite3.Connection,
    shop_id: int,
    xml_text: str,
    ksef_number: str | None = None,
    doc_type: str = "purchase",
) -> dict:
    db.get_shop(conn, shop_id)
    parsed = parse_fa3_xml(xml_text)
    clean_ksef = (ksef_number or "").strip()

    if clean_ksef:
        existing = conn.execute(
            "SELECT id FROM invoices WHERE shop_id = ? AND ksef_number = ? LIMIT 1",
            (shop_id, clean_ksef),
        ).fetchone()
        if existing is not None:
            inv = queries.get_invoice(conn, shop_id, int(existing["id"]))
            matched = sum(1 for it in inv["items"] if it.get("product_id") is not None)
            return {
                "duplicate": True,
                "invoice": inv,
                "parsed": parsed,
                "matched_items": matched,
                "total_items": len(inv["items"]),
            }

    final_doc_type = doc_type
    if parsed["invoice_kind"].upper().startswith("KOR") and doc_type == "purchase":
        final_doc_type = "return"
    if final_doc_type not in ("purchase", "sale", "return"):
        final_doc_type = "purchase"

    party = parsed["seller"] if final_doc_type == "purchase" else parsed["buyer"]
    counterparty_name = party["name"] or "Kontrahent KSeF"
    counterparty_nip = party["nip"]

    supplier_id: int | None = None
    if final_doc_type == "purchase":
        if counterparty_nip:
            sup_rows = conn.execute("SELECT id, nip FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
            for sr in sup_rows:
                if vat_whitelist.normalize_nip(sr["nip"]) == counterparty_nip:
                    supplier_id = int(sr["id"])
                    break
        if supplier_id is None and counterparty_name:
            sup_rows = conn.execute("SELECT id, name FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
            folded_cp = fold(counterparty_name).strip()
            for sr in sup_rows:
                if fold(sr["name"]).strip() == folded_cp:
                    supplier_id = int(sr["id"])
                    break

    catalog_cache = conn.execute(
        "SELECT id, sku, ean, name, unit FROM products WHERE shop_id = ? AND active = 1",
        (shop_id,),
    ).fetchall()

    inv_items: list[dict] = []
    matched_count = 0
    for it in parsed["items"]:
        pid = _match_shop_product(conn, shop_id, it, catalog_cache)
        if pid is not None:
            matched_count += 1
        inv_items.append(
            {
                "product_id": pid,
                "raw_name": it["raw_name"],
                "ean": it["ean"],
                "qty": it["qty"],
                "unit": it["unit"],
                "unit_price_net": it["unit_price_net"],
                "vat_rate": it["vat_rate"],
            }
        )

    notes = "Import KSeF FA(3)"
    if clean_ksef:
        notes = f"Import KSeF FA(3) ({clean_ksef})"

    invoice_id = db.create_invoice(
        conn,
        shop_id,
        final_doc_type,
        counterparty_name,
        counterparty_nip=counterparty_nip,
        ksef_number=clean_ksef,
        supplier_id=supplier_id,
        issue_date=parsed["issue_date"],
        sale_date=parsed["sale_date"],
        due_date=parsed["due_date"],
        payment_method=parsed["payment_method"],
        bank_account=parsed["bank_account"],
        total_net=parsed["total_net"] if not inv_items else None,
        status="unpaid",
        notes=notes,
        items=inv_items,
        doc_number=parsed["doc_number"] or None,
        ksef_status="received",
        ksef_xml=xml_text,
    )
    inv = queries.get_invoice(conn, shop_id, invoice_id)
    return {
        "duplicate": False,
        "invoice": inv,
        "parsed": parsed,
        "matched_items": matched_count,
        "total_items": len(inv_items),
    }


def sample_fa3_path() -> Path:
    return SAMPLES_DIR / SAMPLE_FA3_FILENAME


def import_sample_fa3(conn: sqlite3.Connection, shop_id: int) -> dict:
    path = sample_fa3_path()
    if not path.is_file():
        raise db.NotFoundError(f"Brak pliku przykładowego {SAMPLE_FA3_FILENAME}")
    xml_text = path.read_text(encoding="utf-8")
    return import_fa3_to_db(
        conn,
        shop_id,
        xml_text,
        ksef_number=SAMPLE_FA3_KSEF_NUMBER,
        doc_type="purchase",
    )


def _encrypt_rsa_oaep_sha256(cert_b64: str, plaintext: bytes) -> str:
    der_bytes = base64.b64decode(cert_b64)
    cert = x509.load_der_x509_certificate(der_bytes)
    pub_key = cert.public_key()
    ciphertext = pub_key.encrypt(
        plaintext,
        asym_padding.OAEP(
            mgf=asym_padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    return base64.b64encode(ciphertext).decode("ascii")


def _encrypt_aes_256_cbc(plaintext: bytes, key: bytes, iv: bytes) -> bytes:
    padder = sym_padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    return encryptor.update(padded) + encryptor.finalize()


class KsefClient:
    def __init__(
        self,
        env: str | None = None,
        nip: str | None = None,
        token: str | None = None,
        timeout: float = 12.0,
    ) -> None:
        cfg = get_settings()
        raw_env = (env or cfg.ksef_env or "test").strip().lower()
        self.env = raw_env if raw_env in KSEF_BASE_URLS else "test"
        self.base_url = KSEF_BASE_URLS[self.env]
        self.nip = vat_whitelist.normalize_nip(nip if nip is not None else cfg.ksef_nip)
        self.token = (token if token is not None else cfg.ksef_token or "").strip()
        self.timeout = timeout

    def get_status(self, check_live: bool = False) -> dict:
        payload = {
            "env": self.env,
            "api_url": self.base_url,
            "nip": self.nip,
            "configured": bool(self.nip and self.token),
            "has_token": bool(self.token),
            "masked_token": settings_store.mask_key(self.token),
            "reachable": None,
            "latency_ms": None,
            "error": "",
        }
        if check_live:
            ch = self.check_challenge()
            payload["reachable"] = bool(ch.get("ok"))
            payload["latency_ms"] = ch.get("latency_ms")
            payload["challenge_timestamp"] = ch.get("timestamp", "")
            payload["error"] = ch.get("error", "")
        return payload

    def check_challenge(self) -> dict:
        started = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/auth/challenge")
        except httpx.HTTPError as exc:
            return {
                "ok": False,
                "network_error": True,
                "env": self.env,
                "api_url": self.base_url,
                "latency_ms": int((time.perf_counter() - started) * 1000),
                "error": f"Brak połączenia z KSeF ({self.env}): {exc}",
            }
        latency_ms = int((time.perf_counter() - started) * 1000)
        if resp.status_code != 200:
            return {
                "ok": False,
                "env": self.env,
                "api_url": self.base_url,
                "status_code": resp.status_code,
                "latency_ms": latency_ms,
                "error": f"Błąd challenge KSeF (HTTP {resp.status_code})",
            }
        data = resp.json()
        return {
            "ok": True,
            "env": self.env,
            "api_url": self.base_url,
            "challenge": data.get("challenge", ""),
            "timestamp": data.get("timestamp", ""),
            "timestamp_ms": data.get("timestampMs"),
            "latency_ms": latency_ms,
            "error": "",
        }

    def fetch_public_certificates(self) -> list[dict]:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.get(f"{self.base_url}/security/public-key-certificates")
            resp.raise_for_status()
            data = resp.json()
            return data if isinstance(data, list) else []

    def _pick_cert(self, certs: list[dict], usage_name: str) -> dict:
        for cert in certs:
            usages = cert.get("usage") or []
            if usage_name in usages:
                return cert
        if certs:
            return certs[0]
        raise db.InputError("Brak certyfikatów klucza publicznego KSeF")

    def authenticate_token(self, nip: str | None = None, token: str | None = None) -> dict:
        use_nip = vat_whitelist.normalize_nip(nip if nip is not None else self.nip)
        use_token = (token if token is not None else self.token).strip()
        if not use_nip or not use_token:
            return {"ok": False, "error": "Skonfiguruj NIP i token KSeF w Ustawieniach"}

        ch = self.check_challenge()
        if not ch.get("ok"):
            return {
                "ok": False,
                "network_error": bool(ch.get("network_error")),
                "status_code": ch.get("status_code"),
                "error": ch.get("error") or "Błąd challenge KSeF",
            }

        challenge = ch["challenge"]
        timestamp_ms = ch.get("timestamp_ms")
        if timestamp_ms is None:
            ts_str = ch.get("timestamp", "")
            dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            timestamp_ms = int(dt.timestamp() * 1000)

        try:
            certs = self.fetch_public_certificates()
            cert = self._pick_cert(certs, "KsefTokenEncryption")
            encrypted_token = _encrypt_rsa_oaep_sha256(
                cert["certificate"],
                f"{use_token}|{timestamp_ms}".encode("utf-8"),
            )

            init_payload = {
                "challenge": challenge,
                "contextIdentifier": {"type": "Nip", "value": use_nip},
                "encryptedToken": encrypted_token,
            }
            if cert.get("publicKeyId"):
                init_payload["publicKeyId"] = cert["publicKeyId"]

            with httpx.Client(timeout=self.timeout) as client:
                init_resp = client.post(f"{self.base_url}/auth/ksef-token", json=init_payload)
                if init_resp.status_code not in (200, 201, 202):
                    return {
                        "ok": False,
                        "status_code": init_resp.status_code,
                        "error": f"Odrzucono uwierzytelnianie KSeF (HTTP {init_resp.status_code}): {init_resp.text[:240]}",
                    }
                init_data = init_resp.json()
                ref_num = init_data.get("referenceNumber") or ""
                auth_token_obj = init_data.get("authenticationToken") or {}
                auth_token = auth_token_obj.get("token") if isinstance(auth_token_obj, dict) else str(auth_token_obj)
                headers = {"Authorization": f"Bearer {auth_token}"}

                for _ in range(6):
                    st_resp = client.get(f"{self.base_url}/auth/{ref_num}", headers=headers)
                    if st_resp.status_code == 200:
                        st_data = st_resp.json()
                        code = (st_data.get("status") or {}).get("code", 0)
                        if code == 200:
                            break
                        if code >= 400:
                            desc = (st_data.get("status") or {}).get("description") or "Błąd autoryzacji KSeF"
                            return {"ok": False, "error": f"KSeF ({code}): {desc}"}
                    time.sleep(0.5)

                redeem_resp = client.post(f"{self.base_url}/auth/token/redeem", headers=headers)
                if redeem_resp.status_code != 200:
                    return {
                        "ok": False,
                        "status_code": redeem_resp.status_code,
                        "error": f"Nie udało się odebrać tokenu sesji KSeF (HTTP {redeem_resp.status_code})",
                    }
                redeem_data = redeem_resp.json()
                access_obj = redeem_data.get("accessToken") or {}
                access_token = access_obj.get("token") if isinstance(access_obj, dict) else str(access_obj)
                return {
                    "ok": True,
                    "access_token": access_token,
                    "reference_number": ref_num,
                    "error": "",
                }
        except httpx.HTTPError as exc:
            return {"ok": False, "network_error": True, "error": f"Błąd komunikacji z KSeF: {exc}"}

    def fetch_incoming_invoices(self, conn: sqlite3.Connection, shop_id: int, days: int = 30) -> dict:
        if not self.nip or not self.token:
            return {
                "ok": False,
                "configured": False,
                "fetched": 0,
                "imported": 0,
                "skipped_duplicates": 0,
                "errors": [],
                "invoices": [],
                "error": "Skonfiguruj NIP i token KSeF w Ustawieniach",
            }
        auth = self.authenticate_token()
        if not auth.get("ok"):
            return {
                "ok": False,
                "configured": True,
                "fetched": 0,
                "imported": 0,
                "skipped_duplicates": 0,
                "errors": [auth.get("error", "Błąd autoryzacji")],
                "invoices": [],
                "error": auth.get("error", "Błąd autoryzacji"),
            }

        now_utc = datetime.now(timezone.utc)
        from_utc = now_utc - timedelta(days=max(1, min(365, int(days))))
        headers = {"Authorization": f"Bearer {auth['access_token']}"}
        query_body = {
            "subjectType": "Subject2",
            "dateRange": {
                "dateType": "Invoicing",
                "from": from_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }
        imported_list: list[dict] = []
        skipped_dups = 0
        errors: list[str] = []

        try:
            with httpx.Client(timeout=self.timeout) as client:
                meta_resp = client.post(
                    f"{self.base_url}/invoices/query/metadata",
                    headers=headers,
                    json=query_body,
                )
                if meta_resp.status_code != 200:
                    return {
                        "ok": False,
                        "configured": True,
                        "fetched": 0,
                        "imported": 0,
                        "skipped_duplicates": 0,
                        "errors": [f"HTTP {meta_resp.status_code}"],
                        "invoices": [],
                        "error": f"Nie udało się pobrać listy faktur KSeF (HTTP {meta_resp.status_code})",
                    }
                meta_rows = (meta_resp.json() or {}).get("invoices") or []
                for entry in meta_rows:
                    ksef_num = str(entry.get("ksefNumber") or "").strip()
                    if not ksef_num:
                        continue
                    exists = conn.execute(
                        "SELECT id FROM invoices WHERE shop_id = ? AND ksef_number = ? LIMIT 1",
                        (shop_id, ksef_num),
                    ).fetchone()
                    if exists is not None:
                        skipped_dups += 1
                        continue
                    dl_resp = client.get(f"{self.base_url}/invoices/ksef/{ksef_num}", headers=headers)
                    if dl_resp.status_code != 200:
                        errors.append(f"{ksef_num}: HTTP {dl_resp.status_code}")
                        continue
                    res = import_fa3_to_db(conn, shop_id, dl_resp.text, ksef_number=ksef_num, doc_type="purchase")
                    if res["duplicate"]:
                        skipped_dups += 1
                    else:
                        imported_list.append(res["invoice"])
        except httpx.HTTPError as exc:
            return {
                "ok": False,
                "configured": True,
                "fetched": len(imported_list) + skipped_dups,
                "imported": len(imported_list),
                "skipped_duplicates": skipped_dups,
                "errors": errors + [str(exc)],
                "invoices": imported_list,
                "error": f"Błąd pobierania faktur z KSeF: {exc}",
            }

        return {
            "ok": True,
            "configured": True,
            "fetched": len(imported_list) + skipped_dups,
            "imported": len(imported_list),
            "skipped_duplicates": skipped_dups,
            "errors": errors,
            "invoices": imported_list,
            "error": "",
        }

    def send_invoice_online(self, xml_text: str, offline_mode: bool = False) -> dict:
        auth = self.authenticate_token()
        if not auth.get("ok"):
            return {
                "ok": False,
                "network_error": bool(auth.get("network_error")),
                "status_code": auth.get("status_code"),
                "error": auth.get("error", "Błąd autoryzacji KSeF"),
            }

        headers = {"Authorization": f"Bearer {auth['access_token']}"}
        xml_bytes = xml_text.encode("utf-8")

        try:
            certs = self.fetch_public_certificates()
            sym_cert = self._pick_cert(certs, "SymmetricKeyEncryption")
            aes_key = os.urandom(32)
            iv = os.urandom(16)
            enc_key_b64 = _encrypt_rsa_oaep_sha256(sym_cert["certificate"], aes_key)
            enc_xml_bytes = _encrypt_aes_256_cbc(xml_bytes, aes_key, iv)

            encryption_obj = {
                "encryptedSymmetricKey": enc_key_b64,
                "initializationVector": base64.b64encode(iv).decode("ascii"),
            }
            if sym_cert.get("publicKeyId"):
                encryption_obj["publicKeyId"] = sym_cert["publicKeyId"]

            open_body = {
                "formCode": {
                    "systemCode": FA3_SYSTEM_CODE,
                    "schemaVersion": FA3_SCHEMA_VERSION,
                    "value": "FA",
                },
                "encryption": encryption_obj,
            }
            with httpx.Client(timeout=self.timeout) as client:
                open_resp = client.post(f"{self.base_url}/sessions/online", headers=headers, json=open_body)
                if open_resp.status_code not in (200, 201, 202):
                    return {
                        "ok": False,
                        "status_code": open_resp.status_code,
                        "error": f"Nie udało się otworzyć sesji KSeF (HTTP {open_resp.status_code})",
                    }
                session_ref = (open_resp.json() or {}).get("referenceNumber") or ""

                send_body = {
                    "invoiceHash": base64.b64encode(hashlib.sha256(xml_bytes).digest()).decode("ascii"),
                    "invoiceSize": len(xml_bytes),
                    "encryptedInvoiceHash": base64.b64encode(hashlib.sha256(enc_xml_bytes).digest()).decode("ascii"),
                    "encryptedInvoiceSize": len(enc_xml_bytes),
                    "encryptedInvoiceContent": base64.b64encode(enc_xml_bytes).decode("ascii"),
                    "offlineMode": bool(offline_mode),
                }
                send_resp = client.post(
                    f"{self.base_url}/sessions/online/{session_ref}/invoices",
                    headers=headers,
                    json=send_body,
                )
                try:
                    client.post(f"{self.base_url}/sessions/online/{session_ref}/close", headers=headers)
                except httpx.HTTPError:
                    pass
                if send_resp.status_code not in (200, 201, 202):
                    return {
                        "ok": False,
                        "status_code": send_resp.status_code,
                        "error": f"Wysyłka faktury do KSeF odrzucona (HTTP {send_resp.status_code})",
                    }
                inv_ref = (send_resp.json() or {}).get("referenceNumber") or session_ref
                return {
                    "ok": True,
                    "session_reference": session_ref,
                    "invoice_reference": inv_ref,
                    "error": "",
                }
        except httpx.HTTPError as exc:
            return {"ok": False, "network_error": True, "error": f"Błąd wysyłki do KSeF: {exc}"}


def get_invoice_fa3_xml(conn: sqlite3.Connection, shop_id: int, invoice_id: int) -> tuple[str, str]:
    row = conn.execute(
        "SELECT doc_number, ksef_xml FROM invoices WHERE id = ? AND shop_id = ?",
        (invoice_id, shop_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Faktura {invoice_id} nie istnieje")
    xml_text = (row["ksef_xml"] or "").strip()
    if not xml_text:
        inv = queries.get_invoice(conn, shop_id, invoice_id)
        shop = queries.shop_dict(conn, shop_id)
        xml_text = build_fa3_xml(inv, shop)
        db.update_invoice(conn, shop_id, invoice_id, ksef_xml=xml_text)
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(row["doc_number"] or f"faktura_{invoice_id}"))
    return xml_text, f"{safe_name}_FA3.xml"


def send_invoice_to_ksef(
    conn: sqlite3.Connection,
    shop_id: int,
    invoice_id: int,
    offline_mode: bool = False,
) -> dict:
    inv = queries.get_invoice(conn, shop_id, invoice_id)
    shop = queries.shop_dict(conn, shop_id)
    cfg = get_settings()

    row = conn.execute("SELECT ksef_xml FROM invoices WHERE id = ? AND shop_id = ?", (invoice_id, shop_id)).fetchone()
    xml_text = (row["ksef_xml"] or "").strip() if row else ""
    if not xml_text:
        xml_text = build_fa3_xml(inv, shop)

    env = cfg.ksef_env if cfg.ksef_env in KSEF_BASE_URLS else (shop.get("ksef_env") or "test")
    seller_nip = (
        vat_whitelist.normalize_nip(inv.get("counterparty_nip"))
        if inv.get("doc_type") == "purchase"
        else vat_whitelist.normalize_nip(shop.get("nip") or cfg.ksef_nip)
    )
    qr_payload = build_offline24_qr(inv, seller_nip, env=env, xml_text=xml_text)

    if offline_mode:
        db.update_invoice(
            conn,
            shop_id,
            invoice_id,
            ksef_status="offline24",
            ksef_xml=xml_text,
        )
        return {
            "ok": True,
            "mode": "offline24",
            "ksef_status": "offline24",
            "qr": qr_payload,
            "error": "",
            "invoice": queries.get_invoice(conn, shop_id, invoice_id),
        }

    if not cfg.ksef_token or not (cfg.ksef_nip or shop.get("nip")):
        db.update_invoice(conn, shop_id, invoice_id, ksef_xml=xml_text)
        return {
            "ok": False,
            "mode": "keyless",
            "requires_token": True,
            "ksef_status": inv.get("ksef_status") or "",
            "qr": qr_payload,
            "error": "Brak tokenu lub NIP KSeF. Użyj trybu offline24 albo skonfiguruj token w Ustawieniach.",
            "invoice": queries.get_invoice(conn, shop_id, invoice_id),
        }

    client = KsefClient(env=env, nip=cfg.ksef_nip or shop.get("nip"), token=cfg.ksef_token)
    res = client.send_invoice_online(xml_text, offline_mode=False)
    if res.get("ok"):
        ref = res.get("invoice_reference") or res.get("session_reference") or ""
        db.update_invoice(
            conn,
            shop_id,
            invoice_id,
            ksef_status="sent",
            ksef_xml=xml_text,
            ksef_upo=ref,
        )
        return {
            "ok": True,
            "mode": "online",
            "ksef_status": "sent",
            "reference_number": ref,
            "qr": qr_payload,
            "error": "",
            "invoice": queries.get_invoice(conn, shop_id, invoice_id),
        }

    is_outage = bool(res.get("network_error")) or int(res.get("status_code") or 0) >= 500 or "błąd połączenia" in str(res.get("error") or "").lower()
    if is_outage:
        db.update_invoice(
            conn,
            shop_id,
            invoice_id,
            ksef_status="offline24",
            ksef_xml=xml_text,
        )
        return {
            "ok": True,
            "mode": "offline24",
            "auto_fallback": True,
            "ksef_status": "offline24",
            "qr": qr_payload,
            "error": res.get("error") or "",
            "message": "Brak połączenia z KSeF. Faktura zapisana w trybie offline24 do automatycznego dosłania.",
            "invoice": queries.get_invoice(conn, shop_id, invoice_id),
        }

    db.update_invoice(
        conn,
        shop_id,
        invoice_id,
        ksef_status="error",
        ksef_xml=xml_text,
    )
    return {
        "ok": False,
        "mode": "online",
        "ksef_status": "error",
        "qr": qr_payload,
        "error": res.get("error") or "Błąd wysyłki do KSeF",
        "invoice": queries.get_invoice(conn, shop_id, invoice_id),
    }


def list_offline_queue(conn: sqlite3.Connection, shop_ids: int | list[int] | None = None) -> dict:
    if shop_ids is None:
        rows = conn.execute(
            "SELECT id, shop_id, doc_number, counterparty, issue_date, total_gross, ksef_status "
            "FROM invoices WHERE ksef_status = 'offline24' ORDER BY issue_date ASC, id ASC"
        ).fetchall()
    else:
        ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
        rows = conn.execute(
            f"SELECT id, shop_id, doc_number, counterparty, issue_date, total_gross, ksef_status "
            f"FROM invoices WHERE ksef_status = 'offline24' AND shop_id IN ({ph}) ORDER BY issue_date ASC, id ASC",
            sids,
        ).fetchall()
    items = []
    for r in rows:
        try:
            deadline = next_polish_business_day(date.fromisoformat(str(r["issue_date"])[:10])).isoformat()
        except ValueError:
            deadline = next_polish_business_day().isoformat()
        items.append({
            "id": int(r["id"]),
            "shop_id": int(r["shop_id"]),
            "doc_number": r["doc_number"],
            "counterparty": r["counterparty"],
            "issue_date": r["issue_date"],
            "total_gross": float(r["total_gross"] or 0),
            "submit_deadline": deadline,
        })
    return {
        "pending_count": len(items),
        "offline_cert": offline_certificate_status(),
        "items": items,
    }


def retry_offline_queue(conn: sqlite3.Connection, shop_ids: int | list[int] | None = None) -> dict:
    queue = list_offline_queue(conn, shop_ids)
    cfg = get_settings()
    if not queue["items"]:
        return {"attempted": 0, "sent": 0, "still_offline": 0, "results": []}
    if not cfg.ksef_token:
        return {
            "attempted": 0,
            "sent": 0,
            "still_offline": len(queue["items"]),
            "error": "Brak tokenu KSeF. Skonfiguruj KSeF w Ustawieniach, aby dosłać zaległe faktury.",
            "results": [],
        }
    sent = 0
    still_offline = 0
    results = []
    for item in queue["items"]:
        xml_text, _ = get_invoice_fa3_xml(conn, item["shop_id"], item["id"])
        shop = queries.shop_dict(conn, item["shop_id"])
        effective_nip = vat_whitelist.normalize_nip(cfg.ksef_nip or shop.get("nip"))
        if not effective_nip:
            still_offline += 1
            results.append({"invoice_id": item["id"], "doc_number": item["doc_number"], "ok": False, "error": "Brak NIP sklepu"})
            continue
        env = cfg.ksef_env if cfg.ksef_env in KSEF_BASE_URLS else (shop.get("ksef_env") or "test")
        client = KsefClient(env=env, nip=effective_nip, token=cfg.ksef_token)
        res = client.send_invoice_online(xml_text, offline_mode=True)
        if res.get("ok"):
            ref = res.get("invoice_reference") or res.get("session_reference") or ""
            db.update_invoice(conn, item["shop_id"], item["id"], ksef_status="sent", ksef_upo=ref)
            sent += 1
            results.append({"invoice_id": item["id"], "doc_number": item["doc_number"], "ok": True, "reference": ref})
        else:
            still_offline += 1
            results.append({"invoice_id": item["id"], "doc_number": item["doc_number"], "ok": False, "error": res.get("error", "")})
    return {
        "attempted": len(queue["items"]),
        "sent": sent,
        "still_offline": still_offline,
        "results": results,
    }


def test_ksef_connection(
    env: str | None = None,
    nip: str | None = None,
    token: str | None = None,
) -> dict:
    client = KsefClient(env=env, nip=nip, token=token)
    challenge = client.check_challenge()
    if not challenge.get("ok"):
        return {
            "ok": False,
            "env": client.env,
            "api_url": client.base_url,
            "challenge_ok": False,
            "auth_ok": False,
            "latency_ms": challenge.get("latency_ms", 0),
            "error": challenge.get("error", ""),
        }
    if not client.nip or not client.token:
        return {
            "ok": True,
            "env": client.env,
            "api_url": client.base_url,
            "challenge_ok": True,
            "auth_ok": False,
            "configured": False,
            "latency_ms": challenge.get("latency_ms", 0),
            "challenge": challenge.get("challenge", ""),
            "message": "Bramka KSeF odpowiada. Dodaj NIP i token KSeF, aby włączyć pełną synchronizację.",
            "error": "",
        }
    auth = client.authenticate_token()
    return {
        "ok": bool(auth.get("ok")),
        "env": client.env,
        "api_url": client.base_url,
        "challenge_ok": True,
        "auth_ok": bool(auth.get("ok")),
        "configured": True,
        "latency_ms": challenge.get("latency_ms", 0),
        "challenge": challenge.get("challenge", ""),
        "reference_number": auth.get("reference_number", ""),
        "message": "Połączono z KSeF i zweryfikowano token." if auth.get("ok") else "",
        "error": auth.get("error", ""),
    }
