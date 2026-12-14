import math
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from . import db
from .textutil import fmt_date, fmt_number, fmt_pln, fmt_qty, fold

DEFAULT_LEAD_TIME_DAYS = 3
SAFETY_DAYS = 7
WEIGHT_7D = 0.6
REFILL_COVER_RULE = "zapas na dostawę + bufor bezpieczeństwa, zaokrąglony do opakowania zbiorczego"

PERISHABLE_SAFETY_DAYS = (
    ("pieczyw", 2),
    ("nabial", 4),
    ("owoc", 3),
    ("warzyw", 3),
    ("wedlin", 4),
)


@dataclass
class Metric:
    product_id: int
    sold_7d: float
    sold_30d: float
    avg_daily: float
    predicted_next_7d: float
    days_left: float | None
    incoming: float
    lead_time_days: int
    recommended_order: float


def weighted_daily(sold_7d: float, sold_30d: float) -> float:
    return WEIGHT_7D * sold_7d / 7.0 + (1.0 - WEIGHT_7D) * sold_30d / 30.0


def days_of_cover(stock_qty: float, avg_daily: float) -> float | None:
    if avg_daily <= 0:
        return None
    return round(max(stock_qty, 0.0) / avg_daily, 1)


def safety_days(category: str | None) -> int:
    folded = fold(category)
    for key, days in PERISHABLE_SAFETY_DAYS:
        if key in folded:
            return days
    return SAFETY_DAYS


def recommended_order(
    avg_daily: float,
    stock_qty: float,
    incoming: float,
    lead_time_days: int,
    min_stock: float,
    cover_days: int = SAFETY_DAYS,
    pack_size: int = 1,
) -> float:
    target = max(avg_daily * (lead_time_days + cover_days), min_stock)
    need = target - max(stock_qty, 0.0) - incoming
    if need <= 1e-9:
        return 0.0
    raw = math.ceil(round(need, 6))
    if pack_size > 1 and raw > pack_size:
        return float(math.ceil(raw / pack_size) * pack_size)
    return float(raw)


def sales_totals(conn: sqlite3.Connection, shop_ids: int | list[int], ref_date: date | None = None) -> dict[int, tuple[float, float]]:
    ref_date = ref_date or db.today()
    start30 = (ref_date - timedelta(days=29)).isoformat()
    start7 = (ref_date - timedelta(days=6)).isoformat()
    end = (ref_date + timedelta(days=1)).isoformat()
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    rows = conn.execute(
        f"SELECT si.product_id, "
        f"SUM(CASE WHEN s.sold_at >= ? THEN si.qty ELSE 0 END) AS sold_7d, SUM(si.qty) AS sold_30d "
        f"FROM sale_items si JOIN sales s ON s.id = si.sale_id "
        f"WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? AND s.sold_at < ? GROUP BY si.product_id",
        [start7, *sids, start30, end],
    ).fetchall()
    return {r["product_id"]: (float(r["sold_7d"] or 0.0), float(r["sold_30d"] or 0.0)) for r in rows}


