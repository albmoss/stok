import re
import sqlite3
from datetime import date, timedelta
from difflib import SequenceMatcher

from . import db, llm_providers
from .config import Settings, get_settings
from .textutil import fold, parse_number, token_similarity, tokens

MAX_SCAN_BYTES = 10 * 1024 * 1024
VALID_DOC_KINDS = ("auto", "invoice", "receipt", "order")
VALID_EXTRACTED_KINDS = ("invoice", "receipt", "order")
VALID_DOC_TYPES = ("purchase", "sale", "return")
VALID_VAT_RATES = (0.0, 5.0, 8.0, 23.0)

ALLOWED_MIME_TYPES = {
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/png": "image/png",
    "image/webp": "image/webp",
    "application/pdf": "application/pdf",
}

EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}

PAYMENT_MAP = {
    "transfer": "transfer",
    "przelew": "transfer",
    "bank": "transfer",
    "card": "card",
    "karta": "card",
    "cash": "cash",
    "gotowka": "cash",
    "blik": "blik",
}

KEYLESS_MESSAGE = (
    "Tryb bez klucza. Wpisz dane ręcznie albo dodaj klucz API w Ustawieniach "
    "(Gemini, Anthropic, OpenAI lub własny)."
)


def _digits_only(value: str | None) -> str:
    return re.sub(r"\D+", "", str(value or ""))


def _parse_doc_date(value: str | None) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    iso_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw)
    if iso_match:
        try:
            return date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))).isoformat()
        except ValueError:
            return ""
    pl_match = re.match(r"^(\d{1,2})[./-](\d{1,2})[./-](\d{4})", raw)
    if pl_match:
        try:
            return date(int(pl_match.group(3)), int(pl_match.group(2)), int(pl_match.group(1))).isoformat()
        except ValueError:
            return ""
    return ""


def detect_mime_type(filename: str, content_type: str | None, data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"%PDF"):
        return "application/pdf"

    ct = (content_type or "").split(";")[0].strip().lower()
    if ct in ALLOWED_MIME_TYPES:
        return ALLOWED_MIME_TYPES[ct]

    lower_name = (filename or "").strip().lower()
    for ext, mime in EXT_TO_MIME.items():
        if lower_name.endswith(ext):
            return mime

    raise db.InputError("Obsługiwane formaty dokumentów to JPG, PNG, WebP oraz PDF")


def _build_scan_prompt(doc_kind: str) -> str:
    kind_hint = (
        "Determine doc_kind automatically: invoice, receipt, or order."
        if doc_kind == "auto"
        else f"Expected doc_kind is '{doc_kind}' (use 'invoice', 'receipt', or 'order')."
    )
    return (
        "Extract structured Polish retail document data from this image or PDF. "
        f"{kind_hint} "
        "Return ONLY one valid JSON object with exact keys:\n"
        "{\n"
        '  "doc_kind": "invoice" | "receipt" | "order",\n'
        '  "doc_type": "purchase" | "sale" | "return",\n'
        '  "doc_number": "string",\n'
        '  "counterparty": "string (seller or supplier name)",\n'
        '  "counterparty_nip": "10 digits or empty string",\n'
        '  "issue_date": "YYYY-MM-DD",\n'
        '  "due_date": "YYYY-MM-DD or empty string",\n'
        '  "payment_method": "transfer" | "card" | "cash" | "blik",\n'
        '  "items": [\n'
        "    {\n"
        '      "raw_name": "exact line item product name",\n'
        '      "ean": "EAN barcode digits or empty string",\n'
        '      "qty": 1.0,\n'
        '      "unit": "szt" | "kg" | "l" | "opak",\n'
        '      "unit_price_net": 0.0,\n'
        '      "vat_rate": 23.0\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Use numeric values with dot decimals. Polish VAT rates are 0, 5, 8, or 23."
    )


