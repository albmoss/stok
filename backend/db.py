import json
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from .textutil import fold, slug, tokens

SCHEMA = """
CREATE TABLE IF NOT EXISTS shops (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    nip TEXT NOT NULL DEFAULT '',
    ksef_env TEXT NOT NULL DEFAULT 'test',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    nip TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    lead_time_days INTEGER NOT NULL DEFAULT 3 CHECK (lead_time_days >= 0),
    delivery_days TEXT NOT NULL DEFAULT '',
    cutoff_hour TEXT NOT NULL DEFAULT '',
    min_order_pln REAL NOT NULL DEFAULT 0 CHECK (min_order_pln >= 0),
    payment_terms_days INTEGER NOT NULL DEFAULT 14 CHECK (payment_terms_days >= 0),
    notes TEXT NOT NULL DEFAULT '',
    bank_account TEXT NOT NULL DEFAULT '',
    vat_status TEXT NOT NULL DEFAULT '',
    vat_checked_at TEXT NOT NULL DEFAULT '',
    vat_request_id TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    UNIQUE (shop_id, name)
);

CREATE TABLE IF NOT EXISTS sales_reps (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    brand_scope TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    visit_day TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_sales_reps_supplier ON sales_reps(supplier_id);
CREATE INDEX IF NOT EXISTS ix_sales_reps_shop ON sales_reps(shop_id);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    sku TEXT NOT NULL,
    ean TEXT,
    plu TEXT,
    name TEXT NOT NULL,
    brand TEXT NOT NULL DEFAULT '',
    manufacturer TEXT NOT NULL DEFAULT '',
    variant_size TEXT NOT NULL DEFAULT '',
    pack_size INTEGER NOT NULL DEFAULT 1 CHECK (pack_size >= 1),
    category TEXT NOT NULL DEFAULT 'Bez kategorii',
    subcategory TEXT NOT NULL DEFAULT '',
    unit TEXT NOT NULL DEFAULT 'szt',
    purchase_price REAL NOT NULL DEFAULT 0 CHECK (purchase_price >= 0),
    sell_price REAL NOT NULL DEFAULT 0 CHECK (sell_price >= 0),
    vat_rate REAL NOT NULL DEFAULT 23 CHECK (vat_rate >= 0 AND vat_rate <= 100),
    ptu_letter TEXT NOT NULL DEFAULT 'A',
    stock_qty REAL NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    min_stock REAL NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
    shelf_life_days INTEGER,
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    sales_rep_id INTEGER REFERENCES sales_reps(id) ON DELETE SET NULL,
    weight_kg REAL,
    volume_l REAL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (shop_id, sku)
);
CREATE INDEX IF NOT EXISTS ix_products_shop_cat ON products(shop_id, active, category);
CREATE INDEX IF NOT EXISTS ix_products_shop_sup ON products(shop_id, active, supplier_id);
CREATE INDEX IF NOT EXISTS ix_products_shop_brand ON products(shop_id, active, brand);
CREATE INDEX IF NOT EXISTS ix_products_shop_ean ON products(shop_id, ean);
CREATE INDEX IF NOT EXISTS ix_products_shop_plu ON products(shop_id, plu);

CREATE TABLE IF NOT EXISTS product_suppliers (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    sales_rep_id INTEGER REFERENCES sales_reps(id) ON DELETE SET NULL,
    purchase_price REAL NOT NULL DEFAULT 0 CHECK (purchase_price >= 0),
    lead_time_days INTEGER NOT NULL DEFAULT 3 CHECK (lead_time_days >= 0),
    is_primary INTEGER NOT NULL DEFAULT 0,
    UNIQUE (product_id, supplier_id)
);
CREATE INDEX IF NOT EXISTS ix_product_suppliers_product ON product_suppliers(product_id);
CREATE INDEX IF NOT EXISTS ix_product_suppliers_supplier ON product_suppliers(supplier_id);

CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5(
    name,
    brand,
    manufacturer,
    sku,
    ean,
    plu,
    category,
    subcategory,
    content='products',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TRIGGER IF NOT EXISTS products_ai AFTER INSERT ON products BEGIN
    INSERT INTO products_fts(rowid, name, brand, manufacturer, sku, ean, plu, category, subcategory)
    VALUES (new.id, new.name, new.brand, new.manufacturer, new.sku, COALESCE(new.ean, ''), COALESCE(new.plu, ''), new.category, new.subcategory);
END;

CREATE TRIGGER IF NOT EXISTS products_ad AFTER DELETE ON products BEGIN
    INSERT INTO products_fts(products_fts, rowid, name, brand, manufacturer, sku, ean, plu, category, subcategory)
    VALUES ('delete', old.id, old.name, old.brand, old.manufacturer, old.sku, COALESCE(old.ean, ''), COALESCE(old.plu, ''), old.category, old.subcategory);
END;

CREATE TRIGGER IF NOT EXISTS products_au AFTER UPDATE ON products BEGIN
    INSERT INTO products_fts(products_fts, rowid, name, brand, manufacturer, sku, ean, plu, category, subcategory)
    VALUES ('delete', old.id, old.name, old.brand, old.manufacturer, old.sku, COALESCE(old.ean, ''), COALESCE(old.plu, ''), old.category, old.subcategory);
    INSERT INTO products_fts(rowid, name, brand, manufacturer, sku, ean, plu, category, subcategory)
    VALUES (new.id, new.name, new.brand, new.manufacturer, new.sku, COALESCE(new.ean, ''), COALESCE(new.plu, ''), new.category, new.subcategory);
END;

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    order_number TEXT NOT NULL,
    order_type TEXT NOT NULL CHECK (order_type IN ('supplier', 'customer')),
    origin TEXT NOT NULL DEFAULT 'manual' CHECK (origin IN ('refill', 'manual', 'customer', 'import')),
    counterparty_name TEXT NOT NULL DEFAULT '',
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    sales_rep_id INTEGER REFERENCES sales_reps(id) ON DELETE SET NULL,
    status TEXT NOT NULL CHECK (status IN ('draft', 'sent', 'received', 'cancelled')),
    expected_date TEXT,
    created_at TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    UNIQUE (shop_id, order_number)
);
CREATE INDEX IF NOT EXISTS ix_orders_shop_status ON orders(shop_id, order_type, status);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty REAL NOT NULL CHECK (qty > 0),
    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0)
);
CREATE INDEX IF NOT EXISTS ix_order_items_order ON order_items(order_id);

CREATE TABLE IF NOT EXISTS pos_registers (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    model TEXT NOT NULL DEFAULT '',
    protocol TEXT NOT NULL DEFAULT 'PC-POS',
    last_sync_at TEXT,
    status TEXT NOT NULL DEFAULT 'online' CHECK (status IN ('online', 'offline', 'syncing')),
    UNIQUE (shop_id, code)
);

CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    doc_number TEXT NOT NULL,
    ksef_number TEXT NOT NULL DEFAULT '',
    ksef_status TEXT NOT NULL DEFAULT '',
    ksef_xml TEXT NOT NULL DEFAULT '',
    ksef_upo TEXT NOT NULL DEFAULT '',
    doc_type TEXT NOT NULL CHECK (doc_type IN ('purchase', 'sale', 'return')),
    counterparty TEXT NOT NULL DEFAULT '',
    counterparty_nip TEXT NOT NULL DEFAULT '',
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    issue_date TEXT NOT NULL,
    sale_date TEXT,
    due_date TEXT,
    payment_method TEXT NOT NULL DEFAULT 'transfer',
    bank_account TEXT NOT NULL DEFAULT '',
    vat_check_status TEXT NOT NULL DEFAULT '',
    vat_request_id TEXT NOT NULL DEFAULT '',
    total_net REAL NOT NULL DEFAULT 0,
    total_vat REAL NOT NULL DEFAULT 0,
    total_gross REAL NOT NULL DEFAULT 0,
    vat_breakdown_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL CHECK (status IN ('paid', 'unpaid', 'overdue', 'refunded')),
    paid_at TEXT,
    accounting_exported INTEGER NOT NULL DEFAULT 0,
    linked_receipt_id INTEGER,
    linked_order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_invoices_shop_type_status ON invoices(shop_id, doc_type, status);

CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
    raw_name TEXT NOT NULL DEFAULT '',
    ean TEXT NOT NULL DEFAULT '',
    qty REAL NOT NULL CHECK (qty > 0),
    unit TEXT NOT NULL DEFAULT 'szt',
    unit_price_net REAL NOT NULL DEFAULT 0 CHECK (unit_price_net >= 0),
    vat_rate REAL NOT NULL DEFAULT 23 CHECK (vat_rate >= 0 AND vat_rate <= 100),
    net_total REAL NOT NULL DEFAULT 0,
    gross_total REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_invoice_items_invoice ON invoice_items(invoice_id);

CREATE TABLE IF NOT EXISTS receipts (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    doc_number TEXT NOT NULL,
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
    invoice_id INTEGER REFERENCES invoices(id) ON DELETE SET NULL,
    received_at TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_receipts_order ON receipts(order_id) WHERE order_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_receipts_invoice ON receipts(invoice_id) WHERE invoice_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_receipts_shop ON receipts(shop_id, received_at);

CREATE TABLE IF NOT EXISTS receipt_items (
    id INTEGER PRIMARY KEY,
    receipt_id INTEGER NOT NULL REFERENCES receipts(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty REAL NOT NULL CHECK (qty > 0),
    unit_cost REAL NOT NULL DEFAULT 0 CHECK (unit_cost >= 0)
);
CREATE INDEX IF NOT EXISTS ix_receipt_items_receipt ON receipt_items(receipt_id);

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    receipt_no TEXT NOT NULL,
    fiscal_number TEXT NOT NULL DEFAULT '',
    receipt_format TEXT NOT NULL DEFAULT 'paper',
    eparagon_kid TEXT NOT NULL DEFAULT '',
    register_id INTEGER REFERENCES pos_registers(id) ON DELETE SET NULL,
    cashier_name TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'manual',
    sold_at TEXT NOT NULL,
    payment_method TEXT NOT NULL CHECK (payment_method IN ('card', 'cash', 'blik', 'transfer'))
);
CREATE INDEX IF NOT EXISTS ix_sales_shop_date ON sales(shop_id, sold_at);
CREATE INDEX IF NOT EXISTS ix_sales_register ON sales(shop_id, register_id, sold_at);

CREATE TABLE IF NOT EXISTS sale_items (
    id INTEGER PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty REAL NOT NULL CHECK (qty > 0),
    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0)
);
CREATE INDEX IF NOT EXISTS ix_sale_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS ix_sale_items_product ON sale_items(product_id);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    delta REAL NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    ref_type TEXT NOT NULL DEFAULT '',
    ref_id INTEGER,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_movements_product ON stock_movements(product_id);
CREATE INDEX IF NOT EXISTS ix_movements_shop_date ON stock_movements(shop_id, created_at);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    icon_key TEXT NOT NULL DEFAULT 'tag',
    created_at TEXT NOT NULL,
    UNIQUE (shop_id, name)
);
CREATE INDEX IF NOT EXISTS ix_categories_shop ON categories(shop_id, name);

CREATE TABLE IF NOT EXISTS category_rules (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    pattern TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT NOT NULL DEFAULT '',
    match_type TEXT NOT NULL DEFAULT 'contains',
    priority INTEGER NOT NULL DEFAULT 100,
    created_at TEXT NOT NULL,
    UNIQUE (shop_id, pattern, match_type)
);
CREATE INDEX IF NOT EXISTS ix_category_rules_shop ON category_rules(shop_id, priority);

CREATE TABLE IF NOT EXISTS import_profiles (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    source_system TEXT NOT NULL DEFAULT '',
    import_kind TEXT NOT NULL DEFAULT 'catalog',
    delimiter TEXT,
    encoding TEXT,
    mapping_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS event_outbox (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER REFERENCES shops(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    summary TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'done', 'failed')),
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    processed_at TEXT,
    last_error TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_outbox_status ON event_outbox(status, id);
CREATE INDEX IF NOT EXISTS ix_outbox_shop ON event_outbox(shop_id, id);

CREATE TABLE IF NOT EXISTS vat_whitelist_cache (
    nip TEXT PRIMARY KEY,
    checked_date TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_keys (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    key_prefix TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    scopes_json TEXT NOT NULL DEFAULT '[]',
    shop_id INTEGER REFERENCES shops(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    request_count INTEGER NOT NULL DEFAULT 0,
    revoked_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_api_keys_hash ON api_keys(key_hash);

CREATE TABLE IF NOT EXISTS app_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

SHOP_TABLES_IN_DELETE_ORDER = (
    "event_outbox",
    "sales",
    "receipts",
    "invoices",
    "orders",
    "stock_movements",
    "category_rules",
    "categories",
    "products",
    "sales_reps",
    "pos_registers",
    "suppliers",
)

CATEGORY_ICON_RULES: tuple[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]], ...] = (
    ("brick", ("chemia budowl",), ("budowl", "zapraw", "klej", "cement", "tynk", "silikon", "gladz"), ()),
    ("zap", (), ("elektronarz", "wiertark", "szlifierk", "akumulator", "pilark"), ()),
    ("wrench", (), ("narzedz", "warsztat", "klucz", "mlot", "srubokret"), ()),
    ("bulb", (), ("oswietl", "zarowk", "plafon", "swiatl"), ("led", "lampa", "lampy")),
    ("plug", (), ("elektryk", "kabel", "przewod", "gniazd", "osprzet", "rozdzieln"), ()),
    ("paint", (), ("farb", "lakier", "malow", "impregnat", "pedzel"), ()),
    ("pipe", (), ("hydraul", "rura", "rury", "zawor", "armatur", "sanit", "syfon"), ()),
    ("key", (), ("okuci", "zamk", "zamek", "klodk", "wkret", "srub", "mocow"), ()),
    ("flower", (), ("podloz", "nawoz", "ziemi", "torf", "nasion", "kwiat"), ()),
    ("sprout", (), ("ogrod", "nawadn", "roslin", "trawnik"), ()),
    ("box", (), ("przechow", "pojemn", "pudel", "skrzyn", "regal", "organiz"), ()),
    ("calendar", (), ("sezon", "grill", "lato", "zima", "swiet", "rekreac"), ()),
    ("milk", (), ("nabial", "mlek", "jogurt", "sery", "serek", "masl", "twarog", "kefir", "smietan"), ("ser",)),
    ("wheat", (), ("pieczyw", "piek", "chleb", "bulk", "wypiek", "bagiet"), ()),
    ("meat", (), ("wedlin", "mies", "drob", "kielbas", "szynk"), ("ryby", "ryba")),
    ("apple", (), ("owoc", "warzyw", "swiez", "jablk", "banan", "pomidor"), ()),
    ("droplet", (), ("nektar", "izotonik"), ("woda", "wody", "sok", "soki")),
    ("cup", (), ("napoj", "gazow", "cola", "oran", "energet"), ()),
    ("coffee", (), ("kawow", "herbat", "kakao", "yerb"), ("kawa", "kawy")),
    ("cookie", (), ("slodycz", "przekask", "ciast", "czekolad", "chips", "baton", "wafel"), ()),
    ("grain", (), ("sypk", "makaron", "kasz", "maka", "cukier", "przypraw", "zboz"), ("ryz",)),
    ("jar", (), ("konserw", "przetwor", "dzem", "miod", "sloik", "ketchup"), ("sos", "sosy")),
    ("snowflake", (), ("mrozon", "mroz", "chlod"), ("lod", "lody")),
    ("sparkles", (), ("chemia", "czysto", "prani", "zmyw", "deterg", "sprzat"), ()),
    ("heart", (), ("kosmet", "higien", "droger", "pielegn", "zdrow", "aptecz"), ()),
    ("paw", (), ("zwierz", "zoolog", "karm", "zwirek"), ("pies", "psy", "kot", "koty")),
)
OPEN_ORDER_STATUSES = ("draft", "sent")
EPSILON = 0.0005

PTU_TO_VAT = {"A": 23.0, "B": 8.0, "C": 5.0, "D": 0.0, "E": 0.0, "ZW": 0.0, "NP": 0.0}


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class InputError(Exception):
    pass


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def today() -> date:
    return date.today()


def vat_to_ptu(vat_rate: float) -> str:
    rate = round(float(vat_rate or 0), 2)
    if rate >= 20:
        return "A"
    if rate >= 7:
        return "B"
    if rate >= 4:
        return "C"
    return "D"


def ptu_to_vat(ptu: str | None) -> float | None:
    if not ptu:
        return None
    return PTU_TO_VAT.get(str(ptu).strip().upper())


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.create_function("fold_txt", 1, fold)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA synchronous = FULL")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -64000")
    return conn


def _ensure_columns(conn: sqlite3.Connection, table: str, specs: tuple[tuple[str, str], ...]) -> None:
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for col_name, col_ddl in specs:
        if col_name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}")


def init_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = FULL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -64000")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.executescript(SCHEMA)
    _ensure_columns(conn, "orders", (("origin", "TEXT NOT NULL DEFAULT 'manual'"),))
    _ensure_columns(
        conn,
        "shops",
        (
            ("nip", "TEXT NOT NULL DEFAULT ''"),
            ("ksef_env", "TEXT NOT NULL DEFAULT 'test'"),
        ),
    )
    _ensure_columns(
        conn,
        "suppliers",
        (
            ("bank_account", "TEXT NOT NULL DEFAULT ''"),
            ("vat_status", "TEXT NOT NULL DEFAULT ''"),
            ("vat_checked_at", "TEXT NOT NULL DEFAULT ''"),
            ("vat_request_id", "TEXT NOT NULL DEFAULT ''"),
            ("address", "TEXT NOT NULL DEFAULT ''"),
        ),
    )
    _ensure_columns(
        conn,
        "invoices",
        (
            ("ksef_status", "TEXT NOT NULL DEFAULT ''"),
            ("ksef_xml", "TEXT NOT NULL DEFAULT ''"),
            ("ksef_upo", "TEXT NOT NULL DEFAULT ''"),
            ("bank_account", "TEXT NOT NULL DEFAULT ''"),
            ("vat_check_status", "TEXT NOT NULL DEFAULT ''"),
            ("vat_request_id", "TEXT NOT NULL DEFAULT ''"),
        ),
    )
    _ensure_columns(
        conn,
        "sales",
        (
            ("receipt_format", "TEXT NOT NULL DEFAULT 'paper'"),
            ("eparagon_kid", "TEXT NOT NULL DEFAULT ''"),
            ("fiscal_number", "TEXT NOT NULL DEFAULT ''"),
        ),
    )
    _ensure_columns(
        conn,
        "pos_registers",
        (
            ("connection_type", "TEXT NOT NULL DEFAULT 'lan_tcp'"),
            ("endpoint", "TEXT NOT NULL DEFAULT ''"),
            ("watch_folder", "TEXT NOT NULL DEFAULT ''"),
            ("webhook_token", "TEXT NOT NULL DEFAULT ''"),
            ("baud_rate", "INTEGER NOT NULL DEFAULT 9600"),
        ),
    )
    conn.execute(
        "INSERT OR IGNORE INTO product_suppliers (product_id, supplier_id, sales_rep_id, purchase_price, lead_time_days, is_primary) "
        "SELECT p.id, p.supplier_id, p.sales_rep_id, p.purchase_price, COALESCE(s.lead_time_days, 3), 1 "
        "FROM products p LEFT JOIN suppliers s ON s.id = p.supplier_id "
        "WHERE p.supplier_id IS NOT NULL "
        "AND NOT EXISTS (SELECT 1 FROM product_suppliers ps WHERE ps.product_id = p.id)"
    )
    sync_shop_categories(conn)


@contextmanager
def transaction(conn: sqlite3.Connection):
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def get_state(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_state(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO app_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def enqueue_event(
    conn: sqlite3.Connection,
    shop_id: int | None,
    event_type: str,
    summary: str,
    payload: dict | None = None,
) -> int:
    cur = conn.execute(
        "INSERT INTO event_outbox (shop_id, event_type, payload_json, summary, status, attempts, created_at) "
        "VALUES (?, ?, ?, ?, 'pending', 0, ?)",
        (shop_id, event_type, json.dumps(payload or {}, ensure_ascii=False), summary, now_iso()),
    )
    return cur.lastrowid


def get_shop(conn: sqlite3.Connection, shop_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM shops WHERE id = ?", (shop_id,)).fetchone()
    if row is None:
        raise NotFoundError(f"Sklep {shop_id} nie istnieje")
    return row


def normalize_shop_ids(shop_ids: int | list[int] | tuple[int, ...]) -> list[int]:
    if isinstance(shop_ids, int):
        return [shop_ids]
    seen: list[int] = []
    for sid in shop_ids:
        ival = int(sid)
        if ival not in seen:
            seen.append(ival)
    return seen


def in_clause(ids: list[int]) -> tuple[str, list[int]]:
    clean = normalize_shop_ids(ids)
    return ",".join("?" for _ in clean), clean


def active_shop_id(conn: sqlite3.Connection) -> int:
    value = get_state(conn, "active_shop_id")
    if value is not None:
        row = conn.execute("SELECT id FROM shops WHERE id = ?", (int(value),)).fetchone()
        if row:
            return row["id"]
    row = conn.execute("SELECT id FROM shops ORDER BY id LIMIT 1").fetchone()
    if row is None:
        raise NotFoundError("Brak sklepów w bazie")
    set_state(conn, "active_shop_id", str(row["id"]))
    return row["id"]


def selected_shop_ids(conn: sqlite3.Connection) -> list[int]:
    raw = get_state(conn, "selected_shop_ids")
    if raw:
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            parsed = None
        if isinstance(parsed, list) and parsed:
            candidates = normalize_shop_ids(parsed)
            if candidates:
                ph, params = in_clause(candidates)
                existing = {
                    int(r["id"])
                    for r in conn.execute(f"SELECT id FROM shops WHERE id IN ({ph})", params).fetchall()
                }
                valid = [sid for sid in candidates if sid in existing]
                if valid:
                    return valid
    return [active_shop_id(conn)]


def set_selected_shops(conn: sqlite3.Connection, shop_ids: list[int]) -> list[int]:
    clean = normalize_shop_ids(shop_ids)
    if not clean:
        raise InputError("Wybierz co najmniej jeden sklep")
    for sid in clean:
        get_shop(conn, sid)
    set_state(conn, "selected_shop_ids", json.dumps(clean))
    set_state(conn, "active_shop_id", str(clean[0]))
    return clean


def set_active_shop(conn: sqlite3.Connection, shop_id: int) -> None:
    get_shop(conn, shop_id)
    set_state(conn, "active_shop_id", str(shop_id))
    set_state(conn, "selected_shop_ids", json.dumps([int(shop_id)]))


def resolve_record_shop(
    conn: sqlite3.Connection,
    table: str,
    record_id: int,
    allowed_shop_ids: list[int],
    not_found_msg: str,
) -> int:
    row = conn.execute(f"SELECT shop_id FROM {table} WHERE id = ?", (record_id,)).fetchone()
    allowed = set(normalize_shop_ids(allowed_shop_ids))
    if row is None or int(row["shop_id"]) not in allowed:
        raise NotFoundError(not_found_msg)
    return int(row["shop_id"])


def create_shop(
    conn: sqlite3.Connection,
    code: str,
    name: str,
    kind: str,
    description: str = "",
    nip: str = "",
    ksef_env: str = "test",
) -> int:
    env_val = (ksef_env or "test").strip().lower()
    if env_val not in ("test", "demo", "prod"):
        env_val = "test"
    cur = conn.execute(
        "INSERT INTO shops (code, name, kind, description, nip, ksef_env, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (code, name, kind, description, (nip or "").strip(), env_val, now_iso()),
    )
    return cur.lastrowid


def create_shop_with_register(
    conn: sqlite3.Connection,
    name: str,
    kind: str = "retail",
    description: str = "",
    switch_to: bool = True,
    nip: str = "",
    ksef_env: str = "test",
) -> int:
    clean_name = (name or "").strip()
    if not clean_name:
        raise InputError("Nazwa sklepu nie może być pusta")
    clean_kind = (kind or "retail").strip()
    clean_desc = (description or "").strip()
    with transaction(conn):
        code = unique_shop_code(conn, slug(clean_name) or "shop")
        shop_id = create_shop(conn, code, clean_name, clean_kind, clean_desc, nip=nip, ksef_env=ksef_env)
        conn.execute(
            "INSERT INTO pos_registers (shop_id, code, name, model, protocol, last_sync_at, status) "
            "VALUES (?, 'KASA-01', 'Kasa 1', 'Uniwersalna kasa POS', 'CSV', ?, 'online')",
            (shop_id, now_iso()),
        )
        if switch_to:
            set_active_shop(conn, shop_id)
        enqueue_event(
            conn,
            shop_id,
            "shop.created",
            f"Utworzono sklep {clean_name}",
            {"shop_id": shop_id, "code": code, "kind": clean_kind},
        )
        return shop_id


def infer_category_icon(name: str) -> str:
    folded = fold(name or "").strip()
    if not folded or folded == "bez kategorii":
        return "tag"
    toks = set(tokens(folded))
    for icon_key, phrases, prefixes, exact_tokens in CATEGORY_ICON_RULES:
        if any(phrase in folded for phrase in phrases):
            return icon_key
        if exact_tokens and (toks & set(exact_tokens)):
            return icon_key
        if prefixes and any(t.startswith(prefixes) for t in toks):
            return icon_key
    return "tag"


def ensure_category(
    conn: sqlite3.Connection,
    shop_id: int,
    name: str,
    icon_key: str | None = None,
) -> int | None:
    clean = (name or "").strip()
    if not clean or fold(clean) == "bez kategorii":
        return None
    key = (icon_key or "").strip().lower() or infer_category_icon(clean)
    conn.execute(
        "INSERT OR IGNORE INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
        (shop_id, clean, key, now_iso()),
    )
    row = conn.execute(
        "SELECT id FROM categories WHERE shop_id = ? AND name = ?",
        (shop_id, clean),
    ).fetchone()
    return int(row["id"]) if row else None


def sync_shop_categories(conn: sqlite3.Connection, shop_id: int | None = None) -> None:
    if shop_id is None:
        rows = conn.execute(
            "SELECT DISTINCT shop_id, category FROM products "
            "WHERE TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT DISTINCT shop_id, category FROM products "
            "WHERE shop_id = ? AND TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'",
            (shop_id,),
        ).fetchall()
    for r in rows:
        ensure_category(conn, int(r["shop_id"]), r["category"])


def create_category(
    conn: sqlite3.Connection,
    shop_id: int,
    name: str,
    icon_key: str | None = None,
) -> int:
    clean = (name or "").strip()
    if not clean or fold(clean) == "bez kategorii":
        raise InputError("Podaj poprawną nazwę kategorii")
    key = (icon_key or "").strip().lower() or infer_category_icon(clean)
    with transaction(conn):
        get_shop(conn, shop_id)
        try:
            cur = conn.execute(
                "INSERT INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
                (shop_id, clean, key, now_iso()),
            )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"Kategoria {clean} już istnieje") from exc
        cat_id = cur.lastrowid
        enqueue_event(
            conn,
            shop_id,
            "category.created",
            f"Dodano kategorię {clean}",
            {"category_id": cat_id, "name": clean, "icon_key": key},
        )
        return cat_id


def delete_category(conn: sqlite3.Connection, shop_id: int, category_id: int) -> None:
    with transaction(conn):
        row = conn.execute(
            "SELECT id, name FROM categories WHERE id = ? AND shop_id = ?",
            (category_id, shop_id),
        ).fetchone()
        if row is None:
            raise NotFoundError(f"Kategoria {category_id} nie istnieje")
        cat_name = row["name"]
        cur = conn.execute(
            "UPDATE products SET category = 'Bez kategorii', updated_at = ? WHERE shop_id = ? AND category = ?",
            (now_iso(), shop_id, cat_name),
        )
        reassigned = cur.rowcount
        conn.execute("DELETE FROM categories WHERE id = ? AND shop_id = ?", (category_id, shop_id))
        enqueue_event(
            conn,
            shop_id,
            "category.deleted",
            f"Usunięto kategorię {cat_name}",
            {"category_id": category_id, "name": cat_name, "reassigned_count": reassigned},
        )


def unique_shop_code(conn: sqlite3.Connection, base: str) -> str:
    code = base
    n = 2
    while conn.execute("SELECT 1 FROM shops WHERE code = ?", (code,)).fetchone():
        code = f"{base}-{n}"
        n += 1
    return code


def clear_shop_data(conn: sqlite3.Connection, shop_id: int) -> None:
    conn.execute("UPDATE invoices SET linked_receipt_id = NULL, linked_order_id = NULL WHERE shop_id = ?", (shop_id,))
    conn.execute("UPDATE receipts SET invoice_id = NULL, order_id = NULL WHERE shop_id = ?", (shop_id,))
    for table in SHOP_TABLES_IN_DELETE_ORDER:
        conn.execute(f"DELETE FROM {table} WHERE shop_id = ?", (shop_id,))


def product_row(conn: sqlite3.Connection, shop_id: int, product_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM products WHERE id = ? AND shop_id = ?", (product_id, shop_id)).fetchone()
    if row is None:
        raise NotFoundError(f"Produkt {product_id} nie istnieje w tym sklepie")
    return row


def supplier_row(conn: sqlite3.Connection, shop_id: int, supplier_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM suppliers WHERE id = ? AND shop_id = ?", (supplier_id, shop_id)).fetchone()
    if row is None:
        raise NotFoundError(f"Dostawca {supplier_id} nie istnieje w tym sklepie")
    return row


def sales_rep_row(conn: sqlite3.Connection, shop_id: int, rep_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM sales_reps WHERE id = ? AND shop_id = ?", (rep_id, shop_id)).fetchone()
    if row is None:
        raise NotFoundError(f"Przedstawiciel {rep_id} nie istnieje w tym sklepie")
    return row


def register_row(conn: sqlite3.Connection, shop_id: int, register_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM pos_registers WHERE id = ? AND shop_id = ?", (register_id, shop_id)).fetchone()
    if row is None:
        raise NotFoundError(f"Kasa {register_id} nie istnieje w tym sklepie")
    return row


def next_doc_number(conn: sqlite3.Connection, shop_id: int, table: str, column: str, prefix: str, ref_date: date | None = None) -> str:
    d = ref_date or today()
    stem = f"{prefix}/{d.year:04d}/{d.month:02d}/"
    row = conn.execute(
        f"SELECT {column} FROM {table} WHERE shop_id = ? AND {column} LIKE ? ORDER BY {column} DESC LIMIT 1",
        (shop_id, f"{stem}%"),
    ).fetchone()
    seq = 1
    if row:
        tail = str(row[column]).rsplit("/", 1)[-1]
        if tail.isdigit():
            seq = int(tail) + 1
    return f"{stem}{seq:03d}"


def log_movement(
    conn: sqlite3.Connection,
    shop_id: int,
    product_id: int,
    delta: float,
    reason: str,
    ref_type: str = "",
    ref_id: int | None = None,
    created_at: str | None = None,
) -> None:
    if abs(delta) < 1e-9:
        return
    conn.execute(
        "INSERT INTO stock_movements (shop_id, product_id, delta, reason, ref_type, ref_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (shop_id, product_id, round(delta, 4), reason, ref_type, ref_id, created_at or now_iso()),
    )


def create_supplier(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
    with transaction(conn):
        try:
            cur = conn.execute(
                "INSERT INTO suppliers ("
                "shop_id, name, nip, email, phone, lead_time_days, delivery_days, cutoff_hour, "
                "min_order_pln, payment_terms_days, notes, bank_account, vat_status, vat_checked_at, vat_request_id, address"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    shop_id,
                    data["name"].strip(),
                    (data.get("nip") or "").strip(),
                    (data.get("email") or "").strip(),
                    (data.get("phone") or "").strip(),
                    int(data.get("lead_time_days", 3)),
                    (data.get("delivery_days") or "").strip(),
                    (data.get("cutoff_hour") or "").strip(),
                    float(data.get("min_order_pln", 0)),
                    int(data.get("payment_terms_days", 14)),
                    (data.get("notes") or "").strip(),
                    (data.get("bank_account") or "").strip(),
                    (data.get("vat_status") or "").strip(),
                    (data.get("vat_checked_at") or "").strip(),
                    (data.get("vat_request_id") or "").strip(),
                    (data.get("address") or "").strip(),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"Dostawca o nazwie {data['name']} już istnieje") from exc
        enqueue_event(conn, shop_id, "supplier.created", f"Dodano dostawcę {data['name'].strip()}", {"supplier_id": cur.lastrowid})
        return cur.lastrowid


def update_supplier(conn: sqlite3.Connection, shop_id: int, supplier_id: int, data: dict) -> None:
    allowed = {
        "name",
        "nip",
        "email",
        "phone",
        "lead_time_days",
        "delivery_days",
        "cutoff_hour",
        "min_order_pln",
        "payment_terms_days",
        "notes",
        "bank_account",
        "vat_status",
        "vat_checked_at",
        "vat_request_id",
        "address",
    }
    updates = {k: v for k, v in data.items() if k in allowed and v is not None}
    with transaction(conn):
        sup = supplier_row(conn, shop_id, supplier_id)
        if not updates:
            return
        for key in ("name", "nip", "email", "phone", "delivery_days", "cutoff_hour", "notes", "bank_account", "vat_status", "vat_checked_at", "vat_request_id", "address"):
            if key in updates:
                updates[key] = str(updates[key]).strip()
        if "lead_time_days" in updates:
            updates["lead_time_days"] = max(0, int(updates["lead_time_days"]))
        if "min_order_pln" in updates:
            updates["min_order_pln"] = max(0.0, float(updates["min_order_pln"]))
        if "payment_terms_days" in updates:
            updates["payment_terms_days"] = max(0, int(updates["payment_terms_days"]))
        cols = ", ".join(f"{k} = ?" for k in updates)
        try:
            conn.execute(f"UPDATE suppliers SET {cols} WHERE id = ? AND shop_id = ?", [*updates.values(), supplier_id, shop_id])
        except sqlite3.IntegrityError as exc:
            raise ConflictError("Dostawca o takiej nazwie już istnieje") from exc
        enqueue_event(
            conn,
            shop_id,
            "supplier.updated",
            f"Zaktualizowano dostawcę {updates.get('name', sup['name'])}",
            {"supplier_id": supplier_id},
        )


def create_sales_rep(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
    with transaction(conn):
        sup = supplier_row(conn, shop_id, int(data["supplier_id"]))
        cur = conn.execute(
            "INSERT INTO sales_reps (shop_id, supplier_id, full_name, brand_scope, phone, email, visit_day, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                shop_id,
                sup["id"],
                data["full_name"].strip(),
                (data.get("brand_scope") or "").strip(),
                (data.get("phone") or "").strip(),
                (data.get("email") or "").strip(),
                (data.get("visit_day") or "").strip(),
                (data.get("notes") or "").strip(),
            ),
        )
        enqueue_event(
            conn,
            shop_id,
            "sales_rep.created",
            f"Dodano przedstawiciela {data['full_name'].strip()} ({sup['name']})",
            {"sales_rep_id": cur.lastrowid, "supplier_id": sup["id"]},
        )
        return cur.lastrowid


def create_register(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
    from .pos_connector import generate_webhook_token

    with transaction(conn):
        code = data["code"].strip().upper()
        conn_type = (data.get("connection_type") or "lan_tcp").strip().lower()
        if conn_type not in ("lan_tcp", "serial_com", "folder_watch", "webhook"):
            conn_type = "lan_tcp"
        token = (data.get("webhook_token") or "").strip() or generate_webhook_token()
        try:
            cur = conn.execute(
                "INSERT INTO pos_registers (shop_id, code, name, model, protocol, connection_type, endpoint, watch_folder, webhook_token, baud_rate, last_sync_at, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    shop_id,
                    code,
                    data["name"].strip(),
                    (data.get("model") or "").strip(),
                    (data.get("protocol") or "PC-POS").strip(),
                    conn_type,
                    (data.get("endpoint") or "").strip(),
                    (data.get("watch_folder") or "").strip(),
                    token,
                    int(data.get("baud_rate") or 9600),
                    now_iso(),
                    data.get("status") or "online",
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"Kasa o kodzie {code} już istnieje") from exc
        enqueue_event(conn, shop_id, "pos_register.created", f"Dodano kasę {code}", {"register_id": cur.lastrowid})
        return cur.lastrowid


def update_register(conn: sqlite3.Connection, register_id: int, data: dict) -> int:
    from .pos_connector import generate_webhook_token

    with transaction(conn):
        row = conn.execute("SELECT * FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"Kasa {register_id} nie istnieje")
        name = data["name"].strip() if data.get("name") is not None else row["name"]
        model = data["model"].strip() if data.get("model") is not None else row["model"]
        protocol = data["protocol"].strip() if data.get("protocol") is not None else row["protocol"]
        conn_type = data["connection_type"].strip().lower() if data.get("connection_type") is not None else (row["connection_type"] or "lan_tcp")
        if conn_type not in ("lan_tcp", "serial_com", "folder_watch", "webhook"):
            conn_type = "lan_tcp"
        endpoint = data["endpoint"].strip() if data.get("endpoint") is not None else (row["endpoint"] or "")
        watch_folder = data["watch_folder"].strip() if data.get("watch_folder") is not None else (row["watch_folder"] or "")
        baud_rate = int(data["baud_rate"]) if data.get("baud_rate") is not None else int(row["baud_rate"] or 9600)
        status = data["status"] if data.get("status") in ("online", "offline", "syncing") else row["status"]
        token = row["webhook_token"] or generate_webhook_token()
        if data.get("regenerate_token"):
            token = generate_webhook_token()
        conn.execute(
            "UPDATE pos_registers SET name = ?, model = ?, protocol = ?, connection_type = ?, endpoint = ?, watch_folder = ?, webhook_token = ?, baud_rate = ?, status = ? WHERE id = ?",
            (name, model, protocol, conn_type, endpoint, watch_folder, token, baud_rate, status, register_id),
        )
        return int(row["shop_id"])


def _sync_primary_supplier_in_tx(
    conn: sqlite3.Connection,
    shop_id: int,
    product_id: int,
    supplier_id: int | None,
    sales_rep_id: int | None,
    purchase_price: float,
) -> None:
    if supplier_id is None:
        conn.execute("UPDATE product_suppliers SET is_primary = 0 WHERE product_id = ?", (product_id,))
        return
    sup = supplier_row(conn, shop_id, int(supplier_id))
    lead = int(sup["lead_time_days"])
    conn.execute("UPDATE product_suppliers SET is_primary = 0 WHERE product_id = ? AND supplier_id != ?", (product_id, sup["id"]))
    conn.execute(
        "INSERT INTO product_suppliers (product_id, supplier_id, sales_rep_id, purchase_price, lead_time_days, is_primary) "
        "VALUES (?, ?, ?, ?, ?, 1) "
        "ON CONFLICT(product_id, supplier_id) DO UPDATE SET "
        "sales_rep_id = excluded.sales_rep_id, purchase_price = excluded.purchase_price, is_primary = 1",
        (product_id, sup["id"], sales_rep_id, round(float(purchase_price), 2), lead),
    )


def _replace_product_suppliers_in_tx(
    conn: sqlite3.Connection,
    shop_id: int,
    product_id: int,
    suppliers_list: list[dict],
    default_price: float,
) -> None:
    deduped: dict[int, dict] = {}
    for item in suppliers_list:
        sid = int(item["supplier_id"])
        sup = supplier_row(conn, shop_id, sid)
        rep_id = item.get("sales_rep_id")
        if rep_id is not None:
            sales_rep_row(conn, shop_id, int(rep_id))
        price = round(float(item["purchase_price"]) if item.get("purchase_price") is not None else float(default_price), 2)
        lead = int(item["lead_time_days"]) if item.get("lead_time_days") is not None else int(sup["lead_time_days"])
        deduped[sid] = {
            "supplier_id": sid,
            "sales_rep_id": int(rep_id) if rep_id is not None else None,
            "purchase_price": price,
            "lead_time_days": lead,
            "is_primary": bool(item.get("is_primary")),
        }
    conn.execute("DELETE FROM product_suppliers WHERE product_id = ?", (product_id,))
    entries = list(deduped.values())
    if not entries:
        conn.execute("UPDATE products SET supplier_id = NULL, sales_rep_id = NULL, updated_at = ? WHERE id = ?", (now_iso(), product_id))
        return
    primary_entry = next((e for e in entries if e["is_primary"]), entries[0])
    for e in entries:
        e["is_primary"] = 1 if e["supplier_id"] == primary_entry["supplier_id"] else 0
    conn.executemany(
        "INSERT INTO product_suppliers (product_id, supplier_id, sales_rep_id, purchase_price, lead_time_days, is_primary) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [
            (product_id, e["supplier_id"], e["sales_rep_id"], e["purchase_price"], e["lead_time_days"], e["is_primary"])
            for e in entries
        ],
    )
    conn.execute(
        "UPDATE products SET supplier_id = ?, sales_rep_id = ?, updated_at = ? WHERE id = ?",
        (primary_entry["supplier_id"], primary_entry["sales_rep_id"], now_iso(), product_id),
    )


def upsert_product_supplier(conn: sqlite3.Connection, shop_id: int, product_id: int, data: dict) -> None:
    with transaction(conn):
        prod = product_row(conn, shop_id, product_id)
        sup = supplier_row(conn, shop_id, int(data["supplier_id"]))
        rep_id = data.get("sales_rep_id")
        if rep_id is not None:
            sales_rep_row(conn, shop_id, int(rep_id))
            rep_id = int(rep_id)
        price = round(float(data["purchase_price"]) if data.get("purchase_price") is not None else float(prod["purchase_price"]), 2)
        lead = int(data["lead_time_days"]) if data.get("lead_time_days") is not None else int(sup["lead_time_days"])
        existing_link = conn.execute(
            "SELECT is_primary FROM product_suppliers WHERE product_id = ? AND supplier_id = ?",
            (product_id, sup["id"]),
        ).fetchone()
        other_primary = conn.execute(
            "SELECT 1 FROM product_suppliers WHERE product_id = ? AND supplier_id != ? AND is_primary = 1",
            (product_id, sup["id"]),
        ).fetchone()
        make_primary = bool(data.get("is_primary")) or (
            other_primary is None and (existing_link is None or bool(existing_link["is_primary"]))
        )
        if make_primary:
            conn.execute("UPDATE product_suppliers SET is_primary = 0 WHERE product_id = ?", (product_id,))
        conn.execute(
            "INSERT INTO product_suppliers (product_id, supplier_id, sales_rep_id, purchase_price, lead_time_days, is_primary) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(product_id, supplier_id) DO UPDATE SET "
            "sales_rep_id = excluded.sales_rep_id, purchase_price = excluded.purchase_price, "
            "lead_time_days = excluded.lead_time_days, is_primary = excluded.is_primary",
            (product_id, sup["id"], rep_id, price, lead, 1 if make_primary else 0),
        )
        if make_primary:
            if data.get("purchase_price") is not None:
                conn.execute(
                    "UPDATE products SET supplier_id = ?, sales_rep_id = ?, purchase_price = ?, updated_at = ? WHERE id = ?",
                    (sup["id"], rep_id, price, now_iso(), product_id),
                )
            else:
                conn.execute(
                    "UPDATE products SET supplier_id = ?, sales_rep_id = ?, updated_at = ? WHERE id = ?",
                    (sup["id"], rep_id, now_iso(), product_id),
                )
        enqueue_event(
            conn,
            shop_id,
            "product.supplier_updated",
            f"Powiązano dostawcę {sup['name']} z produktem {prod['name']}",
            {"product_id": product_id, "supplier_id": sup["id"], "is_primary": make_primary},
        )


def remove_product_supplier(conn: sqlite3.Connection, shop_id: int, product_id: int, supplier_id: int) -> None:
    with transaction(conn):
        prod = product_row(conn, shop_id, product_id)
        existing = conn.execute(
            "SELECT is_primary FROM product_suppliers WHERE product_id = ? AND supplier_id = ?",
            (product_id, supplier_id),
        ).fetchone()
        if existing is None:
            raise NotFoundError(f"Powiązanie produktu {product_id} z dostawcą {supplier_id} nie istnieje")
        was_primary = bool(existing["is_primary"])
        conn.execute(
            "DELETE FROM product_suppliers WHERE product_id = ? AND supplier_id = ?",
            (product_id, supplier_id),
        )
        if was_primary:
            replacement = conn.execute(
                "SELECT supplier_id, sales_rep_id FROM product_suppliers WHERE product_id = ? ORDER BY purchase_price ASC, id ASC LIMIT 1",
                (product_id,),
            ).fetchone()
            if replacement is not None:
                conn.execute(
                    "UPDATE product_suppliers SET is_primary = 1 WHERE product_id = ? AND supplier_id = ?",
                    (product_id, replacement["supplier_id"]),
                )
                conn.execute(
                    "UPDATE products SET supplier_id = ?, sales_rep_id = ?, updated_at = ? WHERE id = ?",
                    (replacement["supplier_id"], replacement["sales_rep_id"], now_iso(), product_id),
                )
            else:
                conn.execute(
                    "UPDATE products SET supplier_id = NULL, sales_rep_id = NULL, updated_at = ? WHERE id = ?",
                    (now_iso(), product_id),
                )
        enqueue_event(
            conn,
            shop_id,
            "product.supplier_removed",
            f"Usunięto powiązanie dostawcy {supplier_id} z produktem {prod['name']}",
            {"product_id": product_id, "supplier_id": supplier_id},
        )


def create_product(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
    stamp = now_iso()
    vat_rate = float(data.get("vat_rate", 23))
    ptu = (data.get("ptu_letter") or "").strip().upper() or vat_to_ptu(vat_rate)
    with transaction(conn):
        supplier_id = data.get("supplier_id")
        if supplier_id is not None:
            supplier_row(conn, shop_id, int(supplier_id))
        sales_rep_id = data.get("sales_rep_id")
        if sales_rep_id is not None:
            sales_rep_row(conn, shop_id, int(sales_rep_id))
        try:
            cur = conn.execute(
                "INSERT INTO products ("
                "shop_id, sku, ean, plu, name, brand, manufacturer, variant_size, pack_size, "
                "category, subcategory, unit, purchase_price, sell_price, vat_rate, ptu_letter, "
                "stock_qty, min_stock, shelf_life_days, supplier_id, sales_rep_id, weight_kg, volume_l, active, created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                (
                    shop_id,
                    data["sku"].strip(),
                    (data.get("ean") or "").strip() or None,
                    (data.get("plu") or "").strip() or None,
                    data["name"].strip(),
                    (data.get("brand") or "").strip(),
                    (data.get("manufacturer") or "").strip(),
                    (data.get("variant_size") or "").strip(),
                    max(1, int(data.get("pack_size") or 1)),
                    (data.get("category") or "Bez kategorii").strip(),
                    (data.get("subcategory") or "").strip(),
                    (data.get("unit") or "szt").strip(),
                    round(float(data.get("purchase_price", 0)), 2),
                    round(float(data.get("sell_price", 0)), 2),
                    vat_rate,
                    ptu,
                    round(float(data.get("stock_qty", 0)), 3),
                    round(float(data.get("min_stock", 0)), 3),
                    data.get("shelf_life_days"),
                    supplier_id,
                    sales_rep_id,
                    data.get("weight_kg"),
                    data.get("volume_l"),
                    stamp,
                    stamp,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"Produkt o SKU {data['sku']} już istnieje") from exc
        product_id = cur.lastrowid
        ensure_category(conn, shop_id, (data.get("category") or "Bez kategorii").strip())
        purchase_price = round(float(data.get("purchase_price", 0)), 2)
        suppliers_payload = data.get("suppliers")
        if suppliers_payload is not None:
            entries = list(suppliers_payload)
            if supplier_id is not None and not any(int(s["supplier_id"]) == int(supplier_id) for s in entries):
                entries.insert(
                    0,
                    {
                        "supplier_id": int(supplier_id),
                        "sales_rep_id": sales_rep_id,
                        "purchase_price": purchase_price,
                        "is_primary": not any(s.get("is_primary") for s in entries),
                    },
                )
            _replace_product_suppliers_in_tx(conn, shop_id, product_id, entries, purchase_price)
        elif supplier_id is not None:
            _sync_primary_supplier_in_tx(conn, shop_id, product_id, int(supplier_id), sales_rep_id, purchase_price)
        initial_qty = float(data.get("stock_qty", 0))
        if initial_qty > 0:
            log_movement(conn, shop_id, product_id, initial_qty, "Stan początkowy", "init", product_id, stamp)
        enqueue_event(conn, shop_id, "product.created", f"Dodano produkt {data['name'].strip()}", {"product_id": product_id})
        return product_id


def update_product(conn: sqlite3.Connection, shop_id: int, product_id: int, data: dict) -> None:
    allowed = {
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
        "purchase_price",
        "sell_price",
        "vat_rate",
        "ptu_letter",
        "stock_qty",
        "min_stock",
        "shelf_life_days",
        "supplier_id",
        "sales_rep_id",
        "weight_kg",
        "volume_l",
        "active",
    }
    updates = {k: v for k, v in data.items() if k in allowed}
    has_suppliers_payload = "suppliers" in data and data["suppliers"] is not None
    if not updates and not has_suppliers_payload:
        product_row(conn, shop_id, product_id)
        return
    with transaction(conn):
        existing = product_row(conn, shop_id, product_id)
        if updates:
            if "supplier_id" in updates and updates["supplier_id"] is not None:
                supplier_row(conn, shop_id, int(updates["supplier_id"]))
            if "sales_rep_id" in updates and updates["sales_rep_id"] is not None:
                sales_rep_row(conn, shop_id, int(updates["sales_rep_id"]))
            if "vat_rate" in updates and "ptu_letter" not in updates:
                updates["ptu_letter"] = vat_to_ptu(float(updates["vat_rate"]))
            if "active" in updates and updates["active"] is not None:
                updates["active"] = 1 if updates["active"] else 0
            if "pack_size" in updates and updates["pack_size"] is not None:
                updates["pack_size"] = max(1, int(updates["pack_size"]))
            if "ean" in updates and updates["ean"] is not None:
                updates["ean"] = updates["ean"].strip() or None
            if "plu" in updates and updates["plu"] is not None:
                updates["plu"] = updates["plu"].strip() or None
            if "category" in updates and updates["category"] is not None:
                updates["category"] = updates["category"].strip() or "Bez kategorii"
            updates["updated_at"] = now_iso()
            cols = ", ".join(f"{k} = ?" for k in updates)
            values = list(updates.values()) + [product_id, shop_id]
            try:
                conn.execute(f"UPDATE products SET {cols} WHERE id = ? AND shop_id = ?", values)
            except sqlite3.IntegrityError as exc:
                raise ConflictError("Produkt o takim SKU już istnieje") from exc
            if "category" in updates:
                ensure_category(conn, shop_id, updates["category"])
            if "stock_qty" in updates:
                delta = float(updates["stock_qty"]) - float(existing["stock_qty"])
                if abs(delta) > 1e-9:
                    log_movement(conn, shop_id, product_id, delta, "Edycja stanu", "edit", product_id, updates["updated_at"])
        final_price = float(updates.get("purchase_price", existing["purchase_price"]))
        if has_suppliers_payload:
            _replace_product_suppliers_in_tx(conn, shop_id, product_id, list(data["suppliers"]), final_price)
        elif any(k in updates for k in ("supplier_id", "sales_rep_id", "purchase_price")):
            final_sup = updates["supplier_id"] if "supplier_id" in updates else existing["supplier_id"]
            final_rep = updates["sales_rep_id"] if "sales_rep_id" in updates else existing["sales_rep_id"]
            _sync_primary_supplier_in_tx(conn, shop_id, product_id, final_sup, final_rep, final_price)


def adjust_stock(
    conn: sqlite3.Connection,
    shop_id: int,
    product_id: int,
    delta: float | None = None,
    set_qty: float | None = None,
    reason: str | None = None,
) -> float:
    if delta is None and set_qty is None:
        raise InputError("Podaj delta albo set_qty")
    if delta is not None and set_qty is not None:
        raise InputError("Podaj tylko jedno z pól: delta albo set_qty")
    with transaction(conn):
        prod = product_row(conn, shop_id, product_id)
        current = float(prod["stock_qty"])
        if set_qty is not None:
            new_qty = round(float(set_qty), 3)
            actual_delta = round(new_qty - current, 3)
        else:
            actual_delta = round(float(delta), 3)
            new_qty = round(current + actual_delta, 3)
        if new_qty < -EPSILON:
            raise ConflictError(f"Stan produktu {prod['name']} nie może spaść poniżej zera")
        new_qty = max(0.0, new_qty)
        stamp = now_iso()
        conn.execute("UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?", (new_qty, stamp, product_id))
        log_movement(conn, shop_id, product_id, actual_delta, (reason or "Korekta stanu").strip(), "adjust", product_id, stamp)
        enqueue_event(
            conn,
            shop_id,
            "stock.adjusted",
            f"Korekta stanu {prod['name']}: {actual_delta:+g} ({new_qty:g} {prod['unit']})",
            {"product_id": product_id, "delta": actual_delta, "new_qty": new_qty},
        )
        return new_qty


def delete_product(conn: sqlite3.Connection, shop_id: int, product_id: int) -> None:
    with transaction(conn):
        product_row(conn, shop_id, product_id)
        referenced = (
            conn.execute("SELECT 1 FROM order_items WHERE product_id = ? LIMIT 1", (product_id,)).fetchone()
            or conn.execute("SELECT 1 FROM receipt_items WHERE product_id = ? LIMIT 1", (product_id,)).fetchone()
            or conn.execute("SELECT 1 FROM sale_items WHERE product_id = ? LIMIT 1", (product_id,)).fetchone()
        )
        if referenced:
            conn.execute("UPDATE products SET active = 0, updated_at = ? WHERE id = ?", (now_iso(), product_id))
        else:
            conn.execute("DELETE FROM products WHERE id = ? AND shop_id = ?", (product_id, shop_id))


def bulk_update_category(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    product_ids: list[int],
    category: str,
    subcategory: str = "",
) -> int:
    clean_ids = sorted({int(pid) for pid in product_ids})
    sids = normalize_shop_ids(shop_ids)
    if not clean_ids or not sids:
        return 0
    cat = category.strip()
    sub = subcategory.strip()
    if not cat:
        raise InputError("Kategoria nie może być pusta")
    stamp = now_iso()
    with transaction(conn):
        ph_prod = ",".join("?" for _ in clean_ids)
        ph_shop, shop_params = in_clause(sids)
        cur = conn.execute(
            f"UPDATE products SET category = ?, subcategory = CASE WHEN ? != '' THEN ? ELSE subcategory END, updated_at = ? "
            f"WHERE shop_id IN ({ph_shop}) AND id IN ({ph_prod})",
            [cat, sub, sub, stamp, *shop_params, *clean_ids],
        )
        updated = cur.rowcount
        affected_shops = [
            int(r["shop_id"])
            for r in conn.execute(
                f"SELECT DISTINCT shop_id FROM products WHERE shop_id IN ({ph_shop}) AND id IN ({ph_prod})",
                [*shop_params, *clean_ids],
            ).fetchall()
        ]
        for sid in affected_shops:
            ensure_category(conn, sid, cat)
        enqueue_event(
            conn,
            sids[0],
            "products.bulk_categorized",
            f"Przypisano kategorię {cat} do {updated} produktów",
            {"count": updated, "category": cat, "subcategory": sub},
        )
        return updated


def save_category_rule(
    conn: sqlite3.Connection,
    shop_id: int,
    pattern: str,
    category: str,
    subcategory: str = "",
    match_type: str = "contains",
    priority: int = 100,
) -> int:
    with transaction(conn):
        cur = conn.execute(
            "INSERT INTO category_rules (shop_id, pattern, category, subcategory, match_type, priority, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(shop_id, pattern, match_type) DO UPDATE SET "
            "category = excluded.category, subcategory = excluded.subcategory, priority = excluded.priority",
            (shop_id, pattern.strip(), category.strip(), subcategory.strip(), match_type, priority, now_iso()),
        )
        return cur.lastrowid


def create_order(
    conn: sqlite3.Connection,
    shop_id: int,
    order_type: str,
    items: list[dict],
    counterparty_name: str = "",
    supplier_id: int | None = None,
    sales_rep_id: int | None = None,
    expected_date: str | None = None,
    notes: str = "",
    status: str = "draft",
    origin: str | None = None,
) -> int:
    if not items:
        raise InputError("Zamówienie musi zawierać co najmniej jedną pozycję")
    if status not in ("draft", "sent"):
        status = "draft"
    resolved_origin = origin or ("customer" if order_type == "customer" else "manual")
    if resolved_origin not in ("refill", "manual", "customer", "import"):
        resolved_origin = "manual"
    with transaction(conn):
        counterparty = counterparty_name.strip()
        if order_type == "supplier" and supplier_id is not None:
            sup = supplier_row(conn, shop_id, int(supplier_id))
            if not counterparty:
                counterparty = sup["name"]
            if not expected_date:
                expected_date = (today() + timedelta(days=int(sup["lead_time_days"]))).isoformat()
        if sales_rep_id is not None:
            sales_rep_row(conn, shop_id, int(sales_rep_id))
        if not counterparty:
            raise InputError("Podaj dostawcę albo nazwę klienta")
        prefix = "ZD" if order_type == "supplier" else "ZK"
        number = next_doc_number(conn, shop_id, "orders", "order_number", prefix)
        stamp = now_iso()
        cur = conn.execute(
            "INSERT INTO orders (shop_id, order_number, order_type, origin, counterparty_name, supplier_id, sales_rep_id, status, expected_date, created_at, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (shop_id, number, order_type, resolved_origin, counterparty, supplier_id, sales_rep_id, status, expected_date, stamp, notes.strip()),
        )
        order_id = cur.lastrowid
        total_pln = 0.0
        for item in items:
            prod = product_row(conn, shop_id, int(item["product_id"]))
            qty = round(float(item["qty"]), 3)
            if qty <= 0:
                raise InputError("Ilość musi być większa od zera")
            default_price = prod["purchase_price"] if order_type == "supplier" else prod["sell_price"]
            price = round(float(item["unit_price"]) if item.get("unit_price") is not None else float(default_price), 2)
            total_pln += qty * price
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, prod["id"], qty, price),
            )
        enqueue_event(
            conn,
            shop_id,
            "order.created",
            f"Utworzono zamówienie {number} ({counterparty}, {len(items)} poz.)",
            {"order_id": order_id, "order_number": number, "order_type": order_type, "total_pln": round(total_pln, 2)},
        )
        return order_id


def _create_receipt_in_tx(
    conn: sqlite3.Connection,
    shop_id: int,
    items: list[dict],
    supplier_id: int | None = None,
    order_id: int | None = None,
    invoice_id: int | None = None,
    doc_number: str | None = None,
    notes: str = "",
    received_at: str | None = None,
    update_purchase_price: bool = False,
) -> int:
    if not items:
        raise InputError("Przyjęcie PZ musi zawierać co najmniej jedną pozycję")
    if supplier_id is not None:
        supplier_row(conn, shop_id, int(supplier_id))
    stamp = received_at or now_iso()
    number = (doc_number or "").strip() or next_doc_number(conn, shop_id, "receipts", "doc_number", "PZ")
    cur = conn.execute(
        "INSERT INTO receipts (shop_id, doc_number, supplier_id, order_id, invoice_id, received_at, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (shop_id, number, supplier_id, order_id, invoice_id, stamp, notes.strip()),
    )
    receipt_id = cur.lastrowid
    total_pln = 0.0
    for item in items:
        prod = product_row(conn, shop_id, int(item["product_id"]))
        qty = round(float(item["qty"]), 3)
        if qty <= 0:
            raise InputError("Ilość w przyjęciu musi być większa od zera")
        cost = round(float(item["unit_cost"]) if item.get("unit_cost") is not None else float(prod["purchase_price"]), 2)
        total_pln += qty * cost
        conn.execute(
            "INSERT INTO receipt_items (receipt_id, product_id, qty, unit_cost) VALUES (?, ?, ?, ?)",
            (receipt_id, prod["id"], qty, cost),
        )
        new_qty = round(float(prod["stock_qty"]) + qty, 3)
        if update_purchase_price and cost > 0:
            conn.execute(
                "UPDATE products SET stock_qty = ?, purchase_price = ?, updated_at = ? WHERE id = ?",
                (new_qty, cost, stamp, prod["id"]),
            )
        else:
            conn.execute(
                "UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?",
                (new_qty, stamp, prod["id"]),
            )
        log_movement(conn, shop_id, prod["id"], qty, f"Przyjęcie {number}", "receipt", receipt_id, stamp)
    enqueue_event(
        conn,
        shop_id,
        "receipt.created",
        f"Przyjęcie {number} ({len(items)} poz., {round(total_pln, 2):.2f} zł)",
        {"receipt_id": receipt_id, "doc_number": number, "order_id": order_id, "invoice_id": invoice_id},
    )
    return receipt_id


def create_receipt(
    conn: sqlite3.Connection,
    shop_id: int,
    items: list[dict],
    supplier_id: int | None = None,
    order_id: int | None = None,
    invoice_id: int | None = None,
    doc_number: str | None = None,
    notes: str = "",
    received_at: str | None = None,
    update_purchase_price: bool = False,
) -> int:
    with transaction(conn):
        return _create_receipt_in_tx(
            conn,
            shop_id,
            items,
            supplier_id=supplier_id,
            order_id=order_id,
            invoice_id=invoice_id,
            doc_number=doc_number,
            notes=notes,
            received_at=received_at,
            update_purchase_price=update_purchase_price,
        )


def set_order_status(
    conn: sqlite3.Connection,
    shop_id: int,
    order_id: int,
    status: str,
    received_items: list[dict] | None = None,
) -> None:
    with transaction(conn):
        order = conn.execute("SELECT * FROM orders WHERE id = ? AND shop_id = ?", (order_id, shop_id)).fetchone()
        if order is None:
            raise NotFoundError(f"Zamówienie {order_id} nie istnieje")
        old_status = order["status"]
        if old_status == status:
            return
        if old_status == "received":
            raise ConflictError("Nie można zmienić statusu już przyjętego zamówienia")
        if old_status == "cancelled" and status == "received":
            raise ConflictError("Nie można przyjąć anulowanego zamówienia")
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        if status == "received" and order["order_type"] == "supplier":
            existing_pz = conn.execute("SELECT id FROM receipts WHERE order_id = ?", (order_id,)).fetchone()
            if existing_pz is None:
                order_rows = conn.execute(
                    "SELECT product_id, qty, unit_price FROM order_items WHERE order_id = ?",
                    (order_id,),
                ).fetchall()
                if received_items:
                    price_map = {int(r["product_id"]): float(r["unit_price"]) for r in order_rows}
                    pz_items = [
                        {
                            "product_id": int(ri["product_id"]),
                            "qty": float(ri["qty"]),
                            "unit_cost": ri["unit_cost"] if ri.get("unit_cost") is not None else price_map.get(int(ri["product_id"])),
                        }
                        for ri in received_items
                    ]
                    note = f"Potwierdzone przyjęcie do zamówienia {order['order_number']}"
                else:
                    pz_items = [{"product_id": r["product_id"], "qty": r["qty"], "unit_cost": r["unit_price"]} for r in order_rows]
                    note = f"Przyjęcie do zamówienia {order['order_number']}"
                _create_receipt_in_tx(
                    conn,
                    shop_id,
                    pz_items,
                    supplier_id=order["supplier_id"],
                    order_id=order_id,
                    notes=note,
                )
        enqueue_event(
            conn,
            shop_id,
            "order.status_changed",
            f"Zamówienie {order['order_number']}: status {old_status} -> {status}",
            {"order_id": order_id, "old_status": old_status, "new_status": status},
        )


def update_order(
    conn: sqlite3.Connection,
    shop_id: int,
    order_id: int,
    items: list[dict],
    counterparty_name: str | None = None,
    supplier_id: int | None = None,
    sales_rep_id: int | None = None,
    expected_date: str | None = None,
    notes: str | None = None,
    status: str | None = None,
) -> None:
    if not items:
        raise InputError("Zamówienie musi zawierać co najmniej jedną pozycję")
    with transaction(conn):
        order = conn.execute("SELECT * FROM orders WHERE id = ? AND shop_id = ?", (order_id, shop_id)).fetchone()
        if order is None:
            raise NotFoundError(f"Zamówienie {order_id} nie istnieje")
        if order["status"] in ("received", "cancelled"):
            raise ConflictError("Nie można edytować przyjętego lub anulowanego zamówienia")
        order_type = order["order_type"]
        next_supplier_id = supplier_id if supplier_id is not None else order["supplier_id"]
        next_rep_id = sales_rep_id if sales_rep_id is not None else order["sales_rep_id"]
        next_counterparty = counterparty_name.strip() if counterparty_name is not None else order["counterparty_name"]
        if order_type == "supplier" and next_supplier_id is not None:
            sup = supplier_row(conn, shop_id, int(next_supplier_id))
            next_counterparty = sup["name"]
            if next_rep_id is not None:
                rep = conn.execute("SELECT id FROM sales_reps WHERE id = ? AND supplier_id = ?", (int(next_rep_id), int(next_supplier_id))).fetchone()
                if rep is None:
                    next_rep_id = None
        next_expected = expected_date if expected_date is not None else order["expected_date"]
        next_notes = notes.strip() if notes is not None else order["notes"]
        next_status = status if status in ("draft", "sent") else order["status"]

        conn.execute(
            "UPDATE orders SET counterparty_name = ?, supplier_id = ?, sales_rep_id = ?, expected_date = ?, notes = ?, status = ? WHERE id = ?",
            (next_counterparty, next_supplier_id, next_rep_id, next_expected, next_notes, next_status, order_id),
        )
        conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        for item in items:
            prod = product_row(conn, shop_id, int(item["product_id"]))
            qty = round(float(item["qty"]), 3)
            if qty <= 0:
                raise InputError("Ilość musi być większa od zera")
            default_price = prod["purchase_price"] if order_type == "supplier" else prod["sell_price"]
            price = round(float(item["unit_price"]) if item.get("unit_price") is not None else float(default_price), 2)
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, prod["id"], qty, price),
            )
        enqueue_event(
            conn,
            shop_id,
            "order.updated",
            f"Zaktualizowano zamówienie {order['order_number']} ({len(items)} poz.)",
            {"order_id": order_id, "status": next_status, "items_count": len(items)},
        )


def delete_order(conn: sqlite3.Connection, shop_id: int, order_id: int) -> None:
    with transaction(conn):
        order = conn.execute("SELECT * FROM orders WHERE id = ? AND shop_id = ?", (order_id, shop_id)).fetchone()
        if order is None:
            raise NotFoundError(f"Zamówienie {order_id} nie istnieje")
        if order["status"] == "received":
            raise ConflictError("Nie można usunąć przyjętego zamówienia")
        conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))


def create_sale(
    conn: sqlite3.Connection,
    shop_id: int,
    items: list[dict],
    payment_method: str = "card",
    sold_at: str | None = None,
    register_id: int | None = None,
    fiscal_number: str = "",
    cashier_name: str = "",
    source: str = "manual",
    receipt_no: str | None = None,
    allow_clamp: bool = False,
    receipt_format: str = "paper",
    eparagon_kid: str = "",
) -> tuple[int, list[dict]]:
    if not items:
        raise InputError("Paragon musi zawierać co najmniej jedną pozycję")
    raw_fmt = (receipt_format or "paper").strip().lower()
    clean_fmt = "e_paragon" if raw_fmt in ("e_paragon", "eparagon", "e-paragon") else "paper"
    clean_kid = (eparagon_kid or "").strip()
    if clean_kid and clean_fmt == "paper":
        clean_fmt = "e_paragon"
    anomalies: list[dict] = []
    with transaction(conn):
        if register_id is not None:
            register_row(conn, shop_id, int(register_id))
        stamp = sold_at or now_iso()
        ref_date = date.fromisoformat(stamp[:10])
        rec_no = (receipt_no or "").strip() or next_doc_number(conn, shop_id, "sales", "receipt_no", "PAR", ref_date)
        fisc = (fiscal_number or "").strip() or f"FISC-{rec_no.replace('/', '')}"
        cur = conn.execute(
            "INSERT INTO sales (shop_id, receipt_no, fiscal_number, receipt_format, eparagon_kid, register_id, cashier_name, source, sold_at, payment_method) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (shop_id, rec_no, fisc, clean_fmt, clean_kid, register_id, cashier_name.strip(), source, stamp, payment_method),
        )
        sale_id = cur.lastrowid
        total_pln = 0.0
        for item in items:
            prod = product_row(conn, shop_id, int(item["product_id"]))
            qty = round(float(item["qty"]), 3)
            if qty <= 0:
                raise InputError("Ilość musi być większa od zera")
            available = float(prod["stock_qty"])
            if qty > available + EPSILON:
                if not allow_clamp:
                    raise ConflictError(f"Za mało na stanie: {prod['name']} (dostępne {available:g} {prod['unit']})")
                shortfall = round(qty - available, 3)
                anomalies.append(
                    {
                        "product_id": prod["id"],
                        "sku": prod["sku"],
                        "name": prod["name"],
                        "requested_qty": qty,
                        "available_qty": round(available, 3),
                        "shortfall": shortfall,
                    }
                )
                new_qty = 0.0
                deducted = available
            else:
                new_qty = round(max(0.0, available - qty), 3)
                deducted = qty
            price = round(float(item["unit_price"]) if item.get("unit_price") is not None else float(prod["sell_price"]), 2)
            total_pln += qty * price
            conn.execute(
                "INSERT INTO sale_items (sale_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
                (sale_id, prod["id"], qty, price),
            )
            conn.execute("UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?", (new_qty, stamp, prod["id"]))
            if deducted > 1e-9:
                log_movement(conn, shop_id, prod["id"], -deducted, f"Sprzedaż {rec_no}", "sale", sale_id, stamp)
        if register_id is not None and source == "pos_import":
            conn.execute("UPDATE pos_registers SET last_sync_at = ?, status = 'online' WHERE id = ?", (now_iso(), register_id))
        enqueue_event(
            conn,
            shop_id,
            "sale.created",
            f"Paragon {rec_no} ({round(total_pln, 2):.2f} zł, {len(items)} poz.)",
            {"sale_id": sale_id, "receipt_no": rec_no, "total_pln": round(total_pln, 2), "anomalies_count": len(anomalies)},
        )
        return sale_id, anomalies


def _compute_vat_breakdown(items: list[dict], fallback_net: float | None = None, fallback_vat: float = 23.0) -> tuple[float, float, float, list[dict]]:
    if items:
        buckets: dict[float, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0])
        for it in items:
            rate = round(float(it.get("vat_rate", 23.0)), 2)
            net = round(float(it["qty"]) * float(it["unit_price_net"]), 2)
            vat = round(net * rate / 100.0, 2)
            gross = round(net + vat, 2)
            buckets[rate][0] += net
            buckets[rate][1] += vat
            buckets[rate][2] += gross
        breakdown = [
            {
                "vat_rate": rate,
                "net": round(vals[0], 2),
                "vat": round(vals[1], 2),
                "gross": round(vals[2], 2),
            }
            for rate, vals in sorted(buckets.items())
        ]
        total_net = round(sum(b["net"] for b in breakdown), 2)
        total_vat = round(sum(b["vat"] for b in breakdown), 2)
        total_gross = round(sum(b["gross"] for b in breakdown), 2)
        return total_net, total_vat, total_gross, breakdown
    net = round(float(fallback_net or 0.0), 2)
    rate = round(float(fallback_vat or 0.0), 2)
    vat = round(net * rate / 100.0, 2)
    gross = round(net + vat, 2)
    breakdown = [{"vat_rate": rate, "net": net, "vat": vat, "gross": gross}] if net > 0 else []
    return net, vat, gross, breakdown


def create_invoice(
    conn: sqlite3.Connection,
    shop_id: int,
    doc_type: str,
    counterparty: str,
    counterparty_nip: str = "",
    ksef_number: str = "",
    supplier_id: int | None = None,
    issue_date: str | None = None,
    sale_date: str | None = None,
    due_date: str | None = None,
    payment_method: str = "transfer",
    bank_account: str = "",
    total_net: float | None = None,
    vat_rate: float = 23.0,
    status: str | None = None,
    notes: str = "",
    items: list[dict] | None = None,
    auto_create_receipt: bool = False,
    linked_order_id: int | None = None,
    doc_number: str | None = None,
    ksef_status: str = "",
    ksef_xml: str = "",
    ksef_upo: str = "",
    vat_check_status: str = "",
    vat_request_id: str = "",
) -> int:
    if doc_type not in ("purchase", "sale", "return"):
        raise InputError("Typ dokumentu musi być purchase, sale lub return")
    with transaction(conn):
        if supplier_id is not None:
            sup = supplier_row(conn, shop_id, int(supplier_id))
            if not counterparty.strip():
                counterparty = sup["name"]
            if not counterparty_nip.strip():
                counterparty_nip = sup["nip"]
        prepared_items: list[dict] = []
        for raw in items or []:
            pid = raw.get("product_id")
            ean = (raw.get("ean") or "").strip()
            prod = None
            if pid is not None:
                prod = product_row(conn, shop_id, int(pid))
            elif ean:
                prod = conn.execute("SELECT * FROM products WHERE shop_id = ? AND ean = ? LIMIT 1", (shop_id, ean)).fetchone()
            qty = round(float(raw["qty"]), 3)
            if qty <= 0:
                raise InputError("Ilość na pozycji faktury musi być większa od zera")
            unit_price_net = round(
                float(raw["unit_price_net"])
                if raw.get("unit_price_net") is not None
                else float(prod["purchase_price"] if (prod and doc_type == "purchase") else (prod["sell_price"] / (1 + prod["vat_rate"] / 100.0) if prod else 0)),
                2,
            )
            item_vat = float(raw["vat_rate"]) if raw.get("vat_rate") is not None else float(prod["vat_rate"] if prod else vat_rate)
            net_line = round(qty * unit_price_net, 2)
            gross_line = round(net_line * (1.0 + item_vat / 100.0), 2)
            prepared_items.append(
                {
                    "product_id": prod["id"] if prod else None,
                    "raw_name": (raw.get("raw_name") or (prod["name"] if prod else "")).strip(),
                    "ean": ean or (prod["ean"] if prod and prod["ean"] else ""),
                    "qty": qty,
                    "unit": (raw.get("unit") or (prod["unit"] if prod else "szt")).strip(),
                    "unit_price_net": unit_price_net,
                    "vat_rate": item_vat,
                    "net_total": net_line,
                    "gross_total": gross_line,
                }
            )
        calc_net, calc_vat, calc_gross, breakdown = _compute_vat_breakdown(prepared_items, total_net, vat_rate)
        prefix = {"purchase": "FZ", "sale": "FS", "return": "FK"}[doc_type]
        iss = issue_date or today().isoformat()
        sdate = sale_date or iss
        due = due_date or (date.fromisoformat(iss) + timedelta(days=14)).isoformat()
        final_doc_number = (doc_number or "").strip() or next_doc_number(conn, shop_id, "invoices", "doc_number", prefix, date.fromisoformat(iss))
        final_status = status or ("refunded" if doc_type == "return" else "unpaid")
        paid_at = now_iso() if final_status == "paid" else None
        cur = conn.execute(
            "INSERT INTO invoices ("
            "shop_id, doc_number, ksef_number, ksef_status, ksef_xml, ksef_upo, doc_type, counterparty, counterparty_nip, supplier_id, "
            "issue_date, sale_date, due_date, payment_method, bank_account, vat_check_status, vat_request_id, "
            "total_net, total_vat, total_gross, vat_breakdown_json, status, paid_at, accounting_exported, linked_order_id, notes"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
            (
                shop_id,
                final_doc_number,
                ksef_number.strip(),
                (ksef_status or "").strip(),
                ksef_xml or "",
                (ksef_upo or "").strip(),
                doc_type,
                counterparty.strip(),
                counterparty_nip.strip(),
                supplier_id,
                iss,
                sdate,
                due,
                payment_method,
                bank_account.strip(),
                (vat_check_status or "").strip(),
                (vat_request_id or "").strip(),
                calc_net,
                calc_vat,
                calc_gross,
                json.dumps(breakdown, ensure_ascii=False),
                final_status,
                paid_at,
                linked_order_id,
                notes.strip(),
            ),
        )
        invoice_id = cur.lastrowid
        for it in prepared_items:
            conn.execute(
                "INSERT INTO invoice_items (invoice_id, product_id, raw_name, ean, qty, unit, unit_price_net, vat_rate, net_total, gross_total) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    invoice_id,
                    it["product_id"],
                    it["raw_name"],
                    it["ean"],
                    it["qty"],
                    it["unit"],
                    it["unit_price_net"],
                    it["vat_rate"],
                    it["net_total"],
                    it["gross_total"],
                ),
            )
        if doc_type == "return":
            stamp = now_iso()
            for it in prepared_items:
                if it["product_id"] is None:
                    continue
                prod = product_row(conn, shop_id, it["product_id"])
                new_qty = round(float(prod["stock_qty"]) + it["qty"], 3)
                conn.execute("UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?", (new_qty, stamp, prod["id"]))
                log_movement(conn, shop_id, prod["id"], it["qty"], f"Zwrot {final_doc_number}", "return", invoice_id, stamp)
        if doc_type == "purchase" and auto_create_receipt:
            matched = [it for it in prepared_items if it["product_id"] is not None]
            if matched:
                receipt_id = _create_receipt_in_tx(
                    conn,
                    shop_id,
                    [{"product_id": it["product_id"], "qty": it["qty"], "unit_cost": it["unit_price_net"]} for it in matched],
                    supplier_id=supplier_id,
                    invoice_id=invoice_id,
                    notes=f"Przyjęcie z faktury {final_doc_number}",
                    update_purchase_price=True,
                )
                conn.execute("UPDATE invoices SET linked_receipt_id = ? WHERE id = ?", (receipt_id, invoice_id))
        enqueue_event(
            conn,
            shop_id,
            "invoice.created",
            f"Dokument {final_doc_number} ({counterparty.strip()}, {calc_gross:.2f} zł brutto)",
            {"invoice_id": invoice_id, "doc_number": final_doc_number, "doc_type": doc_type, "total_gross": calc_gross},
        )
        return invoice_id


def receive_invoice_pz(
    conn: sqlite3.Connection,
    shop_id: int,
    invoice_id: int,
    update_purchase_price: bool = True,
    custom_items: list[dict] | None = None,
) -> tuple[int, int]:
    with transaction(conn):
        inv = conn.execute("SELECT * FROM invoices WHERE id = ? AND shop_id = ?", (invoice_id, shop_id)).fetchone()
        if inv is None:
            raise NotFoundError(f"Faktura {invoice_id} nie istnieje")
        if inv["doc_type"] != "purchase":
            raise InputError("Przyjęcie PZ można utworzyć wyłącznie z faktury zakupu (FZ)")
        if inv["linked_receipt_id"] is not None:
            raise ConflictError("Faktura została już przyjęta na magazyn dokumentem PZ")
        rows = conn.execute("SELECT * FROM invoice_items WHERE invoice_id = ? ORDER BY id", (invoice_id,)).fetchall()
        matched: list[dict] = []
        if custom_items:
            inv_price_map = {int(r["product_id"]): float(r["unit_price_net"]) for r in rows if r["product_id"] is not None}
            for ci in custom_items:
                pid = int(ci["product_id"])
                cost = ci["unit_cost"] if ci.get("unit_cost") is not None else inv_price_map.get(pid)
                matched.append({"product_id": pid, "qty": float(ci["qty"]), "unit_cost": cost})
        else:
            for r in rows:
                pid = r["product_id"]
                if pid is None and r["ean"]:
                    found = conn.execute("SELECT id FROM products WHERE shop_id = ? AND ean = ? LIMIT 1", (shop_id, r["ean"])).fetchone()
                    if found:
                        pid = found["id"]
                        conn.execute("UPDATE invoice_items SET product_id = ? WHERE id = ?", (pid, r["id"]))
                if pid is not None:
                    matched.append({"product_id": pid, "qty": r["qty"], "unit_cost": r["unit_price_net"]})
        if not matched:
            raise InputError("Faktura nie zawiera powiązanych pozycji magazynowych do przyjęcia PZ")
        receipt_id = _create_receipt_in_tx(
            conn,
            shop_id,
            matched,
            supplier_id=inv["supplier_id"],
            invoice_id=invoice_id,
            notes=f"Przyjęcie z faktury {inv['doc_number']}",
            update_purchase_price=update_purchase_price,
        )
        conn.execute("UPDATE invoices SET linked_receipt_id = ? WHERE id = ?", (receipt_id, invoice_id))
        enqueue_event(
            conn,
            shop_id,
            "invoice.received_pz",
            f"Przyjęto PZ z faktury {inv['doc_number']} ({len(matched)} poz.)",
            {"invoice_id": invoice_id, "receipt_id": receipt_id},
        )
        return invoice_id, receipt_id


def update_invoice(
    conn: sqlite3.Connection,
    shop_id: int,
    invoice_id: int,
    status: str | None = None,
    accounting_exported: bool | None = None,
    ksef_number: str | None = None,
    ksef_status: str | None = None,
    ksef_xml: str | None = None,
    ksef_upo: str | None = None,
    bank_account: str | None = None,
    vat_check_status: str | None = None,
    vat_request_id: str | None = None,
) -> None:
    with transaction(conn):
        inv = conn.execute("SELECT * FROM invoices WHERE id = ? AND shop_id = ?", (invoice_id, shop_id)).fetchone()
        if inv is None:
            raise NotFoundError(f"Faktura {invoice_id} nie istnieje")
        updates: dict = {}
        if status is not None:
            updates["status"] = status
            if status == "paid" and not inv["paid_at"]:
                updates["paid_at"] = now_iso()
            elif status in ("unpaid", "overdue"):
                updates["paid_at"] = None
        if accounting_exported is not None:
            updates["accounting_exported"] = 1 if accounting_exported else 0
        if ksef_number is not None:
            updates["ksef_number"] = ksef_number.strip()
        if ksef_status is not None:
            updates["ksef_status"] = ksef_status.strip()
        if ksef_xml is not None:
            updates["ksef_xml"] = ksef_xml
        if ksef_upo is not None:
            updates["ksef_upo"] = ksef_upo.strip()
        if bank_account is not None:
            updates["bank_account"] = bank_account.strip()
        if vat_check_status is not None:
            updates["vat_check_status"] = vat_check_status.strip()
        if vat_request_id is not None:
            updates["vat_request_id"] = vat_request_id.strip()
        if not updates:
            return
        cols = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE invoices SET {cols} WHERE id = ?", [*updates.values(), invoice_id])
        event_meta = {k: v for k, v in updates.items() if k != "ksef_xml"}
        enqueue_event(
            conn,
            shop_id,
            "invoice.updated",
            f"Zaktualizowano dokument {inv['doc_number']}",
            {"invoice_id": invoice_id, **event_meta},
        )


def _format_api_key_row(row: sqlite3.Row) -> dict:
    try:
        scopes = json.loads(row["scopes_json"] or "[]")
        if not isinstance(scopes, list):
            scopes = []
    except Exception:
        scopes = []
    return {
        "id": int(row["id"]),
        "name": row["name"],
        "key_prefix": row["key_prefix"],
        "scopes": [str(s) for s in scopes],
        "shop_id": int(row["shop_id"]) if row["shop_id"] is not None else None,
        "shop_name": row["shop_name"] if "shop_name" in row.keys() else None,
        "created_at": row["created_at"],
        "last_used_at": row["last_used_at"],
        "request_count": int(row["request_count"] or 0),
        "revoked_at": row["revoked_at"],
        "active": row["revoked_at"] is None,
    }


def list_api_keys(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT k.*, s.name AS shop_name FROM api_keys k "
        "LEFT JOIN shops s ON s.id = k.shop_id "
        "ORDER BY (k.revoked_at IS NOT NULL) ASC, k.id DESC"
    ).fetchall()
    return [_format_api_key_row(r) for r in rows]


def create_api_key(
    conn: sqlite3.Connection,
    *,
    name: str,
    key_prefix: str,
    key_hash: str,
    scopes: list[str],
    shop_id: int | None = None,
) -> dict:
    clean_name = (name or "").strip()
    if not clean_name:
        raise InputError("Nazwa klucza jest wymagana")
    clean_scopes = sorted({str(s).strip() for s in scopes if str(s).strip()})
    if not clean_scopes:
        raise InputError("Wybierz co najmniej jedno uprawnienie")
    if shop_id is not None:
        get_shop(conn, int(shop_id))
    with transaction(conn):
        cur = conn.execute(
            "INSERT INTO api_keys (name, key_prefix, key_hash, scopes_json, shop_id, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (clean_name, key_prefix, key_hash, json.dumps(clean_scopes), shop_id, now_iso()),
        )
        row = conn.execute(
            "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return _format_api_key_row(row)


def update_api_key(
    conn: sqlite3.Connection,
    key_id: int,
    *,
    name: str | None = None,
    scopes: list[str] | None = None,
    shop_id: int | None = None,
    shop_id_set: bool = False,
) -> dict:
    with transaction(conn):
        existing = conn.execute("SELECT * FROM api_keys WHERE id = ?", (int(key_id),)).fetchone()
        if existing is None:
            raise NotFoundError(f"Klucz API {key_id} nie istnieje")
        if existing["revoked_at"] is not None:
            raise ConflictError("Nie można edytować unieważnionego klucza API")
        updates: dict = {}
        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise InputError("Nazwa klucza jest wymagana")
            updates["name"] = clean_name
        if scopes is not None:
            clean_scopes = sorted({str(s).strip() for s in scopes if str(s).strip()})
            if not clean_scopes:
                raise InputError("Wybierz co najmniej jedno uprawnienie")
            updates["scopes_json"] = json.dumps(clean_scopes)
        if shop_id_set:
            if shop_id is not None:
                get_shop(conn, int(shop_id))
            updates["shop_id"] = shop_id
        if updates:
            cols = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(f"UPDATE api_keys SET {cols} WHERE id = ?", [*updates.values(), int(key_id)])
        row = conn.execute(
            "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.id = ?",
            (int(key_id),),
        ).fetchone()
    return _format_api_key_row(row)


def revoke_api_key(conn: sqlite3.Connection, key_id: int) -> dict:
    with transaction(conn):
        existing = conn.execute("SELECT id, revoked_at FROM api_keys WHERE id = ?", (int(key_id),)).fetchone()
        if existing is None:
            raise NotFoundError(f"Klucz API {key_id} nie istnieje")
        if existing["revoked_at"] is None:
            conn.execute("UPDATE api_keys SET revoked_at = ? WHERE id = ?", (now_iso(), int(key_id)))
        row = conn.execute(
            "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.id = ?",
            (int(key_id),),
        ).fetchone()
    return _format_api_key_row(row)


def delete_api_key(conn: sqlite3.Connection, key_id: int) -> None:
    with transaction(conn):
        cur = conn.execute("DELETE FROM api_keys WHERE id = ?", (int(key_id),))
        if cur.rowcount == 0:
            raise NotFoundError(f"Klucz API {key_id} nie istnieje")


def find_api_key_by_hash(conn: sqlite3.Connection, key_hash: str) -> dict | None:
    row = conn.execute(
        "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.key_hash = ?",
        (key_hash,),
    ).fetchone()
    return _format_api_key_row(row) if row is not None else None


def touch_api_key_usage(conn: sqlite3.Connection, key_id: int) -> None:
    with transaction(conn):
        conn.execute(
            "UPDATE api_keys SET last_used_at = ?, request_count = request_count + 1 WHERE id = ?",
            (now_iso(), int(key_id)),
        )


def create_startup_backup(db_path: Path | str, keep: int = 3) -> Path | None:
    src_path = Path(db_path)
    if not src_path.is_file():
        return None
    backup_dir = src_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"{src_path.stem}_{today().isoformat()}.db"
    if not target.exists():
        src = sqlite3.connect(str(src_path), timeout=10)
        dst = sqlite3.connect(str(target), timeout=10)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    existing = sorted(backup_dir.glob(f"{src_path.stem}_*.db"), reverse=True)
    for stale in existing[max(1, keep):]:
        try:
            stale.unlink()
        except OSError:
            pass
    return target