def incoming_qty(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict[int, float]:
    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
    rows = conn.execute(
        f"SELECT oi.product_id, SUM(oi.qty) AS qty FROM order_items oi JOIN orders o ON o.id = oi.order_id "
        f"WHERE o.shop_id IN ({ph}) AND o.order_type = 'supplier' AND o.status IN (?, ?) GROUP BY oi.product_id",
        [*sids, *db.OPEN_ORDER_STATUSES],
    ).fetchall()
    return {r["product_id"]: float(r["qty"] or 0.0) for r in rows}


def shop_metrics(conn: sqlite3.Connection, shop_ids: int | list[int], ref_date: date | None = None) -> dict[int, Metric]:
    ref_date = ref_date or db.today()
    sids = db.normalize_shop_ids(shop_ids)
    totals = sales_totals(conn, sids, ref_date)
    incoming = incoming_qty(conn, sids)
    ph, params = db.in_clause(sids)
    rows = conn.execute(
        f"SELECT p.id, p.stock_qty, p.min_stock, p.category, p.pack_size, s.lead_time_days "
        f"FROM products p LEFT JOIN suppliers s ON s.id = p.supplier_id "
        f"WHERE p.shop_id IN ({ph}) AND p.active = 1",
        params,
    ).fetchall()
    result: dict[int, Metric] = {}
    for r in rows:
        sold_7d, sold_30d = totals.get(r["id"], (0.0, 0.0))
        avg = weighted_daily(sold_7d, sold_30d)
        lead = DEFAULT_LEAD_TIME_DAYS if r["lead_time_days"] is None else int(r["lead_time_days"])
        inc = incoming.get(r["id"], 0.0)
        result[r["id"]] = Metric(
            product_id=r["id"],
            sold_7d=round(sold_7d, 3),
            sold_30d=round(sold_30d, 3),
            avg_daily=round(avg, 2),
            predicted_next_7d=round(avg * 7.0, 1),
            days_left=days_of_cover(float(r["stock_qty"]), avg),
            incoming=round(inc, 3),
            lead_time_days=lead,
            recommended_order=recommended_order(
                avg,
                float(r["stock_qty"]),
                inc,
                lead,
                float(r["min_stock"]),
                safety_days(r["category"]),
                int(r["pack_size"] or 1),
            ),
        )
    return result


def refill_email(shop_name: str, supplier_name: str, items: list[dict], lead_time_days: int) -> tuple[str, str]:
    subject = f"Zamówienie towaru: {shop_name}, {fmt_date(db.today())}"
    lines = [
        f"{i}. {it['name']} ({it['sku']}): {fmt_qty(it['qty'], it['unit'])}"
        for i, it in enumerate(items, start=1)
    ]
    total = sum(float(it["qty"]) * float(it["unit_price"]) for it in items)
    body = "\n".join(
        [
            "Dzień dobry,",
            "",
            f"prosimy o realizację zamówienia dla sklepu {shop_name} (dostawca: {supplier_name}):",
            "",
            *lines,
            "",
            f"Szacunkowa wartość netto: {fmt_pln(total)}.",
            f"Prosimy o potwierdzenie terminu dostawy (standardowo {lead_time_days} dni robocze).",
            "",
            "Pozdrawiamy,",
            shop_name,
        ]
    )
    return subject, body


def refill_reason(stock_qty: float, min_stock: float, avg_daily: float, lead_time_days: int) -> str:
    lead_txt = "1 dzień" if lead_time_days == 1 else f"{lead_time_days} dni"
    if stock_qty <= 0:
        if avg_daily > 0:
            return f"brak na stanie, sprzedaż ~{fmt_number(avg_daily, 1, trim=True)}/dzień, dostawa {lead_txt}"
        if min_stock > 0:
            return f"brak na stanie, minimum {fmt_number(min_stock, 1, trim=True)}"
        return "brak na stanie"
    if avg_daily > 0:
        return (
            f"stan {fmt_number(stock_qty, 1, trim=True)}, "
            f"sprzedaż ~{fmt_number(avg_daily, 1, trim=True)}/dzień, dostawa {lead_txt}"
        )
    return f"stan {fmt_number(stock_qty, 1, trim=True)}, poniżej minimum {fmt_number(min_stock, 1, trim=True)}"


def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metrics: dict[int, Metric] | None = None) -> list[dict]:
    sids = db.normalize_shop_ids(shop_ids)
    metrics = metrics if metrics is not None else shop_metrics(conn, sids)
    ph, params = db.in_clause(sids)
    rep_rows = conn.execute(
        f"SELECT supplier_id, full_name, phone FROM sales_reps WHERE shop_id IN ({ph}) ORDER BY id ASC",
        params,
    ).fetchall()
    primary_rep: dict[int, tuple[str, str]] = {}
    for r in rep_rows:
        if r["supplier_id"] not in primary_rep:
            primary_rep[r["supplier_id"]] = (r["full_name"], r["phone"])

    rows = conn.execute(
        f"SELECT p.id, p.shop_id, sh.name AS shop_name, p.sku, p.name, p.brand, p.variant_size, p.pack_size, p.stock_qty, p.min_stock, p.unit, "
        f"p.purchase_price, p.supplier_id, s.name AS supplier_name, s.nip AS supplier_nip, "
        f"s.delivery_days, s.cutoff_hour, s.lead_time_days, s.min_order_pln "
        f"FROM products p JOIN suppliers s ON s.id = p.supplier_id JOIN shops sh ON sh.id = p.shop_id "
        f"WHERE p.shop_id IN ({ph}) AND p.active = 1",
        params,
    ).fetchall()

    groups: dict[int, dict] = {}
    for p in rows:
        m = metrics.get(p["id"])
        if m is None or m.recommended_order <= 0:
            continue
        is_low_or_urgent = (
            float(p["stock_qty"]) <= float(p["min_stock"])
            or (m.days_left is not None and m.days_left <= m.lead_time_days + 2)
        )
        if not is_low_or_urgent:
            continue
        sid = p["supplier_id"]
        rep_name, rep_phone = primary_rep.get(sid, ("", ""))
        group = groups.setdefault(
            sid,
            {
                "shop_id": p["shop_id"],
                "shop_name": p["shop_name"],
                "supplier_id": sid,
                "supplier_name": p["supplier_name"],
                "supplier_nip": p["supplier_nip"],
                "rep_name": rep_name,
                "rep_phone": rep_phone,
                "delivery_days": p["delivery_days"],
                "cutoff_hour": p["cutoff_hour"],
                "lead_time_days": int(p["lead_time_days"]),
                "min_order_pln": float(p["min_order_pln"] or 0.0),
                "items": [],
            },
        )
        group["items"].append(
            {
                "product_id": p["id"],
                "shop_id": p["shop_id"],
                "shop_name": p["shop_name"],
                "sku": p["sku"],
                "name": p["name"],
                "brand": p["brand"],
                "variant_size": p["variant_size"],
                "pack_size": int(p["pack_size"] or 1),
                "stock_qty": float(p["stock_qty"]),
                "min_stock": float(p["min_stock"]),
                "qty": m.recommended_order,
                "unit": p["unit"],
                "unit_price": float(p["purchase_price"]),
                "days_left": m.days_left,
                "avg_daily": m.avg_daily,
                "reason": refill_reason(float(p["stock_qty"]), float(p["min_stock"]), m.avg_daily, m.lead_time_days),
            }
        )

    result = []
    for g in groups.values():
        g["items"].sort(key=lambda it: (it["stock_qty"] > 0, it["days_left"] is None, it["days_left"] if it["days_left"] is not None else 9999.0, it["name"]))
        total_pln = round(sum(it["qty"] * it["unit_price"] for it in g["items"]), 2)
        critical_count = sum(
            1 for it in g["items"] if it["stock_qty"] <= 0 or (it["days_left"] is not None and it["days_left"] <= g["lead_time_days"])
        )
        result.append(
            {
                "shop_id": g["shop_id"],
                "shop_name": g["shop_name"],
                "supplier_id": g["supplier_id"],
                "supplier_name": g["supplier_name"],
                "supplier_nip": g["supplier_nip"],
                "rep_name": g["rep_name"],
                "rep_phone": g["rep_phone"],
                "delivery_days": g["delivery_days"],
                "cutoff_hour": g["cutoff_hour"],
                "lead_time_days": g["lead_time_days"],
                "items_count": len(g["items"]),
                "critical_count": critical_count,
                "total_pln": total_pln,
                "min_order_pln": g["min_order_pln"],
                "below_min_order": total_pln < g["min_order_pln"],
                "cover_rule": REFILL_COVER_RULE,
                "items": g["items"],
            }
        )
    result.sort(key=lambda x: (-x["critical_count"], -x["total_pln"], x["supplier_name"]))
    return result


