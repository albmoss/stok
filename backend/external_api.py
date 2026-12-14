import hashlib
import secrets
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from . import db, pos_connector, queries
from .config import Settings, get_settings
from .schemas import PosWebhookBatchIn, PosWebhookReceiptIn

KEY_PREFIX_TAG = "stk_live_"

SCOPE_DEFS: tuple[dict[str, str], ...] = (
    {"id": "read:stock", "label": "Magazyn i stany", "method": "GET", "path": "/api/v1/products"},
    {"id": "read:sales", "label": "Sprzedaż i paragony", "method": "GET", "path": "/api/v1/sales"},
    {"id": "read:orders", "label": "Zamówienia", "method": "GET", "path": "/api/v1/orders"},
    {"id": "read:invoices", "label": "Faktury", "method": "GET", "path": "/api/v1/invoices"},
    {"id": "read:suppliers", "label": "Dostawcy", "method": "GET", "path": "/api/v1/suppliers"},
    {"id": "write:pos", "label": "Zapis paragonu POS", "method": "POST", "path": "/api/v1/pos/receipt"},
)

ENDPOINT_DEFS: tuple[dict[str, str], ...] = (
    *SCOPE_DEFS,
    {"id": "write:pos", "label": "Wsadowy sync offline POS", "method": "POST", "path": "/api/v1/pos/sync-batch"},
)

VALID_SCOPE_IDS = {s["id"] for s in SCOPE_DEFS}

v1_router = APIRouter(prefix="/api/v1", tags=["External API v1"])


def is_local_host(host: str) -> bool:
    clean = (host or "").strip().lower()
    if not clean:
        return True
    if clean.startswith("[") and "]" in clean:
        clean = clean[1 : clean.index("]")]
    elif ":" in clean and clean.count(":") == 1:
        clean = clean.split(":", 1)[0]
    if clean in ("localhost", "127.0.0.1", "::1", "0:0:0:0:0:0:0:1"):
        return True
    if clean.startswith("127."):
        return True
    return False


def external_api_status(settings: Settings | None = None) -> dict[str, Any]:
    cfg = settings or get_settings()
    local_bind = is_local_host(cfg.host)
    available = (not local_bind) or bool(cfg.external_api_enabled)
    return {
        "available": available,
        "is_local": local_bind,
        "external_api_enabled_flag": bool(cfg.external_api_enabled),
        "bind_host": cfg.host,
        "port": cfg.port,
        "base_url": f"http://{cfg.host}:{cfg.port}/api/v1",
        "reason": (
            "Aktywne (dostęp sieciowy odblokowany)"
            if available
            else f"Zablokowane lokalnie ({cfg.host}:{cfg.port})"
        ),
        "enable_hint": "STOK_HOST=0.0.0.0 lub STOK_EXTERNAL_API_ENABLED=1",
        "scopes": list(SCOPE_DEFS),
        "endpoints": list(ENDPOINT_DEFS),
    }


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    raw_key = f"{KEY_PREFIX_TAG}{secrets.token_urlsafe(24)}"
    prefix = raw_key[:16]
    return raw_key, prefix, hash_api_key(raw_key)


