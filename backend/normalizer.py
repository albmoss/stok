import csv
import io
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from difflib import SequenceMatcher

from . import categorizer, db, ksef
from .textutil import fold, parse_number, plural, slug

CANONICAL_FIELDS = (
    "sku",
    "ean",
    "plu",
    "name",
    "brand",
    "manufacturer",
    "variant_size",
    "pack_size",
    "category",
    "subcategory",
    "unit",
    "stock_qty",
    "min_stock",
    "purchase_price",
    "sell_price",
    "vat_rate",
    "supplier_name",
)

POS_FIELDS = (
    "receipt_no",
    "sold_at",
    "register_code",
    "cashier_name",
    "payment_method",
    "receipt_format",
    "eparagon_kid",
    "ean",
    "plu",
    "sku",
    "name",
    "qty",
    "unit_price",
    "ptu_letter",
)

STRONG_SYNONYMS = {
    "sku": ["sku", "sku_code", "indeks", "index", "kod_towaru", "symbol", "kod_wewnetrzny", "product_code", "item_code", "id_towaru", "nr_katalogowy", "symbol_towaru", "kod_produktu", "article", "art_no"],
    "ean": ["ean", "ean13", "ean_13", "kod_kreskowy", "barcode", "gtin", "kod_ean", "ean_code", "kod_paskowy"],
    "plu": ["plu", "kod_plu", "nr_plu", "plu_code"],
    "name": ["nazwa", "nazwa_towaru", "nazwa_produktu", "name", "product_name", "product_title", "title", "towar", "item_name", "nazwa_pelna"],
    "brand": ["marka", "brand", "brand_name", "linia"],
    "manufacturer": ["producent", "manufacturer", "wytworca", "firma"],
    "variant_size": ["gramatura", "pojemnosc", "rozmiar", "variant_size", "size", "waga_op", "opakowanie_opis"],
    "pack_size": ["opakowanie", "pack_size", "zgrzewka", "karton", "szt_w_op", "ilosc_w_op"],
    "category": ["kategoria", "grupa", "grupa_towarowa", "category", "cat_name", "category_name", "dzial", "kategoria_produktu", "product_group", "rodzaj"],
    "subcategory": ["podkategoria", "subcategory", "subcat", "podgrupa"],
    "unit": ["jm", "j_m", "jednostka", "jednostka_miary", "unit", "uom", "unit_of_measure"],
    "stock_qty": ["stan", "stan_mag", "stan_magazynowy", "ilosc", "qty", "quantity", "stock", "qty_available", "stock_qty", "dostepne", "available", "on_hand", "stan_aktualny", "ilosc_dostepna"],
    "min_stock": ["stan_min", "stan_minimalny", "min_stock", "min_level", "minimum", "reorder_level", "min_qty", "stan_minimum", "zapas_min", "safety_stock"],
    "purchase_price": ["cena_zakupu", "cena_zak", "net_buy", "purchase_price", "cost", "koszt", "cena_zakupu_netto", "buy_price", "cena_nabycia", "purchase_net", "cost_price"],
    "sell_price": ["cena_detal", "cena_detaliczna", "cena_sprzedazy", "cena_brutto", "gross_sell", "sell_price", "retail_price", "price", "cena", "price_gross", "cena_sprzedazy_brutto"],
    "vat_rate": ["vat", "stawka_vat", "vat_rate", "tax", "tax_rate", "ptu", "stawka", "podatek", "vat_pct"],
    "supplier_name": ["dostawca", "supplier", "supplier_name", "vendor", "hurtownia", "dostawca_nazwa", "vendor_name"],
}

WEAK_TOKENS = {
    "sku": {"kod", "indeks", "symbol"},
    "ean": {"ean", "kreskowy", "barcode"},
    "plu": {"plu"},
    "name": {"nazwa", "name", "title", "towar"},
    "brand": {"marka", "brand"},
    "manufacturer": {"producent", "manufacturer"},
    "variant_size": {"gramatura", "pojemnosc", "rozmiar", "size"},
    "pack_size": {"pack", "zgrzewka", "karton"},
    "category": {"kategoria", "grupa", "category", "cat"},
    "subcategory": {"podkategoria", "podgrupa", "subcategory"},
    "unit": {"jm", "jednostka", "unit"},
    "stock_qty": {"stan", "ilosc", "qty", "stock", "available"},
    "min_stock": {"min", "minimum", "minimalny"},
    "purchase_price": {"zakupu", "zakup", "buy", "cost", "koszt", "nabycia"},
    "sell_price": {"detal", "sprzedazy", "sell", "retail", "brutto", "price", "cena"},
    "vat_rate": {"vat", "ptu", "tax"},
    "supplier_name": {"dostawca", "supplier", "vendor", "hurtownia"},
}

NEGATIVE_TOKENS = {
    "stock_qty": {"reserved", "zarezerwowane", "rezerwacja", "min", "minimum", "max"},
    "sell_price": {"zakupu", "buy", "net", "netto", "cost"},
    "purchase_price": {"detal", "sell", "gross", "brutto", "sprzedazy"},
    "category": {"id", "podkategoria", "sub"},
    "name": {"supplier", "dostawca", "cat", "category", "kategoria", "brand", "marka", "producent"},
    "sku": {"ean", "plu", "kreskowy"},
}

POS_SYNONYMS = {
    "receipt_no": ["nr_paragonu", "paragon", "receipt_no", "numer_paragonu", "receipt", "nr_dok", "dokument"],
    "sold_at": ["data_czas", "data", "sold_at", "timestamp", "datetime", "czas", "data_sprzedazy"],
    "register_code": ["kasa", "register", "register_code", "nr_kasy", "pos", "stanowisko"],
    "cashier_name": ["kasjer", "cashier", "cashier_name", "sprzedawca", "operator"],
    "payment_method": ["platnosc", "payment", "payment_method", "forma_platnosci", "metoda"],
    "receipt_format": ["receipt_format", "typ_paragonu", "format_paragonu", "eparagon", "e_paragon", "rodzaj_paragonu"],
    "eparagon_kid": ["eparagon_kid", "kid", "kod_kid", "nr_kid", "id_eparagonu"],
    "ean": ["kod_ean", "ean", "barcode", "kod_kreskowy"],
    "plu": ["plu", "kod_plu", "nr_plu"],
    "sku": ["sku", "indeks", "symbol", "kod_towaru"],
    "name": ["nazwa", "nazwa_towaru", "towar", "name", "produkt"],
    "qty": ["ilosc", "qty", "quantity", "szt", "waga"],
    "unit_price": ["cena_brutto", "cena", "unit_price", "price", "cena_detal"],
    "ptu_letter": ["ptu", "vat", "stawka_vat", "stawka"],
}

UNIT_ALIASES = {
    "szt": "szt", "sztuka": "szt", "sztuk": "szt", "pcs": "szt", "pc": "szt", "piece": "szt", "ea": "szt",
    "kg": "kg", "kilogram": "kg", "g": "g", "l": "l", "litr": "l", "ltr": "l", "liter": "l",
    "op": "op", "opak": "op", "opakowanie": "op", "pack": "op", "kpl": "kpl", "komplet": "kpl", "set": "kpl",
    "m": "m", "mb": "m", "m2": "m2", "para": "para", "pary": "para", "rolka": "rolka", "rol": "rolka",
}

PAYMENT_ALIASES = {
    "karta": "card", "card": "card", "visa": "card", "mastercard": "card", "terminal": "card",
    "gotowka": "cash", "cash": "cash", "got": "cash",
    "blik": "blik",
    "przelew": "transfer", "transfer": "transfer",
}