def create_refill_order(
    conn: sqlite3.Connection,
    shop_id: int,
    supplier_id: int,
    custom_items: list[dict] | None = None,
    status: str = "draft",
    sales_rep_id: int | None = None,
    expected_date: str | None = None,
    notes: str | None = None,
) -> tuple[int, str, str]:
    supplier = db.supplier_row(conn, shop_id, supplier_id)
    shop = db.get_shop(conn, shop_id)
    if sales_rep_id is not None:
        rep_id = sales_rep_id
    else:
        rep = conn.execute(
            "SELECT id FROM sales_reps WHERE shop_id = ? AND supplier_id = ? ORDER BY id LIMIT 1",
            (shop_id, supplier_id),
        ).fetchone()
        rep_id = rep["id"] if rep else None

    order_items: list[dict] = []
    email_items: list[dict] = []
    if custom_items:
        for raw in custom_items:
            prod = db.product_row(conn, shop_id, int(raw["product_id"]))
            qty = round(float(raw["qty"]), 3)
            price = round(float(raw["unit_price"]) if raw.get("unit_price") is not None else float(prod["purchase_price"]), 2)
            order_items.append({"product_id": prod["id"], "qty": qty, "unit_price": price})
            email_items.append({"sku": prod["sku"], "name": prod["name"], "qty": qty, "unit": prod["unit"], "unit_price": price})
    else:
        plan = next((d for d in supplier_refills(conn, shop_id) if d["supplier_id"] == supplier_id), None)
        if plan is None:
            raise db.ConflictError(f"Brak pozycji do uzupełnienia u dostawcy {supplier['name']}")
        for it in plan["items"]:
            order_items.append({"product_id": it["product_id"], "qty": it["qty"], "unit_price": it["unit_price"]})
            email_items.append(it)

    expected = expected_date or (db.today() + timedelta(days=int(supplier["lead_time_days"]))).isoformat()
    order_notes = notes if notes is not None else "Zamówienie wygenerowane z planu uzupełnień"
    order_id = db.create_order(
        conn,
        shop_id,
        "supplier",
        order_items,
        counterparty_name=supplier["name"],
        supplier_id=supplier_id,
        sales_rep_id=rep_id,
        expected_date=expected,
        notes=order_notes,
        status=status,
        origin="refill",
    )
    subject, body = refill_email(shop["name"], supplier["name"], email_items, int(supplier["lead_time_days"]))
    return order_id, subject, body
