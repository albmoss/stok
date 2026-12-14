import json
import math
import re
import sqlite3
from datetime import timedelta

from . import db, forecast, outbox
from .textutil import fold

_FTS_TOKEN_RE = re.compile(r"[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+", re.UNICODE)


def _fts_query(q: str) -> str:
    raw_tokens = _FTS_TOKEN_RE.findall(q or "")
    parts: list[str] = []
    for tok in raw_tokens[:8]:
        clean = tok.replace('"', "").strip()
        if not clean:
            continue
        low = clean.lower()
        variants = {clean}
        if "l" in low and len(low) <= 24:
            first_l = low.find("l")
            variants.add(low[:first_l] + "ł" + low[first_l + 1 :])
            if low.count("l") <= 2:
                variants.add(low.replace("l", "ł"))
        if "ł" in low:
            variants.add(low.replace("ł", "l"))
        if len(variants) == 1:
            parts.append(f'"{clean}"*')
        else:
            joined = " OR ".join(f'"{v}"*' for v in sorted(variants))
            parts.append(f"({joined})")
    return " ".join(parts)


def shop_dict(conn: sqlite3.Connection, shop_id: int) -> dict:
    row = db.get_shop(conn, shop_id)
    counts = conn.execute(
        "SELECT COUNT(*) AS total, "
        "SUM(CASE WHEN stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_cnt, "
        "SUM(CASE WHEN category = 'Bez kategorii' OR TRIM(category) = '' THEN 1 ELSE 0 END) AS uncat_cnt "
        "FROM products WHERE shop_id = ? AND active = 1",
        (shop_id,),
    ).fetchone()
    return {
        "id": row["id"],
        "code": row["code"],
        "name": row["name"],
        "kind": row["kind"],
        "description": row["description"],
        "product_count": int(counts["total"] or 0),
        "low_stock_count": int(counts["low_cnt"] or 0),
        "uncategorized_count": int(counts["uncat_cnt"] or 0),
    }


