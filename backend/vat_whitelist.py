import json
import re
import sqlite3
from datetime import date

import httpx

from . import db, queries

MF_WL_BASE_URL = "https://wykazpodatnikowvat.mf.gov.pl/api"
NIP_WEIGHTS = (6, 5, 7, 2, 3, 4, 5, 6, 7)


def normalize_nip(raw: str | None) -> str:
    text = (raw or "").strip().upper()
    if text.startswith("PL"):
        text = text[2:]
    return re.sub(r"\D", "", text)


def validate_nip(raw: str | None) -> tuple[bool, str, str]:
    clean = normalize_nip(raw)
    if not clean:
        return False, "", "Podaj numer NIP"
    if len(clean) != 10:
        return False, clean, "Numer NIP musi mieć dokładnie 10 cyfr"
    digits = [int(ch) for ch in clean]
    checksum = sum(d * w for d, w in zip(digits[:9], NIP_WEIGHTS)) % 11
    if checksum == 10 or checksum != digits[9]:
        return False, clean, "Nieprawidłowa suma kontrolna numeru NIP"
    return True, clean, ""


def normalize_bank_account(raw: str | None) -> str:
    text = (raw or "").strip().upper()
    if text.startswith("PL"):
        text = text[2:]
    return re.sub(r"\D", "", text)


def _resolve_date(date_str: str | None) -> str:
    if date_str and str(date_str).strip():
        try:
            return date.fromisoformat(str(date_str).strip()[:10]).isoformat()
        except ValueError as exc:
            raise db.InputError("Nieprawidłowy format daty (oczekiwano RRRR-MM-DD)") from exc
    return db.today().isoformat()


def _parse_subject_payload(raw_data: dict, nip: str, target_date: str) -> dict:
    result = raw_data.get("result") or {}
    subject = result.get("subject")
    request_id = str(result.get("requestId") or "")
    request_dt = str(result.get("requestDateTime") or "")
    if not isinstance(subject, dict):
        return {
            "ok": True,
            "found": False,
            "cached": False,
            "valid_nip": True,
            "nip": nip,
            "name": "",
            "status_vat": "Niezarejestrowany",
            "regon": "",
            "krs": "",
            "address": "",
            "account_numbers": [],
            "has_virtual_accounts": False,
            "request_id": request_id,
            "request_date_time": request_dt,
            "checked_date": target_date,
            "error": "",
        }
    address = str(subject.get("workingAddress") or subject.get("residenceAddress") or "").strip()
    accounts = [str(acc).strip() for acc in (subject.get("accountNumbers") or []) if str(acc).strip()]
    return {
        "ok": True,
        "found": True,
        "cached": False,
        "valid_nip": True,
        "nip": str(subject.get("nip") or nip),
        "name": str(subject.get("name") or "").strip(),
        "status_vat": str(subject.get("statusVat") or "").strip(),
        "regon": str(subject.get("regon") or "").strip(),
        "krs": str(subject.get("krs") or "").strip(),
        "address": address,
        "account_numbers": accounts,
        "has_virtual_accounts": bool(subject.get("hasVirtualAccounts")),
        "request_id": request_id,
        "request_date_time": request_dt,
        "checked_date": target_date,
        "error": "",
    }


def _extract_mf_error(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict):
            msg = str(body.get("message") or body.get("detail") or "").strip()
            code = str(body.get("code") or "").strip()
            if msg and code:
                return f"{msg} ({code})"
            if msg:
                return msg
    except ValueError:
        pass
    return f"Błąd API Białej Listy MF (HTTP {resp.status_code})"


