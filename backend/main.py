import mimetypes
import secrets
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from . import accounting, categorizer, db, external_api, forecast, ksef, llm_providers, normalizer, outbox, pos_connector, queries, samples, scanner, settings_store, vat_whitelist
from .config import FRONTEND_DIR, get_settings, resolve_env_path
from .schemas import (
    ApiKeyCreate,
    ApiKeyUpdate,
    AutoCategorizeRequest,
    BulkCategoryRequest,
    CategoryCreate,
    ImportCommit,
    ImportPreviewText,
    InvoiceCreate,
    InvoicePatch,
    InvoiceReceivePzBody,
    InvoiceVerifyVatBody,
    KsefImportXmlBody,
    KsefSendBody,
    KsefSyncBody,
    KsefTestBody,
    LoadSample,
    OrderCreate,
    OrderStatusPatch,
    OrderUpdate,
    PosWebhookBatchIn,
    PosWebhookReceiptIn,
    ProductCreate,
    ProductSupplierIn,
    ProductUpdate,
    ReceiptCreate,
    RefillOrderCreate,
    RegisterCreate,
    RegisterUpdate,
    SaleCreate,
    SalesRepCreate,
    SampleKey,
    ScanSampleRequest,
    SettingsUpdate,
    ShopCreate,
    ShopScope,
    ShopSwitch,
    StockPatch,
    SupplierCreate,
    SupplierUpdate,
    TestLlmRequest,
)

for _type, _ext in (
    ("application/javascript", ".js"),
    ("application/javascript", ".mjs"),
    ("text/css", ".css"),
    ("image/svg+xml", ".svg"),
    ("application/json", ".json"),
    ("font/woff2", ".woff2"),
    ("application/manifest+json", ".webmanifest"),
):
    mimetypes.add_type(_type, _ext)

MAX_UPLOAD_BYTES = 15 * 1024 * 1024

def require_local_or_admin(request: Request) -> None:
    path = request.url.path
    if path.startswith("/api/pos/registers/") and (path.endswith("/webhook") or path.endswith("/sync-batch")):
        return
    if path == "/api/health":
        return
    client_host = request.client.host if request.client else ""
    if client_host in ("", "testclient") or external_api.is_local_host(client_host):
        return
    admin_token = get_settings().admin_token
    supplied = (request.headers.get("x-admin-token") or "").strip()
    if admin_token and supplied and secrets.compare_digest(supplied, admin_token):
        return
    raise HTTPException(
        status_code=403,
        detail="Panel administracyjny jest dostępny lokalnie. Zewnętrzne integracje używają /api/v1 z kluczem API.",
    )


api = APIRouter(prefix="/api", dependencies=[Depends(require_local_or_admin)])


def get_conn(request: Request):
    conn = db.connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


Conn = Depends(get_conn)


def active(conn: sqlite3.Connection) -> int:
    return db.active_shop_id(conn)


def selected(conn: sqlite3.Connection) -> list[int]:
    return db.selected_shop_ids(conn)


def resolve_write_shop(
    conn: sqlite3.Connection,
    explicit_shop_id: int | None,
    ref_table: str | None = None,
    ref_id: int | None = None,
) -> int:
    if explicit_shop_id is not None:
        db.get_shop(conn, explicit_shop_id)
        return int(explicit_shop_id)
    sids = selected(conn)
    if len(sids) > 1 and ref_table and ref_id is not None:
        row = conn.execute(f"SELECT shop_id FROM {ref_table} WHERE id = ?", (int(ref_id),)).fetchone()
        if row is not None and int(row["shop_id"]) in sids:
            return int(row["shop_id"])
    return active(conn)


def _wake_outbox(request: Request) -> None:
    worker = getattr(request.app.state, "outbox_worker", None)
    if worker is not None:
        worker.wake()


@api.get("/health")
def health():
    return {"status": "ok", "version": "0.3.0"}


@api.get("/shops")
def shops(conn=Conn):
    return queries.list_shops(conn)


@api.post("/shops", status_code=201)
def create_shop(body: ShopCreate, request: Request, conn=Conn):
    shop_id = db.create_shop_with_register(
        conn,
        name=body.name,
        kind=body.kind,
        description=body.description,
        switch_to=body.switch_to,
        nip=body.nip,
        ksef_env=body.ksef_env,
    )
    _wake_outbox(request)
    state = queries.list_shops(conn)
    state["shop"] = queries.shop_dict(conn, shop_id)
    return state


@api.post("/shops/scope")
def set_shop_scope(body: ShopScope, conn=Conn):
    with db.transaction(conn):
        db.set_selected_shops(conn, body.shop_ids)
    return queries.list_shops(conn)


@api.post("/shops/switch")
def switch_shop(body: ShopSwitch, conn=Conn):
    with db.transaction(conn):
        db.set_active_shop(conn, body.shop_id)
    state = queries.list_shops(conn)
    state["shop"] = queries.shop_dict(conn, body.shop_id)
    return state


@api.post("/shops/load-sample")
def load_sample(body: LoadSample, request: Request, conn=Conn):
    shop_id = samples.load_sample(conn, body.sample_key)
    _wake_outbox(request)
    return {"active_shop_id": shop_id, "shop": queries.shop_dict(conn, shop_id), "stats": queries.shop_stats(conn, shop_id)}