def _match_supplier(
    suppliers: list[dict],
    counterparty: str,
    counterparty_nip: str,
) -> tuple[int | None, str]:
    clean_nip = _digits_only(counterparty_nip)
    if clean_nip:
        for sup in suppliers:
            if _digits_only(sup.get("nip")) == clean_nip:
                return int(sup["id"]), sup["name"]

    folded_cp = fold(counterparty).strip()
    if not folded_cp:
        return None, ""

    for sup in suppliers:
        sup_folded = fold(sup["name"]).strip()
        if sup_folded and (sup_folded == folded_cp or sup_folded in folded_cp or folded_cp in sup_folded):
            return int(sup["id"]), sup["name"]

    cp_toks = [t for t in tokens(folded_cp) if len(t) >= 2]
    if not cp_toks:
        return None, ""

    best_id: int | None = None
    best_name = ""
    best_score = 0.0
    for sup in suppliers:
        sup_folded = fold(sup["name"]).strip()
        sup_toks = [t for t in tokens(sup_folded) if len(t) >= 2]
        if not sup_toks:
            continue
        q_scores = [max(token_similarity(q, st) for st in sup_toks) for q in cp_toks]
        s_scores = [max(token_similarity(st, q) for q in cp_toks) for st in sup_toks]
        seq = SequenceMatcher(None, folded_cp, sup_folded).ratio()
        score = 0.45 * (sum(q_scores) / len(q_scores)) + 0.35 * (sum(s_scores) / len(s_scores)) + 0.2 * seq
        if score > best_score:
            best_score = score
            best_id = int(sup["id"])
            best_name = sup["name"]

    if best_score >= 0.55 and best_id is not None:
        return best_id, best_name
    return None, ""


def _prepare_product_index(products: list[dict]) -> tuple[dict[str, dict], dict[str, dict], list[dict]]:
    by_ean: dict[str, dict] = {}
    by_sku: dict[str, dict] = {}
    prepared: list[dict] = []
    for p in products:
        ean = _digits_only(p.get("ean"))
        if ean:
            by_ean[ean] = p
        sku = fold(p.get("sku")).strip()
        if sku:
            by_sku[sku] = p
        folded_name = fold(p.get("name")).strip()
        name_toks = [t for t in tokens(folded_name) if len(t) >= 2]
        full_toks = [
            t
            for t in tokens(f"{p.get('name') or ''} {p.get('brand') or ''} {p.get('variant_size') or ''}")
            if len(t) >= 2
        ]
        prepared.append(
            {
                "product": p,
                "folded_name": folded_name,
                "name_toks": name_toks,
                "full_toks": full_toks or name_toks,
            }
        )
    return by_ean, by_sku, prepared


def _match_product(
    raw_name: str,
    clean_ean: str,
    by_ean: dict[str, dict],
    by_sku: dict[str, dict],
    prepared: list[dict],
) -> tuple[dict | None, float]:
    if clean_ean and clean_ean in by_ean:
        return by_ean[clean_ean], 1.0

    folded_raw = fold(raw_name).strip()
    if not folded_raw:
        return None, 0.0

    if folded_raw in by_sku:
        return by_sku[folded_raw], 0.96

    for entry in prepared:
        if entry["folded_name"] == folded_raw:
            return entry["product"], 0.99

    q_toks = [t for t in tokens(folded_raw) if len(t) >= 2]
    if not q_toks:
        return None, 0.0

    best_prod: dict | None = None
    best_score = 0.0
    for entry in prepared:
        p_full = entry["full_toks"]
        p_name = entry["name_toks"]
        if not p_full or not p_name:
            continue
        q_scores = [max(token_similarity(q, pt) for pt in p_full) for q in q_toks]
        has_alpha_hit = any(
            q_scores[i] >= 0.75 and not any(ch.isdigit() for ch in q_toks[i])
            for i in range(len(q_toks))
        )
        if not has_alpha_hit:
            continue
        p_scores = [max(token_similarity(pt, q) for q in q_toks) for pt in p_name]
        seq = SequenceMatcher(None, folded_raw, entry["folded_name"]).ratio()
        score = 0.5 * (sum(q_scores) / len(q_scores)) + 0.3 * (sum(p_scores) / len(p_scores)) + 0.2 * seq
        if score > best_score:
            best_score = score
            best_prod = entry["product"]

    if best_prod is not None and best_score >= 0.55:
        return best_prod, round(min(0.98, best_score), 2)
    return None, 0.0


