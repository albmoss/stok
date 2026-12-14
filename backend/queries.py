import json
import math
import re
import sqlite3
from datetime import date, timedelta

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
    return " AND ".join(parts)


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
        "nip": row["nip"],
        "ksef_env": row["ksef_env"],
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
    selected_ids = db.selected_shop_ids(conn)
    rows = conn.execute("SELECT id FROM shops ORDER BY id ASC").fetchall()
    shops = [shop_dict(conn, r["id"]) for r in rows]
    all_ids = {s["id"] for s in shops}
    all_selected = bool(all_ids) and all_ids.issubset(set(selected_ids))
    return {
        "active_shop_id": active_id,
        "selected_shop_ids": selected_ids,
        "all_selected": all_selected,
        "shops": shops,
    }


def _product_suppliers_map(conn: sqlite3.Connection, product_ids: list[int]) -> dict[int, list[dict]]:
    if not product_ids:
        return {}
    ph = ",".join("?" for _ in product_ids)
    rows = conn.execute(
        f"SELECT ps.product_id, ps.supplier_id, s.name AS supplier_name, "
        f"ps.sales_rep_id, sr.full_name AS sales_rep_name, "
        f"ps.purchase_price, ps.lead_time_days, ps.is_primary "
        f"FROM product_suppliers ps "
        f"JOIN suppliers s ON s.id = ps.supplier_id "
        f"LEFT JOIN sales_reps sr ON sr.id = ps.sales_rep_id "
        f"WHERE ps.product_id IN ({ph}) "
        f"ORDER BY ps.is_primary DESC, ps.purchase_price ASC, s.name ASC",
        product_ids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        grouped.setdefault(int(r["product_id"]), []).append(
            {
                "supplier_id": int(r["supplier_id"]),
                "supplier_name": r["supplier_name"],
                "sales_rep_id": r["sales_rep_id"],
                "sales_rep_name": r["sales_rep_name"],
                "purchase_price": float(r["purchase_price"]),
                "lead_time_days": int(r["lead_time_days"]),
                "is_primary": bool(r["is_primary"]),
            }
        )
    return grouped


def _product_dict(
    row: sqlite3.Row,
    metric: forecast.Metric | None = None,
    suppliers: list[dict] | None = None,
) -> dict:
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
        "shop_id": row["shop_id"],
        "shop_name": row["shop_name"],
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
        "suppliers": suppliers if suppliers is not None else [],
        "avg_daily_sales": avg_daily,
        "days_left": days_left,
        "suggested_order_qty": suggested,
        "active": bool(row["active"]),
    }