def _extract_raw_key(request: Request) -> str:
    auth = (request.headers.get("authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        if token:
            return token
    alt = (request.headers.get("x-api-key") or "").strip()
    return alt


def _get_conn(request: Request):
    conn = db.connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


V1Conn = Depends(_get_conn)


def _resolve_shop_ids(
    conn: sqlite3.Connection,
    key_record: dict[str, Any],
    requested_shop_id: int | None,
) -> list[int]:
    key_shop_id = key_record.get("shop_id")
    if key_shop_id is not None:
        if requested_shop_id is not None and int(requested_shop_id) != int(key_shop_id):
            raise HTTPException(
                status_code=403,
                detail=f"Klucz API ma dostęp wyłącznie do sklepu #{key_shop_id}",
            )
        return [int(key_shop_id)]
    if requested_shop_id is not None:
        db.get_shop(conn, int(requested_shop_id))
        return [int(requested_shop_id)]
    rows = conn.execute("SELECT id FROM shops ORDER BY id").fetchall()
    return [int(r["id"]) for r in rows] or [db.active_shop_id(conn)]


def authenticate_v1(
    request: Request,
    conn: sqlite3.Connection,
    required_scope: str | None = None,
) -> dict[str, Any]:
    status = external_api_status()
    if not status["available"]:
        raise HTTPException(
            status_code=403,
            detail=(
                f"Zewnętrzne API jest wyłączone w trybie lokalnym ({status['bind_host']}:{status['port']}). "
                f"Uruchom z {status['enable_hint']} po wystawieniu serwera."
            ),
        )
    raw_key = _extract_raw_key(request)
    if not raw_key:
        raise HTTPException(
            status_code=401,
            detail="Brak klucza API (użyj nagłówka Authorization: Bearer lub X-API-Key)",
        )
    rec = db.find_api_key_by_hash(conn, hash_api_key(raw_key))
    if rec is None or not rec.get("active"):
        raise HTTPException(status_code=401, detail="Nieprawidłowy lub unieważniony klucz API")
    if required_scope and required_scope not in (rec.get("scopes") or []):
        raise HTTPException(status_code=403, detail=f"Brak uprawnienia: {required_scope}")
    db.touch_api_key_usage(conn, int(rec["id"]))
    return rec


@v1_router.get("/ping")
def v1_ping(request: Request, conn=V1Conn):
    key_rec = authenticate_v1(request, conn, required_scope=None)
    return {
        "ok": True,
        "key_id": key_rec["id"],
        "key_name": key_rec["name"],
        "scopes": key_rec["scopes"],
        "shop_id": key_rec["shop_id"],
        "server_time": db.now_iso(),
    }


@v1_router.get("/products")
def v1_products(
    request: Request,
    q: str = "",
    category: str = "",
    stock_filter: str = "all",
    shop_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="read:stock")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    data = queries.list_products(
        conn,
        sids,
        q=q,
        category=category,
        stock_filter=stock_filter,
        page=page,
        page_size=page_size,
    )
    return {"shop_ids": sids, **data}


@v1_router.get("/sales")
def v1_sales(
    request: Request,
    days: int = Query(30, ge=1, le=366),
    day: str = "",
    shop_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="read:sales")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    data = queries.list_sales(conn, sids, days=days, day=day, page=page, page_size=page_size)
    return {"shop_ids": sids, **data}


@v1_router.get("/orders")
def v1_orders(
    request: Request,
    status: str = "",
    order_type: str = "all",
    shop_id: int | None = None,
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="read:orders")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    data = queries.list_orders(conn, sids, order_type=order_type, status=status)
    return {"shop_ids": sids, **data}


@v1_router.get("/invoices")
def v1_invoices(
    request: Request,
    status: str = "",
    doc_type: str = "all",
    shop_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="read:invoices")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    data = queries.list_invoices(conn, sids, doc_type=doc_type, status=status, page=page, page_size=page_size)
    return {"shop_ids": sids, **data}


@v1_router.get("/suppliers")
def v1_suppliers(
    request: Request,
    shop_id: int | None = None,
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="read:suppliers")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    data = queries.list_suppliers(conn, sids)
    return {"shop_ids": sids, **data}


def _resolve_register_id(conn: sqlite3.Connection, sids: list[int], register_id: int | None) -> int:
    if register_id is not None:
        reg = conn.execute("SELECT id, shop_id FROM pos_registers WHERE id = ?", (int(register_id),)).fetchone()
        if reg is None:
            raise HTTPException(status_code=404, detail="Kasa POS nie istnieje")
        if int(reg["shop_id"]) not in sids:
            raise HTTPException(status_code=403, detail="Kasa POS nie należy do dozwolonego sklepu")
        return int(register_id)
    reg = conn.execute(
        f"SELECT id FROM pos_registers WHERE shop_id IN ({','.join('?' for _ in sids)}) ORDER BY id LIMIT 1",
        sids,
    ).fetchone()
    if reg is None:
        raise HTTPException(status_code=404, detail="Brak skonfigurowanej kasy POS w sklepie")
    return int(reg["id"])


@v1_router.post("/pos/receipt", status_code=201)
def v1_pos_receipt(
    body: PosWebhookReceiptIn,
    request: Request,
    register_id: int | None = None,
    shop_id: int | None = None,
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="write:pos")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    target_reg_id = _resolve_register_id(conn, sids, register_id)
    try:
        res = pos_connector.ingest_webhook_receipt(conn, target_reg_id, body.model_dump())
    except ValueError as exc:
        raise db.InputError(str(exc)) from exc
    if not res.get("duplicate"):
        worker = getattr(request.app.state, "outbox_worker", None)
        if worker is not None:
            worker.wake()
    return JSONResponse(status_code=200 if res.get("duplicate") else 201, content=res)


@v1_router.post("/pos/sync-batch")
def v1_pos_sync_batch(
    body: PosWebhookBatchIn,
    request: Request,
    register_id: int | None = None,
    shop_id: int | None = None,
    conn=V1Conn,
):
    key_rec = authenticate_v1(request, conn, required_scope="write:pos")
    sids = _resolve_shop_ids(conn, key_rec, shop_id)
    target_reg_id = _resolve_register_id(conn, sids, register_id)
    res = pos_connector.ingest_webhook_batch(conn, target_reg_id, [r.model_dump() for r in body.receipts])
    if res.get("imported"):
        worker = getattr(request.app.state, "outbox_worker", None)
        if worker is not None:
            worker.wake()
    return res