def verify_and_match_extracted(
    conn: sqlite3.Connection,
    shop_id: int,
    raw_data: dict,
    requested_doc_kind: str = "auto",
) -> dict:
    warnings: list[str] = []

    raw_kind = fold(raw_data.get("doc_kind")).strip()
    if raw_kind in VALID_EXTRACTED_KINDS:
        doc_kind = raw_kind
    elif requested_doc_kind in VALID_EXTRACTED_KINDS:
        doc_kind = requested_doc_kind
    else:
        doc_kind = "invoice"

    raw_type = fold(raw_data.get("doc_type")).strip()
    doc_type = raw_type if raw_type in VALID_DOC_TYPES else "purchase"

    doc_number = str(raw_data.get("doc_number") or "").strip()[:64]
    counterparty = str(raw_data.get("counterparty") or "").strip()[:200]
    counterparty_nip = _digits_only(raw_data.get("counterparty_nip"))
    if counterparty_nip and len(counterparty_nip) != 10:
        warnings.append(f"Nieprawidłowa długość NIP kontrahenta ({counterparty_nip}).")

    issue_date = _parse_doc_date(raw_data.get("issue_date")) or date.today().isoformat()
    due_date = _parse_doc_date(raw_data.get("due_date"))

    raw_pay = fold(raw_data.get("payment_method")).strip()
    payment_method = PAYMENT_MAP.get(raw_pay, "transfer")

    supplier_rows = conn.execute(
        "SELECT id, name, nip FROM suppliers WHERE shop_id = ? ORDER BY id",
        (shop_id,),
    ).fetchall()
    suppliers = [dict(r) for r in supplier_rows]
    supplier_id, matched_supplier_name = _match_supplier(suppliers, counterparty, counterparty_nip)
    if supplier_id is not None and not counterparty:
        counterparty = matched_supplier_name
    elif supplier_id is None and (counterparty or counterparty_nip):
        warnings.append(f"Nie znaleziono dostawcy '{counterparty or counterparty_nip}' w bazie sklepu.")

    product_rows = conn.execute(
        "SELECT id, sku, ean, name, brand, variant_size, unit, purchase_price, vat_rate, supplier_id "
        "FROM products WHERE shop_id = ? AND active = 1 ORDER BY id",
        (shop_id,),
    ).fetchall()
    products = [dict(r) for r in product_rows]
    by_ean, by_sku, prepared = _prepare_product_index(products)

    raw_items = raw_data.get("items")
    if not isinstance(raw_items, list):
        raw_items = []

    verified_items: list[dict] = []
    for raw_item in raw_items:
        if not isinstance(raw_item, dict):
            continue
        raw_name = str(raw_item.get("raw_name") or raw_item.get("name") or "").strip()[:200]
        clean_ean = _digits_only(raw_item.get("ean"))
        if not raw_name and not clean_ean:
            continue

        matched, confidence = _match_product(raw_name, clean_ean, by_ean, by_sku, prepared)
        if not raw_name and matched is not None:
            raw_name = matched["name"]

        parsed_qty = parse_number(raw_item.get("qty"))
        if parsed_qty is None or parsed_qty <= 0:
            qty = 1.0
            warnings.append(f"Pozycja '{raw_name}' miała nieprawidłową ilość, ustawiono 1.")
        else:
            qty = round(float(parsed_qty), 3)

        parsed_price = parse_number(raw_item.get("unit_price_net"))
        if parsed_price is None or parsed_price < 0:
            fallback_price = round(float(matched["purchase_price"]), 2) if matched is not None else 0.0
            unit_price_net = fallback_price
            warnings.append(f"Pozycja '{raw_name}' miała brakującą lub ujemną cenę netto.")
        else:
            unit_price_net = round(float(parsed_price), 2)
            if unit_price_net == 0.0:
                warnings.append(f"Pozycja '{raw_name}' ma cenę netto 0,00 zł, zweryfikuj kwotę.")

        parsed_vat = parse_number(raw_item.get("vat_rate"))
        if parsed_vat is not None and round(float(parsed_vat), 2) in VALID_VAT_RATES:
            vat_rate = float(round(float(parsed_vat), 2))
        else:
            fallback_vat = (
                float(matched["vat_rate"])
                if matched is not None and float(matched["vat_rate"]) in VALID_VAT_RATES
                else 23.0
            )
            vat_rate = fallback_vat
            warnings.append(
                f"Pozycja '{raw_name}' miała nietypową stawkę VAT, podstawiono {int(vat_rate)}%."
            )

        raw_unit = str(raw_item.get("unit") or "").strip()[:16]
        unit = raw_unit or (matched["unit"] if matched is not None else "szt")

        if matched is None:
            warnings.append(f"Nie dopasowano pozycji '{raw_name}' do kartoteki produktów.")

        verified_items.append(
            {
                "raw_name": raw_name,
                "ean": clean_ean or (str(matched.get("ean") or "") if matched is not None else ""),
                "qty": qty,
                "unit": unit,
                "unit_price_net": unit_price_net,
                "vat_rate": vat_rate,
                "product_id": int(matched["id"]) if matched is not None else None,
                "matched_name": matched["name"] if matched is not None else "",
                "match_confidence": confidence,
            }
        )

    if not verified_items:
        warnings.append("Nie wykryto pozycji towarowych na dokumencie.")

    return {
        "doc_kind": doc_kind,
        "doc_type": doc_type,
        "doc_number": doc_number,
        "counterparty": counterparty,
        "counterparty_nip": counterparty_nip,
        "issue_date": issue_date,
        "due_date": due_date,
        "payment_method": payment_method,
        "supplier_id": supplier_id,
        "warnings": warnings,
        "items": verified_items,
    }