FOOTER_WORDS = ("razem", "suma", "total", "podsumowanie", "ogolem")
POLISH_CHARS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
MAX_SAMPLE_ROWS = 10
MAX_REVIEW_ITEMS = 100

EPP_TOWARY_HEADERS = [
    "Typ",
    "Symbol",
    "Kod_dostawcy",
    "EAN",
    "Nazwa",
    "Opis",
    "Nazwa_fiskalna",
    "SWW",
    "PKWiU",
    "JM",
    "PTU",
    "Stawka_VAT",
    "VAT_zak_kod",
    "VAT_zak_proc",
    "Cena_zakupu",
    "Cena_detal",
    "Stan_mag",
    "Stan_min",
    "Grupa",
    "Marka",
    "Producent",
    "Gramatura",
    "Opakowanie",
    "PLU",
    "Dostawca",
]


class ImportFormatError(Exception):
    pass


@dataclass
class ParsedSource:
    import_kind: str
    detected_format: str
    detected_system: str
    detected_delimiter: str | None
    headers: list[str]
    rows: list[dict]
    warnings: list[str] = field(default_factory=list)


def decode_bytes(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace"), "utf-8-sig"
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16"), "utf-16"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    try:
        text = data.decode("cp1250")
        if any(ch in POLISH_CHARS for ch in text):
            return text, "cp1250"
    except UnicodeDecodeError:
        pass
    return data.decode("latin-1"), "latin-1"


def detect_delimiter(text: str) -> str:
    lines = [line for line in text.splitlines() if line.strip()][:40]
    best, best_score = ";", -1.0
    for delimiter in (";", "\t", ",", "|"):
        counts = [len(row) for row in csv.reader(lines, delimiter=delimiter)]
        if not counts:
            continue
        mode, freq = Counter(counts).most_common(1)[0]
        if mode < 2:
            continue
        score = freq / len(counts) * min(mode, 40)
        if score > best_score:
            best, best_score = delimiter, score
    return best


def _dedupe_headers(headers: list[str]) -> list[str]:
    seen: Counter = Counter()
    result = []
    for i, h in enumerate(headers):
        h = re.sub(r"\s+", " ", (h or "").strip().strip('"')) or f"kolumna_{i + 1}"
        seen[h] += 1
        result.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
    return result


def _is_footer(cells: list[str]) -> bool:
    first = [fold(c).strip() for c in cells if c.strip()][:2]
    return any(c.startswith(FOOTER_WORDS) for c in first)


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _child_text(elem: ET.Element, *names: str) -> str:
    wanted = {n.lower() for n in names}
    for ch in elem:
        if _strip_ns(ch.tag).lower() in wanted and ch.text:
            return ch.text.strip()
    return ""


def parse_jpk_mag(text: str) -> ParsedSource:
    try:
        root = ET.fromstring(text.strip())
    except ET.ParseError as exc:
        raise ImportFormatError(f"Niepoprawny plik XML JPK_MAG: {exc}") from exc

    doc_headers: dict[tuple[str, str], dict] = {}
    rows: list[dict] = []

    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        if tag == "PZWartosc":
            nr = _child_text(elem, "NumerPZ")
            doc_headers[("PZ", nr)] = {
                "doc_type": "PZ",
                "doc_number": nr,
                "doc_date": _child_text(elem, "DataPZ", "DataOtrzymaniaPZ"),
                "counterparty": _child_text(elem, "Dostawca"),
            }
        elif tag == "WZWartosc":
            nr = _child_text(elem, "NumerWZ")
            doc_headers[("WZ", nr)] = {
                "doc_type": "WZ",
                "doc_number": nr,
                "doc_date": _child_text(elem, "DataWZ", "DataWydaniaWZ"),
                "counterparty": _child_text(elem, "OdbiorcaWZ"),
            }
        elif tag == "RWWartosc":
            nr = _child_text(elem, "NumerRW")
            doc_headers[("RW", nr)] = {
                "doc_type": "RW",
                "doc_number": nr,
                "doc_date": _child_text(elem, "DataRW", "DataWydaniaRW"),
                "counterparty": _child_text(elem, "DokadRW", "SkadRW") or "Rozchód wewnętrzny",
            }

    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        if tag == "PZWiersz":
            nr = _child_text(elem, "Numer2PZ", "NumerPZ")
            meta = doc_headers.get(("PZ", nr), {"doc_type": "PZ", "doc_number": nr, "doc_date": "", "counterparty": ""})
            rows.append(
                {
                    "doc_type": "PZ",
                    "doc_number": nr or meta["doc_number"],
                    "doc_date": meta["doc_date"],
                    "counterparty": meta["counterparty"],
                    "sku": _child_text(elem, "KodTowaruPZ"),
                    "name": _child_text(elem, "NazwaTowaruPZ"),
                    "qty": _child_text(elem, "IloscPrzyjetaPZ"),
                    "unit": _child_text(elem, "JednostkaMiaryPZ") or "szt",
                    "unit_price": _child_text(elem, "CenaJednPZ"),
                    "line_value": _child_text(elem, "WartoscPozycjiPZ"),
                }
            )
        elif tag == "WZWiersz":
            nr = _child_text(elem, "Numer2WZ", "NumerWZ")
            meta = doc_headers.get(("WZ", nr), {"doc_type": "WZ", "doc_number": nr, "doc_date": "", "counterparty": ""})
            rows.append(
                {
                    "doc_type": "WZ",
                    "doc_number": nr or meta["doc_number"],
                    "doc_date": meta["doc_date"],
                    "counterparty": meta["counterparty"],
                    "sku": _child_text(elem, "KodTowaruWZ"),
                    "name": _child_text(elem, "NazwaTowaruWZ"),
                    "qty": _child_text(elem, "IloscWydanaWZ"),
                    "unit": _child_text(elem, "JednostkaMiaryWZ") or "szt",
                    "unit_price": _child_text(elem, "CenaJednWZ"),
                    "line_value": _child_text(elem, "WartoscPozycjiWZ"),
                }
            )
        elif tag == "RWWiersz":
            nr = _child_text(elem, "Numer2RW", "NumerRW")
            meta = doc_headers.get(("RW", nr), {"doc_type": "RW", "doc_number": nr, "doc_date": "", "counterparty": ""})
            rows.append(
                {
                    "doc_type": "RW",
                    "doc_number": nr or meta["doc_number"],
                    "doc_date": meta["doc_date"],
                    "counterparty": meta["counterparty"],
                    "sku": _child_text(elem, "KodTowaruRW"),
                    "name": _child_text(elem, "NazwaTowaruRW"),
                    "qty": _child_text(elem, "IloscWydanaRW"),
                    "unit": _child_text(elem, "JednostkaMiaryRW") or "szt",
                    "unit_price": _child_text(elem, "CenaJednRW"),
                    "line_value": _child_text(elem, "WartoscPozycjiRW"),
                }
            )

    if not rows:
        raise ImportFormatError("Nie znaleziono wierszy PZ, WZ ani RW w pliku JPK_MAG")
    headers = ["doc_type", "doc_number", "doc_date", "counterparty", "sku", "name", "qty", "unit", "unit_price", "line_value"]
    return ParsedSource("jpk_mag", "xml", "JPK_MAG (Ministerstwo Finansów)", None, headers, rows, [])


def parse_epp(text: str) -> ParsedSource:
    lines = text.splitlines()
    section = ""
    current_block = ""
    raw_rows: list[list[str]] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        upper = line.upper()
        if upper in ("[INFO]", "[NAGLOWEK]", "[ZAWARTOSC]"):
            section = upper
            continue
        if section == "[NAGLOWEK]":
            parts = next(csv.reader([line], delimiter=","))
            current_block = parts[0].strip().strip('"').upper() if parts else ""
            continue
        if section == "[ZAWARTOSC]" and current_block in ("TOWARY", "TOWAR"):
            row = next(csv.reader([line], delimiter=","))
            if len(row) >= 5:
                raw_rows.append(row)

    if not raw_rows:
        raise ImportFormatError("Nie znaleziono sekcji TOWARY w pliku EDI++ (.epp)")

    max_len = max(len(r) for r in raw_rows)
    headers = EPP_TOWARY_HEADERS[:max_len]
    if max_len > len(headers):
        headers = headers + [f"Kolumna_{i + 1}" for i in range(len(headers), max_len)]
    rows = [{headers[i]: (r[i].strip() if i < len(r) else "") for i in range(len(headers))} for r in raw_rows]
    return ParsedSource("catalog", "epp", "InsERT Subiekt GT (EDI++ .epp)", ",", headers, rows, [])


def parse_csv(text: str, delimiter: str | None = None) -> ParsedSource:
    delimiter = delimiter or detect_delimiter(text)
    raw_rows = [row for row in csv.reader(io.StringIO(text), delimiter=delimiter)]
    rows = [r for r in raw_rows if any(c.strip() for c in r)]
    if not rows:
        raise ImportFormatError("Plik jest pusty")
    widest = max(len([c for c in r if c.strip()]) for r in rows)
    header_index = 0
    for i, r in enumerate(rows):
        filled = [c for c in r if c.strip()]
        textual = [c for c in filled if parse_number(c) is None]
        if len(filled) >= max(2, widest * 0.6) and len(textual) >= len(filled) * 0.7:
            header_index = i
            break
    warnings = []
    if header_index:
        warnings.append(f"Pominięto {header_index} {plural(header_index, 'wiersz', 'wiersze', 'wierszy')} nad tabelą")
    headers = _dedupe_headers(rows[header_index])
    data = []
    footers = 0
    for r in rows[header_index + 1:]:
        if _is_footer(r):
            footers += 1
            continue
        if len([c for c in r if c.strip()]) < 2:
            continue
        data.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(headers)})
    if footers:
        warnings.append(f"Pominięto {footers} {plural(footers, 'wiersz', 'wiersze', 'wierszy')} podsumowania")
    kind, system = _detect_tabular_kind(headers)
    return ParsedSource(kind, "csv", system, delimiter, headers, data, warnings)


