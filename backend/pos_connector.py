import csv
import hashlib
import io
import os
import secrets
import shutil
import socket
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import db

_WATCH_FOLDER_LOCKS: dict[int, threading.Lock] = {}
_WATCH_FOLDER_LOCKS_GUARD = threading.Lock()


def _register_lock(register_id: int) -> threading.Lock:
    with _WATCH_FOLDER_LOCKS_GUARD:
        lock = _WATCH_FOLDER_LOCKS.get(register_id)
        if lock is None:
            lock = threading.Lock()
            _WATCH_FOLDER_LOCKS[register_id] = lock
        return lock


VAT_TO_PTU = {
    23: "A",
    8: "B",
    5: "C",
    0: "D",
}

DEFAULT_PORTS = {
    "posnet": 6001,
    "posnet_thermal": 6001,
    "novitus": 2001,
    "novitus_xml": 2001,
    "elzab": 4001,
    "elzab_stx": 4001,
}


def vat_to_ptu(vat_rate: Any) -> str:
    try:
        rate = int(round(float(vat_rate)))
    except (TypeError, ValueError):
        return "A"
    return VAT_TO_PTU.get(rate, "A")


def fiscal_name(name: str, max_len: int = 40) -> str:
    text = " ".join(str(name or "").split()).strip()
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip()


def ascii_clean(name: str, max_len: int = 40) -> str:
    trans = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
    raw = str(name or "").translate(trans)
    norm = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    return fiscal_name(norm, max_len=max_len)


def crc16_ccitt(data: bytes) -> str:
    crc = 0x0000
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def build_posnet_frame(command: str, params: dict[str, Any] | None = None) -> bytes:
    parts = [command]
    if params:
        for k, v in params.items():
            parts.append(f"{k}{v}")
    body = ("\t".join(parts) + "\t").encode("cp1250", errors="replace")
    crc = crc16_ccitt(body).encode("ascii")
    return b"\x02" + body + b"#" + crc + b"\x03"


def build_novitus_info_packet() -> bytes:
    xml_body = '<packet><info type="device"/></packet>'
    return xml_body.encode("utf-8")


def list_serial_ports() -> list[dict[str, str]]:
    ports: list[dict[str, str]] = []
    if os.name == "nt":
        try:
            import winreg

            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM")
            try:
                idx = 0
                while True:
                    device, port_name, _ = winreg.EnumValue(key, idx)
                    ports.append({"port": str(port_name), "device": str(device)})
                    idx += 1
            except OSError:
                pass
            finally:
                winreg.CloseKey(key)
        except OSError:
            pass
    else:
        for base in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/cu.usb*"):
            for path in sorted(Path("/").glob(base.lstrip("/"))):
                ports.append({"port": str(path), "device": path.name})
    ports.sort(key=lambda item: item["port"])
    return ports


def parse_host_port(endpoint: str, protocol: str = "posnet") -> tuple[str, int] | None:
    raw = str(endpoint or "").strip()
    if not raw:
        return None
    if "://" in raw:
        raw = raw.split("://", 1)[1]
    raw = raw.split("/", 1)[0].strip()
    if not raw:
        return None
    if ":" in raw:
        host, port_s = raw.rsplit(":", 1)
        try:
            port = int(port_s)
        except ValueError:
            return None
        if 1 <= port <= 65535 and host.strip():
            return host.strip(), port
        return None
    default_port = DEFAULT_PORTS.get(str(protocol or "").lower(), 6001)
    return raw, default_port