def scan_document(
    conn: sqlite3.Connection,
    shop_id: int,
    filename: str,
    content_type: str | None,
    data: bytes,
    doc_kind: str = "auto",
    settings: Settings | None = None,
) -> dict:
    if doc_kind not in VALID_DOC_KINDS:
        raise db.InputError("Parametr doc_kind musi mieć wartość auto, invoice, receipt lub order")
    if not data:
        raise db.InputError("Plik jest pusty")
    if len(data) > MAX_SCAN_BYTES:
        raise db.InputError("Plik jest większy niż 10 MB")

    mime_type = detect_mime_type(filename, content_type, data)
    cfg = settings or get_settings()
    provider, model = llm_providers.resolve_provider(cfg)

    if provider == "none":
        return {
            "mode": "keyless",
            "provider": "none",
            "model": "",
            "requires_api_key": True,
            "message": KEYLESS_MESSAGE,
            "filename": filename,
            "extracted": None,
        }

    prompt = _build_scan_prompt(doc_kind)
    try:
        raw_extracted = llm_providers.generate_json(
            prompt,
            cfg,
            image_bytes=data,
            mime_type=mime_type,
            provider=provider,
            timeout=45.0,
        )
    except llm_providers.LLMProviderError as exc:
        raise db.InputError(f"Nie udało się odczytać dokumentu przez {provider}: {exc}") from exc

    if not isinstance(raw_extracted, dict):
        raise db.InputError("Model zwrócił niepoprawny format danych dokumentu.")

    extracted = verify_and_match_extracted(conn, shop_id, raw_extracted, requested_doc_kind=doc_kind)
    return {
        "mode": "vision_llm",
        "provider": provider,
        "model": model,
        "requires_api_key": False,
        "message": "Odczytano dokument. Sprawdź dopasowanie pozycji przed zapisaniem.",
        "filename": filename,
        "extracted": extracted,
    }