def _flatten(value, prefix: str = "") -> dict:
    flat = {}
    if isinstance(value, dict):
        for key, inner in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            flat.update(_flatten(inner, path))
    elif isinstance(value, list):
        if all(not isinstance(v, (dict, list)) for v in value):
            flat[prefix] = value[0] if len(value) == 1 else ", ".join(str(v) for v in value)
        elif value and isinstance(value[0], dict):
            flat.update(_flatten(value[0], prefix))
    else:
        flat[prefix] = value
    return flat


def _find_records(node) -> list[dict] | None:
    if isinstance(node, list) and node and all(isinstance(v, dict) for v in node):
        return node
    best = None
    children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else []
    for child in children:
        found = _find_records(child)
        if found and (best is None or len(found) > len(best)):
            best = found
    return best


def parse_json(text: str) -> ParsedSource:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        lines = [line for line in text.splitlines() if line.strip()]
        try:
            data = [json.loads(line) for line in lines]
        except json.JSONDecodeError:
            raise ImportFormatError(f"Niepoprawny JSON: {exc.msg} (linia {exc.lineno})") from exc
    records = _find_records(data)
    if not records:
        raise ImportFormatError("Nie znaleziono listy rekordów w pliku JSON")
    rows = [_flatten(r) for r in records]
    headers: list[str] = []
    for row in rows:
        for key in row:
            if key not in headers:
                headers.append(key)
    kind, system = _detect_tabular_kind(headers, is_json=True)
    return ParsedSource(kind, "json", system, None, headers, rows, [])


def _detect_tabular_kind(headers: list[str], is_json: bool = False) -> tuple[str, str]:
    slugs = {slug(h) for h in headers}
    has_receipt = any(s in slugs for s in POS_SYNONYMS["receipt_no"])
    has_code = any(s in slugs for s in ("kod_ean", "ean", "plu", "kod_plu", "sku", "indeks"))
    has_qty = any(s in slugs for s in ("ilosc", "qty", "quantity"))
    if has_receipt and has_code and has_qty:
        return "pos_sales", "Raport kasowy POS (JSON)" if is_json else "Kasa fiskalna POS (CSV)"
    if is_json:
        return "catalog", "Subiekt / BaseLinker (JSON)"
    if any("indeks" in s or "grupa_towarowa" in s for s in slugs):
        return "catalog", "PC-Market / Insoft (CSV)"
    return "catalog", "Arkusz CSV"


def parse_ksef_fa3(text: str) -> ParsedSource:
    try:
        parsed = ksef.parse_fa3_xml(text)
    except db.InputError as exc:
        raise ImportFormatError(str(exc)) from exc
    headers = ["doc_number", "issue_date", "seller", "seller_nip", "sku", "ean", "name", "qty", "unit", "unit_price_net", "vat_rate", "gross_total"]
    rows = [
        {
            "doc_number": parsed["doc_number"],
            "issue_date": parsed["issue_date"],
            "seller": parsed["seller"]["name"],
            "seller_nip": parsed["seller"]["nip"],
            "sku": it["sku"],
            "ean": it["ean"],
            "name": it["raw_name"],
            "qty": it["qty"],
            "unit": it["unit"],
            "unit_price_net": it["unit_price_net"],
            "vat_rate": it["vat_rate"],
            "gross_total": it["gross_total"],
        }
        for it in parsed["items"]
    ]
    if not rows:
        rows = [
            {
                "doc_number": parsed["doc_number"],
                "issue_date": parsed["issue_date"],
                "seller": parsed["seller"]["name"],
                "seller_nip": parsed["seller"]["nip"],
                "sku": "",
                "ean": "",
                "name": f"Faktura {parsed['doc_number']}",
                "qty": 1,
                "unit": "szt",
                "unit_price_net": parsed["total_net"],
                "vat_rate": 23.0,
                "gross_total": parsed["total_gross"],
            }
        ]
    return ParsedSource("ksef_fa3", "xml", f"KSeF {parsed['system_code']} XML", None, headers, rows, [])


def parse_source(text: str, filename: str = "", delimiter: str | None = None) -> ParsedSource:
    stripped = text.lstrip("\ufeff \r\n\t")
    if not stripped:
        raise ImportFormatError("Plik jest pusty")
    lower_name = (filename or "").lower()
    if stripped.startswith("<") or lower_name.endswith(".xml"):
        head_lower = stripped[:2000].lower()
        if "<faktura" in head_lower and ("<podmiot1" in head_lower or "<fa>" in head_lower or "<fa " in head_lower):
            return parse_ksef_fa3(stripped)
        if "jpk" in stripped[:600].lower() or "<pz" in stripped.lower() or "<wz" in stripped.lower() or "<rw" in stripped.lower():
            return parse_jpk_mag(stripped)
        raise ImportFormatError("Nieobsługiwany format XML (oczekiwano JPK_MAG lub KSeF FA(3))")
    if lower_name.endswith(".epp") or (stripped.startswith("[INFO]") and "[NAGLOWEK]" in stripped[:1500]):
        return parse_epp(stripped)
    if stripped[:1] in ("{", "["):
        return parse_json(stripped)
    return parse_csv(stripped, delimiter)