def test_register_connection(register: dict[str, Any], timeout: float = 2.5) -> dict[str, Any]:
    conn_type = str(register.get("connection_type") or "lan_tcp").lower().strip()
    endpoint = str(register.get("endpoint") or "").strip()
    protocol = str(register.get("protocol") or "posnet").lower().strip()
    watch_folder = str(register.get("watch_folder") or "").strip()

    if conn_type in ("folder", "folder_watch"):
        folder_str = watch_folder or endpoint
        if not folder_str:
            return {
                "ok": False,
                "mode": "folder_watch",
                "message": "Podaj ścieżkę folderu z eksportami kasy (np. C:\\Sklep\\EksportKasy)",
            }
        folder = Path(folder_str)
        if not folder.exists() or not folder.is_dir():
            return {
                "ok": False,
                "mode": "folder_watch",
                "message": f"Folder nie istnieje: {folder_str}",
            }
        pending = [
            f.name
            for f in folder.iterdir()
            if f.is_file() and f.suffix.lower() in (".csv", ".json", ".xml", ".txt")
        ]
        return {
            "ok": True,
            "mode": "folder_watch",
            "pending_files": len(pending),
            "sample_files": pending[:5],
            "message": f"Folder dostępny ({len(pending)} plików gotowych do wczytania)",
        }

    if conn_type == "webhook":
        return {
            "ok": True,
            "mode": "webhook",
            "message": "Webhook aktywny, gotowy na odbiór paragonów z systemu POS",
        }

    if conn_type in ("usb", "rs232", "serial", "serial_com"):
        available = list_serial_ports()
        names = [p["port"].upper() for p in available]
        target = endpoint.upper()
        if not target:
            return {
                "ok": False,
                "mode": "serial_com",
                "available_ports": available,
                "message": "Wybierz port COM kasy",
            }
        if target in names:
            return {
                "ok": True,
                "mode": "serial_com",
                "available_ports": available,
                "message": f"Wykryto port {target} w systemie",
            }
        return {
            "ok": False,
            "mode": "serial_com",
            "available_ports": available,
            "message": f"Port {target} nie jest widoczny w systemie (wykryte: {', '.join(names) or 'brak'})",
        }

    parsed = parse_host_port(endpoint, protocol=protocol)
    if not parsed:
        return {
            "ok": False,
            "mode": "lan_tcp",
            "message": "Podaj poprawny adres IP i port kasy (np. 192.168.1.50:6001)",
        }
    host, port = parsed
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            sock.settimeout(1.2)
            probe = build_novitus_info_packet() if "novitus" in protocol else build_posnet_frame("!sdev")
            try:
                sock.sendall(probe)
                reply = sock.recv(512)
            except OSError:
                reply = b""
        latency_ms = int((time.perf_counter() - started) * 1000)
        reply_preview = reply.decode("utf-8", errors="ignore").strip()[:120]
        return {
            "ok": True,
            "mode": "lan_tcp",
            "host": host,
            "port": port,
            "latency_ms": latency_ms,
            "protocol_reply": reply_preview,
            "message": f"Połączono z kasą {host}:{port} ({latency_ms} ms)",
        }
    except OSError as exc:
        return {
            "ok": False,
            "mode": "lan_tcp",
            "host": host,
            "port": port,
            "message": f"Brak połączenia z {host}:{port} ({exc})",
        }


def export_plu_catalog(conn, shop_id: int, fmt: str = "posnet_csv") -> tuple[bytes, str, str]:
    rows = conn.execute(
        """
        SELECT id, plu, sku, ean, name, unit, vat_rate, sell_price, category
        FROM products
        WHERE shop_id = ?
        ORDER BY COALESCE(NULLIF(plu, ''), printf('%06d', id)) ASC, id ASC
        """,
        (shop_id,),
    ).fetchall()

    fmt_clean = str(fmt or "posnet_csv").lower().strip()
    if fmt_clean == "novitus_xml":
        root = ET.Element("packet")
        plu_list = ET.SubElement(root, "plu_list")
        for idx, r in enumerate(rows, 1):
            plu_code = str(r["plu"] or "").strip() or str(idx)
            attrs = {
                "id": plu_code,
                "name": fiscal_name(r["name"], 40),
                "barcode": str(r["ean"] or ""),
                "ptu": vat_to_ptu(r["vat_rate"]),
                "price": f"{float(r['sell_price'] or 0):.2f}",
                "unit": str(r["unit"] or "szt"),
            }
            ET.SubElement(plu_list, "plu", attrs)
        xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        return xml_bytes, "application/xml; charset=utf-8", f"plu_novitus_sklep_{shop_id}.xml"

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    if fmt_clean == "subiekt_kasiarz_csv":
        writer.writerow(["PLU", "Nazwa", "NazwaFiskalna", "EAN", "SKU", "StawkaVAT", "PTU", "CenaBrutto", "Jednostka"])
        for idx, r in enumerate(rows, 1):
            plu_code = str(r["plu"] or "").strip() or str(idx)
            writer.writerow([
                plu_code,
                r["name"],
                fiscal_name(r["name"], 40),
                r["ean"] or "",
                r["sku"] or "",
                f"{int(round(float(r['vat_rate'] or 23)))}%",
                vat_to_ptu(r["vat_rate"]),
                f"{float(r['sell_price'] or 0):.2f}",
                r["unit"] or "szt",
            ])
        data = ("\ufeff" + buf.getvalue()).encode("utf-8")
        return data, "text/csv; charset=utf-8", f"plu_kasiarz_sklep_{shop_id}.csv"

    writer.writerow(["PLU", "NazwaFiskalna", "EAN", "PTU", "CenaBrutto", "JM", "SKU"])
    for idx, r in enumerate(rows, 1):
        plu_code = str(r["plu"] or "").strip() or str(idx)
        writer.writerow([
            plu_code,
            ascii_clean(r["name"], 40),
            r["ean"] or "",
            vat_to_ptu(r["vat_rate"]),
            f"{float(r['sell_price'] or 0):.2f}",
            r["unit"] or "szt",
            r["sku"] or "",
        ])
    data = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return data, "text/csv; charset=utf-8", f"plu_posnet_sklep_{shop_id}.csv"