def scan_sample_document(
    conn: sqlite3.Connection,
    shop_id: int,
    doc_kind: str = "invoice",
) -> dict:
    if doc_kind not in VALID_EXTRACTED_KINDS:
        raise db.InputError("Parametr doc_kind musi mieć wartość invoice, receipt lub order")

    supplier = conn.execute(
        "SELECT s.id, s.name, s.nip, s.payment_terms_days "
        "FROM suppliers s "
        "JOIN products p ON p.supplier_id = s.id AND p.shop_id = s.shop_id AND p.active = 1 "
        "WHERE s.shop_id = ? "
        "GROUP BY s.id "
        "ORDER BY COUNT(p.id) DESC, s.id ASC LIMIT 1",
        (shop_id,),
    ).fetchone()

    if supplier is not None:
        prod_rows = conn.execute(
            "SELECT id, name, ean, unit, pack_size, purchase_price, vat_rate "
            "FROM products WHERE shop_id = ? AND supplier_id = ? AND active = 1 "
            "ORDER BY CASE WHEN COALESCE(ean, '') != '' THEN 0 ELSE 1 END, id ASC LIMIT 4",
            (shop_id, supplier["id"]),
        ).fetchall()
    else:
        prod_rows = conn.execute(
            "SELECT id, name, ean, unit, pack_size, purchase_price, vat_rate "
            "FROM products WHERE shop_id = ? AND active = 1 ORDER BY id ASC LIMIT 4",
            (shop_id,),
        ).fetchall()

    today = date.today()
    prefix = {"invoice": "FV", "receipt": "PZ", "order": "ZAM"}[doc_kind]
    seq = {"invoice": "0881", "receipt": "0412", "order": "0194"}[doc_kind]
    doc_number = f"{prefix}/{today.year}/{today.month:02d}/{seq}"
    terms = int(supplier["payment_terms_days"]) if supplier is not None else 14
    due_date = (today + timedelta(days=terms)).isoformat() if doc_kind == "invoice" else ""

    qty_presets = (24, 12, 18, 6)
    items: list[dict] = []
    for idx, row in enumerate(prod_rows):
        pack = max(1, int(row["pack_size"] or 1))
        base_qty = qty_presets[idx % len(qty_presets)]
        qty = float(max(pack, ((base_qty + pack - 1) // pack) * pack)) if pack > 1 else float(base_qty)
        ean = _digits_only(row["ean"])
        vat = float(row["vat_rate"]) if float(row["vat_rate"]) in VALID_VAT_RATES else 23.0
        items.append(
            {
                "raw_name": row["name"],
                "ean": ean,
                "qty": qty,
                "unit": row["unit"] or "szt",
                "unit_price_net": round(float(row["purchase_price"] or 0.0), 2),
                "vat_rate": vat,
                "product_id": int(row["id"]),
                "matched_name": row["name"],
                "match_confidence": 1.0 if ean else 0.94,
            }
        )

    return {
        "mode": "simulation",
        "provider": "none",
        "model": "symulacja",
        "requires_api_key": False,
        "message": "Podgląd symulacji na danych aktywnego sklepu. Sprawdź pozycje przed zapisaniem.",
        "filename": f"przyklad_{doc_kind}.jpg",
        "extracted": {
            "doc_kind": doc_kind,
            "doc_type": "purchase",
            "doc_number": doc_number,
            "counterparty": supplier["name"] if supplier is not None else "Dostawca testowy",
            "counterparty_nip": _digits_only(supplier["nip"]) if supplier is not None else "",
            "issue_date": today.isoformat(),
            "due_date": due_date,
            "payment_method": "transfer",
            "supplier_id": int(supplier["id"]) if supplier is not None else None,
            "warnings": [],
            "items": items,
        },
    }