def score_header(header: str, target: str) -> float:
    norm = slug(header)
    last = slug(header.split(".")[-1])
    parts = set(norm.split("_"))
    if parts & NEGATIVE_TOKENS.get(target, set()) and norm not in STRONG_SYNONYMS[target]:
        return 0.0
    best = 0.0
    for synonym in STRONG_SYNONYMS[target]:
        if norm == synonym:
            return 0.98
        if last == synonym:
            best = max(best, 0.95)
        syn_parts = set(synonym.split("_"))
        if len(syn_parts) > 1 and syn_parts <= parts:
            best = max(best, 0.82 + 0.1 * len(syn_parts) / len(parts))
        ratio = SequenceMatcher(None, norm, synonym).ratio()
        if ratio >= 0.84:
            best = max(best, ratio * 0.88)
    weak = parts & WEAK_TOKENS[target]
    if weak:
        best = max(best, 0.62 + 0.08 * len(weak))
    return round(best, 2)


def suggest_catalog_mapping(headers: list[str], rows: list[dict]) -> tuple[dict[str, str], dict[str, float]]:
    candidates: list[tuple[float, str, str]] = []
    for h in headers:
        for target in CANONICAL_FIELDS:
            s = score_header(h, target)
            if s >= 0.55:
                candidates.append((s, target, h))
    candidates.sort(key=lambda x: -x[0])
    mapping: dict[str, str] = {}
    confidence: dict[str, float] = {}
    used_headers: set[str] = set()
    for s, target, h in candidates:
        if target in mapping or h in used_headers:
            continue
        mapping[target] = h
        confidence[target] = s
        used_headers.add(h)
    return mapping, confidence


def suggest_pos_mapping(headers: list[str]) -> tuple[dict[str, str], dict[str, float]]:
    mapping: dict[str, str] = {}
    confidence: dict[str, float] = {}
    used: set[str] = set()
    for target, syns in POS_SYNONYMS.items():
        for h in headers:
            if h in used:
                continue
            s = slug(h)
            last = slug(h.split(".")[-1])
            if s in syns or last in syns:
                mapping[target] = h
                confidence[target] = 0.98
                used.add(h)
                break
    return mapping, confidence


def _clean_vat(value) -> float:
    if value is None:
        return 23.0
    text = str(value).strip().upper().replace("%", "")
    if not text:
        return 23.0
    ptu_val = db.ptu_to_vat(text)
    if ptu_val is not None:
        return ptu_val
    num = parse_number(text)
    if num is None or num < 0 or num > 100:
        return 23.0
    return round(num, 2)


def _clean_unit(value) -> str:
    raw = fold(value or "").strip().strip(".")
    if not raw:
        return "szt"
    return UNIT_ALIASES.get(raw, raw[:16])


def _clean_code(value) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if re.match(r"^\d+[.,]\d+[eE]\+\d+$", text):
        try:
            return str(int(round(float(text.replace(",", ".")))))
        except ValueError:
            return text
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def parse_variable_weight_ean(ean: str) -> tuple[str, str, float] | None:
    digits = re.sub(r"\D", "", ean or "")
    if len(digits) != 13:
        return None
    prefix = digits[:2]
    if prefix not in {"21", "22", "23", "24", "25", "26", "27", "28", "29"}:
        return None
    plu5 = digits[2:7].lstrip("0") or digits[2:7]
    plu4 = digits[2:6].lstrip("0") or digits[2:6]
    weight_5 = int(digits[7:12]) / 1000.0
    return plu5, plu4, round(weight_5, 3)


@dataclass
class CatalogNormalizeResult:
    rows: list[dict]
    auto_cat_count: int
    warnings: list[str]
    review_items: list[dict]
    review_count: int
    skipped_count: int
    review_resolved_count: int


def _is_valid_ean(ean: str | None) -> bool:
    cleaned = (ean or "").strip()
    if not cleaned:
        return True
    compact = re.sub(r"[\s-]+", "", cleaned)
    if not compact.isdigit() or len(compact) not in (8, 13):
        return False
    nums = [int(c) for c in compact]
    if len(nums) == 13:
        total = sum(d if i % 2 == 0 else d * 3 for i, d in enumerate(nums[:12]))
    else:
        total = sum(d * 3 if i % 2 == 0 else d for i, d in enumerate(nums[:7]))
    return nums[-1] == (10 - (total % 10)) % 10


def _is_ambiguous_name(name: str) -> bool:
    cleaned = (name or "").strip()
    if not cleaned:
        return False
    letters = sum(1 for ch in cleaned if ch.isalpha())
    digits = sum(1 for ch in cleaned if ch.isdigit())
    if letters < 3:
        return True
    if digits > 0 and digits > letters:
        return True
    words = [w for w in re.split(r"[\s/_-]+", cleaned) if w]
    alpha_words = [w for w in words if w.isalpha() and len(w) >= 3]
    return not alpha_words


def _effective_override(row_overrides: dict | None, idx: int) -> dict | None:
    if not row_overrides:
        return None
    ov = row_overrides.get(str(idx))
    if ov is None:
        ov = row_overrides.get(idx)
    if not isinstance(ov, dict) or not ov:
        return None
    if ov.get("skip"):
        return ov
    for key in ("name", "sku", "ean", "category", "sell_price", "purchase_price", "stock_qty", "unit"):
        val = ov.get(key)
        if val is not None and str(val).strip() != "":
            return ov
    return None