def _resolve_product_id(conn, shop_id: int, item: dict[str, Any]) -> dict[str, Any] | None:
    pid = item.get("product_id")
    if pid:
        row = conn.execute("SELECT id, name, sell_price FROM products WHERE id = ? AND shop_id = ?", (int(pid), shop_id)).fetchone()
        if row:
            return dict(row)
    for col, key in (("ean", "ean"), ("sku", "sku"), ("plu", "plu")):
        val = str(item.get(key) or "").strip()
        if val:
            row = conn.execute(
                f"SELECT id, name, sell_price FROM products WHERE shop_id = ? AND {col} = ? LIMIT 1",
                (shop_id, val),
            ).fetchone()
            if row:
                return dict(row)
    name = str(item.get("name") or "").strip()
    if name:
        row = conn.execute(
            "SELECT id, name, sell_price FROM products WHERE shop_id = ? AND lower(name) = lower(?) LIMIT 1",
            (shop_id, name),
        ).fetchone()
        if row:
            return dict(row)
    return None


def ingest_webhook_receipt(conn, register_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    reg = conn.execute("SELECT * FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
    if not reg:
        raise ValueError("Nie znaleziono kasy POS")
    shop_id = int(reg["shop_id"])
    raw_items = payload.get("items") or []
    if not raw_items:
        raise ValueError("Paragon musi zawierać przynajmniej jedną pozycję")

    resolved_items: list[dict[str, Any]] = []
    unmatched: list[str] = []
    for item in raw_items:
        matched = _resolve_product_id(conn, shop_id, item)
        qty = float(item.get("qty") or 1)
        if qty <= 0:
            continue
        if not matched:
            unmatched.append(str(item.get("name") or item.get("ean") or item.get("sku") or item.get("plu") or "?"))
            continue
        unit_price = item.get("unit_price")
        if unit_price is None:
            unit_price = float(matched["sell_price"] or 0)
        resolved_items.append({
            "product_id": int(matched["id"]),
            "qty": qty,
            "unit_price": float(unit_price),
        })

    if not resolved_items:
        raise ValueError(f"Nie dopasowano żadnego produktu z paragonu ({', '.join(unmatched[:5])})")

    payment = str(payload.get("payment_method") or "card").lower().strip()
    if payment not in ("cash", "card", "blik", "transfer"):
        payment = "card"

    receipt_format = str(payload.get("receipt_format") or "paper").lower().strip()
    if receipt_format not in ("paper", "e_paragon"):
        receipt_format = "paper"

    fiscal_no = str(payload.get("fiscal_number") or "").strip()
    receipt_no = str(payload.get("receipt_number") or "").strip() or None

    with db.transaction(conn):
        if fiscal_no:
            dup = conn.execute(
                "SELECT id FROM sales WHERE shop_id = ? AND register_id = ? AND fiscal_number = ? LIMIT 1",
                (shop_id, register_id, fiscal_no),
            ).fetchone()
            if dup is not None:
                return {
                    "sale_id": int(dup["id"]),
                    "duplicate": True,
                    "anomalies": [],
                    "matched_count": 0,
                    "unmatched": [],
                }
        if receipt_no:
            dup = conn.execute(
                "SELECT id FROM sales WHERE shop_id = ? AND receipt_no = ? LIMIT 1",
                (shop_id, receipt_no),
            ).fetchone()
            if dup is not None:
                return {
                    "sale_id": int(dup["id"]),
                    "duplicate": True,
                    "anomalies": [],
                    "matched_count": 0,
                    "unmatched": [],
                }

        sale_id, anomalies = db.create_sale(
            conn,
            shop_id,
            resolved_items,
            payment_method=payment,
            sold_at=str(payload.get("sold_at") or "").strip() or None,
            register_id=register_id,
            fiscal_number=fiscal_no,
            cashier_name=str(payload.get("cashier_name") or payload.get("cashier") or "").strip(),
            source="pos_webhook",
            receipt_no=receipt_no,
            allow_clamp=True,
            receipt_format=receipt_format,
            eparagon_kid=str(payload.get("eparagon_kid") or "").strip(),
        )
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        conn.execute(
            "UPDATE pos_registers SET status = 'online', last_sync_at = ? WHERE id = ?",
            (now_iso, register_id),
        )
    return {
        "sale_id": sale_id,
        "duplicate": False,
        "anomalies": anomalies,
        "matched_count": len(resolved_items),
        "unmatched": unmatched,
    }


def ingest_webhook_batch(conn, register_id: int, receipts: list[dict[str, Any]]) -> dict[str, Any]:
    imported = 0
    duplicates = 0
    failed = 0
    results: list[dict[str, Any]] = []
    for idx, rec in enumerate(receipts or []):
        try:
            res = ingest_webhook_receipt(conn, register_id, rec)
            if res.get("duplicate"):
                duplicates += 1
            else:
                imported += 1
            results.append({"index": idx, "ok": True, **res})
        except Exception as exc:
            failed += 1
            results.append({"index": idx, "ok": False, "error": str(exc)})
    return {
        "total": len(receipts or []),
        "imported": imported,
        "duplicates": duplicates,
        "failed": failed,
        "results": results,
    }


def generate_webhook_token() -> str:
    return "pos_" + secrets.token_hex(16)


def poll_register_watch_folder(conn, register_id: int) -> dict[str, Any]:
    with _register_lock(int(register_id)):
        return _poll_register_watch_folder_unlocked(conn, register_id)


def _poll_register_watch_folder_unlocked(conn, register_id: int) -> dict[str, Any]:
    from . import normalizer

    reg = conn.execute("SELECT * FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
    if not reg:
        raise ValueError("Nie znaleziono kasy POS")
    folder_str = str(reg["watch_folder"] or "").strip()
    if not folder_str:
        return {"processed_files": 0, "receipts_imported": 0, "errors": [], "message": "Brak skonfigurowanego folderu"}
    folder = Path(folder_str)
    if not folder.exists() or not folder.is_dir():
        return {"processed_files": 0, "receipts_imported": 0, "errors": [f"Folder nie istnieje: {folder_str}"]}

    done_dir = folder / "processed"
    files = sorted(
        f for f in folder.iterdir()
        if f.is_file() and f.suffix.lower() in (".csv", ".json", ".txt")
    )
    processed_count = 0
    receipts_total = 0
    errors: list[str] = []

    for fpath in files:
        try:
            raw = fpath.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()[:16]
            text, enc = normalizer.decode_bytes(raw)
            parsed = normalizer.parse_source(text, filename=fpath.name)
            if parsed.import_kind != "pos_sales":
                continue
            res = normalizer.commit(
                conn,
                text,
                filename=fpath.name,
                import_kind="pos_sales",
                mode="merge",
                register_id=register_id,
                encoding=enc,
                shop_id=int(reg["shop_id"]),
            )
            receipts_total += int(res.get("sales_created") or res.get("receipts_created") or res.get("inserted") or 0)
            done_dir.mkdir(exist_ok=True)
            target = done_dir / f"{fpath.stem}_{digest}{fpath.suffix}"
            shutil.move(str(fpath), str(target))
            processed_count += 1
        except Exception as exc:
            errors.append(f"{fpath.name}: {exc}")

    if processed_count > 0:
        now_iso = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "UPDATE pos_registers SET status = 'online', last_sync_at = ? WHERE id = ?",
            (now_iso, register_id),
        )
        conn.commit()

    return {
        "processed_files": processed_count,
        "receipts_imported": receipts_total,
        "errors": errors,
    }


def poll_all_watch_folders(db_path: Path | str | None = None) -> int:
    from .config import get_settings

    target_db = Path(db_path) if db_path else get_settings().db_path
    total = 0
    conn = db.connect(target_db)
    try:
        regs = conn.execute(
            "SELECT id FROM pos_registers WHERE COALESCE(watch_folder, '') != '' AND status != 'disabled'"
        ).fetchall()
        for r in regs:
            try:
                out = poll_register_watch_folder(conn, int(r["id"]))
                total += int(out.get("processed_files") or 0)
            except Exception:
                continue
    finally:
        conn.close()
    return total