def lookup_nip(
    conn: sqlite3.Connection,
    nip: str,
    date_str: str | None = None,
    force_refresh: bool = False,
) -> dict:
    valid, clean_nip, err = validate_nip(nip)
    target_date = _resolve_date(date_str)
    if not valid:
        return {
            "ok": False,
            "found": False,
            "cached": False,
            "valid_nip": False,
            "nip": clean_nip,
            "name": "",
            "status_vat": "",
            "regon": "",
            "krs": "",
            "address": "",
            "account_numbers": [],
            "has_virtual_accounts": False,
            "request_id": "",
            "request_date_time": "",
            "checked_date": target_date,
            "error": err,
        }

    if not force_refresh:
        cached_row = conn.execute(
            "SELECT checked_date, payload_json, fetched_at FROM vat_whitelist_cache WHERE nip = ?",
            (clean_nip,),
        ).fetchone()
        if cached_row is not None and cached_row["checked_date"] == target_date:
            try:
                parsed = json.loads(cached_row["payload_json"])
                parsed["cached"] = True
                return parsed
            except (ValueError, TypeError):
                pass

    url = f"{MF_WL_BASE_URL}/search/nip/{clean_nip}"
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, params={"date": target_date})
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "found": False,
            "cached": False,
            "valid_nip": True,
            "offline": True,
            "nip": clean_nip,
            "name": "",
            "status_vat": "",
            "regon": "",
            "krs": "",
            "address": "",
            "account_numbers": [],
            "has_virtual_accounts": False,
            "request_id": "",
            "request_date_time": "",
            "checked_date": target_date,
            "error": f"Brak połączenia z API MF: {exc}",
        }

    if resp.status_code == 429:
        return {
            "ok": False,
            "found": False,
            "cached": False,
            "valid_nip": True,
            "status_code": 429,
            "nip": clean_nip,
            "name": "",
            "status_vat": "",
            "regon": "",
            "krs": "",
            "address": "",
            "account_numbers": [],
            "has_virtual_accounts": False,
            "request_id": "",
            "request_date_time": "",
            "checked_date": target_date,
            "error": "Przekroczony dzienny limit zapytań do Białej Listy MF",
        }

    if resp.status_code != 200:
        return {
            "ok": False,
            "found": False,
            "cached": False,
            "valid_nip": True,
            "status_code": resp.status_code,
            "nip": clean_nip,
            "name": "",
            "status_vat": "",
            "regon": "",
            "krs": "",
            "address": "",
            "account_numbers": [],
            "has_virtual_accounts": False,
            "request_id": "",
            "request_date_time": "",
            "checked_date": target_date,
            "error": _extract_mf_error(resp),
        }

    try:
        raw_data = resp.json()
    except ValueError:
        return {
            "ok": False,
            "found": False,
            "cached": False,
            "valid_nip": True,
            "nip": clean_nip,
            "name": "",
            "status_vat": "",
            "regon": "",
            "krs": "",
            "address": "",
            "account_numbers": [],
            "has_virtual_accounts": False,
            "request_id": "",
            "request_date_time": "",
            "checked_date": target_date,
            "error": "Niepoprawna odpowiedź JSON z Białej Listy MF",
        }

    parsed = _parse_subject_payload(raw_data, clean_nip, target_date)
    with db.transaction(conn):
        conn.execute(
            "INSERT INTO vat_whitelist_cache (nip, checked_date, payload_json, fetched_at) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(nip) DO UPDATE SET checked_date = excluded.checked_date, "
            "payload_json = excluded.payload_json, fetched_at = excluded.fetched_at",
            (clean_nip, target_date, json.dumps(parsed, ensure_ascii=False), db.now_iso()),
        )
    return parsed