def _normalize_catalog_rows(
    rows: list[dict],
    mapping: dict[str, str],
    rules: list[dict],
    shop_index: dict,
    row_overrides: dict[str, dict] | None = None,
    auto_generate_sku: bool = True,
) -> CatalogNormalizeResult:
    normalized: list[dict] = []
    warnings: list[str] = []
    review_items: list[dict] = []
    review_count = 0
    auto_cat_count = 0
    seen_skus: set[str] = set()
    skipped_no_name = 0
    skipped_no_sku = 0
    skipped_by_user = 0
    review_resolved_count = 0
    auto_sku_seq = 0

    for idx, row in enumerate(rows, start=1):
        def get_field(f: str):
            col = mapping.get(f)
            return row.get(col) if col else None

        ov = _effective_override(row_overrides, idx)
        if ov is not None:
            review_resolved_count += 1
            if ov.get("skip"):
                skipped_by_user += 1
                continue

        name = str(get_field("name") or "").strip()
        sku = _clean_code(get_field("sku"))
        ean_str = _clean_code(get_field("ean"))
        plu = _clean_code(get_field("plu")) or None
        brand = str(get_field("brand") or "").strip()
        manufacturer = str(get_field("manufacturer") or "").strip()
        variant_size = str(get_field("variant_size") or "").strip()
        pack_raw = parse_number(get_field("pack_size"))
        pack_size = max(1, int(round(pack_raw))) if pack_raw and pack_raw >= 1 else 1
        raw_cat = str(get_field("category") or "").strip()
        raw_sub = str(get_field("subcategory") or "").strip()
        unit_raw = get_field("unit")
        raw_stock = parse_number(get_field("stock_qty"))
        raw_min_stock = parse_number(get_field("min_stock"))
        raw_purchase = parse_number(get_field("purchase_price"))
        raw_sell = parse_number(get_field("sell_price"))
        vat_rate = _clean_vat(get_field("vat_rate"))
        supplier_name = str(get_field("supplier_name") or "").strip()
        cat_override = ""

        if ov is not None:
            if ov.get("name") is not None and str(ov["name"]).strip():
                name = str(ov["name"]).strip()
            if ov.get("sku") is not None and str(ov["sku"]).strip():
                sku = _clean_code(ov["sku"])
            if ov.get("ean") is not None:
                ean_str = _clean_code(ov["ean"])
            if ov.get("category") is not None and str(ov["category"]).strip():
                cat_override = str(ov["category"]).strip()
            if ov.get("unit") is not None and str(ov["unit"]).strip():
                unit_raw = ov["unit"]
            if "sell_price" in ov and ov["sell_price"] is not None and str(ov["sell_price"]).strip() != "":
                parsed_sell = parse_number(ov["sell_price"])
                if parsed_sell is not None:
                    raw_sell = parsed_sell
            if "purchase_price" in ov and ov["purchase_price"] is not None and str(ov["purchase_price"]).strip() != "":
                parsed_buy = parse_number(ov["purchase_price"])
                if parsed_buy is not None:
                    raw_purchase = parsed_buy
            if "stock_qty" in ov and ov["stock_qty"] is not None and str(ov["stock_qty"]).strip() != "":
                parsed_stock = parse_number(ov["stock_qty"])
                if parsed_stock is not None:
                    raw_stock = parsed_stock

        if cat_override:
            final_cat = cat_override
            final_sub = raw_sub
        else:
            cat_res = categorizer.categorize_text(
                name,
                brand=brand,
                manufacturer=manufacturer,
                raw_category=raw_cat,
                rules=rules,
                shop_index=shop_index,
            )
            final_cat = cat_res.category
            final_sub = raw_sub or cat_res.subcategory
            if name and cat_res.method in ("rules", "taxonomy", "similarity") and (
                categorizer.is_uncategorized(raw_cat) or fold(raw_cat) != fold(final_cat)
            ):
                auto_cat_count += 1

        unit = _clean_unit(unit_raw)
        stock_qty = max(0.0, round(float(raw_stock), 3)) if raw_stock is not None else 0.0
        min_stock = max(0.0, round(float(raw_min_stock), 3)) if raw_min_stock is not None else 0.0
        purchase_price = max(0.0, round(float(raw_purchase), 2)) if raw_purchase is not None else 0.0
        sell_price = max(0.0, round(float(raw_sell), 2)) if raw_sell is not None else 0.0

        issues: list[str] = []
        if not name:
            issues.append("missing_name")
        elif _is_ambiguous_name(name):
            issues.append("ambiguous_name")
        if not sku and not ean_str:
            issues.append("missing_sku")
        if categorizer.is_uncategorized(final_cat):
            issues.append("unknown_category")
        if raw_sell is None or raw_sell <= 0:
            issues.append("missing_price")
        if raw_stock is not None and raw_stock < 0:
            issues.append("negative_stock")
        if ean_str and not _is_valid_ean(ean_str):
            issues.append("invalid_ean")

        if issues:
            review_count += 1
            suggested_sku = ""
            if "missing_sku" in issues:
                auto_sku_seq += 1
                suggested_sku = f"AUTO-{auto_sku_seq:04d}"
            suggested_category = "" if categorizer.is_uncategorized(final_cat) else final_cat
            if len(review_items) < MAX_REVIEW_ITEMS:
                review_items.append(
                    {
                        "row_index": idx,
                        "raw_name": name,
                        "sku": sku,
                        "ean": ean_str,
                        "category": final_cat,
                        "stock_qty": stock_qty if raw_stock is not None else None,
                        "sell_price": round(float(raw_sell), 2) if raw_sell is not None else None,
                        "purchase_price": round(float(raw_purchase), 2) if raw_purchase is not None else None,
                        "unit": unit,
                        "issues": issues,
                        "suggested_sku": suggested_sku,
                        "suggested_category": suggested_category,
                    }
                )

        if not name:
            skipped_no_name += 1
            continue

        ean = ean_str or None
        sku_generated = False
        if not sku:
            if ean:
                sku = ean
            elif auto_generate_sku:
                sku = f"IMP-{idx:05d}"
                sku_generated = True
            else:
                skipped_no_sku += 1
                continue

        base_sku = sku
        suffix = 2
        while sku in seen_skus:
            sku = f"{base_sku}-{suffix}"
            suffix += 1
        seen_skus.add(sku)

        normalized.append(
            {
                "sku": sku,
                "sku_generated": sku_generated,
                "ean": ean,
                "plu": plu,
                "name": name,
                "brand": brand,
                "manufacturer": manufacturer,
                "variant_size": variant_size,
                "pack_size": pack_size,
                "category": final_cat,
                "subcategory": final_sub,
                "unit": unit,
                "stock_qty": stock_qty,
                "min_stock": min_stock,
                "purchase_price": purchase_price,
                "sell_price": sell_price,
                "vat_rate": vat_rate,
                "ptu_letter": db.vat_to_ptu(vat_rate),
                "supplier_name": supplier_name,
            }
        )

    if skipped_no_name:
        warnings.append(f"Pominięto {skipped_no_name} {plural(skipped_no_name, 'wiersz', 'wiersze', 'wierszy')} bez nazwy produktu")
    if skipped_no_sku:
        warnings.append(f"Pominięto {skipped_no_sku} {plural(skipped_no_sku, 'wiersz', 'wiersze', 'wierszy')} bez SKU i kodu EAN")
    if skipped_by_user:
        warnings.append(f"Pominięto ręcznie {skipped_by_user} {plural(skipped_by_user, 'wiersz', 'wiersze', 'wierszy')}")

    return CatalogNormalizeResult(
        rows=normalized,
        auto_cat_count=auto_cat_count,
        warnings=warnings,
        review_items=review_items,
        review_count=review_count,
        skipped_count=skipped_no_name + skipped_no_sku + skipped_by_user,
        review_resolved_count=review_resolved_count,
    )


def _normalize_pos_rows(rows: list[dict], mapping: dict[str, str]) -> tuple[list[dict], list[str]]:
    normalized: list[dict] = []
    warnings: list[str] = []
    var_weight_count = 0
    for row in rows:
        def get_f(f: str):
            col = mapping.get(f)
            return row.get(col) if col else None

        receipt_no = str(get_f("receipt_no") or "").strip()
        if not receipt_no:
            continue
        ean = _clean_code(get_f("ean"))
        plu = _clean_code(get_f("plu"))
        sku = _clean_code(get_f("sku"))
        name = str(get_f("name") or "").strip()
        qty = parse_number(get_f("qty"))
        vw = parse_variable_weight_ean(ean) if ean else None
        is_variable_weight = False
        if vw is not None:
            is_variable_weight = True
            var_weight_count += 1
            plu5, plu4, embedded_weight = vw
            if not plu:
                plu = plu5
            if qty is None or qty <= 0:
                qty = embedded_weight
        qty_val = round(float(qty if qty and qty > 0 else 1.0), 3)
        price_val = round(float(parse_number(get_f("unit_price")) or 0.0), 2)
        raw_pay = fold(get_f("payment_method") or "card").strip()
        payment_method = PAYMENT_ALIASES.get(raw_pay, "card")
        eparagon_kid = str(get_f("eparagon_kid") or "").strip()
        raw_fmt = fold(get_f("receipt_format") or "").strip()
        if eparagon_kid or raw_fmt in ("e_paragon", "eparagon", "e-paragon", "elektroniczny", "tak", "true", "1", "yes"):
            receipt_format = "e_paragon"
        else:
            receipt_format = "paper"
        sold_at_raw = str(get_f("sold_at") or "").strip()
        sold_at = _parse_timestamp(sold_at_raw)
        normalized.append(
            {
                "receipt_no": receipt_no,
                "sold_at": sold_at,
                "register_code": str(get_f("register_code") or "").strip().upper(),
                "cashier_name": str(get_f("cashier_name") or "").strip(),
                "payment_method": payment_method,
                "receipt_format": receipt_format,
                "eparagon_kid": eparagon_kid,
                "ean": ean,
                "plu": plu,
                "sku": sku,
                "name": name,
                "qty": qty_val,
                "unit_price": price_val,
                "ptu_letter": str(get_f("ptu_letter") or "").strip().upper(),
                "variable_weight": is_variable_weight,
            }
        )
    if var_weight_count:
        warnings.append(f"Wykryto {var_weight_count} {plural(var_weight_count, 'pozycję', 'pozycje', 'pozycji')} z wagowym kodem EAN (21-29)")
    return normalized, warnings