@api.get("/dashboard")
def dashboard(days: int = Query(default=7, ge=1, le=90), conn=Conn):
    return queries.dashboard(conn, selected(conn), days=days)


@api.get("/products")
def products(
    q: str = "",
    category: str = "",
    brand: str = "",
    supplier_id: int | None = None,
    stock_filter: Literal["all", "low", "out", "uncategorized"] = "all",
    sort: Literal["urgency", "name", "stock_asc", "stock_desc", "sales_desc"] = "urgency",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    conn=Conn,
):
    return queries.list_products(
        conn,
        selected(conn),
        q=q,
        category=category,
        brand=brand,
        supplier_id=supplier_id,
        stock_filter=stock_filter,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@api.post("/products", status_code=201)
def create_product(body: ProductCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
    product_id = db.create_product(conn, shop_id, body.model_dump())
    _wake_outbox(request)
    return {"item": queries.get_product(conn, shop_id, product_id)}


@api.post("/products/auto-categorize")
def auto_categorize_products(body: AutoCategorizeRequest, request: Request, conn=Conn):
    res = categorizer.auto_categorize_shop(conn, selected(conn), dry_run=body.dry_run, only_uncategorized=body.only_uncategorized)
    if not body.dry_run and res["categorized_count"] > 0:
        _wake_outbox(request)
    return res


@api.post("/products/bulk-category")
def bulk_category_products(body: BulkCategoryRequest, request: Request, conn=Conn):
    updated = db.bulk_update_category(conn, selected(conn), body.product_ids, body.category, body.subcategory)
    _wake_outbox(request)
    return {"updated_count": updated, "category": body.category.strip()}


@api.get("/products/{product_id}")
def get_product(product_id: int, conn=Conn):
    return {"item": queries.get_product(conn, selected(conn), product_id)}


@api.put("/products/{product_id}")
def update_product(product_id: int, body: ProductUpdate, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "products", product_id, selected(conn), f"Produkt {product_id} nie istnieje")
    db.update_product(conn, shop_id, product_id, body.model_dump(exclude_unset=True))
    return {"item": queries.get_product(conn, shop_id, product_id)}


@api.patch("/products/{product_id}/stock")
def patch_stock(product_id: int, body: StockPatch, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "products", product_id, selected(conn), f"Produkt {product_id} nie istnieje")
    db.adjust_stock(conn, shop_id, product_id, body.delta, body.set_qty, body.reason)
    _wake_outbox(request)
    return {"item": queries.get_product(conn, shop_id, product_id)}


@api.post("/products/{product_id}/suppliers")
def upsert_product_supplier(product_id: int, body: ProductSupplierIn, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "products", product_id, selected(conn), f"Produkt {product_id} nie istnieje")
    db.upsert_product_supplier(conn, shop_id, product_id, body.model_dump())
    _wake_outbox(request)
    return {"item": queries.get_product(conn, shop_id, product_id)}


@api.delete("/products/{product_id}/suppliers/{supplier_id}")
def delete_product_supplier(product_id: int, supplier_id: int, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "products", product_id, selected(conn), f"Produkt {product_id} nie istnieje")
    db.remove_product_supplier(conn, shop_id, product_id, supplier_id)
    _wake_outbox(request)
    return {"item": queries.get_product(conn, shop_id, product_id)}


@api.delete("/products/{product_id}")
def delete_product(product_id: int, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "products", product_id, selected(conn), f"Produkt {product_id} nie istnieje")
    db.delete_product(conn, shop_id, product_id)
    return {"deleted": True, "id": product_id}


@api.get("/categories")
def categories(conn=Conn):
    return queries.list_categories(conn, selected(conn))


@api.post("/categories", status_code=201)
def create_category(body: CategoryCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id)
    cat_id = db.create_category(conn, shop_id, body.name, body.icon_key)
    _wake_outbox(request)
    return {"item": queries.get_category(conn, shop_id, cat_id)}


@api.delete("/categories/{category_id}")
def delete_category(category_id: int, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "categories", category_id, selected(conn), f"Kategoria {category_id} nie istnieje")
    db.delete_category(conn, shop_id, category_id)
    _wake_outbox(request)
    return {"deleted": True, "id": category_id}


@api.get("/suppliers")
def suppliers(conn=Conn):
    return queries.list_suppliers(conn, selected(conn))


@api.post("/suppliers", status_code=201)
def create_supplier(body: SupplierCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id)
    supplier_id = db.create_supplier(conn, shop_id, body.model_dump())
    _wake_outbox(request)
    return {"item": queries.get_supplier(conn, shop_id, supplier_id)}


@api.put("/suppliers/{supplier_id}")
def update_supplier(supplier_id: int, body: SupplierUpdate, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "suppliers", supplier_id, selected(conn), f"Dostawca {supplier_id} nie istnieje")
    db.update_supplier(conn, shop_id, supplier_id, body.model_dump(exclude_unset=True))
    _wake_outbox(request)
    return {"item": queries.get_supplier(conn, shop_id, supplier_id)}


@api.get("/sales-reps")
def sales_reps(conn=Conn):
    return queries.list_sales_reps(conn, selected(conn))


@api.post("/sales-reps", status_code=201)
def create_sales_rep(body: SalesRepCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
    rep_id = db.create_sales_rep(conn, shop_id, body.model_dump())
    _wake_outbox(request)
    return {"item": queries.get_sales_rep(conn, shop_id, rep_id)}


@api.get("/orders")
def orders(order_type: Literal["all", "supplier", "customer"] = "all", status: str = "", conn=Conn):
    return queries.list_orders(conn, selected(conn), order_type, status)


@api.post("/orders", status_code=201)
def create_order(body: OrderCreate, request: Request, conn=Conn):
    ref_table = "suppliers" if body.supplier_id is not None else "products"
    ref_id = body.supplier_id if body.supplier_id is not None else (body.items[0].product_id if body.items else None)
    shop_id = resolve_write_shop(conn, body.shop_id, ref_table, ref_id)
    order_id = db.create_order(
        conn,
        shop_id,
        body.order_type,
        [i.model_dump() for i in body.items],
        counterparty_name=body.counterparty_name,
        supplier_id=body.supplier_id,
        sales_rep_id=body.sales_rep_id,
        expected_date=body.expected_date,
        notes=body.notes,
        status=body.status,
        origin=body.origin,
    )
    _wake_outbox(request)
    return {"item": queries.get_order(conn, shop_id, order_id)}


@api.post("/orders/from-refill", status_code=201)
def create_order_from_refill(body: RefillOrderCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
    custom = [i.model_dump() for i in body.items] if body.items else None
    order_id, subject, email = forecast.create_refill_order(
        conn,
        shop_id,
        body.supplier_id,
        custom_items=custom,
        status=body.status,
        sales_rep_id=body.sales_rep_id,
        expected_date=body.expected_date,
        notes=body.notes,
    )
    _wake_outbox(request)
    return {"order": queries.get_order(conn, shop_id, order_id), "email_subject": subject, "email_body": email}


@api.put("/orders/{order_id}")
def update_order(order_id: int, body: OrderUpdate, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "orders", order_id, selected(conn), f"Zamówienie {order_id} nie istnieje")
    db.update_order(
        conn,
        shop_id,
        order_id,
        [i.model_dump() for i in body.items],
        counterparty_name=body.counterparty_name,
        supplier_id=body.supplier_id,
        sales_rep_id=body.sales_rep_id,
        expected_date=body.expected_date,
        notes=body.notes,
        status=body.status,
    )
    _wake_outbox(request)
    return {"item": queries.get_order(conn, shop_id, order_id)}


@api.patch("/orders/{order_id}/status")
def order_status(order_id: int, body: OrderStatusPatch, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "orders", order_id, selected(conn), f"Zamówienie {order_id} nie istnieje")
    received = [i.model_dump() for i in body.received_items] if body.received_items else None
    db.set_order_status(conn, shop_id, order_id, body.status, received_items=received)
    _wake_outbox(request)
    return {"item": queries.get_order(conn, shop_id, order_id)}


@api.delete("/orders/{order_id}")
def delete_order(order_id: int, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "orders", order_id, selected(conn), f"Zamówienie {order_id} nie istnieje")
    db.delete_order(conn, shop_id, order_id)
    return {"deleted": True, "id": order_id}


@api.get("/receipts")
def receipts(
    q: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    conn=Conn,
):
    return queries.list_receipts(conn, selected(conn), q=q, page=page, page_size=page_size)


@api.post("/receipts", status_code=201)
def create_receipt(body: ReceiptCreate, request: Request, conn=Conn):
    ref_table = "suppliers" if body.supplier_id is not None else "products"
    ref_id = body.supplier_id if body.supplier_id is not None else (body.items[0].product_id if body.items else None)
    shop_id = resolve_write_shop(conn, body.shop_id, ref_table, ref_id)
    receipt_id = db.create_receipt(
        conn,
        shop_id,
        [i.model_dump() for i in body.items],
        supplier_id=body.supplier_id,
        doc_number=body.doc_number,
        notes=body.notes,
    )
    _wake_outbox(request)
    return {"item": queries.get_receipt(conn, shop_id, receipt_id)}


@api.get("/pos/registers")
def pos_registers(conn=Conn):
    return queries.list_registers(conn, selected(conn))


@api.post("/pos/registers", status_code=201)
def create_pos_register(body: RegisterCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id)
    reg_id = db.create_register(conn, shop_id, body.model_dump())
    _wake_outbox(request)
    return {"item": queries.get_register(conn, shop_id, reg_id)}


@api.put("/pos/registers/{register_id}")
def update_pos_register(register_id: int, body: RegisterUpdate, conn=Conn):
    shop_id = db.update_register(conn, register_id, body.model_dump(exclude_unset=True))
    return {"item": queries.get_register(conn, shop_id, register_id)}


@api.get("/pos/serial-ports")
def pos_serial_ports():
    return {"ports": pos_connector.list_serial_ports()}


@api.post("/pos/registers/{register_id}/test")
async def test_pos_register(register_id: int, conn=Conn):
    row = conn.execute("SELECT * FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
    if row is None:
        raise db.NotFoundError(f"Kasa {register_id} nie istnieje")
    result = await run_in_threadpool(pos_connector.test_register_connection, dict(row))
    next_status = "online" if result.get("ok") else "offline"
    conn.execute(
        "UPDATE pos_registers SET status = ?, last_sync_at = ? WHERE id = ?",
        (next_status, db.now_iso(), register_id),
    )
    conn.commit()
    result["item"] = queries.get_register(conn, int(row["shop_id"]), register_id)
    return result


@api.post("/pos/registers/{register_id}/poll-folder")
def poll_pos_register_folder(register_id: int, request: Request, conn=Conn):
    row = conn.execute("SELECT id, shop_id FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
    if row is None:
        raise db.NotFoundError(f"Kasa {register_id} nie istnieje")
    result = pos_connector.poll_register_watch_folder(conn, register_id)
    _wake_outbox(request)
    result["item"] = queries.get_register(conn, int(row["shop_id"]), register_id)
    return result


@api.post("/pos/registers/{register_id}/webhook")
def pos_register_webhook(register_id: int, body: PosWebhookReceiptIn, request: Request, conn=Conn):
    row = conn.execute("SELECT id, shop_id, webhook_token FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
    if row is None:
        raise db.NotFoundError(f"Kasa {register_id} nie istnieje")
    expected = (row["webhook_token"] or "").strip()
    provided = (request.headers.get("X-POS-Token") or "").strip()
    if expected and (not provided or not secrets.compare_digest(provided, expected)):
        return JSONResponse(status_code=401, content={"detail": "Nieprawidłowy token webhooka kasy (X-POS-Token)"})
    try:
        out = pos_connector.ingest_webhook_receipt(conn, register_id, body.model_dump())
    except ValueError as exc:
        raise db.InputError(str(exc)) from exc
    _wake_outbox(request)
    return out


@api.post("/pos/registers/{register_id}/sync-batch")
def pos_register_sync_batch(register_id: int, body: PosWebhookBatchIn, request: Request, conn=Conn):
    row = conn.execute("SELECT id, shop_id, webhook_token FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
    if row is None:
        raise db.NotFoundError(f"Kasa {register_id} nie istnieje")
    expected = (row["webhook_token"] or "").strip()
    supplied = (request.headers.get("x-pos-token") or "").strip()
    if expected and (not supplied or not secrets.compare_digest(supplied, expected)):
        return JSONResponse(status_code=401, content={"detail": "Nieprawidłowy token webhooka kasy (X-POS-Token)"})
    out = pos_connector.ingest_webhook_batch(conn, register_id, [r.model_dump() for r in body.receipts])
    _wake_outbox(request)
    return out


@api.get("/pos/plu-export")
def pos_plu_export(
    format: Literal["posnet_csv", "novitus_xml", "subiekt_kasiarz_csv"] = "posnet_csv",
    shop_id: int | None = None,
    conn=Conn,
):
    sid = resolve_write_shop(conn, shop_id)
    raw, media_type, filename = pos_connector.export_plu_catalog(conn, sid, fmt=format)
    return Response(
        content=raw,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _optional_int(value: str | None, field_name: str) -> int | None:
    if value is None or not str(value).strip():
        return None
    try:
        return int(str(value).strip())
    except ValueError as exc:
        raise db.InputError(f"Nieprawidłowa wartość parametru {field_name}") from exc


@api.get("/sales/day")
def sales_day(
    date: str = Query(...),
    register_id: str | None = None,
    conn=Conn,
):
    return queries.sales_day_drilldown(conn, selected(conn), date, register_id=_optional_int(register_id, "register_id"))


@api.get("/sales")
def sales(
    days: int = Query(default=30, ge=1, le=366),
    register_id: str | None = None,
    payment_method: str = "",
    q: str = "",
    day: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    conn=Conn,
):
    return queries.list_sales(
        conn,
        selected(conn),
        days=days,
        register_id=_optional_int(register_id, "register_id"),
        payment_method=payment_method,
        q=q,
        day=day,
        page=page,
        page_size=page_size,
    )


@api.post("/sales", status_code=201)
def create_sale(body: SaleCreate, request: Request, conn=Conn):
    ref_id = body.items[0].product_id if body.items else None
    shop_id = resolve_write_shop(conn, body.shop_id, "products", ref_id)
    sale_id, _ = db.create_sale(
        conn,
        shop_id,
        [i.model_dump() for i in body.items],
        payment_method=body.payment_method,
        sold_at=body.sold_at,
        register_id=body.register_id,
        fiscal_number=body.fiscal_number,
        cashier_name=body.cashier_name,
        source="manual",
        receipt_format=body.receipt_format,
        eparagon_kid=body.eparagon_kid,
    )
    _wake_outbox(request)
    return {"item": queries.get_sale(conn, shop_id, sale_id)}


@api.get("/invoices")
def invoices(
    q: str = "",
    doc_type: Literal["all", "purchase", "sale", "return"] = "all",
    status: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    conn=Conn,
):
    return queries.list_invoices(
        conn,
        selected(conn),
        q=q,
        doc_type=doc_type,
        status=status,
        page=page,
        page_size=page_size,
    )


@api.post("/invoices", status_code=201)
def create_invoice(body: InvoiceCreate, request: Request, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
    invoice_id = db.create_invoice(
        conn,
        shop_id,
        body.doc_type,
        body.counterparty,
        counterparty_nip=body.counterparty_nip,
        ksef_number=body.ksef_number,
        supplier_id=body.supplier_id,
        issue_date=body.issue_date,
        sale_date=body.sale_date,
        due_date=body.due_date,
        payment_method=body.payment_method,
        bank_account=body.bank_account,
        total_net=body.total_net,
        vat_rate=body.vat_rate,
        status=body.status,
        notes=body.notes,
        items=[i.model_dump() for i in body.items or []],
        auto_create_receipt=body.auto_create_receipt,
    )
    _wake_outbox(request)
    return {"item": queries.get_invoice(conn, shop_id, invoice_id)}


@api.post("/invoices/{invoice_id}/receive-pz")
def invoice_receive_pz(invoice_id: int, request: Request, body: InvoiceReceivePzBody | None = None, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
    custom = [i.model_dump() for i in body.items] if body and body.items else None
    inv_id, rec_id = db.receive_invoice_pz(conn, shop_id, invoice_id, custom_items=custom)
    _wake_outbox(request)
    return {"invoice": queries.get_invoice(conn, shop_id, inv_id), "receipt": queries.get_receipt(conn, shop_id, rec_id)}


@api.patch("/invoices/{invoice_id}")
def patch_invoice(invoice_id: int, body: InvoicePatch, request: Request, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
    db.update_invoice(conn, shop_id, invoice_id, status=body.status, accounting_exported=body.accounting_exported)
    _wake_outbox(request)
    return {"item": queries.get_invoice(conn, shop_id, invoice_id)}


@api.post("/invoices/{invoice_id}/verify-vat")
def invoice_verify_vat(invoice_id: int, request: Request, body: InvoiceVerifyVatBody | None = None, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
    force = bool(body.force_refresh) if body is not None else False
    res = vat_whitelist.verify_invoice_vat(conn, shop_id, invoice_id, force_refresh=force)
    _wake_outbox(request)
    return res


@api.get("/invoices/{invoice_id}/fa3-xml")
def invoice_fa3_xml(invoice_id: int, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
    xml_text, filename = ksef.get_invoice_fa3_xml(conn, shop_id, invoice_id)
    return Response(
        content=xml_text.encode("utf-8"),
        media_type="application/xml; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@api.post("/invoices/{invoice_id}/ksef-send")
def invoice_ksef_send(invoice_id: int, request: Request, body: KsefSendBody | None = None, conn=Conn):
    shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
    offline = bool(body.offline_mode) if body is not None else False
    res = ksef.send_invoice_to_ksef(conn, shop_id, invoice_id, offline_mode=offline)
    _wake_outbox(request)
    return res


@api.get("/vat/nip/{nip}")
def vat_lookup_nip(nip: str, refresh: bool = False, date: str | None = None, conn=Conn):
    return vat_whitelist.lookup_nip(conn, nip, date_str=date, force_refresh=refresh)


@api.get("/vat/check-account")
def vat_check_account(
    nip: str = Query(...),
    account: str = Query(...),
    invoice_id: int | None = None,
    date: str | None = None,
    request: Request = None,
    conn=Conn,
):
    res = vat_whitelist.check_bank_account(conn, nip, account, date_str=date)
    if invoice_id is not None:
        shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
        if res.get("ok"):
            status_val = "verified_account_ok" if res.get("assigned") else "verified_account_mismatch"
            db.update_invoice(
                conn,
                shop_id,
                invoice_id,
                bank_account=res.get("account") or account,
                vat_check_status=status_val,
                vat_request_id=res.get("request_id") or "",
            )
            res["vat_check_status"] = status_val
        else:
            db.update_invoice(conn, shop_id, invoice_id, vat_check_status="error")
            res["vat_check_status"] = "error"
        res["invoice"] = queries.get_invoice(conn, shop_id, invoice_id)
        if request is not None:
            _wake_outbox(request)
    return res


@api.get("/ksef/status")
def ksef_status(check_live: bool = False):
    client = ksef.KsefClient()
    out = client.get_status(check_live=check_live)
    out["offline_cert"] = ksef.offline_certificate_status()
    return out


@api.get("/ksef/offline-queue")
def ksef_offline_queue(conn=Conn):
    return ksef.list_offline_queue(conn, selected(conn))


@api.post("/ksef/retry-offline")
def ksef_retry_offline(request: Request, conn=Conn):
    res = ksef.retry_offline_queue(conn, selected(conn))
    _wake_outbox(request)
    return res


@api.post("/ksef/offline-cert/generate-test")
def ksef_generate_test_offline_cert(request: Request, conn=Conn):
    cfg = get_settings()
    shop = queries.shop_dict(conn, active(conn))
    nip = cfg.ksef_nip or shop.get("nip") or "5260250274"
    dest_dir = request.app.state.db_path.parent / "certs"
    bundle = ksef.generate_test_offline_certificate(nip, dest_dir=dest_dir)
    settings_store.update_env_file(
        request.app.state.env_path,
        {
            "STOK_KSEF_OFFLINE_CERT_PATH": bundle["cert_path"],
            "STOK_KSEF_OFFLINE_KEY_PATH": bundle["key_path"],
            "STOK_KSEF_OFFLINE_CERT_SERIAL": bundle["serial"],
        },
        clear_keys=["STOK_KSEF_OFFLINE_KEY_PASSWORD"],
    )
    return {
        "ok": True,
        "offline_cert": ksef.offline_certificate_status(),
    }


@api.post("/ksef/offline-cert/upload")
async def ksef_upload_offline_cert(request: Request):
    form = await request.form()
    cert_upload = form.get("cert_file")
    key_upload = form.get("key_file")
    if cert_upload is None or not hasattr(cert_upload, "read"):
        raise db.InputError("Brak pliku certyfikatu PEM (cert_file)")
    if key_upload is None or not hasattr(key_upload, "read"):
        raise db.InputError("Brak pliku klucza prywatnego PEM (key_file)")
    cert_bytes = await cert_upload.read()
    key_bytes = await key_upload.read()
    password = str(form.get("password") or "")
    dest_dir = request.app.state.db_path.parent / "certs"
    bundle = ksef.save_uploaded_offline_certificate(cert_bytes, key_bytes, password=password, dest_dir=dest_dir)
    updates = {
        "STOK_KSEF_OFFLINE_CERT_PATH": bundle["cert_path"],
        "STOK_KSEF_OFFLINE_KEY_PATH": bundle["key_path"],
        "STOK_KSEF_OFFLINE_CERT_SERIAL": bundle["serial"],
    }
    clear_keys: list[str] = []
    if password:
        updates["STOK_KSEF_OFFLINE_KEY_PASSWORD"] = password
    else:
        clear_keys.append("STOK_KSEF_OFFLINE_KEY_PASSWORD")
    settings_store.update_env_file(request.app.state.env_path, updates, clear_keys=clear_keys)
    return {
        "ok": True,
        "offline_cert": ksef.offline_certificate_status(),
    }


@api.delete("/ksef/offline-cert")
def ksef_delete_offline_cert(request: Request):
    cfg = get_settings()
    for raw_path in (cfg.ksef_offline_cert_path, cfg.ksef_offline_key_path):
        if raw_path:
            p = Path(raw_path)
            if p.is_file() and (request.app.state.db_path.parent / "certs").resolve() in p.resolve().parents:
                try:
                    p.unlink()
                except OSError:
                    pass
    settings_store.update_env_file(
        request.app.state.env_path,
        {},
        clear_keys=[
            "STOK_KSEF_OFFLINE_CERT_PATH",
            "STOK_KSEF_OFFLINE_KEY_PATH",
            "STOK_KSEF_OFFLINE_KEY_PASSWORD",
            "STOK_KSEF_OFFLINE_CERT_SERIAL",
        ],
    )
    return {"ok": True, "offline_cert": ksef.offline_certificate_status()}


@api.post("/ksef/test-connection")
async def ksef_test_connection(body: KsefTestBody | None = None):
    env = body.env if body is not None else None
    nip = body.nip if body is not None else None
    token = body.token if body is not None else None
    return await run_in_threadpool(ksef.test_ksef_connection, env, nip, token)


@api.post("/ksef/import-xml")
async def ksef_import_xml(request: Request):
    content_type = request.headers.get("content-type", "")
    ksef_number = ""
    doc_type = "purchase"
    shop_id: int | None = None
    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise db.InputError("Brak pliku XML w polu file")
        data = await upload.read()
        if not data:
            raise db.InputError("Plik XML jest pusty")
        if len(data) > MAX_UPLOAD_BYTES:
            raise db.InputError("Plik jest większy niż 15 MB")
        xml_text, _ = normalizer.decode_bytes(data)
        ksef_number = str(form.get("ksef_number") or "").strip()
        doc_type = str(form.get("doc_type") or "purchase").strip() or "purchase"
        shop_id = _optional_int(form.get("shop_id"), "shop_id")
    else:
        try:
            body = KsefImportXmlBody.model_validate(await request.json())
        except ValueError as exc:
            raise db.InputError("Wyślij plik XML w polu file albo JSON z polem xml") from exc
        xml_text = body.xml
        ksef_number = body.ksef_number
        doc_type = body.doc_type
        shop_id = body.shop_id

    conn = db.connect(request.app.state.db_path)
    try:
        target_shop = resolve_write_shop(conn, shop_id)
        res = ksef.import_fa3_to_db(conn, target_shop, xml_text, ksef_number=ksef_number, doc_type=doc_type)
    finally:
        conn.close()
    _wake_outbox(request)
    return res


@api.post("/ksef/import-sample")
def ksef_import_sample(request: Request, shop_id: int | None = None, conn=Conn):
    target_shop = resolve_write_shop(conn, shop_id)
    res = ksef.import_sample_fa3(conn, target_shop)
    _wake_outbox(request)
    return res


@api.post("/ksef/sync")
def ksef_sync(request: Request, body: KsefSyncBody | None = None, conn=Conn):
    days = body.days if body is not None else 30
    target_shop = resolve_write_shop(conn, body.shop_id if body is not None else None)
    client = ksef.KsefClient()
    res = client.fetch_incoming_invoices(conn, target_shop, days=days)
    if res.get("imported"):
        _wake_outbox(request)
    return res


@api.get("/accounting/summary")
def accounting_summary(
    date_from: str | None = None,
    date_to: str | None = None,
    conn=Conn,
):
    return accounting.get_accounting_summary(conn, selected(conn), date_from=date_from, date_to=date_to)


@api.get("/accounting/export")
def accounting_export(
    format: Literal["zip", "jpk_mag", "vat_csv", "sales_csv"] = Query(default="zip"),
    date_from: str | None = None,
    date_to: str | None = None,
    conn=Conn,
):
    sids = selected(conn)
    d_from, d_to = accounting.resolve_date_range(date_from, date_to)
    if format == "jpk_mag":
        data = accounting.export_jpk_mag_xml(conn, sids, d_from, d_to)
        return Response(
            content=data,
            media_type="application/xml; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="jpk_mag_{d_from}_{d_to}.xml"'},
        )
    if format == "vat_csv":
        data = accounting.export_vat_register_csv(conn, sids, d_from, d_to)
        return Response(
            content=data,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="rejestr_vat_{d_from}_{d_to}.csv"'},
        )
    if format == "sales_csv":
        data = accounting.export_sales_daily_csv(conn, sids, d_from, d_to)
        return Response(
            content=data,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="raport_pos_dzienny_{d_from}_{d_to}.csv"'},
        )
    data = accounting.export_accounting_zip(conn, sids, d_from, d_to)
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="ksiegowosc_{d_from}_{d_to}.zip"'},
    )


@api.get("/import/sample-files")
def import_sample_files():
    samples.ensure_sample_files()
    return {"files": samples.SAMPLE_FILES}


@api.get("/import/profiles")
def import_profiles(conn=Conn):
    return normalizer.list_profiles(conn)


@api.post("/import/preview")
async def import_preview(request: Request):
    content_type = request.headers.get("content-type", "")
    delimiter = None
    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise db.InputError("Brak pliku w polu file")
        data = await upload.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise db.InputError("Plik jest większy niż 15 MB")
        if not data.strip():
            raise db.InputError("Plik jest pusty")
        text, encoding = normalizer.decode_bytes(data)
        filename = upload.filename or "import"
        delimiter = form.get("delimiter") or None
    else:
        try:
            body = ImportPreviewText.model_validate(await request.json())
        except ValueError as exc:
            raise db.InputError("Wyślij plik w polu file albo JSON z raw_text i filename") from exc
        text, encoding, filename, delimiter = body.raw_text, "utf-8", body.filename, body.delimiter
    return await run_in_threadpool(_preview, request.app.state.db_path, text, filename, encoding, delimiter)


def _preview(db_path: Path, text: str, filename: str, encoding: str, delimiter: str | None) -> dict:
    conn = db.connect(db_path)
    try:
        return normalizer.preview(conn, text, filename=filename, encoding=encoding, delimiter=delimiter)
    finally:
        conn.close()


@api.post("/import/preview-sample")
def import_preview_sample(body: SampleKey, conn=Conn):
    samples.ensure_sample_files()
    path = samples.sample_file_path(body.key)
    if not path.exists():
        raise db.NotFoundError(f"Brak pliku {path.name}")
    text, encoding = normalizer.decode_bytes(path.read_bytes())
    return normalizer.preview(conn, text, filename=path.name, encoding=encoding)


@api.post("/import/commit")
def import_commit(body: ImportCommit, request: Request, conn=Conn):
    res = normalizer.commit(
        conn,
        body.raw_text,
        filename=body.filename,
        import_kind=body.import_kind,
        mapping=body.mapping,
        mode=body.mode,
        delimiter=body.delimiter,
        shop_name=body.shop_name,
        register_id=body.register_id,
        save_profile_name=body.save_profile_name,
        encoding=body.encoding,
        shop_id=body.shop_id,
        row_overrides=body.row_overrides,
        auto_generate_sku=body.auto_generate_sku,
    )
    _wake_outbox(request)
    return res


@api.get("/events")
def events(limit: int = Query(default=30, ge=1, le=200), conn=Conn):
    return outbox.list_events(conn, selected(conn), limit=limit)


@api.get("/settings")
def get_settings_api(request: Request, conn=Conn):
    return settings_store.get_settings_payload(conn, request.app.state.db_path, request.app.state.env_path)


@api.put("/settings")
def put_settings_api(body: SettingsUpdate, request: Request, conn=Conn):
    payload = body.model_dump(exclude_unset=True)
    quick_raw = str(payload.get("quick_api_key") or "").strip()
    detected = settings_store.detect_provider_from_key(quick_raw) if quick_raw else None
    updated = settings_store.apply_settings_update(
        request.app.state.env_path,
        payload,
    )
    result = settings_store.get_settings_payload(
        conn,
        request.app.state.db_path,
        request.app.state.env_path,
        settings=updated,
    )
    if detected is not None:
        result["detected_provider"] = detected
    return result


@api.post("/settings/test-llm")
async def test_settings_llm(body: TestLlmRequest | None = None):
    provider = body.provider if body is not None else None
    return await run_in_threadpool(llm_providers.test_connection, None, provider)


@api.get("/api-keys")
def get_api_keys(conn=Conn):
    return {
        "status": external_api.external_api_status(),
        "items": db.list_api_keys(conn),
        "shops": queries.list_shops(conn)["shops"],
    }


@api.post("/api-keys", status_code=201)
def create_api_key_route(body: ApiKeyCreate, conn=Conn):
    raw_key, prefix, key_hash = external_api.generate_api_key()
    item = db.create_api_key(
        conn,
        name=body.name,
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=list(body.scopes),
        shop_id=body.shop_id,
    )
    return {
        "item": item,
        "secret_key": raw_key,
        "status": external_api.external_api_status(),
    }


@api.patch("/api-keys/{key_id}")
def update_api_key_route(key_id: int, body: ApiKeyUpdate, conn=Conn):
    item = db.update_api_key(
        conn,
        key_id,
        name=body.name,
        scopes=list(body.scopes) if body.scopes is not None else None,
        shop_id=body.shop_id,
        shop_id_set="shop_id" in body.model_fields_set,
    )
    return {"item": item}


@api.post("/api-keys/{key_id}/revoke")
def revoke_api_key_route(key_id: int, conn=Conn):
    item = db.revoke_api_key(conn, key_id)
    return {"item": item}


@api.delete("/api-keys/{key_id}")
def delete_api_key_route(key_id: int, conn=Conn):
    db.delete_api_key(conn, key_id)
    return {"deleted": True, "id": key_id}


def _scan_document_sync(
    db_path: Path,
    filename: str,
    content_type: str | None,
    data: bytes,
    doc_kind: str,
    shop_id: int | None,
) -> dict:
    conn = db.connect(db_path)
    try:
        target_shop = resolve_write_shop(conn, shop_id)
        return scanner.scan_document(conn, target_shop, filename, content_type, data, doc_kind=doc_kind)
    finally:
        conn.close()


@api.post("/documents/scan")
async def scan_document_api(request: Request):
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        raise db.InputError("Brak pliku w polu file")
    data = await upload.read()
    if not data:
        raise db.InputError("Plik jest pusty")
    if len(data) > scanner.MAX_SCAN_BYTES:
        raise db.InputError("Plik jest większy niż 10 MB")
    filename = upload.filename or "dokument.jpg"
    content_type = getattr(upload, "content_type", None)
    raw_kind = str(form.get("doc_kind") or "auto").strip().lower()
    raw_shop = form.get("shop_id")
    shop_id: int | None = None
    if raw_shop is not None and str(raw_shop).strip():
        try:
            shop_id = int(str(raw_shop).strip())
        except ValueError as exc:
            raise db.InputError("Nieprawidłowy identyfikator sklepu") from exc
    return await run_in_threadpool(
        _scan_document_sync,
        request.app.state.db_path,
        filename,
        content_type,
        data,
        raw_kind,
        shop_id,
    )


@api.post("/documents/scan-sample")
def scan_sample_api(body: ScanSampleRequest, conn=Conn):
    shop_id = resolve_write_shop(conn, body.shop_id)
    return scanner.scan_sample_document(conn, shop_id, doc_kind=body.doc_kind)


def _error(status: int):
    async def handler(request: Request, exc: Exception):
        return JSONResponse(status_code=status, content={"detail": str(exc)})

    return handler


def _frontend_routes(app: FastAPI) -> None:
    @app.get("/", include_in_schema=False)
    def index():
        index_file = app.state.frontend_dir / "index.html"
        if index_file.is_file():
            return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
        return JSONResponse({"app": "Stok", "status": "ok", "message": "Frontend not found, API is available under /api", "docs": "/docs"})

    @app.get("/{path:path}", include_in_schema=False)
    def static_file(path: str):
        if path.startswith("api/") or path == "api":
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        root = app.state.frontend_dir.resolve()
        target = (root / path).resolve()
        if root in target.parents and target.is_file():
            return FileResponse(target, headers={"Cache-Control": "no-cache"})
        index_file = root / "index.html"
        if "." not in Path(path).name and index_file.is_file():
            return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
        return JSONResponse(status_code=404, content={"detail": "Not Found"})


def create_app(
    db_path: Path | str | None = None,
    frontend_dir: Path | str | None = None,
    env_path: Path | str | None = None,
) -> FastAPI:
    settings = get_settings()
    path = Path(db_path) if db_path else settings.db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = db.connect(path)
    try:
        db.init_schema(conn)
        samples.ensure_seeded(conn)
    finally:
        conn.close()
    try:
        db.create_startup_backup(path)
    except Exception:
        pass

    worker = outbox.OutboxWorker(path, poll_seconds=settings.outbox_poll_seconds)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        worker.start()
        try:
            yield
        finally:
            await worker.stop()

    app = FastAPI(title="Stok", version="0.3.0", lifespan=lifespan)
    app.state.db_path = path
    app.state.frontend_dir = Path(frontend_dir) if frontend_dir else FRONTEND_DIR
    app.state.env_path = Path(env_path) if env_path else resolve_env_path()
    app.state.outbox_worker = worker
    app.add_exception_handler(db.NotFoundError, _error(404))
    app.add_exception_handler(db.ConflictError, _error(409))
    app.add_exception_handler(db.InputError, _error(400))
    app.add_exception_handler(normalizer.ImportFormatError, _error(400))
    app.add_exception_handler(sqlite3.IntegrityError, _error(409))
    app.include_router(api)
    app.include_router(external_api.v1_router)
    _frontend_routes(app)
    return app


def run() -> None:
    settings = get_settings()
    app = create_app()
    print(f"Stok v3: http://{settings.host}:{settings.port} (baza: {settings.db_path})")
    uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")