def check_bank_account(
    conn: sqlite3.Connection,
    nip: str,
    account: str,
    date_str: str | None = None,
) -> dict:
    valid_nip, clean_nip, nip_err = validate_nip(nip)
    clean_acc = normalize_bank_account(account)
    target_date = _resolve_date(date_str)
    if not valid_nip:
        return {
            "ok": False,
            "assigned": False,
            "nip": clean_nip,
            "account": clean_acc,
            "request_id": "",
            "checked_at": db.now_iso(),
            "checked_date": target_date,
            "error": nip_err,
        }
    if len(clean_acc) != 26:
        return {
            "ok": False,
            "assigned": False,
            "nip": clean_nip,
            "account": clean_acc,
            "request_id": "",
            "checked_at": db.now_iso(),
            "checked_date": target_date,
            "error": "Numer rachunku bankowego musi mieć 26 cyfr (NRB)",
        }

    url = f"{MF_WL_BASE_URL}/check/nip/{clean_nip}/bank-account/{clean_acc}"
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, params={"date": target_date})
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "assigned": False,
            "offline": True,
            "nip": clean_nip,
            "account": clean_acc,
            "request_id": "",
            "checked_at": db.now_iso(),
            "checked_date": target_date,
            "error": f"Brak połączenia z API MF: {exc}",
        }

    if resp.status_code != 200:
        return {
            "ok": False,
            "assigned": False,
            "status_code": resp.status_code,
            "nip": clean_nip,
            "account": clean_acc,
            "request_id": "",
            "checked_at": db.now_iso(),
            "checked_date": target_date,
            "error": _extract_mf_error(resp),
        }

    try:
        raw_data = resp.json()
    except ValueError:
        return {
            "ok": False,
            "assigned": False,
            "nip": clean_nip,
            "account": clean_acc,
            "request_id": "",
            "checked_at": db.now_iso(),
            "checked_date": target_date,
            "error": "Niepoprawna odpowiedź JSON z Białej Listy MF",
        }

    result = raw_data.get("result") or {}
    assigned_raw = str(result.get("accountAssigned") or "").strip().upper()
    return {
        "ok": True,
        "assigned": assigned_raw == "TAK",
        "account_assigned_raw": assigned_raw,
        "nip": clean_nip,
        "account": clean_acc,
        "request_id": str(result.get("requestId") or ""),
        "checked_at": str(result.get("requestDateTime") or db.now_iso()),
        "checked_date": target_date,
        "error": "",
    }


def verify_invoice_vat(
    conn: sqlite3.Connection,
    shop_id: int,
    invoice_id: int,
    force_refresh: bool = False,
) -> dict:
    inv = queries.get_invoice(conn, shop_id, invoice_id)
    nip = (inv.get("counterparty_nip") or "").strip()
    if not nip:
        return {
            "ok": False,
            "vat_check_status": "",
            "vat_request_id": "",
            "subject": None,
            "account_check": None,
            "error": "Faktura nie ma uzupełnionego NIP kontrahenta",
            "invoice": inv,
        }

    subject_res = lookup_nip(conn, nip, force_refresh=force_refresh)
    account_res = None
    bank_acc = normalize_bank_account(inv.get("bank_account"))

    if not subject_res.get("ok"):
        db.update_invoice(
            conn,
            shop_id,
            invoice_id,
            vat_check_status="error",
        )
        return {
            "ok": False,
            "vat_check_status": "error",
            "vat_request_id": "",
            "subject": subject_res,
            "account_check": None,
            "error": subject_res.get("error") or "Nie udało się zweryfikować NIP",
            "invoice": queries.get_invoice(conn, shop_id, invoice_id),
        }

    status_vat = subject_res.get("status_vat") or "Niezarejestrowany"
    req_id = subject_res.get("request_id") or ""

    if status_vat == "Czynny":
        vat_check_status = "active_vat"
    elif status_vat == "Zwolniony":
        vat_check_status = "exempt_vat"
    else:
        vat_check_status = "not_registered"

    if bank_acc and len(bank_acc) == 26:
        account_res = check_bank_account(conn, nip, bank_acc)
        if account_res.get("ok"):
            req_id = account_res.get("request_id") or req_id
            if status_vat == "Czynny":
                vat_check_status = "verified_account_ok" if account_res.get("assigned") else "verified_account_mismatch"

    db.update_invoice(
        conn,
        shop_id,
        invoice_id,
        vat_check_status=vat_check_status,
        vat_request_id=req_id,
    )

    if inv.get("supplier_id"):
        sup_updates = {
            "vat_status": status_vat,
            "vat_checked_at": db.now_iso(),
            "vat_request_id": req_id,
        }
        if subject_res.get("address"):
            sup_updates["address"] = subject_res["address"]
        if subject_res.get("account_numbers") and not bank_acc:
            sup_updates["bank_account"] = subject_res["account_numbers"][0]
        db.update_supplier(conn, shop_id, int(inv["supplier_id"]), sup_updates)

    return {
        "ok": True,
        "vat_check_status": vat_check_status,
        "vat_request_id": req_id,
        "subject": subject_res,
        "account_check": account_res,
        "error": "",
        "invoice": queries.get_invoice(conn, shop_id, invoice_id),
    }