def _parse_timestamp(raw: str) -> str:
    if not raw:
        return db.now_iso()
    cleaned = raw.strip().replace("T", " ").replace("/", "-")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M:%S", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, fmt).isoformat(timespec="seconds")
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).replace(tzinfo=None).isoformat(timespec="seconds")
    except ValueError:
        return db.now_iso()


def preview(
    conn: sqlite3.Connection,
    raw_text: str,
    filename: str = "import.csv",
    encoding: str = "utf-8",
    delimiter: str | None = None,
) -> dict:
    parsed = parse_source(raw_text, filename=filename, delimiter=delimiter)
    shop_id = db.active_shop_id(conn)
    warnings = list(parsed.warnings)
    auto_cat_count = 0
    review_items: list[dict] = []
    review_count = 0

    if parsed.import_kind == "catalog":
        mapping, confidence = suggest_catalog_mapping(parsed.headers, parsed.rows)
        rules = categorizer.load_shop_rules(conn, shop_id)
        shop_index = categorizer.build_shop_token_index(conn, shop_id)
        norm = _normalize_catalog_rows(parsed.rows, mapping, rules, shop_index)
        normalized = norm.rows
        auto_cat_count = norm.auto_cat_count
        review_items = norm.review_items
        review_count = norm.review_count
        warnings.extend(norm.warnings)
    elif parsed.import_kind == "pos_sales":
        mapping, confidence = suggest_pos_mapping(parsed.headers)
        normalized, norm_warnings = _normalize_pos_rows(parsed.rows, mapping)
        warnings.extend(norm_warnings)
    else:
        mapping = {h: h for h in parsed.headers}
        confidence = {h: 1.0 for h in parsed.headers}
        normalized = parsed.rows

    return {
        "import_kind": parsed.import_kind,
        "detected_format": parsed.detected_format,
        "detected_system": parsed.detected_system,
        "detected_encoding": encoding,
        "detected_delimiter": parsed.detected_delimiter,
        "headers": parsed.headers,
        "suggested_mapping": mapping,
        "confidence": confidence,
        "auto_categorized_count": auto_cat_count,
        "sample_rows": parsed.rows[:MAX_SAMPLE_ROWS],
        "normalized_rows": normalized[:MAX_SAMPLE_ROWS],
        "row_count": len(normalized),
        "review_items": review_items,
        "review_count": review_count,
        "warnings": warnings,
        "raw_text": raw_text,
        "filename": filename,
    }