def shop_stats(conn: sqlite3.Connection, shop_id: int) -> dict:
    row = conn.execute(
        "SELECT COUNT(*) AS products, "
        "SUM(CASE WHEN stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_stock, "
        "SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_of_stock, "
        "SUM(CASE WHEN category = 'Bez kategorii' OR TRIM(category) = '' THEN 1 ELSE 0 END) AS uncategorized "
        "FROM products WHERE shop_id = ? AND active = 1",
        (shop_id,),
    ).fetchone()
    suppliers = conn.execute("SELECT COUNT(*) FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchone()[0]
    sales_count = conn.execute("SELECT COUNT(*) FROM sales WHERE shop_id = ?", (shop_id,)).fetchone()[0]
    return {
        "products": int(row["products"] or 0),
        "low_stock": int(row["low_stock"] or 0),
        "out_of_stock": int(row["out_of_stock"] or 0),
        "uncategorized": int(row["uncategorized"] or 0),
        "suppliers": int(suppliers),
        "sales": int(sales_count),
    }


def list_shops(conn: sqlite3.Connection) -> dict:
    active_id = db.active_shop_id(conn)
    rows = conn.execute("SELECT id FROM shops ORDER BY id ASC").fetchall()
    return {"active_shop_id": active_id, "shops": [shop_dict(conn, r["id"]) for r in rows]}


def _product_dict(row: sqlite3.Row, metric: forecast.Metric | None = None) -> dict:
    avg_daily = metric.avg_daily if metric else round(float(row["avg_daily_sales"]), 2)
    days_left = metric.days_left if metric else forecast.days_of_cover(float(row["stock_qty"]), avg_daily)
    if metric is not None:
        suggested = metric.recommended_order
    else:
        lead = int(row["lead_time_days"]) if row["lead_time_days"] is not None else forecast.DEFAULT_LEAD_TIME_DAYS
        inc = float(row["incoming_qty"] or 0.0)
        suggested = forecast.recommended_order(
            avg_daily,
            float(row["stock_qty"]),
            inc,
            lead,
            float(row["min_stock"]),
            forecast.safety_days(row["category"]),
            int(row["pack_size"] or 1),
        )
    return {
        "id": row["id"],
        "sku": row["sku"],
        "ean": row["ean"],
        "plu": row["plu"],
        "name": row["name"],
        "brand": row["brand"],
        "manufacturer": row["manufacturer"],
        "variant_size": row["variant_size"],
        "pack_size": int(row["pack_size"] or 1),
        "category": row["category"],
        "subcategory": row["subcategory"],
        "unit": row["unit"],
        "purchase_price": float(row["purchase_price"]),
        "sell_price": float(row["sell_price"]),
        "vat_rate": float(row["vat_rate"]),
        "ptu_letter": row["ptu_letter"],
        "stock_qty": float(row["stock_qty"]),
        "min_stock": float(row["min_stock"]),
        "shelf_life_days": row["shelf_life_days"],
        "supplier_id": row["supplier_id"],
        "supplier_name": row["supplier_name"],
        "sales_rep_id": row["sales_rep_id"],
        "sales_rep_name": row["sales_rep_name"],
        "avg_daily_sales": avg_daily,
        "days_left": days_left,
        "suggested_order_qty": suggested,
        "active": bool(row["active"]),
    }


def get_product(conn: sqlite3.Connection, shop_id: int, product_id: int) -> dict:
    row = conn.execute(
        "SELECT p.*, s.name AS supplier_name, s.lead_time_days, sr.full_name AS sales_rep_name, "
        "0.0 AS avg_daily_sales, 0.0 AS incoming_qty "
        "FROM products p "
        "LEFT JOIN suppliers s ON s.id = p.supplier_id "
        "LEFT JOIN sales_reps sr ON sr.id = p.sales_rep_id "
        "WHERE p.shop_id = ? AND p.id = ?",
        (shop_id, product_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Produkt {product_id} nie istnieje")
    metrics = forecast.shop_metrics(conn, shop_id)
    return _product_dict(row, metrics.get(product_id))


def list_products(
    conn: sqlite3.Connection,
    shop_id: int,
    q: str = "",
    category: str = "",
    brand: str = "",
    supplier_id: int | None = None,
    stock_filter: str = "all",
    sort: str = "urgency",
    page: int = 1,
    page_size: int = 50,
) -> dict:
    ref = db.today()
    start30 = (ref - timedelta(days=29)).isoformat()
    start7 = (ref - timedelta(days=6)).isoformat()
    end = (ref + timedelta(days=1)).isoformat()

    where = ["p.shop_id = ?", "p.active = 1"]
    params: list = [shop_id]

    fts_expr = _fts_query(q)
    if fts_expr:
        where.append("p.id IN (SELECT rowid FROM products_fts WHERE products_fts MATCH ?)")
        params.append(fts_expr)
    if category:
        where.append("p.category = ?")
        params.append(category)
    if brand:
        where.append("p.brand = ?")
        params.append(brand)
    if supplier_id is not None:
        where.append("p.supplier_id = ?")
        params.append(supplier_id)
    if stock_filter == "low":
        where.append("p.stock_qty > 0 AND p.stock_qty <= p.min_stock")
    elif stock_filter == "out":
        where.append("p.stock_qty <= 0")
    elif stock_filter == "uncategorized":
        where.append("(p.category = 'Bez kategorii' OR TRIM(p.category) = '')")

    where_sql = " AND ".join(where)
    total = int(conn.execute(f"SELECT COUNT(*) FROM products p WHERE {where_sql}", params).fetchone()[0])

    page = max(1, int(page))
    page_size = max(1, min(200, int(page_size)))
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    order_map = {
        "urgency": (
            "CASE WHEN p.stock_qty <= 0 THEN 0 WHEN p.stock_qty <= p.min_stock THEN 1 ELSE 2 END ASC, "
            "CASE WHEN avg_daily_sales > 0 THEN p.stock_qty / avg_daily_sales ELSE 999999 END ASC, "
            "p.name ASC"
        ),
        "name": "p.name ASC",
        "stock_asc": "p.stock_qty ASC, p.name ASC",
        "stock_desc": "p.stock_qty DESC, p.name ASC",
        "sales_desc": "avg_daily_sales DESC, p.name ASC",
    }
    order_sql = order_map.get(sort, order_map["urgency"])

    cte_sql = f"""
    WITH sales_agg AS (
        SELECT si.product_id,
               SUM(CASE WHEN s.sold_at >= ? THEN si.qty ELSE 0 END) AS s7,
               SUM(si.qty) AS s30
        FROM sale_items si
        JOIN sales s ON s.id = si.sale_id
        WHERE s.shop_id = ? AND s.sold_at >= ? AND s.sold_at < ?
        GROUP BY si.product_id
    ),
    inc_agg AS (
        SELECT oi.product_id, SUM(oi.qty) AS inc_qty
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        WHERE o.shop_id = ? AND o.order_type = 'supplier' AND o.status IN ('draft', 'sent')
        GROUP BY oi.product_id
    )
    SELECT p.*,
           s.name AS supplier_name,
           s.lead_time_days,
           sr.full_name AS sales_rep_name,
           ROUND(COALESCE(sa.s7, 0) * 0.6 / 7.0 + COALESCE(sa.s30, 0) * 0.4 / 30.0, 2) AS avg_daily_sales,
           COALESCE(ia.inc_qty, 0.0) AS incoming_qty
    FROM products p
    LEFT JOIN suppliers s ON s.id = p.supplier_id
    LEFT JOIN sales_reps sr ON sr.id = p.sales_rep_id
    LEFT JOIN sales_agg sa ON sa.product_id = p.id
    LEFT JOIN inc_agg ia ON ia.product_id = p.id
    WHERE {where_sql}
    ORDER BY {order_sql}
    LIMIT ? OFFSET ?
    """
    rows = conn.execute(cte_sql, [start7, shop_id, start30, end, shop_id, *params, page_size, offset]).fetchall()
    items = [_product_dict(r) for r in rows]

    cat_rows = conn.execute(
        "SELECT category, COUNT(*) AS cnt, "
        "SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_cnt, "
        "SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_cnt "
        "FROM products WHERE shop_id = ? AND active = 1 GROUP BY category ORDER BY category ASC",
        (shop_id,),
    ).fetchall()
    categories = [r["category"] for r in cat_rows]
    category_counts = [
        {"category": r["category"], "count": int(r["cnt"]), "low_count": int(r["low_cnt"] or 0), "out_count": int(r["out_cnt"] or 0)}
        for r in cat_rows
    ]
    uncat_count = sum(c["count"] for c in category_counts if fold(c["category"]) in ("", "bez kategorii"))

    brand_rows = conn.execute(
        "SELECT DISTINCT brand FROM products WHERE shop_id = ? AND active = 1 AND TRIM(brand) != '' ORDER BY brand ASC",
        (shop_id,),
    ).fetchall()
    brands = [r["brand"] for r in brand_rows]

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "categories": categories,
        "brands": brands,
        "category_counts": category_counts,
        "uncategorized_count": uncat_count,
    }


def _reps_by_supplier(conn: sqlite3.Connection, shop_id: int) -> dict[int, list[dict]]:
    rows = conn.execute(
        "SELECT id, supplier_id, full_name, brand_scope, phone, email, visit_day, notes "
        "FROM sales_reps WHERE shop_id = ? ORDER BY full_name ASC",
        (shop_id,),
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        grouped.setdefault(r["supplier_id"], []).append(dict(r))
    return grouped


def get_supplier(conn: sqlite3.Connection, shop_id: int, supplier_id: int) -> dict:
    row = conn.execute(
        "SELECT s.*, (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.active = 1) AS product_count "
        "FROM suppliers s WHERE s.shop_id = ? AND s.id = ?",
        (shop_id, supplier_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Dostawca {supplier_id} nie istnieje")
    reps = _reps_by_supplier(conn, shop_id).get(supplier_id, [])
    d = dict(row)
    d["reps"] = reps
    return d


def list_suppliers(conn: sqlite3.Connection, shop_id: int) -> dict:
    rows = conn.execute(
        "SELECT s.*, (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.active = 1) AS product_count "
        "FROM suppliers s WHERE s.shop_id = ? ORDER BY s.name ASC",
        (shop_id,),
    ).fetchall()
    reps_map = _reps_by_supplier(conn, shop_id)
    items = []
    for r in rows:
        d = dict(r)
        d["reps"] = reps_map.get(r["id"], [])
        items.append(d)
    return {"items": items}


def list_sales_reps(conn: sqlite3.Connection, shop_id: int) -> dict:
    rows = conn.execute(
        "SELECT sr.id, sr.supplier_id, s.name AS supplier_name, sr.full_name, sr.brand_scope, sr.phone, sr.email, sr.visit_day, sr.notes "
        "FROM sales_reps sr JOIN suppliers s ON s.id = sr.supplier_id "
        "WHERE sr.shop_id = ? ORDER BY sr.full_name ASC",
        (shop_id,),
    ).fetchall()
    return {"items": [dict(r) for r in rows]}


def get_sales_rep(conn: sqlite3.Connection, shop_id: int, rep_id: int) -> dict:
    row = conn.execute(
        "SELECT sr.id, sr.supplier_id, s.name AS supplier_name, sr.full_name, sr.brand_scope, sr.phone, sr.email, sr.visit_day, sr.notes "
        "FROM sales_reps sr JOIN suppliers s ON s.id = sr.supplier_id "
        "WHERE sr.shop_id = ? AND sr.id = ?",
        (shop_id, rep_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Przedstawiciel {rep_id} nie istnieje")
    return dict(row)


def _order_items_map(conn: sqlite3.Connection, order_ids: list[int]) -> dict[int, list[dict]]:
    if not order_ids:
        return {}
    ph = ",".join("?" for _ in order_ids)
    rows = conn.execute(
        f"SELECT oi.id, oi.order_id, oi.product_id, p.sku, p.name AS product_name, p.brand, p.variant_size, p.pack_size, p.unit, oi.qty, oi.unit_price "
        f"FROM order_items oi JOIN products p ON p.id = oi.product_id WHERE oi.order_id IN ({ph}) ORDER BY oi.id",
        order_ids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        d = dict(r)
        d["line_total"] = round(float(r["qty"]) * float(r["unit_price"]), 2)
        del d["order_id"]
        grouped.setdefault(r["order_id"], []).append(d)
    return grouped


def _order_dict(row: sqlite3.Row, items: list[dict]) -> dict:
    return {
        "id": row["id"],
        "order_number": row["order_number"],
        "order_type": row["order_type"],
        "counterparty_name": row["counterparty_name"],
        "supplier_id": row["supplier_id"],
        "sales_rep_id": row["sales_rep_id"],
        "sales_rep_name": row["sales_rep_name"],
        "status": row["status"],
        "expected_date": row["expected_date"],
        "created_at": row["created_at"],
        "total_pln": round(sum(it["line_total"] for it in items), 2),
        "notes": row["notes"],
        "items": items,
    }


def get_order(conn: sqlite3.Connection, shop_id: int, order_id: int) -> dict:
    row = conn.execute(
        "SELECT o.*, sr.full_name AS sales_rep_name FROM orders o "
        "LEFT JOIN sales_reps sr ON sr.id = o.sales_rep_id "
        "WHERE o.shop_id = ? AND o.id = ?",
        (shop_id, order_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Zamówienie {order_id} nie istnieje")
    items = _order_items_map(conn, [order_id]).get(order_id, [])
    return _order_dict(row, items)


def list_orders(conn: sqlite3.Connection, shop_id: int, order_type: str = "all", status: str = "") -> dict:
    where = ["o.shop_id = ?"]
    params: list = [shop_id]
    if order_type in ("supplier", "customer"):
        where.append("o.order_type = ?")
        params.append(order_type)
    if status:
        where.append("o.status = ?")
        params.append(status)
    rows = conn.execute(
        f"SELECT o.*, sr.full_name AS sales_rep_name FROM orders o "
        f"LEFT JOIN sales_reps sr ON sr.id = o.sales_rep_id "
        f"WHERE {' AND '.join(where)} ORDER BY o.created_at DESC, o.id DESC",
        params,
    ).fetchall()
    items_map = _order_items_map(conn, [r["id"] for r in rows])
    return {"items": [_order_dict(r, items_map.get(r["id"], [])) for r in rows]}


def _receipt_items_map(conn: sqlite3.Connection, receipt_ids: list[int]) -> dict[int, list[dict]]:
    if not receipt_ids:
        return {}
    ph = ",".join("?" for _ in receipt_ids)
    rows = conn.execute(
        f"SELECT ri.id, ri.receipt_id, ri.product_id, p.sku, p.name AS product_name, p.unit, ri.qty, ri.unit_cost "
        f"FROM receipt_items ri JOIN products p ON p.id = ri.product_id WHERE ri.receipt_id IN ({ph}) ORDER BY ri.id",
        receipt_ids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        d = dict(r)
        d["line_total"] = round(float(r["qty"]) * float(r["unit_cost"]), 2)
        del d["receipt_id"]
        grouped.setdefault(r["receipt_id"], []).append(d)
    return grouped


def _receipt_dict(row: sqlite3.Row, items: list[dict]) -> dict:
    return {
        "id": row["id"],
        "doc_number": row["doc_number"],
        "supplier_id": row["supplier_id"],
        "supplier_name": row["supplier_name"],
        "order_id": row["order_id"],
        "invoice_id": row["invoice_id"],
        "received_at": row["received_at"],
        "total_pln": round(sum(it["line_total"] for it in items), 2),
        "notes": row["notes"],
        "items": items,
    }


def get_receipt(conn: sqlite3.Connection, shop_id: int, receipt_id: int) -> dict:
    row = conn.execute(
        "SELECT r.*, s.name AS supplier_name FROM receipts r LEFT JOIN suppliers s ON s.id = r.supplier_id "
        "WHERE r.shop_id = ? AND r.id = ?",
        (shop_id, receipt_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Przyjęcie {receipt_id} nie istnieje")
    items = _receipt_items_map(conn, [receipt_id]).get(receipt_id, [])
    return _receipt_dict(row, items)


def list_receipts(conn: sqlite3.Connection, shop_id: int) -> dict:
    rows = conn.execute(
        "SELECT r.*, s.name AS supplier_name FROM receipts r LEFT JOIN suppliers s ON s.id = r.supplier_id "
        "WHERE r.shop_id = ? ORDER BY r.received_at DESC, r.id DESC LIMIT 200",
        (shop_id,),
    ).fetchall()
    items_map = _receipt_items_map(conn, [r["id"] for r in rows])
    return {"items": [_receipt_dict(r, items_map.get(r["id"], [])) for r in rows]}


def list_registers(conn: sqlite3.Connection, shop_id: int) -> dict:
    today_str = db.today().isoformat()
    rows = conn.execute(
        "SELECT r.id, r.code, r.name, r.model, r.protocol, r.last_sync_at, r.status, "
        "(SELECT COUNT(*) FROM sales s WHERE s.register_id = r.id AND s.sold_at >= ?) AS today_receipts, "
        "(SELECT COALESCE(SUM(si.qty * si.unit_price), 0) FROM sales s JOIN sale_items si ON si.sale_id = s.id "
        " WHERE s.register_id = r.id AND s.sold_at >= ?) AS today_total_pln "
        "FROM pos_registers r WHERE r.shop_id = ? ORDER BY r.code ASC",
        (today_str, today_str, shop_id),
    ).fetchall()
    return {
        "items": [
            {
                "id": r["id"],
                "code": r["code"],
                "name": r["name"],
                "model": r["model"],
                "protocol": r["protocol"],
                "last_sync_at": r["last_sync_at"],
                "today_receipts": int(r["today_receipts"] or 0),
                "today_total_pln": round(float(r["today_total_pln"] or 0.0), 2),
                "status": r["status"],
            }
            for r in rows
        ]
    }


def get_register(conn: sqlite3.Connection, shop_id: int, register_id: int) -> dict:
    items = list_registers(conn, shop_id)["items"]
    for it in items:
        if it["id"] == register_id:
            return it
    raise db.NotFoundError(f"Kasa {register_id} nie istnieje")


def _sale_items_map(conn: sqlite3.Connection, sale_ids: list[int]) -> dict[int, list[dict]]:
    if not sale_ids:
        return {}
    ph = ",".join("?" for _ in sale_ids)
    rows = conn.execute(
        f"SELECT si.id, si.sale_id, si.product_id, p.sku, p.name AS product_name, p.unit, si.qty, si.unit_price "
        f"FROM sale_items si JOIN products p ON p.id = si.product_id WHERE si.sale_id IN ({ph}) ORDER BY si.id",
        sale_ids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        d = dict(r)
        d["line_total"] = round(float(r["qty"]) * float(r["unit_price"]), 2)
        del d["sale_id"]
        grouped.setdefault(r["sale_id"], []).append(d)
    return grouped


def _sale_dict(row: sqlite3.Row, items: list[dict]) -> dict:
    return {
        "id": row["id"],
        "receipt_no": row["receipt_no"],
        "fiscal_number": row["fiscal_number"],
        "register_id": row["register_id"],
        "register_name": row["register_name"],
        "cashier_name": row["cashier_name"],
        "source": row["source"],
        "sold_at": row["sold_at"],
        "payment_method": row["payment_method"],
        "total_pln": round(sum(it["line_total"] for it in items), 2),
        "items": items,
    }


def get_sale(conn: sqlite3.Connection, shop_id: int, sale_id: int) -> dict:
    row = conn.execute(
        "SELECT s.*, pr.name AS register_name FROM sales s LEFT JOIN pos_registers pr ON pr.id = s.register_id "
        "WHERE s.shop_id = ? AND s.id = ?",
        (shop_id, sale_id),
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Paragon {sale_id} nie istnieje")
    items = _sale_items_map(conn, [sale_id]).get(sale_id, [])
    return _sale_dict(row, items)


def list_sales(
    conn: sqlite3.Connection,
    shop_id: int,
    days: int = 30,
    register_id: int | None = None,
    page: int = 1,
    page_size: int = 50,
) -> dict:
    start = (db.today() - timedelta(days=max(1, days) - 1)).isoformat()
    where = ["s.shop_id = ?", "s.sold_at >= ?"]
    params: list = [shop_id, start]
    if register_id is not None:
        where.append("s.register_id = ?")
        params.append(register_id)
    where_sql = " AND ".join(where)

    summary_row = conn.execute(
        f"SELECT COUNT(DISTINCT s.id) AS cnt, COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln "
        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE {where_sql}",
        params,
    ).fetchone()
    total = int(summary_row["cnt"] or 0)
    total_pln = round(float(summary_row["total_pln"] or 0.0), 2)
    avg_basket = round(total_pln / total, 2) if total > 0 else 0.0

    page = max(1, int(page))
    page_size = max(1, min(200, int(page_size)))
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    rows = conn.execute(
        f"SELECT s.*, pr.name AS register_name FROM sales s LEFT JOIN pos_registers pr ON pr.id = s.register_id "
        f"WHERE {where_sql} ORDER BY s.sold_at DESC, s.id DESC LIMIT ? OFFSET ?",
        [*params, page_size, offset],
    ).fetchall()
    items_map = _sale_items_map(conn, [r["id"] for r in rows])
    return {
        "items": [_sale_dict(r, items_map.get(r["id"], [])) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "summary": {"total_pln": total_pln, "count": total, "avg_basket_pln": avg_basket},
    }


def _invoice_items_map(conn: sqlite3.Connection, invoice_ids: list[int]) -> dict[int, list[dict]]:
    if not invoice_ids:
        return {}
    ph = ",".join("?" for _ in invoice_ids)
    rows = conn.execute(
        f"SELECT ii.id, ii.invoice_id, ii.product_id, p.name AS product_name, ii.raw_name, ii.ean, ii.qty, ii.unit, "
        f"ii.unit_price_net, ii.vat_rate, ii.net_total, ii.gross_total "
        f"FROM invoice_items ii LEFT JOIN products p ON p.id = ii.product_id WHERE ii.invoice_id IN ({ph}) ORDER BY ii.id",
        invoice_ids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        d = dict(r)
        del d["invoice_id"]
        grouped.setdefault(r["invoice_id"], []).append(d)
    return grouped


def _invoice_dict(row: sqlite3.Row, items: list[dict]) -> dict:
    return {
        "id": row["id"],
        "doc_number": row["doc_number"],
        "ksef_number": row["ksef_number"],
        "doc_type": row["doc_type"],
        "counterparty": row["counterparty"],
        "counterparty_nip": row["counterparty_nip"],
        "supplier_id": row["supplier_id"],
        "issue_date": row["issue_date"],
        "sale_date": row["sale_date"],
        "due_date": row["due_date"],
        "payment_method": row["payment_method"],
        "bank_account": row["bank_account"],
        "total_net": float(row["total_net"]),
        "total_vat": float(row["total_vat"]),
        "total_gross": float(row["total_gross"]),
        "vat_breakdown": json.loads(row["vat_breakdown_json"] or "[]"),
        "status": row["status"],
        "paid_at": row["paid_at"],
        "accounting_exported": bool(row["accounting_exported"]),
        "linked_receipt_id": row["linked_receipt_id"],
        "linked_order_id": row["linked_order_id"],
        "notes": row["notes"],
        "items": items,
    }


def get_invoice(conn: sqlite3.Connection, shop_id: int, invoice_id: int) -> dict:
    row = conn.execute("SELECT * FROM invoices WHERE shop_id = ? AND id = ?", (shop_id, invoice_id)).fetchone()
    if row is None:
        raise db.NotFoundError(f"Faktura {invoice_id} nie istnieje")
    items = _invoice_items_map(conn, [invoice_id]).get(invoice_id, [])
    return _invoice_dict(row, items)


def list_invoices(conn: sqlite3.Connection, shop_id: int, doc_type: str = "all", status: str = "") -> dict:
    where = ["shop_id = ?"]
    params: list = [shop_id]
    if doc_type in ("purchase", "sale", "return"):
        where.append("doc_type = ?")
        params.append(doc_type)
    if status:
        where.append("status = ?")
        params.append(status)
    rows = conn.execute(
        f"SELECT * FROM invoices WHERE {' AND '.join(where)} ORDER BY issue_date DESC, id DESC",
        params,
    ).fetchall()
    items_map = _invoice_items_map(conn, [r["id"] for r in rows])
    return {"items": [_invoice_dict(r, items_map.get(r["id"], [])) for r in rows]}


def dashboard(conn: sqlite3.Connection, shop_id: int) -> dict:
    today = db.today()
    today_str = today.isoformat()
    start7 = (today - timedelta(days=6)).isoformat()
    start14 = (today - timedelta(days=13)).isoformat()

    shop = shop_dict(conn, shop_id)

    prod_kpi = conn.execute(
        "SELECT COUNT(*) AS total_products, "
        "SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_stock_count, "
        "SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_of_stock_count, "
        "SUM(CASE WHEN category = 'Bez kategorii' OR TRIM(category) = '' THEN 1 ELSE 0 END) AS uncategorized_count, "
        "COALESCE(SUM(stock_qty * purchase_price), 0) AS inventory_value_pln "
        "FROM products WHERE shop_id = ? AND active = 1",
        (shop_id,),
    ).fetchone()

    sales_kpi = conn.execute(
        "SELECT COALESCE(SUM(si.qty * si.unit_price), 0) AS sales_7d_pln, "
        "COALESCE(SUM(CASE WHEN s.sold_at >= ? THEN si.qty * si.unit_price ELSE 0 END), 0) AS sales_today_pln "
        "FROM sales s JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id = ? AND s.sold_at >= ?",
        (today_str, shop_id, start7),
    ).fetchone()

    pending_orders = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE shop_id = ? AND status IN ('draft', 'sent')",
        (shop_id,),
    ).fetchone()[0]

    inv_kpi = conn.execute(
        "SELECT SUM(CASE WHEN status IN ('unpaid', 'overdue') THEN 1 ELSE 0 END) AS unpaid, "
        "SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) AS overdue "
        "FROM invoices WHERE shop_id = ?",
        (shop_id,),
    ).fetchone()

    sales_day_rows = conn.execute(
        "SELECT SUBSTR(s.sold_at, 1, 10) AS day, "
        "COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln, "
        "COALESCE(SUM(si.qty), 0) AS units "
        "FROM sales s JOIN sale_items si ON si.sale_id = s.id "
        "WHERE s.shop_id = ? AND s.sold_at >= ? GROUP BY day ORDER BY day ASC",
        (shop_id, start14),
    ).fetchall()
    day_map = {r["day"]: (round(float(r["revenue_pln"]), 2), round(float(r["units"]), 1)) for r in sales_day_rows}
    sales_by_day = []
    for i in range(13, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        rev, units = day_map.get(d, (0.0, 0.0))
        sales_by_day.append({"date": d, "revenue_pln": rev, "units": units})

    cat_health_rows = conn.execute(
        "WITH cat_sales AS ("
        "  SELECT p.category, COALESCE(SUM(si.qty * si.unit_price), 0) AS sales_7d_pln "
        "  FROM sale_items si JOIN sales s ON s.id = si.sale_id JOIN products p ON p.id = si.product_id "
        "  WHERE s.shop_id = ? AND s.sold_at >= ? GROUP BY p.category"
        ") "
        "SELECT p.category, COUNT(*) AS total_skus, "
        "SUM(CASE WHEN p.stock_qty > 0 AND p.stock_qty <= p.min_stock THEN 1 ELSE 0 END) AS low_count, "
        "SUM(CASE WHEN p.stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count, "
        "ROUND(COALESCE(SUM(p.stock_qty * p.purchase_price), 0), 2) AS inventory_value_pln, "
        "ROUND(COALESCE(cs.sales_7d_pln, 0), 2) AS sales_7d_pln "
        "FROM products p LEFT JOIN cat_sales cs ON cs.category = p.category "
        "WHERE p.shop_id = ? AND p.active = 1 GROUP BY p.category "
        "ORDER BY (out_count * 3 + low_count) DESC, sales_7d_pln DESC",
        (shop_id, start7, shop_id),
    ).fetchall()
    category_health = [
        {
            "category": r["category"],
            "total_skus": int(r["total_skus"]),
            "low_count": int(r["low_count"] or 0),
            "out_count": int(r["out_count"] or 0),
            "inventory_value_pln": float(r["inventory_value_pln"] or 0.0),
            "sales_7d_pln": float(r["sales_7d_pln"] or 0.0),
        }
        for r in cat_health_rows
    ]

    metrics = forecast.shop_metrics(conn, shop_id)
    refills = forecast.supplier_refills(conn, shop_id, metrics)

    inc_rows = conn.execute(
        "SELECT o.id, o.order_number, o.supplier_id, o.counterparty_name, o.status, o.expected_date, "
        "COUNT(oi.id) AS items_count, ROUND(COALESCE(SUM(oi.qty * oi.unit_price), 0), 2) AS total_pln "
        "FROM orders o LEFT JOIN order_items oi ON oi.order_id = o.id "
        "WHERE o.shop_id = ? AND o.order_type = 'supplier' AND o.status IN ('draft', 'sent') "
        "GROUP BY o.id ORDER BY o.expected_date ASC, o.id DESC",
        (shop_id,),
    ).fetchall()
    incoming_deliveries = [dict(r) for r in inc_rows]

    registers = list_registers(conn, shop_id)["items"]
    ob_stats = outbox.outbox_stats(conn, shop_id)

    recent_activity: list[dict] = []
    for r in conn.execute(
        "SELECT s.receipt_no, s.sold_at, s.source, ROUND(COALESCE(SUM(si.qty * si.unit_price), 0), 2) AS amt "
        "FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id = ? "
        "GROUP BY s.id ORDER BY s.sold_at DESC LIMIT 4",
        (shop_id,),
    ).fetchall():
        recent_activity.append({"kind": "sale", "title": f"Paragon {r['receipt_no']}", "amount_pln": float(r["amt"]), "date": r["sold_at"], "status": r["source"]})
    for r in conn.execute(
        "SELECT r.doc_number, r.received_at, ROUND(COALESCE(SUM(ri.qty * ri.unit_cost), 0), 2) AS amt "
        "FROM receipts r LEFT JOIN receipt_items ri ON ri.receipt_id = r.id WHERE r.shop_id = ? "
        "GROUP BY r.id ORDER BY r.received_at DESC LIMIT 3",
        (shop_id,),
    ).fetchall():
        recent_activity.append({"kind": "receipt", "title": f"Przyjęcie {r['doc_number']}", "amount_pln": float(r["amt"]), "date": r["received_at"], "status": "received"})
    for r in conn.execute(
        "SELECT o.order_number, o.counterparty_name, o.status, o.created_at, ROUND(COALESCE(SUM(oi.qty * oi.unit_price), 0), 2) AS amt "
        "FROM orders o LEFT JOIN order_items oi ON oi.order_id = o.id WHERE o.shop_id = ? "
        "GROUP BY o.id ORDER BY o.created_at DESC LIMIT 3",
        (shop_id,),
    ).fetchall():
        recent_activity.append({"kind": "order", "title": f"{r['order_number']} ({r['counterparty_name']})", "amount_pln": float(r["amt"]), "date": r["created_at"], "status": r["status"]})
    for r in conn.execute(
        "SELECT doc_number, counterparty, total_gross, issue_date, status FROM invoices WHERE shop_id = ? ORDER BY issue_date DESC, id DESC LIMIT 3",
        (shop_id,),
    ).fetchall():
        recent_activity.append({"kind": "invoice", "title": f"{r['doc_number']} ({r['counterparty']})", "amount_pln": float(r["total_gross"]), "date": r["issue_date"], "status": r["status"]})

    recent_activity.sort(key=lambda x: x["date"] or "", reverse=True)

    return {
        "shop": {
            "id": shop["id"],
            "code": shop["code"],
            "name": shop["name"],
            "kind": shop["kind"],
            "description": shop["description"],
        },
        "kpis": {
            "total_products": int(prod_kpi["total_products"] or 0),
            "low_stock_count": int(prod_kpi["low_stock_count"] or 0),
            "out_of_stock_count": int(prod_kpi["out_of_stock_count"] or 0),
            "uncategorized_count": int(prod_kpi["uncategorized_count"] or 0),
            "inventory_value_pln": round(float(prod_kpi["inventory_value_pln"] or 0.0), 2),
            "sales_7d_pln": round(float(sales_kpi["sales_7d_pln"] or 0.0), 2),
            "sales_today_pln": round(float(sales_kpi["sales_today_pln"] or 0.0), 2),
            "pending_orders_count": int(pending_orders or 0),
            "unpaid_invoices_count": int(inv_kpi["unpaid"] or 0),
            "overdue_invoices_count": int(inv_kpi["overdue"] or 0),
        },
        "sales_by_day": sales_by_day,
        "category_health": category_health,
        "supplier_refills": refills,
        "incoming_deliveries": incoming_deliveries,
        "pos_registers": registers,
        "outbox_stats": ob_stats,
        "recent_activity": recent_activity[:10],
    }