def get_product(conn: sqlite3.Connection, shop_ids: int | list[int], product_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT p.*, sh.name AS shop_name, s.name AS supplier_name, s.lead_time_days, sr.full_name AS sales_rep_name, "
        f"0.0 AS avg_daily_sales, 0.0 AS incoming_qty "
        f"FROM products p "
        f"JOIN shops sh ON sh.id = p.shop_id "
        f"LEFT JOIN suppliers s ON s.id = p.supplier_id "
        f"LEFT JOIN sales_reps sr ON sr.id = p.sales_rep_id "
        f"WHERE p.shop_id IN ({ph}) AND p.id = ?",
        [*sids, product_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Produkt {product_id} nie istnieje")
    metrics = forecast.shop_metrics(conn, int(row["shop_id"]))
    sup_list = _product_suppliers_map(conn, [product_id]).get(product_id, [])
    return _product_dict(row, metrics.get(product_id), sup_list)


def list_products(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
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

    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    where = [f"p.shop_id IN ({ph})", "p.active = 1"]
    params: list = [*sids]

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
        where.append(
            "(p.supplier_id = ? OR EXISTS (SELECT 1 FROM product_suppliers ps WHERE ps.product_id = p.id AND ps.supplier_id = ?))"
        )
        params.extend([supplier_id, supplier_id])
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
        WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? AND s.sold_at < ?
        GROUP BY si.product_id
    ),
    inc_agg AS (
        SELECT oi.product_id, SUM(oi.qty) AS inc_qty
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        WHERE o.shop_id IN ({ph}) AND o.order_type = 'supplier' AND o.status IN ('draft', 'sent')
        GROUP BY oi.product_id
    )
    SELECT p.*,
           sh.name AS shop_name,
           s.name AS supplier_name,
           s.lead_time_days,
           sr.full_name AS sales_rep_name,
           ROUND(COALESCE(sa.s7, 0) * 0.6 / 7.0 + COALESCE(sa.s30, 0) * 0.4 / 30.0, 2) AS avg_daily_sales,
           COALESCE(ia.inc_qty, 0.0) AS incoming_qty
    FROM products p
    JOIN shops sh ON sh.id = p.shop_id
    LEFT JOIN suppliers s ON s.id = p.supplier_id
    LEFT JOIN sales_reps sr ON sr.id = p.sales_rep_id
    LEFT JOIN sales_agg sa ON sa.product_id = p.id
    LEFT JOIN inc_agg ia ON ia.product_id = p.id
    WHERE {where_sql}
    ORDER BY {order_sql}
    LIMIT ? OFFSET ?
    """
    rows = conn.execute(cte_sql, [start7, *sids, start30, end, *sids, *params, page_size, offset]).fetchall()
    suppliers_map = _product_suppliers_map(conn, [int(r["id"]) for r in rows])
    items = [_product_dict(r, suppliers=suppliers_map.get(int(r["id"]), [])) for r in rows]

    cat_rows = conn.execute(
        f"SELECT category, COUNT(*) AS cnt, "
        f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_cnt, "
        f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_cnt "
        f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category ORDER BY category ASC",
        sids,
    ).fetchall()
    stats_by_cat = {
        r["category"]: (int(r["cnt"] or 0), int(r["low_cnt"] or 0), int(r["out_cnt"] or 0))
        for r in cat_rows
    }
    cat_table_rows = conn.execute(
        f"SELECT name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
        sids,
    ).fetchall()
    icon_by_cat: dict[str, str] = {}
    for r in cat_table_rows:
        if r["name"] not in icon_by_cat:
            icon_by_cat[r["name"]] = r["icon_key"] or db.infer_category_icon(r["name"])

    all_cat_names = sorted(set(stats_by_cat.keys()) | set(icon_by_cat.keys()))
    categories = list(all_cat_names)
    category_counts = []
    category_meta = []
    for name in all_cat_names:
        cnt, low_cnt, out_cnt = stats_by_cat.get(name, (0, 0, 0))
        category_counts.append(
            {"category": name, "count": cnt, "low_count": low_cnt, "out_count": out_cnt}
        )
        category_meta.append(
            {
                "name": name,
                "icon_key": icon_by_cat.get(name) or db.infer_category_icon(name),
                "count": cnt,
                "low_count": low_cnt,
                "out_count": out_cnt,
            }
        )
    uncat_count = sum(c["count"] for c in category_counts if fold(c["category"]) in ("", "bez kategorii"))

    brand_rows = conn.execute(
        f"SELECT DISTINCT brand FROM products WHERE shop_id IN ({ph}) AND active = 1 AND TRIM(brand) != '' ORDER BY brand ASC",
        sids,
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
        "category_meta": category_meta,
        "uncategorized_count": uncat_count,
    }


def list_categories(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    cat_rows = conn.execute(
        f"SELECT id, shop_id, name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
        sids,
    ).fetchall()
    prod_rows = conn.execute(
        f"SELECT category, COUNT(*) AS product_count, "
        f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_count, "
        f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count "
        f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category",
        sids,
    ).fetchall()
    stats = {
        r["category"]: (
            int(r["product_count"] or 0),
            int(r["low_count"] or 0),
            int(r["out_count"] or 0),
        )
        for r in prod_rows
    }
    merged: dict[str, dict] = {}
    for r in cat_rows:
        name = r["name"]
        if name in merged:
            continue
        cnt, low_cnt, out_cnt = stats.get(name, (0, 0, 0))
        merged[name] = {
            "id": int(r["id"]),
            "shop_id": int(r["shop_id"]),
            "name": name,
            "icon_key": r["icon_key"] or db.infer_category_icon(name),
            "product_count": cnt,
            "low_count": low_cnt,
            "out_count": out_cnt,
        }
    items = sorted(merged.values(), key=lambda x: x["name"].lower())
    return {"items": items}


def get_category(conn: sqlite3.Connection, shop_ids: int | list[int], category_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT id, shop_id, name, icon_key FROM categories WHERE shop_id IN ({ph}) AND id = ?",
        [*sids, category_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Kategoria {category_id} nie istnieje")
    counts = conn.execute(
        "SELECT COUNT(*) AS product_count, "
        "SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_count, "
        "SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count "
        "FROM products WHERE shop_id = ? AND active = 1 AND category = ?",
        (row["shop_id"], row["name"]),
    ).fetchone()
    return {
        "id": int(row["id"]),
        "shop_id": int(row["shop_id"]),
        "name": row["name"],
        "icon_key": row["icon_key"] or db.infer_category_icon(row["name"]),
        "product_count": int(counts["product_count"] or 0),
        "low_count": int(counts["low_count"] or 0),
        "out_count": int(counts["out_count"] or 0),
    }


def _reps_by_supplier(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict[int, list[dict]]:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    rows = conn.execute(
        f"SELECT sr.id, sr.shop_id, sh.name AS shop_name, sr.supplier_id, sr.full_name, sr.brand_scope, sr.phone, sr.email, sr.visit_day, sr.notes "
        f"FROM sales_reps sr JOIN shops sh ON sh.id = sr.shop_id "
        f"WHERE sr.shop_id IN ({ph}) ORDER BY sr.full_name ASC",
        sids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        grouped.setdefault(r["supplier_id"], []).append(dict(r))
    return grouped


def get_supplier(conn: sqlite3.Connection, shop_ids: int | list[int], supplier_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT s.*, sh.name AS shop_name, "
        f"(SELECT COUNT(DISTINCT p.id) FROM products p LEFT JOIN product_suppliers ps ON ps.product_id = p.id "
        f" WHERE p.active = 1 AND (p.supplier_id = s.id OR ps.supplier_id = s.id)) AS product_count "
        f"FROM suppliers s JOIN shops sh ON sh.id = s.shop_id "
        f"WHERE s.shop_id IN ({ph}) AND s.id = ?",
        [*sids, supplier_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Dostawca {supplier_id} nie istnieje")
    reps = _reps_by_supplier(conn, int(row["shop_id"])).get(supplier_id, [])
    d = dict(row)
    d["reps"] = reps
    return d


def list_suppliers(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    rows = conn.execute(
        f"SELECT s.*, sh.name AS shop_name, "
        f"(SELECT COUNT(DISTINCT p.id) FROM products p LEFT JOIN product_suppliers ps ON ps.product_id = p.id "
        f" WHERE p.active = 1 AND (p.supplier_id = s.id OR ps.supplier_id = s.id)) AS product_count "
        f"FROM suppliers s JOIN shops sh ON sh.id = s.shop_id "
        f"WHERE s.shop_id IN ({ph}) ORDER BY s.name ASC",
        sids,
    ).fetchall()
    reps_map = _reps_by_supplier(conn, sids)
    items = []
    for r in rows:
        d = dict(r)
        d["reps"] = reps_map.get(r["id"], [])
        items.append(d)
    return {"items": items}


def list_sales_reps(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    rows = conn.execute(
        f"SELECT sr.id, sr.shop_id, sh.name AS shop_name, sr.supplier_id, s.name AS supplier_name, "
        f"sr.full_name, sr.brand_scope, sr.phone, sr.email, sr.visit_day, sr.notes "
        f"FROM sales_reps sr JOIN suppliers s ON s.id = sr.supplier_id JOIN shops sh ON sh.id = sr.shop_id "
        f"WHERE sr.shop_id IN ({ph}) ORDER BY sr.full_name ASC",
        sids,
    ).fetchall()
    return {"items": [dict(r) for r in rows]}


def get_sales_rep(conn: sqlite3.Connection, shop_ids: int | list[int], rep_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT sr.id, sr.shop_id, sh.name AS shop_name, sr.supplier_id, s.name AS supplier_name, "
        f"sr.full_name, sr.brand_scope, sr.phone, sr.email, sr.visit_day, sr.notes "
        f"FROM sales_reps sr JOIN suppliers s ON s.id = sr.supplier_id JOIN shops sh ON sh.id = sr.shop_id "
        f"WHERE sr.shop_id IN ({ph}) AND sr.id = ?",
        [*sids, rep_id],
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
        "shop_id": row["shop_id"],
        "shop_name": row["shop_name"],
        "order_number": row["order_number"],
        "order_type": row["order_type"],
        "origin": row["origin"],
        "counterparty_name": row["counterparty_name"],
        "supplier_id": row["supplier_id"],
        "supplier_nip": row["supplier_nip"] or "",
        "delivery_days": row["delivery_days"] or "",
        "cutoff_hour": row["cutoff_hour"] or "",
        "sales_rep_id": row["sales_rep_id"],
        "sales_rep_name": row["sales_rep_name"],
        "status": row["status"],
        "expected_date": row["expected_date"],
        "created_at": row["created_at"],
        "total_pln": round(sum(it["line_total"] for it in items), 2),
        "notes": row["notes"],
        "items": items,
    }


def get_order(conn: sqlite3.Connection, shop_ids: int | list[int], order_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT o.*, sh.name AS shop_name, sr.full_name AS sales_rep_name, "
        f"COALESCE(s.nip, '') AS supplier_nip, COALESCE(s.delivery_days, '') AS delivery_days, "
        f"COALESCE(s.cutoff_hour, '') AS cutoff_hour "
        f"FROM orders o "
        f"JOIN shops sh ON sh.id = o.shop_id "
        f"LEFT JOIN suppliers s ON s.id = o.supplier_id "
        f"LEFT JOIN sales_reps sr ON sr.id = o.sales_rep_id "
        f"WHERE o.shop_id IN ({ph}) AND o.id = ?",
        [*sids, order_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Zamówienie {order_id} nie istnieje")
    items = _order_items_map(conn, [order_id]).get(order_id, [])
    return _order_dict(row, items)


def list_orders(conn: sqlite3.Connection, shop_ids: int | list[int], order_type: str = "all", status: str = "") -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    where = [f"o.shop_id IN ({ph})"]
    params: list = [*sids]
    if order_type in ("supplier", "customer"):
        where.append("o.order_type = ?")
        params.append(order_type)
    if status:
        where.append("o.status = ?")
        params.append(status)
    rows = conn.execute(
        f"SELECT o.*, sh.name AS shop_name, sr.full_name AS sales_rep_name, "
        f"COALESCE(s.nip, '') AS supplier_nip, COALESCE(s.delivery_days, '') AS delivery_days, "
        f"COALESCE(s.cutoff_hour, '') AS cutoff_hour "
        f"FROM orders o "
        f"JOIN shops sh ON sh.id = o.shop_id "
        f"LEFT JOIN suppliers s ON s.id = o.supplier_id "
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
        "shop_id": row["shop_id"],
        "shop_name": row["shop_name"],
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


def get_receipt(conn: sqlite3.Connection, shop_ids: int | list[int], receipt_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT r.*, sh.name AS shop_name, s.name AS supplier_name "
        f"FROM receipts r JOIN shops sh ON sh.id = r.shop_id LEFT JOIN suppliers s ON s.id = r.supplier_id "
        f"WHERE r.shop_id IN ({ph}) AND r.id = ?",
        [*sids, receipt_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Przyjęcie {receipt_id} nie istnieje")
    items = _receipt_items_map(conn, [receipt_id]).get(receipt_id, [])
    return _receipt_dict(row, items)


def list_receipts(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    q: str = "",
    page: int = 1,
    page_size: int = 25,
) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    where = [f"r.shop_id IN ({ph})"]
    params: list = [*sids]

    q_folded = fold(q).strip()
    if q_folded:
        like = f"%{q_folded}%"
        where.append(
            "(fold_txt(r.doc_number) LIKE ? OR fold_txt(COALESCE(s.name, '')) LIKE ? "
            "OR fold_txt(r.notes) LIKE ? OR EXISTS ("
            "SELECT 1 FROM receipt_items ri JOIN products p ON p.id = ri.product_id "
            "WHERE ri.receipt_id = r.id AND (fold_txt(p.name) LIKE ? OR fold_txt(p.sku) LIKE ?)"
            "))"
        )
        params.extend([like, like, like, like, like])

    where_sql = " AND ".join(where)
    total = int(
        conn.execute(
            f"SELECT COUNT(*) FROM receipts r LEFT JOIN suppliers s ON s.id = r.supplier_id WHERE {where_sql}",
            params,
        ).fetchone()[0]
    )

    page = max(1, int(page))
    page_size = max(1, min(200, int(page_size)))
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    rows = conn.execute(
        f"SELECT r.*, sh.name AS shop_name, s.name AS supplier_name "
        f"FROM receipts r JOIN shops sh ON sh.id = r.shop_id LEFT JOIN suppliers s ON s.id = r.supplier_id "
        f"WHERE {where_sql} ORDER BY r.received_at DESC, r.id DESC LIMIT ? OFFSET ?",
        [*params, page_size, offset],
    ).fetchall()
    items_map = _receipt_items_map(conn, [r["id"] for r in rows])
    return {
        "items": [_receipt_dict(r, items_map.get(r["id"], [])) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


def list_registers(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
    today_str = db.today().isoformat()
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    rows = conn.execute(
        f"SELECT r.id, r.shop_id, sh.name AS shop_name, r.code, r.name, r.model, r.protocol, "
        f"COALESCE(r.connection_type, 'lan_tcp') AS connection_type, COALESCE(r.endpoint, '') AS endpoint, "
        f"COALESCE(r.watch_folder, '') AS watch_folder, COALESCE(r.webhook_token, '') AS webhook_token, "
        f"COALESCE(r.baud_rate, 9600) AS baud_rate, r.last_sync_at, r.status, "
        f"(SELECT COUNT(*) FROM sales s WHERE s.register_id = r.id AND s.sold_at >= ?) AS today_receipts, "
        f"(SELECT COALESCE(SUM(si.qty * si.unit_price), 0) FROM sales s JOIN sale_items si ON si.sale_id = s.id "
        f" WHERE s.register_id = r.id AND s.sold_at >= ?) AS today_total_pln "
        f"FROM pos_registers r JOIN shops sh ON sh.id = r.shop_id WHERE r.shop_id IN ({ph}) ORDER BY r.shop_id ASC, r.code ASC",
        [today_str, today_str, *sids],
    ).fetchall()
    return {
        "items": [
            {
                "id": r["id"],
                "shop_id": r["shop_id"],
                "shop_name": r["shop_name"],
                "code": r["code"],
                "name": r["name"],
                "model": r["model"],
                "protocol": r["protocol"],
                "connection_type": r["connection_type"],
                "endpoint": r["endpoint"],
                "watch_folder": r["watch_folder"],
                "webhook_token": r["webhook_token"],
                "baud_rate": int(r["baud_rate"] or 9600),
                "last_sync_at": r["last_sync_at"],
                "today_receipts": int(r["today_receipts"] or 0),
                "today_total_pln": round(float(r["today_total_pln"] or 0.0), 2),
                "status": r["status"],
            }
            for r in rows
        ]
    }


def get_register(conn: sqlite3.Connection, shop_ids: int | list[int], register_id: int) -> dict:
    items = list_registers(conn, shop_ids)["items"]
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
        "shop_id": row["shop_id"],
        "shop_name": row["shop_name"],
        "receipt_no": row["receipt_no"],
        "fiscal_number": row["fiscal_number"],
        "receipt_format": row["receipt_format"],
        "eparagon_kid": row["eparagon_kid"],
        "register_id": row["register_id"],
        "register_name": row["register_name"],
        "cashier_name": row["cashier_name"],
        "source": row["source"],
        "sold_at": row["sold_at"],
        "payment_method": row["payment_method"],
        "total_pln": round(sum(it["line_total"] for it in items), 2),
        "items": items,
    }


def get_sale(conn: sqlite3.Connection, shop_ids: int | list[int], sale_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT s.*, sh.name AS shop_name, pr.name AS register_name "
        f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN pos_registers pr ON pr.id = s.register_id "
        f"WHERE s.shop_id IN ({ph}) AND s.id = ?",
        [*sids, sale_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Paragon {sale_id} nie istnieje")
    items = _sale_items_map(conn, [sale_id]).get(sale_id, [])
    return _sale_dict(row, items)


def _parse_iso_day(raw: str) -> date:
    clean = (raw or "").strip()
    if len(clean) != 10:
        raise db.InputError("Nieprawidłowy format daty (oczekiwano YYYY-MM-DD)")
    try:
        return date.fromisoformat(clean)
    except ValueError as exc:
        raise db.InputError("Nieprawidłowy format daty (oczekiwano YYYY-MM-DD)") from exc


def sales_day_drilldown(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    day_str: str,
    register_id: int | None = None,
) -> dict:
    target = _parse_iso_day(day_str)
    day_iso = target.isoformat()
    next_day_iso = (target + timedelta(days=1)).isoformat()
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    where = [f"s.shop_id IN ({ph})", "s.sold_at >= ?", "s.sold_at < ?"]
    params: list = [*sids, day_iso, next_day_iso]
    if register_id is not None:
        where.append("s.register_id = ?")
        params.append(register_id)
    where_sql = " AND ".join(where)

    summary_row = conn.execute(
        f"SELECT COUNT(DISTINCT s.id) AS receipts_count, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln, "
        f"COALESCE(SUM(si.qty), 0) AS units_sold "
        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE {where_sql}",
        params,
    ).fetchone()
    receipts_count = int(summary_row["receipts_count"] or 0)
    total_pln = round(float(summary_row["total_pln"] or 0.0), 2)
    units_sold = round(float(summary_row["units_sold"] or 0.0), 3)
    avg_basket_pln = round(total_pln / receipts_count, 2) if receipts_count > 0 else 0.0

    pay_rows = conn.execute(
        f"SELECT s.payment_method AS method, "
        f"COUNT(DISTINCT s.id) AS count, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln "
        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id "
        f"WHERE {where_sql} GROUP BY s.payment_method ORDER BY total_pln DESC, count DESC, method ASC",
        params,
    ).fetchall()
    payment_breakdown = [
        {
            "method": r["method"],
            "count": int(r["count"] or 0),
            "total_pln": round(float(r["total_pln"] or 0.0), 2),
        }
        for r in pay_rows
    ]

    top_rows = conn.execute(
        f"SELECT si.product_id, p.name, p.unit, "
        f"COALESCE(SUM(si.qty), 0) AS qty, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln "
        f"FROM sale_items si JOIN sales s ON s.id = si.sale_id JOIN products p ON p.id = si.product_id "
        f"WHERE {where_sql} GROUP BY si.product_id, p.name, p.unit "
        f"ORDER BY revenue_pln DESC, qty DESC, p.name ASC LIMIT 10",
        params,
    ).fetchall()
    top_products = [
        {
            "product_id": int(r["product_id"]),
            "name": r["name"],
            "qty": round(float(r["qty"] or 0.0), 3),
            "unit": r["unit"],
            "revenue_pln": round(float(r["revenue_pln"] or 0.0), 2),
        }
        for r in top_rows
    ]

    return {
        "date": day_iso,
        "total_pln": total_pln,
        "receipts_count": receipts_count,
        "units_sold": units_sold,
        "avg_basket_pln": avg_basket_pln,
        "payment_breakdown": payment_breakdown,
        "top_products": top_products,
    }


def list_sales(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    days: int = 30,
    register_id: int | None = None,
    payment_method: str = "",
    q: str = "",
    day: str = "",
    page: int = 1,
    page_size: int = 25,
) -> dict:
    ref = db.today()
    days = max(1, min(366, int(days)))
    start = (ref - timedelta(days=days - 1)).isoformat()
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))

    base_where = [f"s.shop_id IN ({ph})"]
    base_params: list = [*sids]
    if register_id is not None:
        base_where.append("s.register_id = ?")
        base_params.append(register_id)
    if payment_method:
        base_where.append("s.payment_method = ?")
        base_params.append(payment_method)
    q_folded = fold(q).strip()
    if q_folded:
        like = f"%{q_folded}%"
        base_where.append(
            "(fold_txt(s.receipt_no) LIKE ? OR fold_txt(s.fiscal_number) LIKE ? "
            "OR fold_txt(s.cashier_name) LIKE ? OR EXISTS ("
            "SELECT 1 FROM sale_items si2 JOIN products p2 ON p2.id = si2.product_id "
            "WHERE si2.sale_id = s.id AND (fold_txt(p2.name) LIKE ? OR fold_txt(p2.sku) LIKE ?)"
            "))"
        )
        base_params.extend([like, like, like, like, like])

    chart_where = [*base_where, "s.sold_at >= ?"]
    chart_params = [*base_params, start]
    chart_where_sql = " AND ".join(chart_where)

    if (day or "").strip():
        target = _parse_iso_day(day)
        day_iso = target.isoformat()
        next_day_iso = (target + timedelta(days=1)).isoformat()
        where = [*base_where, "s.sold_at >= ?", "s.sold_at < ?"]
        params = [*base_params, day_iso, next_day_iso]
    else:
        where = chart_where
        params = chart_params
    where_sql = " AND ".join(where)

    summary_row = conn.execute(
        f"SELECT COUNT(DISTINCT s.id) AS cnt, "
        f"COUNT(DISTINCT CASE WHEN s.receipt_format = 'e_paragon' THEN s.id END) AS eparagon_cnt, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln "
        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE {where_sql}",
        params,
    ).fetchone()
    total = int(summary_row["cnt"] or 0)
    eparagon_count = int(summary_row["eparagon_cnt"] or 0)
    total_pln = round(float(summary_row["total_pln"] or 0.0), 2)
    avg_basket = round(total_pln / total, 2) if total > 0 else 0.0

    day_rows = conn.execute(
        f"SELECT SUBSTR(s.sold_at, 1, 10) AS day, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln, "
        f"COALESCE(SUM(si.qty), 0) AS units "
        f"FROM sales s JOIN sale_items si ON si.sale_id = s.id "
        f"WHERE {chart_where_sql} GROUP BY day ORDER BY day ASC",
        chart_params,
    ).fetchall()
    day_map = {r["day"]: (round(float(r["revenue_pln"]), 2), round(float(r["units"]), 1)) for r in day_rows}
    sales_by_day = []
    for i in range(days - 1, -1, -1):
        d = (ref - timedelta(days=i)).isoformat()
        rev, units = day_map.get(d, (0.0, 0.0))
        sales_by_day.append({"date": d, "revenue_pln": rev, "units": units})

    page = max(1, int(page))
    page_size = max(1, min(200, int(page_size)))
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    rows = conn.execute(
        f"SELECT s.*, sh.name AS shop_name, pr.name AS register_name "
        f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN pos_registers pr ON pr.id = s.register_id "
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
        "sales_by_day": sales_by_day,
        "summary": {
            "total_pln": total_pln,
            "count": total,
            "avg_basket_pln": avg_basket,
            "eparagon_count": eparagon_count,
        },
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
        "shop_id": row["shop_id"],
        "shop_name": row["shop_name"],
        "doc_number": row["doc_number"],
        "ksef_number": row["ksef_number"],
        "ksef_status": row["ksef_status"],
        "has_ksef_xml": bool((row["ksef_xml"] or "").strip()),
        "ksef_upo": row["ksef_upo"],
        "doc_type": row["doc_type"],
        "counterparty": row["counterparty"],
        "counterparty_nip": row["counterparty_nip"],
        "supplier_id": row["supplier_id"],
        "issue_date": row["issue_date"],
        "sale_date": row["sale_date"],
        "due_date": row["due_date"],
        "payment_method": row["payment_method"],
        "bank_account": row["bank_account"],
        "vat_check_status": row["vat_check_status"],
        "vat_request_id": row["vat_request_id"],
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


def get_invoice(conn: sqlite3.Connection, shop_ids: int | list[int], invoice_id: int) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    row = conn.execute(
        f"SELECT i.*, sh.name AS shop_name FROM invoices i JOIN shops sh ON sh.id = i.shop_id "
        f"WHERE i.shop_id IN ({ph}) AND i.id = ?",
        [*sids, invoice_id],
    ).fetchone()
    if row is None:
        raise db.NotFoundError(f"Faktura {invoice_id} nie istnieje")
    items = _invoice_items_map(conn, [invoice_id]).get(invoice_id, [])
    return _invoice_dict(row, items)


def list_invoices(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    q: str = "",
    doc_type: str = "all",
    status: str = "",
    page: int = 1,
    page_size: int = 25,
) -> dict:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    where = [f"i.shop_id IN ({ph})"]
    params: list = [*sids]
    if doc_type in ("purchase", "sale", "return"):
        where.append("i.doc_type = ?")
        params.append(doc_type)
    if status:
        where.append("i.status = ?")
        params.append(status)
    q_folded = fold(q).strip()
    if q_folded:
        like = f"%{q_folded}%"
        where.append(
            "(fold_txt(i.doc_number) LIKE ? OR fold_txt(i.ksef_number) LIKE ? "
            "OR fold_txt(i.counterparty) LIKE ? OR fold_txt(i.counterparty_nip) LIKE ? OR EXISTS ("
            "SELECT 1 FROM invoice_items ii LEFT JOIN products p ON p.id = ii.product_id "
            "WHERE ii.invoice_id = i.id AND (fold_txt(ii.raw_name) LIKE ? OR fold_txt(COALESCE(p.name, '')) LIKE ?)"
            "))"
        )
        params.extend([like, like, like, like, like, like])

    where_sql = " AND ".join(where)
    sum_row = conn.execute(
        f"SELECT COUNT(*) AS total_count, "
        f"SUM(CASE WHEN i.status IN ('unpaid', 'overdue') THEN 1 ELSE 0 END) AS unpaid_count, "
        f"SUM(CASE WHEN i.status = 'overdue' THEN 1 ELSE 0 END) AS overdue_count, "
        f"COALESCE(SUM(CASE WHEN i.status IN ('unpaid', 'overdue') THEN i.total_gross ELSE 0 END), 0) AS unpaid_gross_pln "
        f"FROM invoices i WHERE {where_sql}",
        params,
    ).fetchone()
    total = int(sum_row["total_count"] or 0)
    summary = {
        "total_count": total,
        "unpaid_count": int(sum_row["unpaid_count"] or 0),
        "overdue_count": int(sum_row["overdue_count"] or 0),
        "unpaid_gross_pln": round(float(sum_row["unpaid_gross_pln"] or 0.0), 2),
    }

    page = max(1, int(page))
    page_size = max(1, min(200, int(page_size)))
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    rows = conn.execute(
        f"SELECT i.*, sh.name AS shop_name FROM invoices i JOIN shops sh ON sh.id = i.shop_id "
        f"WHERE {where_sql} ORDER BY i.issue_date DESC, i.id DESC LIMIT ? OFFSET ?",
        [*params, page_size, offset],
    ).fetchall()
    items_map = _invoice_items_map(conn, [r["id"] for r in rows])
    return {
        "items": [_invoice_dict(r, items_map.get(r["id"], [])) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "summary": summary,
    }


def dashboard(conn: sqlite3.Connection, shop_ids: int | list[int], days: int = 7) -> dict:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    days = max(1, min(90, int(days)))

    today = db.today()
    today_str = today.isoformat()
    start7 = (today - timedelta(days=6)).isoformat()
    start_window = (today - timedelta(days=days - 1)).isoformat()

    if len(sids) == 1:
        single = shop_dict(conn, sids[0])
        shop_header = {
            "id": single["id"],
            "code": single["code"],
            "name": single["name"],
            "kind": single["kind"],
            "description": single["description"],
        }
    else:
        shop_rows = conn.execute(f"SELECT id, name FROM shops WHERE id IN ({ph}) ORDER BY id ASC", params).fetchall()
        total_shops = int(conn.execute("SELECT COUNT(*) FROM shops").fetchone()[0])
        names = [r["name"] for r in shop_rows]
        title = f"Wszystkie sklepy ({len(sids)})" if len(sids) >= total_shops else f"Wybrane sklepy ({len(sids)})"
        shop_header = {
            "id": sids[0],
            "code": "multi",
            "name": title,
            "kind": "multi",
            "description": ", ".join(names),
        }

    prod_kpi = conn.execute(
        f"SELECT COUNT(*) AS total_products, "
        f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_stock_count, "
        f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_of_stock_count, "
        f"SUM(CASE WHEN category = 'Bez kategorii' OR TRIM(category) = '' THEN 1 ELSE 0 END) AS uncategorized_count, "
        f"COALESCE(SUM(stock_qty * purchase_price), 0) AS inventory_value_pln "
        f"FROM products WHERE shop_id IN ({ph}) AND active = 1",
        params,
    ).fetchone()

    sales_kpi = conn.execute(
        f"SELECT COALESCE(SUM(si.qty * si.unit_price), 0) AS sales_7d_pln, "
        f"COALESCE(SUM(CASE WHEN s.sold_at >= ? THEN si.qty * si.unit_price ELSE 0 END), 0) AS sales_today_pln "
        f"FROM sales s JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id IN ({ph}) AND s.sold_at >= ?",
        [today_str, *params, start7],
    ).fetchone()

    pending_orders = conn.execute(
        f"SELECT COUNT(*) FROM orders WHERE shop_id IN ({ph}) AND status IN ('draft', 'sent')",
        params,
    ).fetchone()[0]

    inv_kpi = conn.execute(
        f"SELECT SUM(CASE WHEN status IN ('unpaid', 'overdue') THEN 1 ELSE 0 END) AS unpaid, "
        f"SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) AS overdue "
        f"FROM invoices WHERE shop_id IN ({ph})",
        params,
    ).fetchone()

    sales_day_rows = conn.execute(
        f"SELECT SUBSTR(s.sold_at, 1, 10) AS day, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln, "
        f"COALESCE(SUM(si.qty), 0) AS units "
        f"FROM sales s JOIN sale_items si ON si.sale_id = s.id "
        f"WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? GROUP BY day ORDER BY day ASC",
        [*params, start_window],
    ).fetchall()
    day_map = {r["day"]: (round(float(r["revenue_pln"]), 2), round(float(r["units"]), 1)) for r in sales_day_rows}
    sales_by_day = []
    for i in range(days - 1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        rev, units = day_map.get(d, (0.0, 0.0))
        sales_by_day.append({"date": d, "revenue_pln": rev, "units": units})

    cat_health_rows = conn.execute(
        f"WITH cat_sales AS ("
        f"  SELECT p.category, COALESCE(SUM(si.qty * si.unit_price), 0) AS sales_7d_pln "
        f"  FROM sale_items si JOIN sales s ON s.id = si.sale_id JOIN products p ON p.id = si.product_id "
        f"  WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? GROUP BY p.category"
        f") "
        f"SELECT p.category, COUNT(*) AS total_skus, "
        f"SUM(CASE WHEN p.stock_qty > 0 AND p.stock_qty <= p.min_stock THEN 1 ELSE 0 END) AS low_count, "
        f"SUM(CASE WHEN p.stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count, "
        f"ROUND(COALESCE(SUM(p.stock_qty * p.purchase_price), 0), 2) AS inventory_value_pln, "
        f"ROUND(COALESCE(cs.sales_7d_pln, 0), 2) AS sales_7d_pln "
        f"FROM products p LEFT JOIN cat_sales cs ON cs.category = p.category "
        f"WHERE p.shop_id IN ({ph}) AND p.active = 1 GROUP BY p.category "
        f"ORDER BY (out_count * 3 + low_count) DESC, sales_7d_pln DESC",
        [*params, start7, *params],
    ).fetchall()
    cat_icon_rows = conn.execute(
        f"SELECT name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY id",
        params,
    ).fetchall()
    cat_icons = {r["name"]: r["icon_key"] for r in cat_icon_rows}
    category_health = [
        {
            "category": r["category"],
            "icon_key": cat_icons.get(r["category"], db.infer_category_icon(r["category"])),
            "total_skus": int(r["total_skus"]),
            "low_count": int(r["low_count"] or 0),
            "out_count": int(r["out_count"] or 0),
            "inventory_value_pln": float(r["inventory_value_pln"] or 0.0),
            "sales_7d_pln": float(r["sales_7d_pln"] or 0.0),
        }
        for r in cat_health_rows
    ]

    metrics = forecast.shop_metrics(conn, sids)
    refills = forecast.supplier_refills(conn, sids, metrics)

    inc_rows = conn.execute(
        f"SELECT o.id, o.shop_id, sh.name AS shop_name, o.order_number, o.origin, o.supplier_id, o.counterparty_name, o.status, o.expected_date, "
        f"COUNT(oi.id) AS items_count, ROUND(COALESCE(SUM(oi.qty * oi.unit_price), 0), 2) AS total_pln "
        f"FROM orders o JOIN shops sh ON sh.id = o.shop_id LEFT JOIN order_items oi ON oi.order_id = o.id "
        f"WHERE o.shop_id IN ({ph}) AND o.order_type = 'supplier' AND o.status IN ('draft', 'sent') "
        f"GROUP BY o.id ORDER BY o.expected_date ASC, o.id DESC",
        params,
    ).fetchall()
    incoming_deliveries = [dict(r) for r in inc_rows]

    registers = list_registers(conn, sids)["items"]
    ob_stats = outbox.outbox_stats(conn, sids)

    recent_activity: list[dict] = []
    for r in conn.execute(
        f"SELECT s.shop_id, sh.name AS shop_name, s.receipt_no, s.sold_at, s.source, ROUND(COALESCE(SUM(si.qty * si.unit_price), 0), 2) AS amt "
        f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id IN ({ph}) "
        f"GROUP BY s.id ORDER BY s.sold_at DESC LIMIT 4",
        params,
    ).fetchall():
        recent_activity.append(
            {
                "kind": "sale",
                "shop_id": r["shop_id"],
                "shop_name": r["shop_name"],
                "title": f"Paragon {r['receipt_no']}",
                "amount_pln": float(r["amt"]),
                "date": r["sold_at"],
                "status": r["source"],
            }
        )
    for r in conn.execute(
        f"SELECT r.shop_id, sh.name AS shop_name, r.doc_number, r.received_at, ROUND(COALESCE(SUM(ri.qty * ri.unit_cost), 0), 2) AS amt "
        f"FROM receipts r JOIN shops sh ON sh.id = r.shop_id LEFT JOIN receipt_items ri ON ri.receipt_id = r.id WHERE r.shop_id IN ({ph}) "
        f"GROUP BY r.id ORDER BY r.received_at DESC LIMIT 3",
        params,
    ).fetchall():
        recent_activity.append(
            {
                "kind": "receipt",
                "shop_id": r["shop_id"],
                "shop_name": r["shop_name"],
                "title": f"Przyjęcie {r['doc_number']}",
                "amount_pln": float(r["amt"]),
                "date": r["received_at"],
                "status": "received",
            }
        )
    for r in conn.execute(
        f"SELECT o.shop_id, sh.name AS shop_name, o.order_number, o.counterparty_name, o.status, o.created_at, ROUND(COALESCE(SUM(oi.qty * oi.unit_price), 0), 2) AS amt "
        f"FROM orders o JOIN shops sh ON sh.id = o.shop_id LEFT JOIN order_items oi ON oi.order_id = o.id WHERE o.shop_id IN ({ph}) "
        f"GROUP BY o.id ORDER BY o.created_at DESC LIMIT 3",
        params,
    ).fetchall():
        recent_activity.append(
            {
                "kind": "order",
                "shop_id": r["shop_id"],
                "shop_name": r["shop_name"],
                "title": f"{r['order_number']} ({r['counterparty_name']})",
                "amount_pln": float(r["amt"]),
                "date": r["created_at"],
                "status": r["status"],
            }
        )
    for r in conn.execute(
        f"SELECT i.shop_id, sh.name AS shop_name, i.doc_number, i.counterparty, i.total_gross, i.issue_date, i.status "
        f"FROM invoices i JOIN shops sh ON sh.id = i.shop_id WHERE i.shop_id IN ({ph}) ORDER BY i.issue_date DESC, i.id DESC LIMIT 3",
        params,
    ).fetchall():
        recent_activity.append(
            {
                "kind": "invoice",
                "shop_id": r["shop_id"],
                "shop_name": r["shop_name"],
                "title": f"{r['doc_number']} ({r['counterparty']})",
                "amount_pln": float(r["total_gross"]),
                "date": r["issue_date"],
                "status": r["status"],
            }
        )

    recent_activity.sort(key=lambda x: x["date"] or "", reverse=True)

    return {
        "shop": shop_header,
        "shop_count": len(sids),
        "selected_shop_ids": sids,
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