def list_profiles(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT * FROM import_profiles ORDER BY created_at DESC, id DESC").fetchall()
    return {
        "items": [
            {
                "id": r["id"],
                "name": r["name"],
                "source_system": r["source_system"],
                "import_kind": r["import_kind"],
                "delimiter": r["delimiter"],
                "encoding": r["encoding"],
                "mapping": json.loads(r["mapping_json"] or "{}"),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    }


def _save_profile(conn: sqlite3.Connection, name: str, source_system: str, import_kind: str, delimiter: str | None, encoding: str | None, mapping: dict) -> None:
    conn.execute(
        "INSERT INTO import_profiles (name, source_system, import_kind, delimiter, encoding, mapping_json, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(name) DO UPDATE SET source_system = excluded.source_system, import_kind = excluded.import_kind, "
        "delimiter = excluded.delimiter, encoding = excluded.encoding, mapping_json = excluded.mapping_json",
        (name.strip(), source_system, import_kind, delimiter, encoding, json.dumps(mapping, ensure_ascii=False), db.now_iso()),
    )


def _build_product_lookup(conn: sqlite3.Connection, shop_id: int) -> tuple[dict, dict, dict, dict]:
    rows = conn.execute(
        "SELECT id, sku, ean, plu, name, unit, purchase_price, sell_price, stock_qty FROM products WHERE shop_id = ? AND active = 1",
        (shop_id,),
    ).fetchall()
    by_ean: dict[str, sqlite3.Row] = {}
    by_plu: dict[str, sqlite3.Row] = {}
    by_sku: dict[str, sqlite3.Row] = {}
    by_name: dict[str, sqlite3.Row] = {}
    for r in rows:
        if r["ean"]:
            by_ean[str(r["ean"]).strip()] = r
        if r["plu"]:
            p = str(r["plu"]).strip()
            by_plu[p] = r
            by_plu[p.lstrip("0") or p] = r
        if r["sku"]:
            by_sku[str(r["sku"]).strip().upper()] = r
        by_name[fold(r["name"]).strip()] = r
    return by_ean, by_plu, by_sku, by_name


def _match_pos_product(line: dict, by_ean: dict, by_plu: dict, by_sku: dict, by_name: dict) -> tuple[sqlite3.Row | None, float]:
    ean = line.get("ean") or ""
    plu = line.get("plu") or ""
    sku = (line.get("sku") or "").upper()
    qty = float(line.get("qty") or 1.0)

    if ean and ean in by_ean:
        return by_ean[ean], qty

    vw = parse_variable_weight_ean(ean) if ean else None
    if vw is not None:
        plu5, plu4, embedded_weight = vw
        for candidate in (plu5, plu5.zfill(4), plu4, plu4.zfill(4), ean[2:7], ean[2:6]):
            if candidate in by_plu:
                prod = by_plu[candidate]
                use_qty = qty if qty > 0 else embedded_weight
                if prod["unit"] == "kg" and abs(use_qty - 1.0) < 1e-6 and embedded_weight > 0:
                    use_qty = embedded_weight
                return prod, round(use_qty, 3)

    if plu:
        for candidate in (plu, plu.lstrip("0") or plu, plu.zfill(4)):
            if candidate in by_plu:
                return by_plu[candidate], qty

    if sku and sku in by_sku:
        return by_sku[sku], qty

    fname = fold(line.get("name") or "").strip()
    if fname and fname in by_name:
        return by_name[fname], qty
    return None, qty


def _commit_catalog(
    conn: sqlite3.Connection,
    parsed: ParsedSource,
    mapping: dict[str, str],
    mode: str,
    shop_name: str | None,
    save_profile_name: str | None,
    encoding: str | None,
    target_shop_id: int | None = None,
    row_overrides: dict[str, dict] | None = None,
    auto_generate_sku: bool = True,
) -> dict:
    if mode == "new_shop":
        name = (shop_name or "Nowy sklep").strip()
        code = db.unique_shop_code(conn, slug(name) or "import")
        with db.transaction(conn):
            shop_id = db.create_shop(conn, code, name, "custom", f"Zaimportowano z {parsed.detected_system}")
            db.set_active_shop(conn, shop_id)
    elif target_shop_id is not None:
        db.get_shop(conn, target_shop_id)
        shop_id = int(target_shop_id)
    else:
        shop_id = db.active_shop_id(conn)

    rules = categorizer.load_shop_rules(conn, shop_id)
    shop_index = categorizer.build_shop_token_index(conn, shop_id)
    norm = _normalize_catalog_rows(
        parsed.rows,
        mapping,
        rules,
        shop_index,
        row_overrides=row_overrides,
        auto_generate_sku=auto_generate_sku,
    )
    normalized = norm.rows
    auto_cat_count = norm.auto_cat_count
    warnings = list(parsed.warnings) + norm.warnings

    imported = 0
    updated = 0
    skipped = norm.skipped_count
    stamp = db.now_iso()

    with db.transaction(conn):
        if save_profile_name and save_profile_name.strip():
            _save_profile(conn, save_profile_name, parsed.detected_system, "catalog", parsed.detected_delimiter, encoding, mapping)

        sup_rows = conn.execute("SELECT id, name FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
        sup_map = {fold(r["name"]): r["id"] for r in sup_rows}
        existing_rows = conn.execute("SELECT id, sku, stock_qty FROM products WHERE shop_id = ?", (shop_id,)).fetchall()
        existing_map = {r["sku"]: (r["id"], float(r["stock_qty"])) for r in existing_rows}
        used_skus = set(existing_map.keys())
        auto_seq = 1

        for item in normalized:
            supplier_id = None
            if item["supplier_name"]:
                skey = fold(item["supplier_name"])
                if skey not in sup_map:
                    cur = conn.execute(
                        "INSERT INTO suppliers (shop_id, name, lead_time_days, min_order_pln, payment_terms_days) VALUES (?, ?, 3, 0, 14)",
                        (shop_id, item["supplier_name"]),
                    )
                    sup_map[skey] = cur.lastrowid
                supplier_id = sup_map[skey]

            if item.get("sku_generated"):
                candidate = item["sku"]
                while candidate in used_skus:
                    candidate = f"IMP-{auto_seq:05d}"
                    auto_seq += 1
                item["sku"] = candidate
                used_skus.add(candidate)

            if not item.get("sku_generated") and item["sku"] in existing_map:
                pid, old_stock = existing_map[item["sku"]]
                conn.execute(
                    "UPDATE products SET ean = COALESCE(?, ean), plu = COALESCE(?, plu), name = ?, "
                    "brand = CASE WHEN ? != '' THEN ? ELSE brand END, "
                    "manufacturer = CASE WHEN ? != '' THEN ? ELSE manufacturer END, "
                    "variant_size = CASE WHEN ? != '' THEN ? ELSE variant_size END, "
                    "pack_size = ?, category = ?, subcategory = CASE WHEN ? != '' THEN ? ELSE subcategory END, "
                    "unit = ?, purchase_price = ?, sell_price = ?, vat_rate = ?, ptu_letter = ?, "
                    "stock_qty = ?, min_stock = ?, supplier_id = COALESCE(?, supplier_id), active = 1, updated_at = ? "
                    "WHERE id = ?",
                    (
                        item["ean"],
                        item["plu"],
                        item["name"],
                        item["brand"],
                        item["brand"],
                        item["manufacturer"],
                        item["manufacturer"],
                        item["variant_size"],
                        item["variant_size"],
                        item["pack_size"],
                        item["category"],
                        item["subcategory"],
                        item["subcategory"],
                        item["unit"],
                        item["purchase_price"],
                        item["sell_price"],
                        item["vat_rate"],
                        item["ptu_letter"],
                        item["stock_qty"],
                        item["min_stock"],
                        supplier_id,
                        stamp,
                        pid,
                    ),
                )
                if supplier_id is not None:
                    db._sync_primary_supplier_in_tx(conn, shop_id, pid, supplier_id, None, item["purchase_price"])
                delta = round(item["stock_qty"] - old_stock, 3)
                if abs(delta) > 1e-9:
                    db.log_movement(conn, shop_id, pid, delta, "Import katalogu", "import", None, stamp)
                updated += 1
            else:
                cur = conn.execute(
                    "INSERT INTO products ("
                    "shop_id, sku, ean, plu, name, brand, manufacturer, variant_size, pack_size, "
                    "category, subcategory, unit, purchase_price, sell_price, vat_rate, ptu_letter, "
                    "stock_qty, min_stock, supplier_id, active, created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                    (
                        shop_id,
                        item["sku"],
                        item["ean"],
                        item["plu"],
                        item["name"],
                        item["brand"],
                        item["manufacturer"],
                        item["variant_size"],
                        item["pack_size"],
                        item["category"],
                        item["subcategory"],
                        item["unit"],
                        item["purchase_price"],
                        item["sell_price"],
                        item["vat_rate"],
                        item["ptu_letter"],
                        item["stock_qty"],
                        item["min_stock"],
                        supplier_id,
                        stamp,
                        stamp,
                    ),
                )
                pid = cur.lastrowid
                existing_map[item["sku"]] = (pid, item["stock_qty"])
                if supplier_id is not None:
                    db._sync_primary_supplier_in_tx(conn, shop_id, pid, supplier_id, None, item["purchase_price"])
                if item["stock_qty"] > 0:
                    db.log_movement(conn, shop_id, pid, item["stock_qty"], "Import katalogu", "import", None, stamp)
                imported += 1

        for cat_name in sorted({it["category"] for it in normalized if it.get("category")}):
            db.ensure_category(conn, shop_id, cat_name)

        db.enqueue_event(
            conn,
            shop_id,
            "import.committed",
            f"Import katalogu ({parsed.detected_system}): +{imported} nowych, {updated} zaktualizowanych",
            {"import_kind": "catalog", "imported_count": imported, "updated_count": updated, "auto_categorized_count": auto_cat_count},
        )

    return {
        "import_kind": "catalog",
        "imported_count": imported,
        "updated_count": updated,
        "skipped_count": max(0, skipped),
        "auto_categorized_count": auto_cat_count,
        "review_resolved_count": norm.review_resolved_count,
        "warnings": warnings,
        "shop_id": shop_id,
    }


def _commit_pos_sales(
    conn: sqlite3.Connection,
    parsed: ParsedSource,
    mapping: dict[str, str],
    register_id: int | None,
    save_profile_name: str | None,
    encoding: str | None,
    target_shop_id: int | None = None,
) -> dict:
    if target_shop_id is not None:
        db.get_shop(conn, target_shop_id)
        shop_id = int(target_shop_id)
    else:
        shop_id = db.active_shop_id(conn)
    normalized, norm_warnings = _normalize_pos_rows(parsed.rows, mapping)
    warnings = list(parsed.warnings) + norm_warnings
    by_ean, by_plu, by_sku, by_name = _build_product_lookup(conn, shop_id)

    reg_rows = conn.execute("SELECT id, code FROM pos_registers WHERE shop_id = ?", (shop_id,)).fetchall()
    reg_by_code = {r["code"].upper(): r["id"] for r in reg_rows}

    grouped: dict[str, list[dict]] = defaultdict(list)
    for line in normalized:
        grouped[line["receipt_no"]].append(line)

    receipts_imported = 0
    lines_matched = 0
    unmatched_codes: list[dict] = []
    stock_anomalies: list[dict] = []
    total_pln = 0.0

    with db.transaction(conn):
        if save_profile_name and save_profile_name.strip():
            _save_profile(conn, save_profile_name, parsed.detected_system, "pos_sales", parsed.detected_delimiter, encoding, mapping)

        for receipt_no, lines in grouped.items():
            matched_items: list[dict] = []
            for line in lines:
                prod, use_qty = _match_pos_product(line, by_ean, by_plu, by_sku, by_name)
                if prod is None:
                    unmatched_codes.append(
                        {
                            "receipt_no": receipt_no,
                            "ean": line["ean"],
                            "plu": line["plu"],
                            "name": line["name"],
                            "qty": line["qty"],
                        }
                    )
                    continue
                unit_price = line["unit_price"] if line["unit_price"] > 0 else float(prod["sell_price"])
                matched_items.append({"product_id": prod["id"], "qty": use_qty, "unit_price": unit_price})
                lines_matched += 1
                total_pln += use_qty * unit_price

            if not matched_items:
                continue
            head = lines[0]
            reg_id = register_id or reg_by_code.get(head["register_code"])
            fiscal_no = f"FISC-{receipt_no}"
            existing_sale = conn.execute(
                "SELECT id FROM sales WHERE shop_id = ? AND (receipt_no = ? OR fiscal_number = ?) LIMIT 1",
                (shop_id, receipt_no, fiscal_no),
            ).fetchone()
            if existing_sale is not None:
                continue
            _, anomalies = db.create_sale(
                conn,
                shop_id,
                matched_items,
                payment_method=head["payment_method"],
                sold_at=head["sold_at"],
                register_id=reg_id,
                fiscal_number=fiscal_no,
                cashier_name=head["cashier_name"],
                source="pos_import",
                receipt_no=receipt_no,
                allow_clamp=True,
                receipt_format=head.get("receipt_format", "paper"),
                eparagon_kid=head.get("eparagon_kid", ""),
            )
            stock_anomalies.extend(anomalies)
            receipts_imported += 1

        if unmatched_codes:
            warnings.append(f"Nie dopasowano {len(unmatched_codes)} {plural(len(unmatched_codes), 'pozycji', 'pozycji', 'pozycji')} z raportu kasowego")
        if stock_anomalies:
            warnings.append(f"Wykryto {len(stock_anomalies)} {plural(len(stock_anomalies), 'rozbieżność', 'rozbieżności', 'rozbieżności')} stanów magazynowych")

        db.enqueue_event(
            conn,
            shop_id,
            "import.committed",
            f"Import raportu POS: {receipts_imported} paragonów, {round(total_pln, 2):.2f} zł",
            {
                "import_kind": "pos_sales",
                "receipts_imported": receipts_imported,
                "lines_matched": lines_matched,
                "unmatched_count": len(unmatched_codes),
                "anomalies_count": len(stock_anomalies),
            },
        )

    return {
        "import_kind": "pos_sales",
        "receipts_imported": receipts_imported,
        "lines_matched": lines_matched,
        "unmatched_codes": unmatched_codes,
        "stock_anomalies": stock_anomalies,
        "total_pln": round(total_pln, 2),
        "warnings": warnings,
    }


def _commit_jpk_mag(conn: sqlite3.Connection, parsed: ParsedSource, target_shop_id: int | None = None) -> dict:
    if target_shop_id is not None:
        db.get_shop(conn, target_shop_id)
        shop_id = int(target_shop_id)
    else:
        shop_id = db.active_shop_id(conn)
    by_ean, by_plu, by_sku, by_name = _build_product_lookup(conn, shop_id)
    sup_rows = conn.execute("SELECT id, name FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
    sup_by_name = {fold(r["name"]): r["id"] for r in sup_rows}

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in parsed.rows:
        grouped[(row["doc_type"], row["doc_number"] or "DOC")].append(row)

    pz_imported = 0
    wz_imported = 0
    rw_imported = 0
    lines_matched = 0
    warnings: list[str] = list(parsed.warnings)

    with db.transaction(conn):
        for (doc_type, doc_number), lines in grouped.items():
            matched: list[tuple[sqlite3.Row, float, float]] = []
            for line in lines:
                sku_key = (line.get("sku") or "").strip().upper()
                name_key = fold(line.get("name") or "").strip()
                prod = by_sku.get(sku_key) or by_ean.get(sku_key) or by_name.get(name_key)
                if prod is None:
                    warnings.append(f"JPK_MAG {doc_type} {doc_number}: nie znaleziono SKU {line.get('sku') or line.get('name')}")
                    continue
                qty = round(float(parse_number(line.get("qty")) or 0.0), 3)
                if qty <= 0:
                    continue
                price = round(float(parse_number(line.get("unit_price")) or prod["purchase_price"]), 2)
                matched.append((prod, qty, price))
                lines_matched += 1

            if not matched:
                continue
            head = lines[0]
            doc_date = head.get("doc_date") or db.today().isoformat()
            stamp = f"{doc_date[:10]}T12:00:00" if len(doc_date) >= 10 else db.now_iso()

            if doc_type == "PZ":
                sup_id = sup_by_name.get(fold(head.get("counterparty") or ""))
                db.create_receipt(
                    conn,
                    shop_id,
                    [{"product_id": p["id"], "qty": q, "unit_cost": pr} for p, q, pr in matched],
                    supplier_id=sup_id,
                    doc_number=doc_number,
                    notes=f"Import JPK_MAG PZ ({head.get('counterparty') or 'dostawa'})",
                    received_at=stamp,
                )
                pz_imported += 1
            elif doc_type == "WZ":
                db.create_sale(
                    conn,
                    shop_id,
                    [{"product_id": p["id"], "qty": q, "unit_price": float(p["sell_price"]) or pr} for p, q, pr in matched],
                    payment_method="transfer",
                    sold_at=stamp,
                    source="jpk_mag",
                    receipt_no=doc_number,
                    allow_clamp=True,
                )
                wz_imported += 1
            elif doc_type == "RW":
                for p, q, _ in matched:
                    cur_row = db.product_row(conn, shop_id, p["id"])
                    avail = float(cur_row["stock_qty"])
                    deduct = min(avail, q)
                    if deduct > 1e-9:
                        db.adjust_stock(conn, shop_id, p["id"], delta=-deduct, reason=f"JPK_MAG RW {doc_number}")
                rw_imported += 1

        db.enqueue_event(
            conn,
            shop_id,
            "import.committed",
            f"Import JPK_MAG: PZ={pz_imported}, WZ={wz_imported}, RW={rw_imported} ({lines_matched} poz.)",
            {"import_kind": "jpk_mag", "pz_imported": pz_imported, "wz_imported": wz_imported, "rw_imported": rw_imported},
        )

    return {
        "import_kind": "jpk_mag",
        "pz_imported": pz_imported,
        "wz_imported": wz_imported,
        "rw_imported": rw_imported,
        "lines_matched": lines_matched,
        "warnings": warnings,
    }


def commit(
    conn: sqlite3.Connection,
    raw_text: str,
    filename: str = "import.csv",
    import_kind: str | None = None,
    mapping: dict[str, str] | None = None,
    mode: str = "merge",
    delimiter: str | None = None,
    shop_name: str | None = None,
    register_id: int | None = None,
    save_profile_name: str | None = None,
    encoding: str | None = None,
    shop_id: int | None = None,
    row_overrides: dict[str, dict] | None = None,
    auto_generate_sku: bool = True,
) -> dict:
    parsed = parse_source(raw_text, filename=filename, delimiter=delimiter)
    kind = import_kind or parsed.import_kind
    if kind == "ksef_fa3":
        if shop_id is not None:
            db.get_shop(conn, shop_id)
            target_shop = int(shop_id)
        else:
            target_shop = db.active_shop_id(conn)
        res = ksef.import_fa3_to_db(conn, target_shop, raw_text, doc_type="purchase")
        return {
            "import_kind": "ksef_fa3",
            "duplicate": res["duplicate"],
            "invoice": res["invoice"],
            "matched_items": res["matched_items"],
            "total_items": res["total_items"],
            "warnings": [],
            "shop_id": target_shop,
        }
    if kind == "jpk_mag":
        return _commit_jpk_mag(conn, parsed, target_shop_id=shop_id)
    if kind == "pos_sales":
        use_map = mapping or suggest_pos_mapping(parsed.headers)[0]
        return _commit_pos_sales(conn, parsed, use_map, register_id, save_profile_name, encoding, target_shop_id=shop_id)
    use_map = mapping or suggest_catalog_mapping(parsed.headers, parsed.rows)[0]
    return _commit_catalog(
        conn,
        parsed,
        use_map,
        mode,
        shop_name,
        save_profile_name,
        encoding,
        target_shop_id=shop_id,
        row_overrides=row_overrides,
        auto_generate_sku=auto_generate_sku,
    )
