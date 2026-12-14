# Poteto Stack clean-context code review (Codex Luna)

- Narzędzie: T3 Code, dostawca `codex`, model `gpt-6-luna`
- Start: 2026-12-14 11:13:52 UTC
- Wątek nadrzędny: [Panel zarządzania sklepem i zapasami](01_panel_zarzadzania_sklepem_i_zapasami.md)

---

## Użytkownik (2026-12-14 11:13:52 UTC)

Act as the review sub-agent for this task.

Read ~/.agents/skills/poteto-mode/worker.md before anything else.

Goal: Perform a clean-context Poteto Stack code review of the uncommitted changes and core architecture in `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL`, focusing on real bugs, security/data integrity, unnecessary complexity, and genuine test gaps. Do NOT edit any files.

Review scope (`git status` / `git diff` + core backend/tests/frontend API contracts):
1. **Correctness & Data Integrity (`backend/`)**:
   - Inspect `db.py`, `main.py`, `queries.py`, `normalizer.py`, `categorizer.py`, `forecast.py`, `settings_store.py`, `llm_providers.py`, `scanner.py`, `schemas.py`.
   - Look for real bugs a shopkeeper would hit: multi-shop scope leaks, stock ledger race/rounding/negative bugs, FTS5 query crash inputs, `POST /api/shops` or `DELETE /api/categories/{id}` edge cases, `row_overrides` / `auto_generate_sku` import edge cases (e.g. duplicate SKU collisions, wrong row indexing when title/blank lines exist before CSV header, negative stock, invalid numbers), `.env` parsing/quoting/key-detection bugs, `GET /api/sales/day` date/timezone/register filter edge cases.
2. **Backend <-> Frontend Contract Alignment**:
   - Check that every new/updated v4 frontend API call (`POST /api/shops`, `GET/POST/DELETE /api/categories`, `GET /api/sales/day`, `GET /api/sales?day=`, `PUT /api/settings` with `quick_api_key`, `POST /api/import/commit` with `row_overrides`/`auto_generate_sku`, `POST /api/orders` multi-supplier wizard) matches backend request/response shapes exactly!
3. **Poteto Stack Simplicity Check**:
   - Check against `Laziness Protocol` and `Minimize Reader Load`: flag dead code, over-complicated helpers, or duplicated logic that should be simplified (only high-value simplifications, not nitpicks).
   - Check project rules: 0 code comments in Python/JS/CSS/HTML, 0 em/en dashes in Polish UI strings, no secrets leaked.
4. **Test Coverage Gaps (`Test Behavior Not Implementation`)**:
   - Run `uv run pytest -v` and inspect `tests/`. Name concrete high-risk behaviors that currently lack a behavioral test (especially real failure modes, NOT implementation trivia).

Output format (concise, prioritized):
- **Must-fix bugs** (exact file + line + reproduction + minimal fix)
- **Contract / edge-case gaps**
- **Missing high-value behavioral tests** (max 3-5 concrete test cases)
- **Simplicity / dead-code cleanups** (only concrete high-signal ones)
Keep it direct and evidence-based.

**Polecenie** (2026-12-14 11:14:03, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content -Raw '~\\.agents\\skills\\poteto-mode\\worker.md'"
```

<details><summary>Wynik</summary>

```
[treść pominięta: prywatne notatki lub instrukcje użytkownika spoza projektu]
```

</details>

## Agent (2026-12-14 11:14:05 UTC)

Sprawdzam reguły projektu, stan zmian i wskazane ścieżki backendu, a potem uruchomię wymagane testy.

**Polecenie** (2026-12-14 11:14:08, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-ChildItem -Force '~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL' | Select-Object Name,Mode; rg --files -g AGENTS.md -g '"'!node_modules'"' '~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL' '~\\jose-brain'"
```

<details><summary>Wynik</summary>

```
[treść pominięta: prywatne notatki lub instrukcje użytkownika spoza projektu]
```

</details>

**Polecenie** (2026-12-14 11:14:11, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content -Raw '~\\jose-brain\\INDEX.md'; Get-Content -Raw '~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\AGENTS.md'"
```

<details><summary>Wynik</summary>

```
[treść pominięta: prywatne notatki lub instrukcje użytkownika spoza projektu]
```

</details>

**Polecenie** (2026-12-14 11:14:14, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'git status --short; git diff --stat; git diff --'
```

<details><summary>Wynik</summary>

```
 M backend/categorizer.py
 M backend/db.py
 M backend/forecast.py
 M backend/main.py
 M backend/normalizer.py
 M backend/queries.py
 M backend/samples.py
 M backend/schemas.py
 M backend/settings_store.py
 M frontend/css/styles.css
 M frontend/js/app.js
 M frontend/js/dom.js
 M frontend/js/icons.js
 M frontend/js/modals.js
 M frontend/js/ui.js
 M frontend/js/views/dostawcy.js
 M frontend/js/views/dostawy.js
 M frontend/js/views/faktury.js
 M frontend/js/views/import.js
 M frontend/js/views/magazyn.js
 M frontend/js/views/pulpit.js
 M frontend/js/views/sprzedaz.js
 M frontend/js/views/ustawienia.js
 M frontend/js/views/zamowienia.js
?? tests/test_import_edge_cases.py
?? tests/test_v4_features.py
warning: in the working copy of 'backend/categorizer.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/db.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/forecast.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/main.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/normalizer.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/queries.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/samples.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/schemas.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/settings_store.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/css/styles.css', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/app.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/dom.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/icons.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/modals.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/ui.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/dostawcy.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/dostawy.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/faktury.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/import.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/magazyn.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/pulpit.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/sprzedaz.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/ustawienia.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/zamowienia.js', LF will be replaced by CRLF the next time Git touches it
 backend/categorizer.py          |   43 +-
 backend/db.py                   |  195 +++-
 backend/forecast.py             |   22 +-
 backend/main.py                 |   74 +-
 backend/normalizer.py           |  298 +++++-
 backend/queries.py              |  226 ++++-
 backend/samples.py              |    1 +
 backend/schemas.py              |   37 +
 backend/settings_store.py       |   92 ++
 frontend/css/styles.css         | 1100 +++++++++++++++++++-
 frontend/js/app.js              |   89 +-
 frontend/js/dom.js              |   25 +-
 frontend/js/icons.js            |   49 +-
 frontend/js/modals.js           | 2136 +++++++++++++++++++++++++++++++++------
 frontend/js/ui.js               |  623 +++++++++++-
 frontend/js/views/dostawcy.js   |    2 +-
 frontend/js/views/dostawy.js    |   10 +-
 frontend/js/views/faktury.js    |   31 +-
 frontend/js/views/import.js     |  301 +++++-
 frontend/js/views/magazyn.js    |  357 +++++--
 frontend/js/views/pulpit.js     |  174 +++-
 frontend/js/views/sprzedaz.js   |  106 +-
 frontend/js/views/ustawienia.js | 1160 +++++++++++----------
 frontend/js/views/zamowienia.js |   15 +-
 24 files changed, 6024 insertions(+), 1142 deletions(-)
warning: in the working copy of 'backend/categorizer.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/db.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/forecast.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/main.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/normalizer.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/queries.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/samples.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/schemas.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/settings_store.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/css/styles.css', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/app.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/dom.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/icons.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/modals.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/ui.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/dostawcy.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/dostawy.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/faktury.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/import.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/magazyn.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/pulpit.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/sprzedaz.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/ustawienia.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/zamowienia.js', LF will be replaced by CRLF the next time Git touches it
diff --git a/backend/categorizer.py b/backend/categorizer.py
index d5590b8..51d2dbf 100644
--- a/backend/categorizer.py
+++ b/backend/categorizer.py
@@ -585,6 +585,28 @@ def load_shop_rules(conn: sqlite3.Connection, shop_id: int) -> list[dict]:
     return [dict(r) for r in rows]
 
 
+def load_allowed_categories(conn: sqlite3.Connection, shop_ids: int | list[int]) -> set[str]:
+    allowed = set(ALLOWED_CATEGORIES)
+    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
+    cat_rows = conn.execute(
+        f"SELECT DISTINCT name FROM categories WHERE shop_id IN ({ph})",
+        sids,
+    ).fetchall()
+    for r in cat_rows:
+        name = (r["name"] or "").strip()
+        if name and not is_uncategorized(name):
+            allowed.add(name)
+    prod_rows = conn.execute(
+        f"SELECT DISTINCT category FROM products WHERE shop_id IN ({ph}) AND active = 1",
+        sids,
+    ).fetchall()
+    for r in prod_rows:
+        name = (r["category"] or "").strip()
+        if name and not is_uncategorized(name):
+            allowed.add(name)
+    return allowed
+
+
 def build_shop_token_index(conn: sqlite3.Connection, shop_id: int) -> dict[str, list[tuple[set[str], str, str]]]:
     rows = conn.execute(
         "SELECT name, brand, manufacturer, category, subcategory FROM products "
@@ -724,6 +746,9 @@ def categorize_text(
     if short is not None:
         return CategorizeResult(short[0], short[1], "rules", 0.95)
 
+    if raw_cat_clean and not is_uncategorized(raw_cat_clean):
+        return CategorizeResult(raw_cat_clean, "", "unchanged", 1.0)
+
     tax = _match_taxonomy(combined, toks)
     if tax is not None:
         return CategorizeResult(tax[0], tax[1], "taxonomy", tax[2])
@@ -733,8 +758,6 @@ def categorize_text(
         if sim is not None:
             return CategorizeResult(sim[0], sim[1], "similarity", sim[2])
 
-    if raw_cat_clean and not is_uncategorized(raw_cat_clean):
-        return CategorizeResult(raw_cat_clean, "", "unchanged", 1.0)
     return CategorizeResult(UNCATEGORIZED_LABEL, "", "unchanged", 0.0)
 
 
@@ -804,7 +827,7 @@ def verify_llm_category(
     suggested_category: str,
     brand: str = "",
     manufacturer: str = "",
-    allowed_categories: set[str] | frozenset[str] | None = None,
+    allowed_categories: set[str] | frozenset[str] | list[str] | tuple[str, ...] | None = None,
 ) -> tuple[bool, str, str]:
     raw_cat = (suggested_category or "").strip()
     if not raw_cat or is_uncategorized(raw_cat):
@@ -833,7 +856,7 @@ def verify_llm_category(
 
     if has_food and canonical in NON_FOOD_CATEGORIES:
         return False, "", "food_assigned_to_non_food"
-    if has_dairy and canonical not in ("Nabiał", "Słodycze i przekąski", "Mrożonki"):
+    if has_dairy and canonical in ALLOWED_CATEGORIES and canonical not in ("Nabiał", "Słodycze i przekąski", "Mrożonki"):
         return False, "", "dairy_contradiction"
     if (has_hardware or has_chem) and canonical in FOOD_CATEGORIES:
         return False, "", "non_food_assigned_to_food"
@@ -870,6 +893,7 @@ def auto_categorize_shop(
     ph, params = db.in_clause(sids)
     rules_by_shop = {sid: load_shop_rules(conn, sid) for sid in sids}
     index_by_shop = {sid: build_shop_token_index(conn, sid) for sid in sids}
+    allowed_by_shop = {sid: load_allowed_categories(conn, sid) for sid in sids}
     rows = conn.execute(
         f"SELECT id, shop_id, name, brand, manufacturer, category, subcategory FROM products "
         f"WHERE shop_id IN ({ph}) AND active = 1 ORDER BY id",
@@ -880,6 +904,7 @@ def auto_categorize_shop(
     breakdown_counter: Counter = Counter()
     samples: list[dict] = []
     updates: list[tuple[str, str, str, int]] = []
+    ensured_cats: set[tuple[int, str]] = set()
     learned_rules: list[tuple[int, str, str, str]] = []
     unmatched: list[sqlite3.Row] = []
     unchanged = 0
@@ -908,6 +933,7 @@ def auto_categorize_shop(
         breakdown_counter[res.category] += 1
         new_sub = res.subcategory or r["subcategory"] or ""
         updates.append((res.category, new_sub, stamp, r["id"]))
+        ensured_cats.add((int(r["shop_id"]), res.category))
         if len(samples) < 25:
             samples.append(
                 {
@@ -921,7 +947,10 @@ def auto_categorize_shop(
             )
 
     if unmatched:
-        allowed_list = sorted(ALLOWED_CATEGORIES)
+        union_allowed: set[str] = set()
+        for cats in allowed_by_shop.values():
+            union_allowed.update(cats)
+        allowed_list = sorted(union_allowed)
         unmatched_by_id = {int(r["id"]): r for r in unmatched}
         suggestions_by_id: dict[int, dict] = {}
         for start in range(0, len(unmatched), LLM_BATCH_SIZE):
@@ -956,6 +985,7 @@ def auto_categorize_shop(
                 str(suggestion.get("category") or ""),
                 brand=r["brand"] or "",
                 manufacturer=r["manufacturer"] or "",
+                allowed_categories=allowed_by_shop.get(int(r["shop_id"]), ALLOWED_CATEGORIES),
             )
             if not ok or canonical_cat == old_cat:
                 rejected_llm_count += 1
@@ -966,6 +996,7 @@ def auto_categorize_shop(
             breakdown_counter[canonical_cat] += 1
             sub = str(suggestion.get("subcategory") or "").strip() or CANONICAL_SUBCATEGORY.get(canonical_cat, "") or (r["subcategory"] or "")
             updates.append((canonical_cat, sub, stamp, pid))
+            ensured_cats.add((int(r["shop_id"]), canonical_cat))
             pat = _derive_rule_pattern(r["name"], r["brand"] or "", str(suggestion.get("pattern") or ""))
             if pat:
                 learned_rules.append((int(r["shop_id"]), pat, canonical_cat, sub))
@@ -987,6 +1018,8 @@ def auto_categorize_shop(
                 "UPDATE products SET category = ?, subcategory = ?, updated_at = ? WHERE id = ?",
                 updates,
             )
+            for r_shop_id, cat in sorted(ensured_cats):
+                db.ensure_category(conn, r_shop_id, cat)
             for r_shop_id, pat, cat, sub in learned_rules:
                 conn.execute(
                     "INSERT INTO category_rules (shop_id, pattern, category, subcategory, match_type, priority, created_at) "
diff --git a/backend/db.py b/backend/db.py
index 61afa35..a532a91 100644
--- a/backend/db.py
+++ b/backend/db.py
@@ -5,7 +5,7 @@ from contextlib import contextmanager
 from datetime import date, datetime, timedelta
 from pathlib import Path
 
-from .textutil import fold
+from .textutil import fold, slug, tokens
 
 SCHEMA = """
 CREATE TABLE IF NOT EXISTS shops (
@@ -267,6 +267,16 @@ CREATE TABLE IF NOT EXISTS stock_movements (
 CREATE INDEX IF NOT EXISTS ix_movements_product ON stock_movements(product_id);
 CREATE INDEX IF NOT EXISTS ix_movements_shop_date ON stock_movements(shop_id, created_at);
 
+CREATE TABLE IF NOT EXISTS categories (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    name TEXT NOT NULL,
+    icon_key TEXT NOT NULL DEFAULT 'tag',
+    created_at TEXT NOT NULL,
+    UNIQUE (shop_id, name)
+);
+CREATE INDEX IF NOT EXISTS ix_categories_shop ON categories(shop_id, name);
+
 CREATE TABLE IF NOT EXISTS category_rules (
     id INTEGER PRIMARY KEY,
     shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
@@ -320,11 +330,41 @@ SHOP_TABLES_IN_DELETE_ORDER = (
     "orders",
     "stock_movements",
     "category_rules",
+    "categories",
     "products",
     "sales_reps",
     "pos_registers",
     "suppliers",
 )
+
+CATEGORY_ICON_RULES: tuple[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]], ...] = (
+    ("brick", ("chemia budowl",), ("budowl", "zapraw", "klej", "cement", "tynk", "silikon", "gladz"), ()),
+    ("zap", (), ("elektronarz", "wiertark", "szlifierk", "akumulator", "pilark"), ()),
+    ("wrench", (), ("narzedz", "warsztat", "klucz", "mlot", "srubokret"), ()),
+    ("bulb", (), ("oswietl", "zarowk", "plafon", "swiatl"), ("led", "lampa", "lampy")),
+    ("plug", (), ("elektryk", "kabel", "przewod", "gniazd", "osprzet", "rozdzieln"), ()),
+    ("paint", (), ("farb", "lakier", "malow", "impregnat", "pedzel"), ()),
+    ("pipe", (), ("hydraul", "rura", "rury", "zawor", "armatur", "sanit", "syfon"), ()),
+    ("key", (), ("okuci", "zamk", "zamek", "klodk", "wkret", "srub", "mocow"), ()),
+    ("flower", (), ("podloz", "nawoz", "ziemi", "torf", "nasion", "kwiat"), ()),
+    ("sprout", (), ("ogrod", "nawadn", "roslin", "trawnik"), ()),
+    ("box", (), ("przechow", "pojemn", "pudel", "skrzyn", "regal", "organiz"), ()),
+    ("calendar", (), ("sezon", "grill", "lato", "zima", "swiet", "rekreac"), ()),
+    ("milk", (), ("nabial", "mlek", "jogurt", "sery", "serek", "masl", "twarog", "kefir", "smietan"), ("ser",)),
+    ("wheat", (), ("pieczyw", "piek", "chleb", "bulk", "wypiek", "bagiet"), ()),
+    ("meat", (), ("wedlin", "mies", "drob", "kielbas", "szynk"), ("ryby", "ryba")),
+    ("apple", (), ("owoc", "warzyw", "swiez", "jablk", "banan", "pomidor"), ()),
+    ("droplet", (), ("nektar", "izotonik"), ("woda", "wody", "sok", "soki")),
+    ("cup", (), ("napoj", "gazow", "cola", "oran", "energet"), ()),
+    ("coffee", (), ("kawow", "herbat", "kakao", "yerb"), ("kawa", "kawy")),
+    ("cookie", (), ("slodycz", "przekask", "ciast", "czekolad", "chips", "baton", "wafel"), ()),
+    ("grain", (), ("sypk", "makaron", "kasz", "maka", "cukier", "przypraw", "zboz"), ("ryz",)),
+    ("jar", (), ("konserw", "przetwor", "dzem", "miod", "sloik", "ketchup"), ("sos", "sosy")),
+    ("snowflake", (), ("mrozon", "mroz", "chlod"), ("lod", "lody")),
+    ("sparkles", (), ("chemia", "czysto", "prani", "zmyw", "deterg", "sprzat"), ()),
+    ("heart", (), ("kosmet", "higien", "droger", "pielegn", "zdrow", "aptecz"), ()),
+    ("paw", (), ("zwierz", "zoolog", "karm", "zwirek"), ("pies", "psy", "kot", "koty")),
+)
 OPEN_ORDER_STATUSES = ("draft", "sent")
 EPSILON = 0.0005
 
@@ -398,6 +438,7 @@ def init_schema(conn: sqlite3.Connection) -> None:
         "WHERE p.supplier_id IS NOT NULL "
         "AND NOT EXISTS (SELECT 1 FROM product_suppliers ps WHERE ps.product_id = p.id)"
     )
+    sync_shop_categories(conn)
 
 
 @contextmanager
@@ -538,6 +579,144 @@ def create_shop(conn: sqlite3.Connection, code: str, name: str, kind: str, descr
     return cur.lastrowid
 
 
+def create_shop_with_register(
+    conn: sqlite3.Connection,
+    name: str,
+    kind: str = "retail",
+    description: str = "",
+    switch_to: bool = True,
+) -> int:
+    clean_name = (name or "").strip()
+    if not clean_name:
+        raise InputError("Nazwa sklepu nie może być pusta")
+    clean_kind = (kind or "retail").strip()
+    clean_desc = (description or "").strip()
+    with transaction(conn):
+        code = unique_shop_code(conn, slug(clean_name) or "shop")
+        shop_id = create_shop(conn, code, clean_name, clean_kind, clean_desc)
+        conn.execute(
+            "INSERT INTO pos_registers (shop_id, code, name, model, protocol, last_sync_at, status) "
+            "VALUES (?, 'KASA-01', 'Kasa 1', 'Uniwersalna kasa POS', 'CSV', ?, 'online')",
+            (shop_id, now_iso()),
+        )
+        if switch_to:
+            set_active_shop(conn, shop_id)
+        enqueue_event(
+            conn,
+            shop_id,
+            "shop.created",
+            f"Utworzono sklep {clean_name}",
+            {"shop_id": shop_id, "code": code, "kind": clean_kind},
+        )
+        return shop_id
+
+
+def infer_category_icon(name: str) -> str:
+    folded = fold(name or "").strip()
+    if not folded or folded == "bez kategorii":
+        return "tag"
+    toks = set(tokens(folded))
+    for icon_key, phrases, prefixes, exact_tokens in CATEGORY_ICON_RULES:
+        if any(phrase in folded for phrase in phrases):
+            return icon_key
+        if exact_tokens and (toks & set(exact_tokens)):
+            return icon_key
+        if prefixes and any(t.startswith(prefixes) for t in toks):
+            return icon_key
+    return "tag"
+
+
+def ensure_category(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    name: str,
+    icon_key: str | None = None,
+) -> int | None:
+    clean = (name or "").strip()
+    if not clean or fold(clean) == "bez kategorii":
+        return None
+    key = (icon_key or "").strip().lower() or infer_category_icon(clean)
+    conn.execute(
+        "INSERT OR IGNORE INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
+        (shop_id, clean, key, now_iso()),
+    )
+    row = conn.execute(
+        "SELECT id FROM categories WHERE shop_id = ? AND name = ?",
+        (shop_id, clean),
+    ).fetchone()
+    return int(row["id"]) if row else None
+
+
+def sync_shop_categories(conn: sqlite3.Connection, shop_id: int | None = None) -> None:
+    if shop_id is None:
+        rows = conn.execute(
+            "SELECT DISTINCT shop_id, category FROM products "
+            "WHERE TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'"
+        ).fetchall()
+    else:
+        rows = conn.execute(
+            "SELECT DISTINCT shop_id, category FROM products "
+            "WHERE shop_id = ? AND TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'",
+            (shop_id,),
+        ).fetchall()
+    for r in rows:
+        ensure_category(conn, int(r["shop_id"]), r["category"])
+
+
+def create_category(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    name: str,
+    icon_key: str | None = None,
+) -> int:
+    clean = (name or "").strip()
+    if not clean or fold(clean) == "bez kategorii":
+        raise InputError("Podaj poprawną nazwę kategorii")
+    key = (icon_key or "").strip().lower() or infer_category_icon(clean)
+    with transaction(conn):
+        get_shop(conn, shop_id)
+        try:
+            cur = conn.execute(
+                "INSERT INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
+                (shop_id, clean, key, now_iso()),
+            )
+        except sqlite3.IntegrityError as exc:
+            raise ConflictError(f"Kategoria {clean} już istnieje") from exc
+        cat_id = cur.lastrowid
+        enqueue_event(
+            conn,
+            shop_id,
+            "category.created",
+            f"Dodano kategorię {clean}",
+            {"category_id": cat_id, "name": clean, "icon_key": key},
+        )
+        return cat_id
+
+
+def delete_category(conn: sqlite3.Connection, shop_id: int, category_id: int) -> None:
+    with transaction(conn):
+        row = conn.execute(
+            "SELECT id, name FROM categories WHERE id = ? AND shop_id = ?",
+            (category_id, shop_id),
+        ).fetchone()
+        if row is None:
+            raise NotFoundError(f"Kategoria {category_id} nie istnieje")
+        cat_name = row["name"]
+        cur = conn.execute(
+            "UPDATE products SET category = 'Bez kategorii', updated_at = ? WHERE shop_id = ? AND category = ?",
+            (now_iso(), shop_id, cat_name),
+        )
+        reassigned = cur.rowcount
+        conn.execute("DELETE FROM categories WHERE id = ? AND shop_id = ?", (category_id, shop_id))
+        enqueue_event(
+            conn,
+            shop_id,
+            "category.deleted",
+            f"Usunięto kategorię {cat_name}",
+            {"category_id": category_id, "name": cat_name, "reassigned_count": reassigned},
+        )
+
+
 def unique_shop_code(conn: sqlite3.Connection, base: str) -> str:
     code = base
     n = 2
@@ -902,6 +1081,7 @@ def create_product(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
         except sqlite3.IntegrityError as exc:
             raise ConflictError(f"Produkt o SKU {data['sku']} już istnieje") from exc
         product_id = cur.lastrowid
+        ensure_category(conn, shop_id, (data.get("category") or "Bez kategorii").strip())
         purchase_price = round(float(data.get("purchase_price", 0)), 2)
         suppliers_payload = data.get("suppliers")
         if suppliers_payload is not None:
@@ -974,6 +1154,8 @@ def update_product(conn: sqlite3.Connection, shop_id: int, product_id: int, data
                 updates["ean"] = updates["ean"].strip() or None
             if "plu" in updates and updates["plu"] is not None:
                 updates["plu"] = updates["plu"].strip() or None
+            if "category" in updates and updates["category"] is not None:
+                updates["category"] = updates["category"].strip() or "Bez kategorii"
             updates["updated_at"] = now_iso()
             cols = ", ".join(f"{k} = ?" for k in updates)
             values = list(updates.values()) + [product_id, shop_id]
@@ -981,6 +1163,8 @@ def update_product(conn: sqlite3.Connection, shop_id: int, product_id: int, data
                 conn.execute(f"UPDATE products SET {cols} WHERE id = ? AND shop_id = ?", values)
             except sqlite3.IntegrityError as exc:
                 raise ConflictError("Produkt o takim SKU już istnieje") from exc
+            if "category" in updates:
+                ensure_category(conn, shop_id, updates["category"])
             if "stock_qty" in updates:
                 delta = float(updates["stock_qty"]) - float(existing["stock_qty"])
                 if abs(delta) > 1e-9:
@@ -1070,6 +1254,15 @@ def bulk_update_category(
             [cat, sub, sub, stamp, *shop_params, *clean_ids],
         )
         updated = cur.rowcount
+        affected_shops = [
+            int(r["shop_id"])
+            for r in conn.execute(
+                f"SELECT DISTINCT shop_id FROM products WHERE shop_id IN ({ph_shop}) AND id IN ({ph_prod})",
+                [*shop_params, *clean_ids],
+            ).fetchall()
+        ]
+        for sid in affected_shops:
+            ensure_category(conn, sid, cat)
         enqueue_event(
             conn,
             sids[0],
diff --git a/backend/forecast.py b/backend/forecast.py
index b571953..e9445e4 100644
--- a/backend/forecast.py
+++ b/backend/forecast.py
@@ -4,11 +4,12 @@ from dataclasses import dataclass
 from datetime import date, timedelta
 
 from . import db
-from .textutil import fmt_date, fmt_pln, fmt_qty, fold
+from .textutil import fmt_date, fmt_number, fmt_pln, fmt_qty, fold
 
 DEFAULT_LEAD_TIME_DAYS = 3
 SAFETY_DAYS = 7
 WEIGHT_7D = 0.6
+REFILL_COVER_RULE = "zapas na dostawę + bufor bezpieczeństwa, zaokrąglony do opakowania zbiorczego"
 
 PERISHABLE_SAFETY_DAYS = (
     ("pieczyw", 2),
@@ -160,6 +161,22 @@ def refill_email(shop_name: str, supplier_name: str, items: list[dict], lead_tim
     return subject, body
 
 
+def refill_reason(stock_qty: float, min_stock: float, avg_daily: float, lead_time_days: int) -> str:
+    lead_txt = "1 dzień" if lead_time_days == 1 else f"{lead_time_days} dni"
+    if stock_qty <= 0:
+        if avg_daily > 0:
+            return f"brak na stanie, sprzedaż ~{fmt_number(avg_daily, 1, trim=True)}/dzień, dostawa {lead_txt}"
+        if min_stock > 0:
+            return f"brak na stanie, minimum {fmt_number(min_stock, 1, trim=True)}"
+        return "brak na stanie"
+    if avg_daily > 0:
+        return (
+            f"stan {fmt_number(stock_qty, 1, trim=True)}, "
+            f"sprzedaż ~{fmt_number(avg_daily, 1, trim=True)}/dzień, dostawa {lead_txt}"
+        )
+    return f"stan {fmt_number(stock_qty, 1, trim=True)}, poniżej minimum {fmt_number(min_stock, 1, trim=True)}"
+
+
 def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metrics: dict[int, Metric] | None = None) -> list[dict]:
     sids = db.normalize_shop_ids(shop_ids)
     metrics = metrics if metrics is not None else shop_metrics(conn, sids)
@@ -228,6 +245,8 @@ def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metric
                 "unit": p["unit"],
                 "unit_price": float(p["purchase_price"]),
                 "days_left": m.days_left,
+                "avg_daily": m.avg_daily,
+                "reason": refill_reason(float(p["stock_qty"]), float(p["min_stock"]), m.avg_daily, m.lead_time_days),
             }
         )
 
@@ -255,6 +274,7 @@ def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metric
                 "total_pln": total_pln,
                 "min_order_pln": g["min_order_pln"],
                 "below_min_order": total_pln < g["min_order_pln"],
+                "cover_rule": REFILL_COVER_RULE,
                 "items": g["items"],
             }
         )
diff --git a/backend/main.py b/backend/main.py
index d1cb3fd..7a968f1 100644
--- a/backend/main.py
+++ b/backend/main.py
@@ -14,6 +14,7 @@ from .config import DEFAULT_ENV_PATH, FRONTEND_DIR, get_settings, resolve_env_pa
 from .schemas import (
     AutoCategorizeRequest,
     BulkCategoryRequest,
+    CategoryCreate,
     ImportCommit,
     ImportPreviewText,
     InvoiceCreate,
@@ -33,6 +34,7 @@ from .schemas import (
     SampleKey,
     ScanSampleRequest,
     SettingsUpdate,
+    ShopCreate,
     ShopScope,
     ShopSwitch,
     StockPatch,
@@ -108,6 +110,21 @@ def shops(conn=Conn):
     return queries.list_shops(conn)
 
 
+@api.post("/shops", status_code=201)
+def create_shop(body: ShopCreate, request: Request, conn=Conn):
+    shop_id = db.create_shop_with_register(
+        conn,
+        name=body.name,
+        kind=body.kind,
+        description=body.description,
+        switch_to=body.switch_to,
+    )
+    _wake_outbox(request)
+    state = queries.list_shops(conn)
+    state["shop"] = queries.shop_dict(conn, shop_id)
+    return state
+
+
 @api.post("/shops/scope")
 def set_shop_scope(body: ShopScope, conn=Conn):
     with db.transaction(conn):
@@ -228,6 +245,27 @@ def delete_product(product_id: int, conn=Conn):
     return {"deleted": True, "id": product_id}
 
 
+@api.get("/categories")
+def categories(conn=Conn):
+    return queries.list_categories(conn, selected(conn))
+
+
+@api.post("/categories", status_code=201)
+def create_category(body: CategoryCreate, request: Request, conn=Conn):
+    shop_id = resolve_write_shop(conn, body.shop_id)
+    cat_id = db.create_category(conn, shop_id, body.name, body.icon_key)
+    _wake_outbox(request)
+    return {"item": queries.get_category(conn, shop_id, cat_id)}
+
+
+@api.delete("/categories/{category_id}")
+def delete_category(category_id: int, request: Request, conn=Conn):
+    shop_id = db.resolve_record_shop(conn, "categories", category_id, selected(conn), f"Kategoria {category_id} nie istnieje")
+    db.delete_category(conn, shop_id, category_id)
+    _wake_outbox(request)
+    return {"deleted": True, "id": category_id}
+
+
 @api.get("/suppliers")
 def suppliers(conn=Conn):
     return queries.list_suppliers(conn, selected(conn))
@@ -346,12 +384,31 @@ def create_pos_register(body: RegisterCreate, request: Request, conn=Conn):
     return {"item": queries.get_register(conn, shop_id, reg_id)}
 
 
+def _optional_int(value: str | None, field_name: str) -> int | None:
+    if value is None or not str(value).strip():
+        return None
+    try:
+        return int(str(value).strip())
+    except ValueError as exc:
+        raise db.InputError(f"Nieprawidłowa wartość parametru {field_name}") from exc
+
+
+@api.get("/sales/day")
+def sales_day(
+    date: str = Query(...),
+    register_id: str | None = None,
+    conn=Conn,
+):
+    return queries.sales_day_drilldown(conn, selected(conn), date, register_id=_optional_int(register_id, "register_id"))
+
+
 @api.get("/sales")
 def sales(
     days: int = Query(default=30, ge=1, le=366),
-    register_id: int | None = None,
+    register_id: str | None = None,
     payment_method: str = "",
     q: str = "",
+    day: str = "",
     page: int = Query(default=1, ge=1),
     page_size: int = Query(default=25, ge=1, le=200),
     conn=Conn,
@@ -360,9 +417,10 @@ def sales(
         conn,
         selected(conn),
         days=days,
-        register_id=register_id,
+        register_id=_optional_int(register_id, "register_id"),
         payment_method=payment_method,
         q=q,
+        day=day,
         page=page,
         page_size=page_size,
     )
@@ -520,6 +578,8 @@ def import_commit(body: ImportCommit, request: Request, conn=Conn):
         save_profile_name=body.save_profile_name,
         encoding=body.encoding,
         shop_id=body.shop_id,
+        row_overrides=body.row_overrides,
+        auto_generate_sku=body.auto_generate_sku,
     )
     _wake_outbox(request)
     return res
@@ -537,16 +597,22 @@ def get_settings_api(request: Request, conn=Conn):
 
 @api.put("/settings")
 def put_settings_api(body: SettingsUpdate, request: Request, conn=Conn):
+    payload = body.model_dump(exclude_unset=True)
+    quick_raw = str(payload.get("quick_api_key") or "").strip()
+    detected = settings_store.detect_provider_from_key(quick_raw) if quick_raw else None
     updated = settings_store.apply_settings_update(
         request.app.state.env_path,
-        body.model_dump(exclude_unset=True),
+        payload,
     )
-    return settings_store.get_settings_payload(
+    result = settings_store.get_settings_payload(
         conn,
         request.app.state.db_path,
         request.app.state.env_path,
         settings=updated,
     )
+    if detected is not None:
+        result["detected_provider"] = detected
+    return result
 
 
 @api.post("/settings/test-llm")
diff --git a/backend/normalizer.py b/backend/normalizer.py
index 364927b..3aa736f 100644
--- a/backend/normalizer.py
+++ b/backend/normalizer.py
@@ -128,6 +128,7 @@ PAYMENT_ALIASES = {
 FOOTER_WORDS = ("razem", "suma", "total", "podsumowanie", "ogolem")
 POLISH_CHARS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
 MAX_SAMPLE_ROWS = 10
+MAX_REVIEW_ITEMS = 100
 
 EPP_TOWARY_HEADERS = [
     "Typ",
@@ -587,39 +588,100 @@ def parse_variable_weight_ean(ean: str) -> tuple[str, str, float] | None:
     return plu5, plu4, round(weight_5, 3)
 
 
+@dataclass
+class CatalogNormalizeResult:
+    rows: list[dict]
+    auto_cat_count: int
+    warnings: list[str]
+    review_items: list[dict]
+    review_count: int
+    skipped_count: int
+    review_resolved_count: int
+
+
+def _is_valid_ean(ean: str | None) -> bool:
+    cleaned = (ean or "").strip()
+    if not cleaned:
+        return True
+    compact = re.sub(r"[\s-]+", "", cleaned)
+    if not compact.isdigit() or len(compact) not in (8, 13):
+        return False
+    nums = [int(c) for c in compact]
+    if len(nums) == 13:
+        total = sum(d if i % 2 == 0 else d * 3 for i, d in enumerate(nums[:12]))
+    else:
+        total = sum(d * 3 if i % 2 == 0 else d for i, d in enumerate(nums[:7]))
+    return nums[-1] == (10 - (total % 10)) % 10
+
+
+def _is_ambiguous_name(name: str) -> bool:
+    cleaned = (name or "").strip()
+    if not cleaned:
+        return False
+    letters = sum(1 for ch in cleaned if ch.isalpha())
+    digits = sum(1 for ch in cleaned if ch.isdigit())
+    if letters < 3:
+        return True
+    if digits > 0 and digits > letters:
+        return True
+    words = [w for w in re.split(r"[\s/_-]+", cleaned) if w]
+    alpha_words = [w for w in words if w.isalpha() and len(w) >= 3]
+    return not alpha_words
+
+
+def _effective_override(row_overrides: dict | None, idx: int) -> dict | None:
+    if not row_overrides:
+        return None
+    ov = row_overrides.get(str(idx))
+    if ov is None:
+        ov = row_overrides.get(idx)
+    if not isinstance(ov, dict) or not ov:
+        return None
+    if ov.get("skip"):
+        return ov
+    for key in ("name", "sku", "ean", "category", "sell_price", "purchase_price", "stock_qty", "unit"):
+        val = ov.get(key)
+        if val is not None and str(val).strip() != "":
+            return ov
+    return None
+
+
 def _normalize_catalog_rows(
     rows: list[dict],
     mapping: dict[str, str],
     rules: list[dict],
     shop_index: dict,
-) -> tuple[list[dict], int, list[str]]:
+    row_overrides: dict[str, dict] | None = None,
+    auto_generate_sku: bool = True,
+) -> CatalogNormalizeResult:
     normalized: list[dict] = []
     warnings: list[str] = []
+    review_items: list[dict] = []
+    review_count = 0
     auto_cat_count = 0
     seen_skus: set[str] = set()
-    skipped = 0
+    skipped_no_name = 0
+    skipped_no_sku = 0
+    skipped_by_user = 0
+    review_resolved_count = 0
+    auto_sku_seq = 0
 
     for idx, row in enumerate(rows, start=1):
         def get_field(f: str):
             col = mapping.get(f)
             return row.get(col) if col else None
 
+        ov = _effective_override(row_overrides, idx)
+        if ov is not None:
+            review_resolved_count += 1
+            if ov.get("skip"):
+                skipped_by_user += 1
+                continue
+
         name = str(get_field("name") or "").strip()
-        if not name:
-            skipped += 1
-            continue
         sku = _clean_code(get_field("sku"))
-        ean = _clean_code(get_field("ean")) or None
+        ean_str = _clean_code(get_field("ean"))
         plu = _clean_code(get_field("plu")) or None
-        if not sku:
-            sku = ean or f"IMP-{idx:04d}"
-        base_sku = sku
-        suffix = 2
-        while sku in seen_skus:
-            sku = f"{base_sku}-{suffix}"
-            suffix += 1
-        seen_skus.add(sku)
-
         brand = str(get_field("brand") or "").strip()
         manufacturer = str(get_field("manufacturer") or "").strip()
         variant_size = str(get_field("variant_size") or "").strip()
@@ -627,29 +689,125 @@ def _normalize_catalog_rows(
         pack_size = max(1, int(round(pack_raw))) if pack_raw and pack_raw >= 1 else 1
         raw_cat = str(get_field("category") or "").strip()
         raw_sub = str(get_field("subcategory") or "").strip()
-
-        cat_res = categorizer.categorize_text(
-            name,
-            brand=brand,
-            manufacturer=manufacturer,
-            raw_category=raw_cat,
-            rules=rules,
-            shop_index=shop_index,
-        )
-        final_cat = cat_res.category
-        final_sub = raw_sub or cat_res.subcategory
-        if cat_res.method in ("rules", "taxonomy", "similarity") and (
-            categorizer.is_uncategorized(raw_cat) or fold(raw_cat) != fold(final_cat)
-        ):
-            auto_cat_count += 1
-
-        unit = _clean_unit(get_field("unit"))
-        stock_qty = max(0.0, round(float(parse_number(get_field("stock_qty")) or 0.0), 3))
-        min_stock = max(0.0, round(float(parse_number(get_field("min_stock")) or 0.0), 3))
-        purchase_price = max(0.0, round(float(parse_number(get_field("purchase_price")) or 0.0), 2))
-        sell_price = max(0.0, round(float(parse_number(get_field("sell_price")) or 0.0), 2))
+        unit_raw = get_field("unit")
+        raw_stock = parse_number(get_field("stock_qty"))
+        raw_min_stock = parse_number(get_field("min_stock"))
+        raw_purchase = parse_number(get_field("purchase_price"))
+        raw_sell = parse_number(get_field("sell_price"))
         vat_rate = _clean_vat(get_field("vat_rate"))
         supplier_name = str(get_field("supplier_name") or "").strip()
+        cat_override = ""
+
+        if ov is not None:
+            if ov.get("name") is not None and str(ov["name"]).strip():
+                name = str(ov["name"]).strip()
+            if ov.get("sku") is not None and str(ov["sku"]).strip():
+                sku = _clean_code(ov["sku"])
+            if ov.get("ean") is not None:
+                ean_str = _clean_code(ov["ean"])
+            if ov.get("category") is not None and str(ov["category"]).strip():
+                cat_override = str(ov["category"]).strip()
+            if ov.get("unit") is not None and str(ov["unit"]).strip():
+                unit_raw = ov["unit"]
+            if "sell_price" in ov and ov["sell_price"] is not None and str(ov["sell_price"]).strip() != "":
+                parsed_sell = parse_number(ov["sell_price"])
+                if parsed_sell is not None:
+                    raw_sell = parsed_sell
+            if "purchase_price" in ov and ov["purchase_price"] is not None and str(ov["purchase_price"]).strip() != "":
+                parsed_buy = parse_number(ov["purchase_price"])
+                if parsed_buy is not None:
+                    raw_purchase = parsed_buy
+            if "stock_qty" in ov and ov["stock_qty"] is not None and str(ov["stock_qty"]).strip() != "":
+                parsed_stock = parse_number(ov["stock_qty"])
+                if parsed_stock is not None:
+                    raw_stock = parsed_stock
+
+        if cat_override:
+            final_cat = cat_override
+  
[... ucięto 302116 znaków z powodu rozmiaru ...]
```

</details>

**Polecenie** (2026-12-14 11:14:19, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'uv run pytest -v'
```

<details><summary>Wynik</summary>

```
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0
collected 24 items

tests\test_categorizer.py ..                                             [  8%]
tests\test_import_edge_cases.py ...                                      [ 20%]
tests\test_importers.py .                                                [ 25%]
tests\test_ledger.py ...                                                 [ 37%]
tests\test_scale_and_outbox.py ..                                        [ 45%]
tests\test_settings_and_scan.py ....                                     [ 62%]
tests\test_v3_features.py .....                                          [ 83%]
tests\test_v4_features.py ....                                           [100%]

============================= 24 passed in 9.21s ==============================
```

</details>

**Polecenie** (2026-12-14 11:14:32, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'git diff --unified=3 -- backend/db.py backend/main.py backend/normalizer.py backend/queries.py backend/settings_store.py backend/schemas.py backend/forecast.py; Get-Content tests/test_v4_features.py; Get-Content tests/test_import_edge_cases.py'
```

<details><summary>Wynik</summary>

```
warning: in the working copy of 'backend/db.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/forecast.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/main.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/normalizer.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/queries.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/schemas.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/settings_store.py', LF will be replaced by CRLF the next time Git touches it
diff --git a/backend/db.py b/backend/db.py
index 61afa35..a532a91 100644
--- a/backend/db.py
+++ b/backend/db.py
@@ -5,7 +5,7 @@ from contextlib import contextmanager
 from datetime import date, datetime, timedelta
 from pathlib import Path
 
-from .textutil import fold
+from .textutil import fold, slug, tokens
 
 SCHEMA = """
 CREATE TABLE IF NOT EXISTS shops (
@@ -267,6 +267,16 @@ CREATE TABLE IF NOT EXISTS stock_movements (
 CREATE INDEX IF NOT EXISTS ix_movements_product ON stock_movements(product_id);
 CREATE INDEX IF NOT EXISTS ix_movements_shop_date ON stock_movements(shop_id, created_at);
 
+CREATE TABLE IF NOT EXISTS categories (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    name TEXT NOT NULL,
+    icon_key TEXT NOT NULL DEFAULT 'tag',
+    created_at TEXT NOT NULL,
+    UNIQUE (shop_id, name)
+);
+CREATE INDEX IF NOT EXISTS ix_categories_shop ON categories(shop_id, name);
+
 CREATE TABLE IF NOT EXISTS category_rules (
     id INTEGER PRIMARY KEY,
     shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
@@ -320,11 +330,41 @@ SHOP_TABLES_IN_DELETE_ORDER = (
     "orders",
     "stock_movements",
     "category_rules",
+    "categories",
     "products",
     "sales_reps",
     "pos_registers",
     "suppliers",
 )
+
+CATEGORY_ICON_RULES: tuple[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]], ...] = (
+    ("brick", ("chemia budowl",), ("budowl", "zapraw", "klej", "cement", "tynk", "silikon", "gladz"), ()),
+    ("zap", (), ("elektronarz", "wiertark", "szlifierk", "akumulator", "pilark"), ()),
+    ("wrench", (), ("narzedz", "warsztat", "klucz", "mlot", "srubokret"), ()),
+    ("bulb", (), ("oswietl", "zarowk", "plafon", "swiatl"), ("led", "lampa", "lampy")),
+    ("plug", (), ("elektryk", "kabel", "przewod", "gniazd", "osprzet", "rozdzieln"), ()),
+    ("paint", (), ("farb", "lakier", "malow", "impregnat", "pedzel"), ()),
+    ("pipe", (), ("hydraul", "rura", "rury", "zawor", "armatur", "sanit", "syfon"), ()),
+    ("key", (), ("okuci", "zamk", "zamek", "klodk", "wkret", "srub", "mocow"), ()),
+    ("flower", (), ("podloz", "nawoz", "ziemi", "torf", "nasion", "kwiat"), ()),
+    ("sprout", (), ("ogrod", "nawadn", "roslin", "trawnik"), ()),
+    ("box", (), ("przechow", "pojemn", "pudel", "skrzyn", "regal", "organiz"), ()),
+    ("calendar", (), ("sezon", "grill", "lato", "zima", "swiet", "rekreac"), ()),
+    ("milk", (), ("nabial", "mlek", "jogurt", "sery", "serek", "masl", "twarog", "kefir", "smietan"), ("ser",)),
+    ("wheat", (), ("pieczyw", "piek", "chleb", "bulk", "wypiek", "bagiet"), ()),
+    ("meat", (), ("wedlin", "mies", "drob", "kielbas", "szynk"), ("ryby", "ryba")),
+    ("apple", (), ("owoc", "warzyw", "swiez", "jablk", "banan", "pomidor"), ()),
+    ("droplet", (), ("nektar", "izotonik"), ("woda", "wody", "sok", "soki")),
+    ("cup", (), ("napoj", "gazow", "cola", "oran", "energet"), ()),
+    ("coffee", (), ("kawow", "herbat", "kakao", "yerb"), ("kawa", "kawy")),
+    ("cookie", (), ("slodycz", "przekask", "ciast", "czekolad", "chips", "baton", "wafel"), ()),
+    ("grain", (), ("sypk", "makaron", "kasz", "maka", "cukier", "przypraw", "zboz"), ("ryz",)),
+    ("jar", (), ("konserw", "przetwor", "dzem", "miod", "sloik", "ketchup"), ("sos", "sosy")),
+    ("snowflake", (), ("mrozon", "mroz", "chlod"), ("lod", "lody")),
+    ("sparkles", (), ("chemia", "czysto", "prani", "zmyw", "deterg", "sprzat"), ()),
+    ("heart", (), ("kosmet", "higien", "droger", "pielegn", "zdrow", "aptecz"), ()),
+    ("paw", (), ("zwierz", "zoolog", "karm", "zwirek"), ("pies", "psy", "kot", "koty")),
+)
 OPEN_ORDER_STATUSES = ("draft", "sent")
 EPSILON = 0.0005
 
@@ -398,6 +438,7 @@ def init_schema(conn: sqlite3.Connection) -> None:
         "WHERE p.supplier_id IS NOT NULL "
         "AND NOT EXISTS (SELECT 1 FROM product_suppliers ps WHERE ps.product_id = p.id)"
     )
+    sync_shop_categories(conn)
 
 
 @contextmanager
@@ -538,6 +579,144 @@ def create_shop(conn: sqlite3.Connection, code: str, name: str, kind: str, descr
     return cur.lastrowid
 
 
+def create_shop_with_register(
+    conn: sqlite3.Connection,
+    name: str,
+    kind: str = "retail",
+    description: str = "",
+    switch_to: bool = True,
+) -> int:
+    clean_name = (name or "").strip()
+    if not clean_name:
+        raise InputError("Nazwa sklepu nie może być pusta")
+    clean_kind = (kind or "retail").strip()
+    clean_desc = (description or "").strip()
+    with transaction(conn):
+        code = unique_shop_code(conn, slug(clean_name) or "shop")
+        shop_id = create_shop(conn, code, clean_name, clean_kind, clean_desc)
+        conn.execute(
+            "INSERT INTO pos_registers (shop_id, code, name, model, protocol, last_sync_at, status) "
+            "VALUES (?, 'KASA-01', 'Kasa 1', 'Uniwersalna kasa POS', 'CSV', ?, 'online')",
+            (shop_id, now_iso()),
+        )
+        if switch_to:
+            set_active_shop(conn, shop_id)
+        enqueue_event(
+            conn,
+            shop_id,
+            "shop.created",
+            f"Utworzono sklep {clean_name}",
+            {"shop_id": shop_id, "code": code, "kind": clean_kind},
+        )
+        return shop_id
+
+
+def infer_category_icon(name: str) -> str:
+    folded = fold(name or "").strip()
+    if not folded or folded == "bez kategorii":
+        return "tag"
+    toks = set(tokens(folded))
+    for icon_key, phrases, prefixes, exact_tokens in CATEGORY_ICON_RULES:
+        if any(phrase in folded for phrase in phrases):
+            return icon_key
+        if exact_tokens and (toks & set(exact_tokens)):
+            return icon_key
+        if prefixes and any(t.startswith(prefixes) for t in toks):
+            return icon_key
+    return "tag"
+
+
+def ensure_category(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    name: str,
+    icon_key: str | None = None,
+) -> int | None:
+    clean = (name or "").strip()
+    if not clean or fold(clean) == "bez kategorii":
+        return None
+    key = (icon_key or "").strip().lower() or infer_category_icon(clean)
+    conn.execute(
+        "INSERT OR IGNORE INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
+        (shop_id, clean, key, now_iso()),
+    )
+    row = conn.execute(
+        "SELECT id FROM categories WHERE shop_id = ? AND name = ?",
+        (shop_id, clean),
+    ).fetchone()
+    return int(row["id"]) if row else None
+
+
+def sync_shop_categories(conn: sqlite3.Connection, shop_id: int | None = None) -> None:
+    if shop_id is None:
+        rows = conn.execute(
+            "SELECT DISTINCT shop_id, category FROM products "
+            "WHERE TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'"
+        ).fetchall()
+    else:
+        rows = conn.execute(
+            "SELECT DISTINCT shop_id, category FROM products "
+            "WHERE shop_id = ? AND TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'",
+            (shop_id,),
+        ).fetchall()
+    for r in rows:
+        ensure_category(conn, int(r["shop_id"]), r["category"])
+
+
+def create_category(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    name: str,
+    icon_key: str | None = None,
+) -> int:
+    clean = (name or "").strip()
+    if not clean or fold(clean) == "bez kategorii":
+        raise InputError("Podaj poprawną nazwę kategorii")
+    key = (icon_key or "").strip().lower() or infer_category_icon(clean)
+    with transaction(conn):
+        get_shop(conn, shop_id)
+        try:
+            cur = conn.execute(
+                "INSERT INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
+                (shop_id, clean, key, now_iso()),
+            )
+        except sqlite3.IntegrityError as exc:
+            raise ConflictError(f"Kategoria {clean} już istnieje") from exc
+        cat_id = cur.lastrowid
+        enqueue_event(
+            conn,
+            shop_id,
+            "category.created",
+            f"Dodano kategorię {clean}",
+            {"category_id": cat_id, "name": clean, "icon_key": key},
+        )
+        return cat_id
+
+
+def delete_category(conn: sqlite3.Connection, shop_id: int, category_id: int) -> None:
+    with transaction(conn):
+        row = conn.execute(
+            "SELECT id, name FROM categories WHERE id = ? AND shop_id = ?",
+            (category_id, shop_id),
+        ).fetchone()
+        if row is None:
+            raise NotFoundError(f"Kategoria {category_id} nie istnieje")
+        cat_name = row["name"]
+        cur = conn.execute(
+            "UPDATE products SET category = 'Bez kategorii', updated_at = ? WHERE shop_id = ? AND category = ?",
+            (now_iso(), shop_id, cat_name),
+        )
+        reassigned = cur.rowcount
+        conn.execute("DELETE FROM categories WHERE id = ? AND shop_id = ?", (category_id, shop_id))
+        enqueue_event(
+            conn,
+            shop_id,
+            "category.deleted",
+            f"Usunięto kategorię {cat_name}",
+            {"category_id": category_id, "name": cat_name, "reassigned_count": reassigned},
+        )
+
+
 def unique_shop_code(conn: sqlite3.Connection, base: str) -> str:
     code = base
     n = 2
@@ -902,6 +1081,7 @@ def create_product(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
         except sqlite3.IntegrityError as exc:
             raise ConflictError(f"Produkt o SKU {data['sku']} już istnieje") from exc
         product_id = cur.lastrowid
+        ensure_category(conn, shop_id, (data.get("category") or "Bez kategorii").strip())
         purchase_price = round(float(data.get("purchase_price", 0)), 2)
         suppliers_payload = data.get("suppliers")
         if suppliers_payload is not None:
@@ -974,6 +1154,8 @@ def update_product(conn: sqlite3.Connection, shop_id: int, product_id: int, data
                 updates["ean"] = updates["ean"].strip() or None
             if "plu" in updates and updates["plu"] is not None:
                 updates["plu"] = updates["plu"].strip() or None
+            if "category" in updates and updates["category"] is not None:
+                updates["category"] = updates["category"].strip() or "Bez kategorii"
             updates["updated_at"] = now_iso()
             cols = ", ".join(f"{k} = ?" for k in updates)
             values = list(updates.values()) + [product_id, shop_id]
@@ -981,6 +1163,8 @@ def update_product(conn: sqlite3.Connection, shop_id: int, product_id: int, data
                 conn.execute(f"UPDATE products SET {cols} WHERE id = ? AND shop_id = ?", values)
             except sqlite3.IntegrityError as exc:
                 raise ConflictError("Produkt o takim SKU już istnieje") from exc
+            if "category" in updates:
+                ensure_category(conn, shop_id, updates["category"])
             if "stock_qty" in updates:
                 delta = float(updates["stock_qty"]) - float(existing["stock_qty"])
                 if abs(delta) > 1e-9:
@@ -1070,6 +1254,15 @@ def bulk_update_category(
             [cat, sub, sub, stamp, *shop_params, *clean_ids],
         )
         updated = cur.rowcount
+        affected_shops = [
+            int(r["shop_id"])
+            for r in conn.execute(
+                f"SELECT DISTINCT shop_id FROM products WHERE shop_id IN ({ph_shop}) AND id IN ({ph_prod})",
+                [*shop_params, *clean_ids],
+            ).fetchall()
+        ]
+        for sid in affected_shops:
+            ensure_category(conn, sid, cat)
         enqueue_event(
             conn,
             sids[0],
diff --git a/backend/forecast.py b/backend/forecast.py
index b571953..e9445e4 100644
--- a/backend/forecast.py
+++ b/backend/forecast.py
@@ -4,11 +4,12 @@ from dataclasses import dataclass
 from datetime import date, timedelta
 
 from . import db
-from .textutil import fmt_date, fmt_pln, fmt_qty, fold
+from .textutil import fmt_date, fmt_number, fmt_pln, fmt_qty, fold
 
 DEFAULT_LEAD_TIME_DAYS = 3
 SAFETY_DAYS = 7
 WEIGHT_7D = 0.6
+REFILL_COVER_RULE = "zapas na dostawę + bufor bezpieczeństwa, zaokrąglony do opakowania zbiorczego"
 
 PERISHABLE_SAFETY_DAYS = (
     ("pieczyw", 2),
@@ -160,6 +161,22 @@ def refill_email(shop_name: str, supplier_name: str, items: list[dict], lead_tim
     return subject, body
 
 
+def refill_reason(stock_qty: float, min_stock: float, avg_daily: float, lead_time_days: int) -> str:
+    lead_txt = "1 dzień" if lead_time_days == 1 else f"{lead_time_days} dni"
+    if stock_qty <= 0:
+        if avg_daily > 0:
+            return f"brak na stanie, sprzedaż ~{fmt_number(avg_daily, 1, trim=True)}/dzień, dostawa {lead_txt}"
+        if min_stock > 0:
+            return f"brak na stanie, minimum {fmt_number(min_stock, 1, trim=True)}"
+        return "brak na stanie"
+    if avg_daily > 0:
+        return (
+            f"stan {fmt_number(stock_qty, 1, trim=True)}, "
+            f"sprzedaż ~{fmt_number(avg_daily, 1, trim=True)}/dzień, dostawa {lead_txt}"
+        )
+    return f"stan {fmt_number(stock_qty, 1, trim=True)}, poniżej minimum {fmt_number(min_stock, 1, trim=True)}"
+
+
 def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metrics: dict[int, Metric] | None = None) -> list[dict]:
     sids = db.normalize_shop_ids(shop_ids)
     metrics = metrics if metrics is not None else shop_metrics(conn, sids)
@@ -228,6 +245,8 @@ def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metric
                 "unit": p["unit"],
                 "unit_price": float(p["purchase_price"]),
                 "days_left": m.days_left,
+                "avg_daily": m.avg_daily,
+                "reason": refill_reason(float(p["stock_qty"]), float(p["min_stock"]), m.avg_daily, m.lead_time_days),
             }
         )
 
@@ -255,6 +274,7 @@ def supplier_refills(conn: sqlite3.Connection, shop_ids: int | list[int], metric
                 "total_pln": total_pln,
                 "min_order_pln": g["min_order_pln"],
                 "below_min_order": total_pln < g["min_order_pln"],
+                "cover_rule": REFILL_COVER_RULE,
                 "items": g["items"],
             }
         )
diff --git a/backend/main.py b/backend/main.py
index d1cb3fd..7a968f1 100644
--- a/backend/main.py
+++ b/backend/main.py
@@ -14,6 +14,7 @@ from .config import DEFAULT_ENV_PATH, FRONTEND_DIR, get_settings, resolve_env_pa
 from .schemas import (
     AutoCategorizeRequest,
     BulkCategoryRequest,
+    CategoryCreate,
     ImportCommit,
     ImportPreviewText,
     InvoiceCreate,
@@ -33,6 +34,7 @@ from .schemas import (
     SampleKey,
     ScanSampleRequest,
     SettingsUpdate,
+    ShopCreate,
     ShopScope,
     ShopSwitch,
     StockPatch,
@@ -108,6 +110,21 @@ def shops(conn=Conn):
     return queries.list_shops(conn)
 
 
+@api.post("/shops", status_code=201)
+def create_shop(body: ShopCreate, request: Request, conn=Conn):
+    shop_id = db.create_shop_with_register(
+        conn,
+        name=body.name,
+        kind=body.kind,
+        description=body.description,
+        switch_to=body.switch_to,
+    )
+    _wake_outbox(request)
+    state = queries.list_shops(conn)
+    state["shop"] = queries.shop_dict(conn, shop_id)
+    return state
+
+
 @api.post("/shops/scope")
 def set_shop_scope(body: ShopScope, conn=Conn):
     with db.transaction(conn):
@@ -228,6 +245,27 @@ def delete_product(product_id: int, conn=Conn):
     return {"deleted": True, "id": product_id}
 
 
+@api.get("/categories")
+def categories(conn=Conn):
+    return queries.list_categories(conn, selected(conn))
+
+
+@api.post("/categories", status_code=201)
+def create_category(body: CategoryCreate, request: Request, conn=Conn):
+    shop_id = resolve_write_shop(conn, body.shop_id)
+    cat_id = db.create_category(conn, shop_id, body.name, body.icon_key)
+    _wake_outbox(request)
+    return {"item": queries.get_category(conn, shop_id, cat_id)}
+
+
+@api.delete("/categories/{category_id}")
+def delete_category(category_id: int, request: Request, conn=Conn):
+    shop_id = db.resolve_record_shop(conn, "categories", category_id, selected(conn), f"Kategoria {category_id} nie istnieje")
+    db.delete_category(conn, shop_id, category_id)
+    _wake_outbox(request)
+    return {"deleted": True, "id": category_id}
+
+
 @api.get("/suppliers")
 def suppliers(conn=Conn):
     return queries.list_suppliers(conn, selected(conn))
@@ -346,12 +384,31 @@ def create_pos_register(body: RegisterCreate, request: Request, conn=Conn):
     return {"item": queries.get_register(conn, shop_id, reg_id)}
 
 
+def _optional_int(value: str | None, field_name: str) -> int | None:
+    if value is None or not str(value).strip():
+        return None
+    try:
+        return int(str(value).strip())
+    except ValueError as exc:
+        raise db.InputError(f"Nieprawidłowa wartość parametru {field_name}") from exc
+
+
+@api.get("/sales/day")
+def sales_day(
+    date: str = Query(...),
+    register_id: str | None = None,
+    conn=Conn,
+):
+    return queries.sales_day_drilldown(conn, selected(conn), date, register_id=_optional_int(register_id, "register_id"))
+
+
 @api.get("/sales")
 def sales(
     days: int = Query(default=30, ge=1, le=366),
-    register_id: int | None = None,
+    register_id: str | None = None,
     payment_method: str = "",
     q: str = "",
+    day: str = "",
     page: int = Query(default=1, ge=1),
     page_size: int = Query(default=25, ge=1, le=200),
     conn=Conn,
@@ -360,9 +417,10 @@ def sales(
         conn,
         selected(conn),
         days=days,
-        register_id=register_id,
+        register_id=_optional_int(register_id, "register_id"),
         payment_method=payment_method,
         q=q,
+        day=day,
         page=page,
         page_size=page_size,
     )
@@ -520,6 +578,8 @@ def import_commit(body: ImportCommit, request: Request, conn=Conn):
         save_profile_name=body.save_profile_name,
         encoding=body.encoding,
         shop_id=body.shop_id,
+        row_overrides=body.row_overrides,
+        auto_generate_sku=body.auto_generate_sku,
     )
     _wake_outbox(request)
     return res
@@ -537,16 +597,22 @@ def get_settings_api(request: Request, conn=Conn):
 
 @api.put("/settings")
 def put_settings_api(body: SettingsUpdate, request: Request, conn=Conn):
+    payload = body.model_dump(exclude_unset=True)
+    quick_raw = str(payload.get("quick_api_key") or "").strip()
+    detected = settings_store.detect_provider_from_key(quick_raw) if quick_raw else None
     updated = settings_store.apply_settings_update(
         request.app.state.env_path,
-        body.model_dump(exclude_unset=True),
+        payload,
     )
-    return settings_store.get_settings_payload(
+    result = settings_store.get_settings_payload(
         conn,
         request.app.state.db_path,
         request.app.state.env_path,
         settings=updated,
     )
+    if detected is not None:
+        result["detected_provider"] = detected
+    return result
 
 
 @api.post("/settings/test-llm")
diff --git a/backend/normalizer.py b/backend/normalizer.py
index 364927b..3aa736f 100644
--- a/backend/normalizer.py
+++ b/backend/normalizer.py
@@ -128,6 +128,7 @@ PAYMENT_ALIASES = {
 FOOTER_WORDS = ("razem", "suma", "total", "podsumowanie", "ogolem")
 POLISH_CHARS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
 MAX_SAMPLE_ROWS = 10
+MAX_REVIEW_ITEMS = 100
 
 EPP_TOWARY_HEADERS = [
     "Typ",
@@ -587,39 +588,100 @@ def parse_variable_weight_ean(ean: str) -> tuple[str, str, float] | None:
     return plu5, plu4, round(weight_5, 3)
 
 
+@dataclass
+class CatalogNormalizeResult:
+    rows: list[dict]
+    auto_cat_count: int
+    warnings: list[str]
+    review_items: list[dict]
+    review_count: int
+    skipped_count: int
+    review_resolved_count: int
+
+
+def _is_valid_ean(ean: str | None) -> bool:
+    cleaned = (ean or "").strip()
+    if not cleaned:
+        return True
+    compact = re.sub(r"[\s-]+", "", cleaned)
+    if not compact.isdigit() or len(compact) not in (8, 13):
+        return False
+    nums = [int(c) for c in compact]
+    if len(nums) == 13:
+        total = sum(d if i % 2 == 0 else d * 3 for i, d in enumerate(nums[:12]))
+    else:
+        total = sum(d * 3 if i % 2 == 0 else d for i, d in enumerate(nums[:7]))
+    return nums[-1] == (10 - (total % 10)) % 10
+
+
+def _is_ambiguous_name(name: str) -> bool:
+    cleaned = (name or "").strip()
+    if not cleaned:
+        return False
+    letters = sum(1 for ch in cleaned if ch.isalpha())
+    digits = sum(1 for ch in cleaned if ch.isdigit())
+    if letters < 3:
+        return True
+    if digits > 0 and digits > letters:
+        return True
+    words = [w for w in re.split(r"[\s/_-]+", cleaned) if w]
+    alpha_words = [w for w in words if w.isalpha() and len(w) >= 3]
+    return not alpha_words
+
+
+def _effective_override(row_overrides: dict | None, idx: int) -> dict | None:
+    if not row_overrides:
+        return None
+    ov = row_overrides.get(str(idx))
+    if ov is None:
+        ov = row_overrides.get(idx)
+    if not isinstance(ov, dict) or not ov:
+        return None
+    if ov.get("skip"):
+        return ov
+    for key in ("name", "sku", "ean", "category", "sell_price", "purchase_price", "stock_qty", "unit"):
+        val = ov.get(key)
+        if val is not None and str(val).strip() != "":
+            return ov
+    return None
+
+
 def _normalize_catalog_rows(
     rows: list[dict],
     mapping: dict[str, str],
     rules: list[dict],
     shop_index: dict,
-) -> tuple[list[dict], int, list[str]]:
+    row_overrides: dict[str, dict] | None = None,
+    auto_generate_sku: bool = True,
+) -> CatalogNormalizeResult:
     normalized: list[dict] = []
     warnings: list[str] = []
+    review_items: list[dict] = []
+    review_count = 0
     auto_cat_count = 0
     seen_skus: set[str] = set()
-    skipped = 0
+    skipped_no_name = 0
+    skipped_no_sku = 0
+    skipped_by_user = 0
+    review_resolved_count = 0
+    auto_sku_seq = 0
 
     for idx, row in enumerate(rows, start=1):
         def get_field(f: str):
             col = mapping.get(f)
             return row.get(col) if col else None
 
+        ov = _effective_override(row_overrides, idx)
+        if ov is not None:
+            review_resolved_count += 1
+            if ov.get("skip"):
+                skipped_by_user += 1
+                continue
+
         name = str(get_field("name") or "").strip()
-        if not name:
-            skipped += 1
-            continue
         sku = _clean_code(get_field("sku"))
-        ean = _clean_code(get_field("ean")) or None
+        ean_str = _clean_code(get_field("ean"))
         plu = _clean_code(get_field("plu")) or None
-        if not sku:
-            sku = ean or f"IMP-{idx:04d}"
-        base_sku = sku
-        suffix = 2
-        while sku in seen_skus:
-            sku = f"{base_sku}-{suffix}"
-            suffix += 1
-        seen_skus.add(sku)
-
         brand = str(get_field("brand") or "").strip()
         manufacturer = str(get_field("manufacturer") or "").strip()
         variant_size = str(get_field("variant_size") or "").strip()
@@ -627,29 +689,125 @@ def _normalize_catalog_rows(
         pack_size = max(1, int(round(pack_raw))) if pack_raw and pack_raw >= 1 else 1
         raw_cat = str(get_field("category") or "").strip()
         raw_sub = str(get_field("subcategory") or "").strip()
-
-        cat_res = categorizer.categorize_text(
-            name,
-            brand=brand,
-            manufacturer=manufacturer,
-            raw_category=raw_cat,
-            rules=rules,
-            shop_index=shop_index,
-        )
-        final_cat = cat_res.category
-        final_sub = raw_sub or cat_res.subcategory
-        if cat_res.method in ("rules", "taxonomy", "similarity") and (
-            categorizer.is_uncategorized(raw_cat) or fold(raw_cat) != fold(final_cat)
-        ):
-            auto_cat_count += 1
-
-        unit = _clean_unit(get_field("unit"))
-        stock_qty = max(0.0, round(float(parse_number(get_field("stock_qty")) or 0.0), 3))
-        min_stock = max(0.0, round(float(parse_number(get_field("min_stock")) or 0.0), 3))
-        purchase_price = max(0.0, round(float(parse_number(get_field("purchase_price")) or 0.0), 2))
-        sell_price = max(0.0, round(float(parse_number(get_field("sell_price")) or 0.0), 2))
+        unit_raw = get_field("unit")
+        raw_stock = parse_number(get_field("stock_qty"))
+        raw_min_stock = parse_number(get_field("min_stock"))
+        raw_purchase = parse_number(get_field("purchase_price"))
+        raw_sell = parse_number(get_field("sell_price"))
         vat_rate = _clean_vat(get_field("vat_rate"))
         supplier_name = str(get_field("supplier_name") or "").strip()
+        cat_override = ""
+
+        if ov is not None:
+            if ov.get("name") is not None and str(ov["name"]).strip():
+                name = str(ov["name"]).strip()
+            if ov.get("sku") is not None and str(ov["sku"]).strip():
+                sku = _clean_code(ov["sku"])
+            if ov.get("ean") is not None:
+                ean_str = _clean_code(ov["ean"])
+            if ov.get("category") is not None and str(ov["category"]).strip():
+                cat_override = str(ov["category"]).strip()
+            if ov.get("unit") is not None and str(ov["unit"]).strip():
+                unit_raw = ov["unit"]
+            if "sell_price" in ov and ov["sell_price"] is not None and str(ov["sell_price"]).strip() != "":
+                parsed_sell = parse_number(ov["sell_price"])
+                if parsed_sell is not None:
+                    raw_sell = parsed_sell
+            if "purchase_price" in ov and ov["purchase_price"] is not None and str(ov["purchase_price"]).strip() != "":
+                parsed_buy = parse_number(ov["purchase_price"])
+                if parsed_buy is not None:
+                    raw_purchase = parsed_buy
+            if "stock_qty" in ov and ov["stock_qty"] is not None and str(ov["stock_qty"]).strip() != "":
+                parsed_stock = parse_number(ov["stock_qty"])
+                if parsed_stock is not None:
+                    raw_stock = parsed_stock
+
+        if cat_override:
+            final_cat = cat_override
+            final_sub = raw_sub
+        else:
+            cat_res = categorizer.categorize_text(
+                name,
+                brand=brand,
+                manufacturer=manufacturer,
+                raw_category=raw_cat,
+                rules=rules,
+                shop_index=shop_index,
+            )
+            final_cat = cat_res.category
+            final_sub = raw_sub or cat_res.subcategory
+            if name and cat_res.method in ("rules", "taxonomy", "similarity") and (
+                categorizer.is_uncategorized(raw_cat) or fold(raw_cat) != fold(final_cat)
+            ):
+                auto_cat_count += 1
+
+        unit = _clean_unit(unit_raw)
+        stock_qty = max(0.0, round(float(raw_stock), 3)) if raw_stock is not None else 0.0
+        min_stock = max(0.0, round(float(raw_min_stock), 3)) if raw_min_stock is not None else 0.0
+        purchase_price = max(0.0, round(float(raw_purchase), 2)) if raw_purchase is not None else 0.0
+        sell_price = max(0.0, round(float(raw_sell), 2)) if raw_sell is not None else 0.0
+
+        issues: list[str] = []
+        if not name:
+            issues.append("missing_name")
+        elif _is_ambiguous_name(name):
+            issues.append("ambiguous_name")
+        if not sku and not ean_str:
+            issues.append("missing_sku")
+        if categorizer.is_uncategorized(final_cat):
+            issues.append("unknown_category")
+        if raw_sell is None or raw_sell <= 0:
+            issues.append("missing_price")
+        if raw_stock is not None and raw_stock < 0:
+            issues.append("negative_stock")
+        if ean_str and not _is_valid_ean(ean_str):
+            issues.append("invalid_ean")
+
+        if issues:
+            review_count += 1
+            suggested_sku = ""
+            if "missing_sku" in issues:
+                auto_sku_seq += 1
+                suggested_sku = f"AUTO-{auto_sku_seq:04d}"
+            suggested_category = "" if categorizer.is_uncategorized(final_cat) else final_cat
+            if len(review_items) < MAX_REVIEW_ITEMS:
+                review_items.append(
+                    {
+                        "row_index": idx,
+                        "raw_name": name,
+                        "sku": sku,
+                        "ean": ean_str,
+                        "category": final_cat,
+                        "stock_qty": stock_qty if raw_stock is not None else None,
+                        "sell_price": round(float(raw_sell), 2) if raw_sell is not None else None,
+                        "purchase_price": round(float(raw_purchase), 2) if raw_purchase is not None else None,
+                        "unit": unit,
+                        "issues": issues,
+                        "suggested_sku": suggested_sku,
+                        "suggested_category": suggested_category,
+                    }
+                )
+
+        if not name:
+            skipped_no_name += 1
+            continue
+
+        ean = ean_str or None
+        if not sku:
+            if ean:
+                sku = ean
+            elif auto_generate_sku:
+                sku = f"IMP-{idx:05d}"
+            else:
+                skipped_no_sku += 1
+                continue
+
+        base_sku = sku
+        suffix = 2
+        while sku in seen_skus:
+            sku = f"{base_sku}-{suffix}"
+            suffix += 1
+        seen_skus.add(sku)
 
         normalized.append(
             {
@@ -673,9 +831,23 @@ def _normalize_catalog_rows(
                 "supplier_name": supplier_name,
             }
         )
-    if skipped:
-        warnings.append(f"Pominięto {skipped} {plural(skipped, 'wiersz', 'wiersze', 'wierszy')} bez nazwy produktu")
-    return normalized, auto_cat_count, warnings
+
+    if skipped_no_name:
+        warnings.append(f"Pominięto {skipped_no_name} {plural(skipped_no_name, 'wiersz', 'wiersze', 'wierszy')} bez nazwy produktu")
+    if skipped_no_sku:
+        warnings.append(f"Pominięto {skipped_no_sku} {plural(skipped_no_sku, 'wiersz', 'wiersze', 'wierszy')} bez SKU i kodu EAN")
+    if skipped_by_user:
+        warnings.append(f"Pominięto ręcznie {skipped_by_user} {plural(skipped_by_user, 'wiersz', 'wiersze', 'wierszy')}")
+
+    return CatalogNormalizeResult(
+        rows=normalized,
+        auto_cat_count=auto_cat_count,
+        warnings=warnings,
+        review_items=review_items,
+        review_count=review_count,
+        skipped_count=skipped_no_name + skipped_no_sku + skipped_by_user,
+        review_resolved_count=review_resolved_count,
+    )
 
 
 def _normalize_pos_rows(rows: list[dict], mapping: dict[str, str]) -> tuple[list[dict], list[str]]:
@@ -759,13 +931,19 @@ def preview(
     shop_id = db.active_shop_id(conn)
     warnings = list(parsed.warnings)
     auto_cat_count = 0
+    review_items: list[dict] = []
+    review_count = 0
 
     if parsed.import_kind == "catalog":
         mapping, confidence = suggest_catalog_mapping(parsed.headers, parsed.rows)
         rules = categorizer.load_shop_rules(conn, shop_id)
         shop_index = categorizer.build_shop_token_index(conn, shop_id)
-        normalized, auto_cat_count, norm_warnings = _normalize_catalog_rows(parsed.rows, mapping, rules, shop_index)
-        warnings.extend(norm_warnings)
+        norm = _normalize_catalog_rows(parsed.rows, mapping, rules, shop_index)
+        normalized = norm.rows
+        auto_cat_count = norm.auto_cat_count
+        review_items = norm.review_items
+        review_count = norm.review_count
+        warnings.extend(norm.warnings)
     elif parsed.import_kind == "pos_sales":
         mapping, confidence = suggest_pos_mapping(parsed.headers)
         normalized, norm_warnings = _normalize_pos_rows(parsed.rows, mapping)
@@ -788,6 +966,8 @@ def preview(
         "sample_rows": parsed.rows[:MAX_SAMPLE_ROWS],
         "normalized_rows": normalized[:MAX_SAMPLE_ROWS],
         "row_count": len(normalized),
+        "review_items": review_items,
+        "review_count": review_count,
         "warnings": warnings,
         "raw_text": raw_text,
         "filename": filename,
@@ -888,6 +1068,8 @@ def _commit_catalog(
     save_profile_name: str | None,
     encoding: str | None,
     target_shop_id: int | None = None,
+    row_overrides: dict[str, dict] | None = None,
+    auto_generate_sku: bool = True,
 ) -> dict:
     if mode == "new_shop":
         name = (shop_name or "Nowy sklep").strip()
@@ -903,12 +1085,21 @@ def _commit_catalog(
 
     rules = categorizer.load_shop_rules(conn, shop_id)
     shop_index = categorizer.build_shop_token_index(conn, shop_id)
-    normalized, auto_cat_count, norm_warnings = _normalize_catalog_rows(parsed.rows, mapping, rules, shop_index)
-    warnings = list(parsed.warnings) + norm_warnings
+    norm = _normalize_catalog_rows(
+        parsed.rows,
+        mapping,
+        rules,
+        shop_index,
+        row_overrides=row_overrides,
+        auto_generate_sku=auto_generate_sku,
+    )
+    normalized = norm.rows
+    auto_cat_count = norm.auto_cat_count
+    warnings = list(parsed.warnings) + norm.warnings
 
     imported = 0
     updated = 0
-    skipped = len(parsed.rows) - len(normalized)
+    skipped = norm.skipped_count
     stamp = db.now_iso()
 
     with db.transaction(conn):
@@ -1014,6 +1205,9 @@ def _commit_catalog(
                     db.log_movement(conn, shop_id, pid, item["stock_qty"], "Import katalogu", "import", None, stamp)
                 imported += 1
 
+        for cat_name in sorted({it["category"] for it in normalized if it.get("category")}):
+            db.ensure_category(conn, shop_id, cat_name)
+
         db.enqueue_event(
             conn,
             shop_id,
@@ -1028,6 +1222,7 @@ def _commit_catalog(
         "updated_count": updated,
         "skipped_count": max(0, skipped),
         "auto_categorized_count": auto_cat_count,
+        "review_resolved_count": norm.review_resolved_count,
         "warnings": warnings,
         "shop_id": shop_id,
     }
@@ -1245,6 +1440,8 @@ def commit(
     save_profile_name: str | None = None,
     encoding: str | None = None,
     shop_id: int | None = None,
+    row_overrides: dict[str, dict] | None = None,
+    auto_generate_sku: bool = True,
 ) -> dict:
     parsed = parse_source(raw_text, filename=filename, delimiter=delimiter)
     kind = import_kind or parsed.import_kind
@@ -1254,4 +1451,15 @@ def commit(
         use_map = mapping or suggest_pos_mapping(parsed.headers)[0]
         return _commit_pos_sales(conn, parsed, use_map, register_id, save_profile_name, encoding, target_shop_id=shop_id)
     use_map = mapping or suggest_catalog_mapping(parsed.headers, parsed.rows)[0]
-    return _commit_catalog(conn, parsed, use_map, mode, shop_name, save_profile_name, encoding, target_shop_id=shop_id)
+    return _commit_catalog(
+        conn,
+        parsed,
+        use_map,
+        mode,
+        shop_name,
+        save_profile_name,
+        encoding,
+        target_shop_id=shop_id,
+        row_overrides=row_overrides,
+        auto_generate_sku=auto_generate_sku,
+    )
diff --git a/backend/queries.py b/backend/queries.py
index 7ff0c0b..c700049 100644
--- a/backend/queries.py
+++ b/backend/queries.py
@@ -2,7 +2,7 @@ import json
 import math
 import re
 import sqlite3
-from datetime import timedelta
+from datetime import date, timedelta
 
 from . import db, forecast, outbox
 from .textutil import fold
@@ -305,11 +305,37 @@ def list_products(
         f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category ORDER BY category ASC",
         sids,
     ).fetchall()
-    categories = [r["category"] for r in cat_rows]
-    category_counts = [
-        {"category": r["category"], "count": int(r["cnt"]), "low_count": int(r["low_cnt"] or 0), "out_count": int(r["out_cnt"] or 0)}
+    stats_by_cat = {
+        r["category"]: (int(r["cnt"] or 0), int(r["low_cnt"] or 0), int(r["out_cnt"] or 0))
         for r in cat_rows
-    ]
+    }
+    cat_table_rows = conn.execute(
+        f"SELECT name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
+        sids,
+    ).fetchall()
+    icon_by_cat: dict[str, str] = {}
+    for r in cat_table_rows:
+        if r["name"] not in icon_by_cat:
+            icon_by_cat[r["name"]] = r["icon_key"] or db.infer_category_icon(r["name"])
+
+    all_cat_names = sorted(set(stats_by_cat.keys()) | set(icon_by_cat.keys()))
+    categories = list(all_cat_names)
+    category_counts = []
+    category_meta = []
+    for name in all_cat_names:
+        cnt, low_cnt, out_cnt = stats_by_cat.get(name, (0, 0, 0))
+        category_counts.append(
+            {"category": name, "count": cnt, "low_count": low_cnt, "out_count": out_cnt}
+        )
+        category_meta.append(
+            {
+                "name": name,
+                "icon_key": icon_by_cat.get(name) or db.infer_category_icon(name),
+                "count": cnt,
+                "low_count": low_cnt,
+                "out_count": out_cnt,
+            }
+        )
     uncat_count = sum(c["count"] for c in category_counts if fold(c["category"]) in ("", "bez kategorii"))
 
     brand_rows = conn.execute(
@@ -327,10 +353,77 @@ def list_products(
         "categories": categories,
         "brands": brands,
         "category_counts": category_counts,
+        "category_meta": category_meta,
         "uncategorized_count": uncat_count,
     }
 
 
+def list_categories(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
+    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
+    cat_rows = conn.execute(
+        f"SELECT id, shop_id, name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
+        sids,
+    ).fetchall()
+    prod_rows = conn.execute(
+        f"SELECT category, COUNT(*) AS product_count, "
+        f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_count, "
+        f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count "
+        f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category",
+        sids,
+    ).fetchall()
+    stats = {
+        r["category"]: (
+            int(r["product_count"] or 0),
+            int(r["low_count"] or 0),
+            int(r["out_count"] or 0),
+        )
+        for r in prod_rows
+    }
+    merged: dict[str, dict] = {}
+    for r in cat_rows:
+        name = r["name"]
+        if name in merged:
+            continue
+        cnt, low_cnt, out_cnt = stats.get(name, (0, 0, 0))
+        merged[name] = {
+            "id": int(r["id"]),
+            "shop_id": int(r["shop_id"]),
+            "name": name,
+            "icon_key": r["icon_key"] or db.infer_category_icon(name),
+            "product_count": cnt,
+            "low_count": low_cnt,
+            "out_count": out_cnt,
+        }
+    items = sorted(merged.valu
[... ucięto 36250 znaków z powodu rozmiaru ...]
```

</details>

**Polecenie** (2026-12-14 11:14:38, kod wyjścia: 1)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n \"def (sales_day_drilldown|list_sales|parse|preview|commit|_parse_env|apply_settings|detect_provider|list_categories|create_shop)|row_overrides|auto_generate_sku|header_row|row_index|quick_api_key|class (ShopCreate|CategoryCreate|ImportCommit|SettingsUpdate)\" backend; rg -n \"api\\.(post|get|put|delete)\\('/api/(shops|categories|sales/day|sales|settings|import/commit|orders)|/api/(shops|categories|sales/day|sales\\?|settings|import/commit|orders)\" frontend/js"
```

<details><summary>Wynik</summary>

```
backend\textutil.py:80:def parse_number(value) -> float | None:
backend\settings_store.py:20:def detect_provider_from_key(raw: str) -> dict:
backend\settings_store.py:166:def apply_settings_update(env_path: Path, payload: dict) -> Settings:
backend\settings_store.py:186:    quick_raw = str(payload.get("quick_api_key") or "").strip()
backend\schemas.py:23:class ShopCreate(BaseModel):
backend\schemas.py:38:class CategoryCreate(BaseModel):
backend\schemas.py:302:class ImportCommit(BaseModel):
backend\schemas.py:314:    row_overrides: dict[str, dict] = Field(default_factory=dict)
backend\schemas.py:315:    auto_generate_sku: bool = True
backend\schemas.py:326:class SettingsUpdate(BaseModel):
backend\schemas.py:337:    quick_api_key: str | None = Field(default=None, max_length=512)
backend\main.py:114:def create_shop(body: ShopCreate, request: Request, conn=Conn):
backend\main.py:581:        row_overrides=body.row_overrides,
backend\main.py:582:        auto_generate_sku=body.auto_generate_sku,
backend\main.py:601:    quick_raw = str(payload.get("quick_api_key") or "").strip()
backend\queries.py:361:def list_categories(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
backend\queries.py:478:def list_sales_reps(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
backend\queries.py:790:def sales_day_drilldown(
backend\queries.py:867:def list_sales(
backend\normalizer.py:238:def parse_jpk_mag(text: str) -> ParsedSource:
backend\normalizer.py:334:def parse_epp(text: str) -> ParsedSource:
backend\normalizer.py:367:def parse_csv(text: str, delimiter: str | None = None) -> ParsedSource:
backend\normalizer.py:428:def parse_json(text: str) -> ParsedSource:
backend\normalizer.py:464:def parse_source(text: str, filename: str = "", delimiter: str | None = None) -> ParsedSource:
backend\normalizer.py:578:def parse_variable_weight_ean(ean: str) -> tuple[str, str, float] | None:
backend\normalizer.py:632:def _effective_override(row_overrides: dict | None, idx: int) -> dict | None:
backend\normalizer.py:633:    if not row_overrides:
backend\normalizer.py:635:    ov = row_overrides.get(str(idx))
backend\normalizer.py:637:        ov = row_overrides.get(idx)
backend\normalizer.py:654:    row_overrides: dict[str, dict] | None = None,
backend\normalizer.py:655:    auto_generate_sku: bool = True,
backend\normalizer.py:674:        ov = _effective_override(row_overrides, idx)
backend\normalizer.py:776:                        "row_index": idx,
backend\normalizer.py:799:            elif auto_generate_sku:
backend\normalizer.py:923:def preview(
backend\normalizer.py:1071:    row_overrides: dict[str, dict] | None = None,
backend\normalizer.py:1072:    auto_generate_sku: bool = True,
backend\normalizer.py:1093:        row_overrides=row_overrides,
backend\normalizer.py:1094:        auto_generate_sku=auto_generate_sku,
backend\normalizer.py:1430:def commit(
backend\normalizer.py:1443:    row_overrides: dict[str, dict] | None = None,
backend\normalizer.py:1444:    auto_generate_sku: bool = True,
backend\normalizer.py:1463:        row_overrides=row_overrides,
backend\normalizer.py:1464:        auto_generate_sku=auto_generate_sku,
backend\db.py:574:def create_shop(conn: sqlite3.Connection, code: str, name: str, kind: str, description: str = "") -> int:
backend\db.py:582:def create_shop_with_register(
```

</details>

**Polecenie** (2026-12-14 11:14:42, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'Get-Content backend/normalizer.py | Select-Object -Skip 360 -First 55; Get-Content backend/normalizer.py | Select-Object -Skip 620 -First 245; Get-Content backend/queries.py | Select-Object -Skip 780 -First 150; Get-Content backend/settings_store.py | Select-Object -First 250; Get-Content backend/schemas.py | Select-Object -First 55; Get-Content backend/schemas.py | Select-Object -Skip 298 -First 45'
```

<details><summary>Wynik</summary>

```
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
        warnings.append(f"PominiÄ™to {header_index} {plural(header_index, 'wiersz', 'wiersze', 'wierszy')} nad tabelÄ…")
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
        warnings.append(f"PominiÄ™to {footers} {plural(footers, 'wiersz', 'wiersze', 'wierszy')} podsumowania")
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
        if not sku:
            if ean:
                sku = ean
            elif auto_generate_sku:
                sku = f"IMP-{idx:05d}"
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
        warnings.append(f"PominiÄ™to {skipped_no_name} {plural(skipped_no_name, 'wiersz', 'wiersze', 'wierszy')} bez nazwy produktu")
    if skipped_no_sku:
        warnings.append(f"PominiÄ™to {skipped_no_sku} {plural(skipped_no_sku, 'wiersz', 'wiersze', 'wierszy')} bez SKU i kodu EAN")
    if skipped_by_user:
        warnings.append(f"PominiÄ™to rÄ™cznie {skipped_by_user} {plural(skipped_by_user, 'wiersz', 'wiersze', 'wierszy')}")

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
    clean = (raw or "").strip()
    if len(clean) != 10:
        raise db.InputError("NieprawidÅ‚owy format daty (oczekiwano YYYY-MM-DD)")
    try:
        return date.fromisoformat(clean)
    except ValueError as exc:
        raise db.InputError("NieprawidÅ‚owy format daty (oczekiwano YYYY-MM-DD)") from exc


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
        f"SELECT COUNT(DISTINCT s.id) AS cnt, COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln "
        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE {where_sql}",
        params,
    ).fetchone()
    total = int(summary_row["cnt"] or 0)
    total_pln = round(float(summary_row["total_pln"] or 0.0), 2)
    avg_basket = round(total_pln / total, 2) if total > 0 else 0.0

    day_rows = conn.execute(
        f"SELECT SUBSTR(s.sold_at, 1, 10) AS day, "
        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln, "
        f"COALESCE(SUM(si.qty), 0) AS units "
import os
import re
import sqlite3
from pathlib import Path

from . import llm_providers, outbox
from .config import ROOT_DIR, Settings, get_settings

PROVIDER_KEY_ENV: dict[str, str] = {
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "custom": "CUSTOM_LLM_API_KEY",
}

_ENV_LINE_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
_KNOWN_PREFIXES = ("sk-proj-", "sk-ant-", "sk-or-")


def detect_provider_from_key(raw: str) -> dict:
    value = (raw or "").strip()
    lower = value.lower()
    if lower.startswith("sk-ant-"):
        return {
            "provider": "anthropic",
            "base_url": "",
            "default_model": "claude-haiku-4-5",
            "label": "Anthropic Claude",
        }
    if value.startswith("AIza"):
        return {
            "provider": "gemini",
            "base_url": "",
            "default_model": "gemini-2.5-flash",
            "label": "Google Gemini",
        }
    if lower.startswith("sk-or-"):
        return {
            "provider": "custom",
            "base_url": "https://openrouter.ai/api/v1",
            "default_model": "google/gemini-2.5-flash",
            "label": "OpenRouter",
        }
    if lower.startswith("xai-"):
        return {
            "provider": "custom",
            "base_url": "https://api.x.ai/v1",
            "default_model": "grok-3-mini",
            "label": "xAI / Grok",
        }
    if lower.startswith("gsk_"):
        return {
            "provider": "custom",
            "base_url": "https://api.groq.com/openai/v1",
            "default_model": "llama-3.3-70b-versatile",
            "label": "Groq",
        }
    if lower.startswith("sk-"):
        return {
            "provider": "openai",
            "base_url": "",
            "default_model": "gpt-6-luna",
            "label": "OpenAI",
        }
    if lower.startswith("http://") or lower.startswith("https://"):
        return {
            "provider": "custom",
            "base_url": value,
            "default_model": "llama3.2-vision",
            "label": "WÅ‚asny endpoint / Ollama",
        }
    return {
        "provider": "custom",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "",
        "label": "WÅ‚asny klucz",
    }


def mask_key(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 6:
        return "*" * len(cleaned)
    if len(cleaned) <= 10:
        return f"{cleaned[:2]}...{cleaned[-2:]}"
    for prefix in _KNOWN_PREFIXES:
        if cleaned.startswith(prefix) and len(cleaned) >= len(prefix) + 6:
            return f"{cleaned[:len(prefix)]}...{cleaned[-4:]}"
    return f"{cleaned[:4]}...{cleaned[-4:]}"


def _format_env_value(value: str) -> str:
    sanitized = value.replace("\r", "").replace("\n", "").strip()
    if not sanitized:
        return ""
    if any(ch in sanitized for ch in (" ", "\t", "#", '"', "'")):
        escaped = sanitized.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return sanitized


def update_env_file(
    env_path: Path,
    updates: dict[str, str],
    clear_keys: list[str] | set[str] | None = None,
) -> None:
    keys_to_delete: set[str] = set()
    for item in clear_keys or ():
        name = str(item).strip()
        if not name:
            continue
        mapped = PROVIDER_KEY_ENV.get(name.lower())
        if mapped:
            keys_to_delete.add(mapped)
        else:
            keys_to_delete.add(name)

    clean_updates: dict[str, str] = {}
    for k, v in updates.items():
        if v is None:
            keys_to_delete.add(k)
        else:
            clean_updates[k] = str(v).replace("\r", "").replace("\n", "").strip()
            keys_to_delete.discard(k)

    existing_lines: list[str] = []
    if env_path.is_file():
        existing_lines = env_path.read_text(encoding="utf-8").splitlines()

    written_keys: set[str] = set()
    out_lines: list[str] = []
    for line in existing_lines:
        match = _ENV_LINE_RE.match(line)
        if not match:
            out_lines.append(line)
            continue
        key = match.group(1)
        if key in keys_to_delete:
            continue
        if key in clean_updates:
            if key not in written_keys:
                out_lines.append(f"{key}={_format_env_value(clean_updates[key])}")
                written_keys.add(key)
            continue
        out_lines.append(line)

    for key, val in clean_updates.items():
        if key not in written_keys:
            out_lines.append(f"{key}={_format_env_value(val)}")
            written_keys.add(key)

    env_path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(out_lines)
    if content and not content.endswith("\n"):
        content += "\n"
    env_path.write_text(content, encoding="utf-8")

    for key in keys_to_delete:
        os.environ.pop(key, None)
    for key, val in clean_updates.items():
        os.environ[key] = val


def apply_settings_update(env_path: Path, payload: dict) -> Settings:
    updates: dict[str, str] = {}
    clear_env_keys: set[str] = set()

    raw_clear = payload.get("clear_keys") or []
    legacy_base = os.environ.get("LLM_BASE_URL", "").strip().lower()
    legacy_is_openai = not legacy_base or "api.openai.com" in legacy_base

    for item in raw_clear:
        prov = str(item).strip().lower()
        if prov in PROVIDER_KEY_ENV:
            clear_env_keys.add(PROVIDER_KEY_ENV[prov])
            if prov == "openai" and legacy_is_openai:
                clear_env_keys.add("LLM_API_KEY")
            elif prov == "custom" and not legacy_is_openai:
                clear_env_keys.add("LLM_API_KEY")

    if payload.get("llm_provider") is not None:
        updates["LLM_PROVIDER"] = str(payload["llm_provider"]).strip().lower()

    quick_raw = str(payload.get("quick_api_key") or "").strip()
    if quick_raw:
        detected = detect_provider_from_key(quick_raw)
        prov = detected["provider"]
        quick_model = str(payload.get("quick_model") or "").strip()
        quick_base_url = str(payload.get("quick_base_url") or "").strip()
        is_url = quick_raw.lower().startswith(("http://", "https://"))

        if prov == "gemini":
            updates["GEMINI_API_KEY"] = quick_raw
            clear_env_keys.discard("GEMINI_API_KEY")
            updates["GEMINI_MODEL"] = quick_model or detected["default_model"]
        elif prov == "anthropic":
            updates["ANTHROPIC_API_KEY"] = quick_raw
            clear_env_keys.discard("ANTHROPIC_API_KEY")
            updates["ANTHROPIC_MODEL"] = quick_model or detected["default_model"]
        elif prov == "openai":
            updates["OPENAI_API_KEY"] = quick_raw
            clear_env_keys.discard("OPENAI_API_KEY")
            updates["OPENAI_MODEL"] = quick_model or detected["default_model"]
        else:
            if is_url:
                clear_env_keys.add("CUSTOM_LLM_API_KEY")
            else:
                updates["CUSTOM_LLM_API_KEY"] = quick_raw
                clear_env_keys.discard("CUSTOM_LLM_API_KEY")
            updates["CUSTOM_LLM_BASE_URL"] = quick_base_url or detected["base_url"]
            updates["CUSTOM_LLM_MODEL"] = quick_model or detected["default_model"]

        if payload.get("llm_provider") is None and get_settings().llm_provider == "none":
            updates["LLM_PROVIDER"] = "auto"

    key_field_map = (
        ("gemini_api_key", "GEMINI_API_KEY"),
        ("anthropic_api_key", "ANTHROPIC_API_KEY"),
        ("openai_api_key", "OPENAI_API_KEY"),
        ("custom_llm_api_key", "CUSTOM_LLM_API_KEY"),
    )
    for field_name, env_name in key_field_map:
        raw_val = payload.get(field_name)
        if raw_val is not None and str(raw_val).strip():
            updates[env_name] = str(raw_val).strip()
            clear_env_keys.discard(env_name)

    text_field_map = (
        ("gemini_model", "GEMINI_MODEL", False),
        ("anthropic_model", "ANTHROPIC_MODEL", False),
        ("openai_model", "OPENAI_MODEL", False),
        ("custom_llm_base_url", "CUSTOM_LLM_BASE_URL", False),
        ("custom_llm_model", "CUSTOM_LLM_MODEL", True),
    )
    for field_name, env_name, allow_empty in text_field_map:
        raw_val = payload.get(field_name)
        if raw_val is None:
            continue
        cleaned = str(raw_val).strip()
        if cleaned or allow_empty:
            updates[env_name] = cleaned

    if updates or clear_env_keys:
        update_env_file(env_path, updates, clear_env_keys)

    return get_settings()


from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

OrderStatus = Literal["draft", "sent", "received", "cancelled"]
OrderOrigin = Literal["refill", "manual", "customer", "import"]
InvoiceStatus = Literal["paid", "unpaid", "overdue", "refunded"]
InvoiceDocType = Literal["purchase", "sale", "return"]
PaymentMethod = Literal["card", "cash", "blik", "transfer"]
ImportKind = Literal["catalog", "pos_sales", "jpk_mag"]


ShopKind = Literal["grocery_small", "home_medium", "retail", "custom"]


def _iso_date(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return date.fromisoformat(str(value)[:10]).isoformat()


class ShopCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    kind: ShopKind = "retail"
    description: str = Field(default="", max_length=1000)
    switch_to: bool = True

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Nazwa sklepu nie moÅ¼e byÄ‡ pusta")
        return value


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    icon_key: str | None = Field(default=None, max_length=40)
    shop_id: int | None = None

    @field_validator("name")
    @classmethod
    def strip_cat_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Nazwa kategorii nie moÅ¼e byÄ‡ pusta")
        return value


class ShopSwitch(BaseModel):
    shop_id: int


    delimiter: str | None = None


class ImportCommit(BaseModel):
    shop_id: int | None = None
    raw_text: str = Field(min_length=1)
    filename: str = "import.csv"
    import_kind: ImportKind | None = None
    mapping: dict[str, str] | None = None
    delimiter: str | None = None
    encoding: str | None = None
    shop_name: str | None = Field(default=None, max_length=200)
    mode: Literal["merge", "new_shop"] = "merge"
    register_id: int | None = None
    save_profile_name: str | None = Field(default=None, max_length=100)
    row_overrides: dict[str, dict] = Field(default_factory=dict)
    auto_generate_sku: bool = True


class SampleKey(BaseModel):
    key: str


LlmProviderChoice = Literal["none", "auto", "gemini", "anthropic", "openai", "custom"]
LlmKeyProvider = Literal["gemini", "anthropic", "openai", "custom"]


class SettingsUpdate(BaseModel):
    llm_provider: LlmProviderChoice | None = None
    gemini_api_key: str | None = Field(default=None, max_length=512)
    gemini_model: str | None = Field(default=None, max_length=128)
    anthropic_api_key: str | None = Field(default=None, max_length=512)
    anthropic_model: str | None = Field(default=None, max_length=128)
    openai_api_key: str | None = Field(default=None, max_length=512)
    openai_model: str | None = Field(default=None, max_length=128)
    custom_llm_api_key: str | None = Field(default=None, max_length=512)
    custom_llm_base_url: str | None = Field(default=None, max_length=512)
    custom_llm_model: str | None = Field(default=None, max_length=128)
    quick_api_key: str | None = Field(default=None, max_length=512)
    quick_model: str | None = Field(default=None, max_length=128)
    quick_base_url: str | None = Field(default=None, max_length=512)
    clear_keys: list[LlmKeyProvider] = Field(default_factory=list)


class TestLlmRequest(BaseModel):
```

</details>

**Polecenie** (2026-12-14 11:14:49, kod wyjścia: 1)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content backend/normalizer.py | Select-Object -Skip 1430 -First 180; rg -n \"def _parse_iso_day|def list_sales|day_rows|register_id\" backend/queries.py | Select-Object -Last 25; rg -n \"delete_category|create_category|create_shop_with_register|resolve_write_shop|def delete_shop|def set_active_shop\" backend/db.py backend/main.py; rg -n \"fetch\\(|api\\(\" frontend/js/views/{ustawienia,import,sprzedaz,zamowienia}.js frontend/js/modals.js frontend/js/api.js"
```

<details><summary>Wynik</summary>

```
At line:2 char:385
+ ... main.py; rg -n "fetch\(|api\(" frontend/js/views/{ustawienia,import,s ...
+                                                                 ~
Missing argument in parameter list.
    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
    + FullyQualifiedErrorId : MissingArgument
```

</details>

**Polecenie** (2026-12-14 11:14:53, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content backend/normalizer.py | Select-Object -Skip 1430 -First 180; rg -n \"def _parse_iso_day|def list_sales|day_rows|register_id\" backend/queries.py; rg -n \"delete_category|create_category|create_shop_with_register|resolve_write_shop|def delete_shop|def set_active_shop\" backend/db.py backend/main.py; rg -n \"fetch\\(|api\\(\" frontend/js/views frontend/js/modals.js frontend/js/api.js"
```

<details><summary>Wynik</summary>

```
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
478:def list_sales_reps(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
696:        f"(SELECT COUNT(*) FROM sales s WHERE s.register_id = r.id AND s.sold_at >= ?) AS today_receipts, "
698:        f" WHERE s.register_id = r.id AND s.sold_at >= ?) AS today_total_pln "
722:def get_register(conn: sqlite3.Connection, shop_ids: int | list[int], register_id: int) -> dict:
725:        if it["id"] == register_id:
727:    raise db.NotFoundError(f"Kasa {register_id} nie istnieje")
755:        "register_id": row["register_id"],
770:        f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN pos_registers pr ON pr.id = s.register_id "
780:def _parse_iso_day(raw: str) -> date:
794:    register_id: int | None = None,
802:    if register_id is not None:
803:        where.append("s.register_id = ?")
804:        params.append(register_id)
867:def list_sales(
871:    register_id: int | None = None,
885:    if register_id is not None:
886:        base_where.append("s.register_id = ?")
887:        base_params.append(register_id)
927:    day_rows = conn.execute(
935:    day_map = {r["day"]: (round(float(r["revenue_pln"]), 2), round(float(r["units"]), 1)) for r in day_rows}
949:        f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN pos_registers pr ON pr.id = s.register_id "
1155:    sales_day_rows = conn.execute(
1163:    day_map = {r["day"]: (round(float(r["revenue_pln"]), 2), round(float(r["units"]), 1)) for r in sales_day_rows}
backend/db.py:554:def set_active_shop(conn: sqlite3.Connection, shop_id: int) -> None:
backend/db.py:582:def create_shop_with_register(
backend/db.py:666:def create_category(
backend/db.py:696:def delete_category(conn: sqlite3.Connection, shop_id: int, category_id: int) -> None:
backend/main.py:80:def resolve_write_shop(
backend/main.py:115:    shop_id = db.create_shop_with_register(
backend/main.py:184:    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
backend/main.py:254:def create_category(body: CategoryCreate, request: Request, conn=Conn):
backend/main.py:255:    shop_id = resolve_write_shop(conn, body.shop_id)
backend/main.py:256:    cat_id = db.create_category(conn, shop_id, body.name, body.icon_key)
backend/main.py:262:def delete_category(category_id: int, request: Request, conn=Conn):
backend/main.py:264:    db.delete_category(conn, shop_id, category_id)
backend/main.py:276:    shop_id = resolve_write_shop(conn, body.shop_id)
backend/main.py:289:    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
backend/main.py:304:    shop_id = resolve_write_shop(conn, body.shop_id, ref_table, ref_id)
backend/main.py:324:    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
backend/main.py:361:    shop_id = resolve_write_shop(conn, body.shop_id, ref_table, ref_id)
backend/main.py:381:    shop_id = resolve_write_shop(conn, body.shop_id)
backend/main.py:432:    shop_id = resolve_write_shop(conn, body.shop_id, "products", ref_id)
backend/main.py:469:    shop_id = resolve_write_shop(conn, body.shop_id, "suppliers", body.supplier_id)
backend/main.py:634:        target_shop = resolve_write_shop(conn, shop_id)
backend/main.py:674:    shop_id = resolve_write_shop(conn, body.shop_id)
frontend/js/api.js:30:    res = await fetch(`/api${path}`, init);
```

</details>

**Polecenie** (2026-12-14 11:14:56, kod wyjścia: 1)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n \"api\\('(POST|GET|PUT|DELETE)'|api\\("'`(POST|GET|PUT|DELETE)'"'|api\\(\\\"(POST|GET|PUT|DELETE)\" frontend/js"
```

<details><summary>Wynik</summary>

```
The string is missing the terminator: ".
    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
    + FullyQualifiedErrorId : TerminatorExpectedAtEndOfString
```

</details>

**Polecenie** (2026-12-14 11:15:00, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n '\"/shops|/categories|/sales/day|/sales\\?|/settings|/import/commit|/orders' frontend/js"
```

<details><summary>Wynik</summary>

```
tests\test_v4_features.py:7:    initial = client.get("/api/shops").json()
tests\test_v4_features.py:11:        "/api/shops",
tests\test_v4_features.py:42:        "/api/shops",
tests\test_v4_features.py:61:    cats_resp = client.get("/api/categories")
tests\test_v4_features.py:72:        "/api/categories",
tests\test_v4_features.py:81:    dup = client.post("/api/categories", json={"name": "Produkty regionalne"})
tests\test_v4_features.py:108:    cats_after_create = {c["name"]: c for c in client.get("/api/categories").json()["items"]}
tests\test_v4_features.py:115:    assert "Kuchnia świata" in {c["name"] for c in client.get("/api/categories").json()["items"]}
tests\test_v4_features.py:122:    assert "Promocja tygodnia" in {c["name"] for c in client.get("/api/categories").json()["items"]}
tests\test_v4_features.py:125:    imp = client.post("/api/import/commit", json={"raw_text": csv_text, "filename": "custom.csv", "mode": "merge"})
tests\test_v4_features.py:127:    assert "Produkty z pasieki" in {c["name"] for c in client.get("/api/categories").json()["items"]}
tests\test_v4_features.py:185:    del_resp = client.delete(f"/api/categories/{custom_cat['id']}")
tests\test_v4_features.py:189:    assert "Produkty regionalne" not in {c["name"] for c in client.get("/api/categories").json()["items"]}
tests\test_v4_features.py:191:    all_shops = client.get("/api/shops").json()["shops"]
tests\test_v4_features.py:192:    client.post("/api/shops/scope", json={"shop_ids": [s["id"] for s in all_shops]})
tests\test_v4_features.py:193:    multi_cats = client.get("/api/categories").json()["items"]
tests\test_v4_features.py:236:    drill = client.get(f"/api/sales/day?date={target_day}&register_id=")
tests\test_v4_features.py:253:    drill_reg1 = client.get(f"/api/sales/day?date={target_day}&register_id={reg1}").json()
tests\test_v4_features.py:257:    bad = client.get("/api/sales/day?date=2026-99-99")
tests\test_v4_features.py:260:    filtered = client.get(f"/api/sales?days=30&day={target_day}")
tests\test_v3_features.py:5:    shops_resp = client.get("/api/shops").json()
tests\test_v3_features.py:13:    scope_resp = client.post("/api/shops/scope", json={"shop_ids": [grocery["id"], home["id"]]})
tests\test_v3_features.py:58:    switch_resp = client.post("/api/shops/switch", json={"shop_id": grocery["id"]})
tests\test_v3_features.py:68:    shops = client.get("/api/shops").json()["shops"]
tests\test_v3_features.py:70:        client.post("/api/shops/switch", json={"shop_id": shop["id"]})
tests\test_v3_features.py:280:    sales_90 = client.get("/api/sales?days=90&payment_method=card&page=1&page_size=10").json()
tests\test_v3_features.py:286:    sales_q = client.get("/api/sales?days=30&q=Anna&page=1&page_size=10").json()
tests\test_import_edge_cases.py:126:        "/api/import/commit",
tests\test_import_edge_cases.py:176:    cats = client.get("/api/categories").json()["items"]
tests\test_import_edge_cases.py:181:        "/api/import/commit",
tests\test_import_edge_cases.py:273:        resp = client.put("/api/settings", json={"quick_api_key": raw_key})
tests\test_import_edge_cases.py:307:        "/api/settings",
tests\test_importers.py:24:        "/api/import/commit",
tests\test_importers.py:48:        "/api/import/commit",
tests\test_importers.py:65:        "/api/import/commit",
tests\test_importers.py:77:    shops = client.get("/api/shops").json()["shops"]
tests\test_importers.py:79:    client.post("/api/shops/switch", json={"shop_id": grocery_id})
tests\test_importers.py:86:        "/api/import/commit",
tests\test_importers.py:115:        "/api/import/commit",
tests\test_settings_and_scan.py:201:    initial = client.get("/api/settings")
tests\test_settings_and_scan.py:212:    test_keyless = client.post("/api/settings/test-llm", json={})
tests\test_settings_and_scan.py:220:        "/api/settings",
tests\test_settings_and_scan.py:250:        "/api/settings",
tests\test_settings_and_scan.py:264:    tested = client.post("/api/settings/test-llm", json={"provider": "gemini"})
tests\test_settings_and_scan.py:270:    cleared_gem = client.put("/api/settings", json={"clear_keys": ["gemini"]})
tests\test_settings_and_scan.py:279:    cleared_ant = client.put("/api/settings", json={"clear_keys": ["anthropic"]})
tests\test_settings_and_scan.py:328:        "/api/settings",
tests\test_scale_and_outbox.py:32:    shops = client.get("/api/shops").json()["shops"]
tests\test_scale_and_outbox.py:53:    client.post("/api/shops/switch", json={"shop_id": home_id})
tests\test_scale_and_outbox.py:73:    sales_page = client.get("/api/sales?days=30&page=1&page_size=25").json()
tests\test_scale_and_outbox.py:78:    client.post("/api/shops/switch", json={"shop_id": grocery_id})
frontend\js\app.js:121:    const res = await api.post('/shops/scope', { shop_ids: clean });
frontend\js\app.js:257:    const data = await api.get('/shops');
backend\main.py:108:@api.get("/shops")
backend\main.py:113:@api.post("/shops", status_code=201)
backend\main.py:128:@api.post("/shops/scope")
backend\main.py:135:@api.post("/shops/switch")
backend\main.py:144:@api.post("/shops/load-sample")
backend\main.py:248:@api.get("/categories")
backend\main.py:253:@api.post("/categories", status_code=201)
backend\main.py:261:@api.delete("/categories/{category_id}")
backend\main.py:396:@api.get("/sales/day")
backend\main.py:566:@api.post("/import/commit")
backend\main.py:593:@api.get("/settings")
backend\main.py:598:@api.put("/settings")
backend\main.py:618:@api.post("/settings/test-llm")
frontend\js\views\ustawienia.js:113:  let data = await api.get('/settings');
frontend\js\views\ustawienia.js:162:      data = await api.put('/settings', { llm_provider: nextProvider });
frontend\js\views\ustawienia.js:193:      data = await api.put('/settings', payload);
frontend\js\views\ustawienia.js:223:      data = await api.put('/settings', payload);
frontend\js\views\ustawienia.js:238:      data = await api.put('/settings', { clear_keys: [providerId] });
frontend\js\views\ustawienia.js:252:      const res = await api.post('/settings/test-llm', { provider: providerId });
frontend\js\ui.js:311:    .get(`/sales/day${qs({ date, register_id: registerId || '' })}`)
frontend\js\views\magazyn.js:48:      api.get('/categories').catch(() => ({ items: [] }))
frontend\js\views\magazyn.js:170:              const fresh = await api.get('/categories');
frontend\js\views\import.js:67:      api.get('/categories').catch(() => ({ items: [] }))
frontend\js\views\import.js:261:        const res = await api.post('/import/commit', body);
frontend\js\modals.js:450:        const res = await api.post('/shops/load-sample', { sample_key: state.sampleKey });
frontend\js\modals.js:456:        const res = await api.post('/shops', {
frontend\js\modals.js:556:      const res = await api.post('/categories', {
frontend\js\modals.js:1189:  api.get('/settings').then((cfg) => {
frontend\js\modals.js:2609:    api.get('/categories').then((r) => r?.items || []).catch(() => [])
frontend\js\modals.js:3233:    const res = await api.get('/categories');
```

</details>

**Polecenie** (2026-12-14 11:15:08, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'Get-Content frontend/js/views/sprzedaz.js | Select-Object -First 180; Get-Content frontend/js/views/import.js | Select-Object -Skip 220 -First 75; Get-Content frontend/js/modals.js | Select-Object -Skip 430 -First 45; Get-Content frontend/js/modals.js | Select-Object -Skip 545 -First 30; Get-Content backend/queries.py | Select-Object -Skip 920 -First 75; Get-Content backend/db.py | Select-Object -Skip 540 -First 40'
```

<details><summary>Wynik</summary>

```
import { h, mount, fmt, debounce } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { consumeIntent } from '../store.js';
import { PAYMENT, REGISTER_STATUS, statusBadge as labelStatus } from '../labels.js';
import { badge, shopTag, emptyState, loadingState, errorState, barChart, salesDayDrawer, paginationBar } from '../ui.js';

const state = {
  days: 30,
  day: '',
  selectedDay: '',
  register_id: '',
  payment_method: '',
  q: '',
  page: 1,
  page_size: 25,
  expanded: new Set()
};

export default {
  id: 'sprzedaz',
  label: 'SprzedaÅ¼',
  icon: 'trend',

  resetState() {
    state.days = 30;
    state.day = '';
    state.selectedDay = '';
    state.register_id = '';
    state.payment_method = '';
    state.q = '';
    state.page = 1;
    state.expanded.clear();
  },

  async render(root) {
    const intent = consumeIntent('sprzedaz');
    if (intent) {
      if (intent.register_id !== undefined) state.register_id = intent.register_id;
      if (intent.days !== undefined) state.days = intent.days;
      if (intent.day !== undefined) {
        state.day = intent.day;
        state.selectedDay = intent.day;
      }
      state.page = 1;
    }

    const regRes = await api.get('/pos/registers');
    const registers = regRes?.items || [];

    const pulseEl = h('div', { class: 'pulse-line' });
    const regGridWrap = h('div');
    const chartWrap = h('div');
    const dayDrawerWrap = h('div');
    const chartTitleEl = h('h2', { class: 'section-title' });
    const daysChips = h('div', { class: 'chip-group' });
    const payChips = h('div', { class: 'chip-group' });
    const receiptsSlot = h('div');
    let lastSalesByDay = [];
    let fetchToken = 0;

    const searchInput = h('input', {
      type: 'search',
      class: 'search-input',
      placeholder: 'Szukaj nr paragonu, kasjera lub produktu...',
      value: state.q
    });
    const clearBtn = h(
      'button',
      {
        type: 'button',
        class: 'search-clear',
        hidden: !state.q,
        'aria-label': 'WyczyÅ›Ä‡',
        onclick: () => {
          state.q = '';
          searchInput.value = '';
          clearBtn.hidden = true;
          state.page = 1;
          loadSales();
        }
      },
      icon('x', 14)
    );

    const debouncedSearch = debounce(() => {
      state.page = 1;
      loadSales();
    }, 200);

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      debouncedSearch();
    });

    function paintChart() {
      chartWrap.replaceChildren(
        barChart(lastSalesByDay, {
          selectedDate: state.selectedDay || state.day,
          onSelectDay: (dateStr) => {
            state.selectedDay = state.selectedDay === dateStr ? '' : dateStr;
            if (!state.selectedDay && state.day === dateStr) {
              state.day = '';
              state.page = 1;
              loadSales();
              return;
            }
            paintChart();
            paintDayDrawer();
          }
        })
      );
    }

    function paintDayDrawer() {
      if (!state.selectedDay) {
        dayDrawerWrap.replaceChildren();
        return;
      }
      dayDrawerWrap.replaceChildren(
        salesDayDrawer({
          date: state.selectedDay,
          registerId: state.register_id,
          onClose: () => {
            const hadFilter = state.day === state.selectedDay;
            state.selectedDay = '';
            if (hadFilter) {
              state.day = '';
              state.page = 1;
              loadSales();
            } else {
              paintChart();
              paintDayDrawer();
            }
          },
          onShowReceipts: (dateStr) => {
            state.day = dateStr;
            state.selectedDay = dateStr;
            state.page = 1;
            loadSales();
            receiptsSlot.scrollIntoView({ behavior: 'smooth', block: 'start' });
          }
        })
      );
    }

    function paintDaysChips() {
      const ranges = [
        { d: 7, l: '7 dni' },
        { d: 14, l: '14 dni' },
        { d: 30, l: '30 dni' },
        { d: 90, l: '90 dni' }
      ];
      daysChips.replaceChildren(
        ...ranges.map((o) =>
          h(
            'button',
            {
              type: 'button',
              class: 'chip',
              'aria-pressed': String(state.days === o.d),
              onclick: () => {
                state.days = o.d;
                state.day = '';
                state.selectedDay = '';
                state.page = 1;
                paintDaysChips();
                loadSales();
              }
            },
            o.l
          )
        )
      );
    }

    function paintPayChips() {
      const options = [
        { k: '', l: 'Wszystkie pÅ‚atnoÅ›ci', ic: null },
          clean.skip = true;
          out[key] = clean;
          continue;
        }
        if (ov.dirty?.sku && ov.sku.trim()) clean.sku = ov.sku.trim();
        if (ov.dirty?.name && ov.name.trim()) clean.name = ov.name.trim();
        if (ov.dirty?.category && ov.category.trim()) clean.category = ov.category.trim();
        if (ov.dirty?.sell_price && ov.sell_price !== '') clean.sell_price = Math.max(0, toNum(ov.sell_price));
        if (ov.dirty?.stock_qty && ov.stock_qty !== '') clean.stock_qty = Math.max(0, toNum(ov.stock_qty));
        if (Object.keys(clean).length > 0) out[key] = clean;
      }
      return out;
    }

    async function commitImport() {
      const p = state.preview;
      if (!p) return;
      const body = {
        raw_text: p.raw_text,
        filename: p.filename,
        import_kind: p.import_kind,
        delimiter: p.detected_delimiter || undefined,
        encoding: p.detected_encoding || undefined,
        shop_id: state.mode !== 'new_shop' && state.targetShopId ? Number(state.targetShopId) : undefined
      };
      if (p.import_kind === 'catalog') {
        body.mapping = state.mapping;
        body.mode = state.mode;
        body.auto_generate_sku = Boolean(state.autoGenerateSku);
        const overrides = buildRowOverridesPayload();
        if (Object.keys(overrides).length > 0) {
          body.row_overrides = overrides;
        }
        if (state.mode === 'new_shop' && state.shopName.trim()) body.shop_name = state.shopName.trim();
        if (state.saveProfileName.trim()) body.save_profile_name = state.saveProfileName.trim();
      } else if (p.import_kind === 'pos_sales') {
        if (state.registerId) body.register_id = Number(state.registerId);
      }

      try {
        const res = await api.post('/import/commit', body);
        state.lastResult = res;
        state.preview = null;
        state.rowOverrides = {};
        previewSlot.replaceChildren();
        paintStepper();
        paintResult();
        emit('shops-refresh');
        loadEvents();
        toast('Import zakoÅ„czony', 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    function paintResult() {
      const r = state.lastResult;
      if (!r) {
        resultSlot.replaceChildren();
        return;
      }
      const kind = labelStatus(IMPORT_KIND, r.import_kind);
      let metrics = [];
      let nextBtn = null;
      if (r.import_kind === 'catalog') {
        metrics = [
          badge(`Dodano: ${fmt.num(r.imported_count ?? 0)}`, 'ok'),
          badge(`Zaktualizowano: ${fmt.num(r.updated_count ?? 0)}`, 'accent'),
          Number(r.skipped_count) > 0 && badge(`PominiÄ™to: ${fmt.num(r.skipped_count)}`, 'warn'),
          Number(r.auto_categorized_count) > 0 && badge(`Auto-kategoryzacja: ${fmt.num(r.auto_categorized_count)}`, 'ok')
        ];
        nextBtn = h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => navigateTo('magazyn') }, 'OtwÃ³rz magazyn');
      } else if (r.import_kind === 'pos_sales') {
        metrics = [
          badge(`Paragony: ${fmt.num(r.receipts_imported ?? 0)}`, 'ok'),
  }

  function updateSubmitLabel() {
    const def = START_MODES.find((m) => m.id === state.mode) || START_MODES[0];
    submitBtn.textContent = state.busy ? 'Tworzenie...' : def.cta;
    submitBtn.disabled = state.busy;
  }

  async function submit() {
    if (state.busy) return;
    if (state.mode !== 'sample' && !state.name.trim()) {
      toast('Wpisz nazwÄ™ nowego sklepu', 'crit');
      nameInput.focus();
      return;
    }
    state.busy = true;
    updateSubmitLabel();
    try {
      if (state.mode === 'sample') {
        const res = await api.post('/shops/load-sample', { sample_key: state.sampleKey });
        if (res?.shops) syncShopState(res);
        close();
        emit('shop-switched', { gotoView: 'pulpit' });
        toast(`ZaÅ‚adowano ${res?.shop?.name || 'sklep przykÅ‚adowy'}`, 'ok');
      } else {
        const res = await api.post('/shops', {
          name: state.name.trim(),
          kind: state.kind,
          switch_to: true
        });
        if (res?.shops) syncShopState(res);
        const createdId = res?.shop?.id ?? res?.active_shop_id ?? null;
        close();
        if (state.mode === 'import') {
          emit('shop-switched', { gotoView: 'import', intent: { shop_id: createdId, mode: 'merge' } });
          toast(`Utworzono sklep "${res?.shop?.name || state.name.trim()}". Wczytaj plik z bazÄ….`, 'ok');
        } else {
          emit('shop-switched', { gotoView: 'pulpit' });
          toast(`Utworzono sklep "${res?.shop?.name || state.name.trim()}"`, 'ok');
        }
      }
    } catch (err) {
      toastError(err);
      state.busy = false;
      updateSubmitLabel();
    if (state.busy) return;
    const cleanName = state.name.trim();
    if (!cleanName) {
      toast('Podaj nazwÄ™ kategorii', 'crit');
      nameInput.focus();
      return;
    }
    state.busy = true;
    saveBtn.disabled = true;
    try {
      const res = await api.post('/categories', {
        name: cleanName,
        icon_key: state.icon_key,
        shop_id: state.shop_id || undefined
      });
      const item = res?.item || { name: cleanName, icon_key: state.icon_key, product_count: 0 };
      close();
      emit('data-changed');
      onCreated?.(item);
      toast(`Dodano kategoriÄ™ "${item.name}"`, 'ok');
    } catch (err) {
      toastError(err);
      state.busy = false;
      saveBtn.disabled = false;
    }
  }

  paintIcons();

  const { close } = openModal({
        params,
    ).fetchone()
    total = int(summary_row["cnt"] or 0)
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
        "shop_id": row["shop_id"],
        "shop_name": row["shop_name"],
        "doc_number": row["doc_number"],
        "ksef_number": row["ksef_number"],
        "doc_type": row["doc_type"],
        "counterparty": row["counterparty"],
        "counterparty_nip": row["counterparty_nip"],
        "supplier_id": row["supplier_id"],
        "issue_date": row["issue_date"],
        "sale_date": row["sale_date"],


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


def create_shop(conn: sqlite3.Connection, code: str, name: str, kind: str, description: str = "") -> int:
    cur = conn.execute(
        "INSERT INTO shops (code, name, kind, description, created_at) VALUES (?, ?, ?, ?, ?)",
        (code, name, kind, description, now_iso()),
    )
    return cur.lastrowid
```

</details>

**Polecenie** (2026-12-14 11:15:13, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "git diff --unified=2 -- backend/queries.py backend/normalizer.py backend/settings_store.py | Select-String -Pattern '"'^'"\\+|"'^@@'"' | Select-Object -First 240; rg -n '—|–|//|/\\*|<"'!--|''^[[:space:]]*#'"' backend frontend/js frontend/css --glob '*.py' --glob '*.js' --glob '*.css' --glob '*.html'"
```

<details><summary>Wynik</summary>

```
warning: in the working copy of 'backend/normalizer.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/queries.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'backend/settings_store.py', LF will be replaced by CRLF the next time Git touches it

+++ b/backend/normalizer.py
@@ -129,4 +129,5 @@ FOOTER_WORDS = ("razem", "suma", "total", "podsumowanie", "ogolem")
+MAX_REVIEW_ITEMS = 100
@@ -588,4 +589,62 @@ def parse_variable_weight_ean(ean: str) -> tuple[str, str, float] | None:
+@dataclass
+class CatalogNormalizeResult:
+    rows: list[dict]
+    auto_cat_count: int
+    warnings: list[str]
+    review_items: list[dict]
+    review_count: int
+    skipped_count: int
+    review_resolved_count: int
+
+
+def _is_valid_ean(ean: str | None) -> bool:
+    cleaned = (ean or "").strip()
+    if not cleaned:
+        return True
+    compact = re.sub(r"[\s-]+", "", cleaned)
+    if not compact.isdigit() or len(compact) not in (8, 13):
+        return False
+    nums = [int(c) for c in compact]
+    if len(nums) == 13:
+        total = sum(d if i % 2 == 0 else d * 3 for i, d in enumerate(nums[:12]))
+    else:
+        total = sum(d * 3 if i % 2 == 0 else d for i, d in enumerate(nums[:7]))
+    return nums[-1] == (10 - (total % 10)) % 10
+
+
+def _is_ambiguous_name(name: str) -> bool:
+    cleaned = (name or "").strip()
+    if not cleaned:
+        return False
+    letters = sum(1 for ch in cleaned if ch.isalpha())
+    digits = sum(1 for ch in cleaned if ch.isdigit())
+    if letters < 3:
+        return True
+    if digits > 0 and digits > letters:
+        return True
+    words = [w for w in re.split(r"[\s/_-]+", cleaned) if w]
+    alpha_words = [w for w in words if w.isalpha() and len(w) >= 3]
+    return not alpha_words
+
+
+def _effective_override(row_overrides: dict | None, idx: int) -> dict | None:
+    if not row_overrides:
+        return None
+    ov = row_overrides.get(str(idx))
+    if ov is None:
+        ov = row_overrides.get(idx)
+    if not isinstance(ov, dict) or not ov:
+        return None
+    if ov.get("skip"):
+        return ov
+    for key in ("name", "sku", "ean", "category", "sell_price", "purchase_price", "stock_qty", "unit"):
+        val = ov.get(key)
+        if val is not None and str(val).strip() != "":
+            return ov
+    return None
+
+
@@ -593,10 +652,18 @@ def _normalize_catalog_rows(
+    row_overrides: dict[str, dict] | None = None,
+    auto_generate_sku: bool = True,
+) -> CatalogNormalizeResult:
+    review_items: list[dict] = []
+    review_count = 0
+    skipped_no_name = 0
+    skipped_no_sku = 0
+    skipped_by_user = 0
+    review_resolved_count = 0
+    auto_sku_seq = 0
@@ -605,20 +672,15 @@ def _normalize_catalog_rows(
+        ov = _effective_override(row_overrides, idx)
+        if ov is not None:
+            review_resolved_count += 1
+            if ov.get("skip"):
+                skipped_by_user += 1
+                continue
+
+        ean_str = _clean_code(get_field("ean"))
@@ -628,27 +690,123 @@ def _normalize_catalog_rows(
+        unit_raw = get_field("unit")
+        raw_stock = parse_number(get_field("stock_qty"))
+        raw_min_stock = parse_number(get_field("min_stock"))
+        raw_purchase = parse_number(get_field("purchase_price"))
+        raw_sell = parse_number(get_field("sell_price"))
+        cat_override = ""
+
+        if ov is not None:
+            if ov.get("name") is not None and str(ov["name"]).strip():
+                name = str(ov["name"]).strip()
+            if ov.get("sku") is not None and str(ov["sku"]).strip():
+                sku = _clean_code(ov["sku"])
+            if ov.get("ean") is not None:
+                ean_str = _clean_code(ov["ean"])
+            if ov.get("category") is not None and str(ov["category"]).strip():
+                cat_override = str(ov["category"]).strip()
+            if ov.get("unit") is not None and str(ov["unit"]).strip():
+                unit_raw = ov["unit"]
+            if "sell_price" in ov and ov["sell_price"] is not None and str(ov["sell_price"]).strip() != "":
+                parsed_sell = parse_number(ov["sell_price"])
+                if parsed_sell is not None:
+                    raw_sell = parsed_sell
+            if "purchase_price" in ov and ov["purchase_price"] is not None and str(ov["purchase_price"]).strip() != 
"":
+                parsed_buy = parse_number(ov["purchase_price"])
+                if parsed_buy is not None:
+                    raw_purchase = parsed_buy
+            if "stock_qty" in ov and ov["stock_qty"] is not None and str(ov["stock_qty"]).strip() != "":
+                parsed_stock = parse_number(ov["stock_qty"])
+                if parsed_stock is not None:
+                    raw_stock = parsed_stock
+
+        if cat_override:
+            final_cat = cat_override
+            final_sub = raw_sub
+        else:
+            cat_res = categorizer.categorize_text(
+                name,
+                brand=brand,
+                manufacturer=manufacturer,
+                raw_category=raw_cat,
+                rules=rules,
+                shop_index=shop_index,
+            )
+            final_cat = cat_res.category
+            final_sub = raw_sub or cat_res.subcategory
+            if name and cat_res.method in ("rules", "taxonomy", "similarity") and (
+                categorizer.is_uncategorized(raw_cat) or fold(raw_cat) != fold(final_cat)
+            ):
+                auto_cat_count += 1
+
+        unit = _clean_unit(unit_raw)
+        stock_qty = max(0.0, round(float(raw_stock), 3)) if raw_stock is not None else 0.0
+        min_stock = max(0.0, round(float(raw_min_stock), 3)) if raw_min_stock is not None else 0.0
+        purchase_price = max(0.0, round(float(raw_purchase), 2)) if raw_purchase is not None else 0.0
+        sell_price = max(0.0, round(float(raw_sell), 2)) if raw_sell is not None else 0.0
+
+        issues: list[str] = []
+        if not name:
+            issues.append("missing_name")
+        elif _is_ambiguous_name(name):
+            issues.append("ambiguous_name")
+        if not sku and not ean_str:
+            issues.append("missing_sku")
+        if categorizer.is_uncategorized(final_cat):
+            issues.append("unknown_category")
+        if raw_sell is None or raw_sell <= 0:
+            issues.append("missing_price")
+        if raw_stock is not None and raw_stock < 0:
+            issues.append("negative_stock")
+        if ean_str and not _is_valid_ean(ean_str):
+            issues.append("invalid_ean")
+
+        if issues:
+            review_count += 1
+            suggested_sku = ""
+            if "missing_sku" in issues:
+                auto_sku_seq += 1
+                suggested_sku = f"AUTO-{auto_sku_seq:04d}"
+            suggested_category = "" if categorizer.is_uncategorized(final_cat) else final_cat
+            if len(review_items) < MAX_REVIEW_ITEMS:
+                review_items.append(
+                    {
+                        "row_index": idx,
+                        "raw_name": name,
+                        "sku": sku,
+                        "ean": ean_str,
+                        "category": final_cat,
+                        "stock_qty": stock_qty if raw_stock is not None else None,
+                        "sell_price": round(float(raw_sell), 2) if raw_sell is not None else None,
+                        "purchase_price": round(float(raw_purchase), 2) if raw_purchase is not None else None,
+                        "unit": unit,
+                        "issues": issues,
+                        "suggested_sku": suggested_sku,
+                        "suggested_category": suggested_category,
+                    }
+                )
+
+        if not name:
+            skipped_no_name += 1
+            continue
+
+        ean = ean_str or None
+        if not sku:
+            if ean:
+                sku = ean
+            elif auto_generate_sku:
+                sku = f"IMP-{idx:05d}"
+            else:
+                skipped_no_sku += 1
+                continue
+
+        base_sku = sku
+        suffix = 2
+        while sku in seen_skus:
+            sku = f"{base_sku}-{suffix}"
+            suffix += 1
+        seen_skus.add(sku)
@@ -674,7 +832,21 @@ def _normalize_catalog_rows(
+
+    if skipped_no_name:
+        warnings.append(f"Pominięto {skipped_no_name} {plural(skipped_no_name, 'wiersz', 'wiersze', 'wierszy')} bez 
nazwy produktu")
+    if skipped_no_sku:
+        warnings.append(f"Pominięto {skipped_no_sku} {plural(skipped_no_sku, 'wiersz', 'wiersze', 'wierszy')} bez SKU 
i kodu EAN")
+    if skipped_by_user:
+        warnings.append(f"Pominięto ręcznie {skipped_by_user} {plural(skipped_by_user, 'wiersz', 'wiersze', 
'wierszy')}")
+
+    return CatalogNormalizeResult(
+        rows=normalized,
+        auto_cat_count=auto_cat_count,
+        warnings=warnings,
+        review_items=review_items,
+        review_count=review_count,
+        skipped_count=skipped_no_name + skipped_no_sku + skipped_by_user,
+        review_resolved_count=review_resolved_count,
+    )
@@ -760,4 +932,6 @@ def preview(
+    review_items: list[dict] = []
+    review_count = 0
@@ -765,6 +939,10 @@ def preview(
+        norm = _normalize_catalog_rows(parsed.rows, mapping, rules, shop_index)
+        normalized = norm.rows
+        auto_cat_count = norm.auto_cat_count
+        review_items = norm.review_items
+        review_count = norm.review_count
+        warnings.extend(norm.warnings)
@@ -789,4 +967,6 @@ def preview(
+        "review_items": review_items,
+        "review_count": review_count,
@@ -889,4 +1069,6 @@ def _commit_catalog(
+    row_overrides: dict[str, dict] | None = None,
+    auto_generate_sku: bool = True,
@@ -904,10 +1086,19 @@ def _commit_catalog(
+    norm = _normalize_catalog_rows(
+        parsed.rows,
+        mapping,
+        rules,
+        shop_index,
backend\settings_store.py:40:            "base_url": "https://openrouter.ai/api/v1",
backend\settings_store.py:47:            "base_url": "https://api.x.ai/v1",
backend\settings_store.py:54:            "base_url": "https://api.groq.com/openai/v1",
backend\settings_store.py:65:    if lower.startswith("http://") or lower.startswith("https://"):
backend\settings_store.py:74:        "base_url": "https://openrouter.ai/api/v1",
backend\settings_store.py:192:        is_url = quick_raw.lower().startswith(("http://", "https://"))
frontend/js\views\ustawienia.js:24:  { label: 'Ollama lokalnie', baseUrl: 'http://localhost:11434/v1', model: 'llama3.2-vision' },
frontend/js\views\ustawienia.js:25:  { label: 'OpenRouter', baseUrl: 'https://openrouter.ai/api/v1', model: 'google/gemini-2.5-flash' },
frontend/js\views\ustawienia.js:26:  { label: 'xAI / Grok', baseUrl: 'https://api.x.ai/v1', model: 'grok-2-vision-1212' },
frontend/js\views\ustawienia.js:27:  { label: 'Groq', baseUrl: 'https://api.groq.com/openai/v1', model: 'meta-llama/llama-4-scout-17b-16e-instruct' },
frontend/js\views\ustawienia.js:28:  { label: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' }
frontend/js\views\ustawienia.js:34:  if (k.startsWith('http://') || k.startsWith('https://')) {
frontend/js\views\ustawienia.js:67:      baseUrl: 'https://openrouter.ai/api/v1'
frontend/js\views\ustawienia.js:76:      baseUrl: 'https://api.x.ai/v1'
frontend/js\views\ustawienia.js:85:      baseUrl: 'https://api.groq.com/openai/v1'
frontend/js\views\ustawienia.js:124:    baseUrl: data?.providers?.custom?.base_url || 'http://localhost:11434/v1',
frontend/js\views\ustawienia.js:548:      placeholder: 'http://localhost:11434/v1',
backend\scanner.py:493:        qty = float(max(pack, ((base_qty + pack - 1) // pack) * pack)) if pack > 1 else float(base_qty)
backend\samples.py:1287:        ts = f"{day_str} {8 + (rec_idx // 3) % 12:02d}:{(rec_idx * 17) % 60:02d}:12"
backend\samples.py:1364:<JPK xmlns="http://jpk.mf.gov.pl/wzor/2016/03/09/03093/">
backend\llm_providers.py:18:GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
backend\llm_providers.py:19:ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
backend\llm_providers.py:21:OPENAI_API_BASE = "https://api.openai.com/v1"
frontend/js\dom.js:1:const SVG_NS = 'http://www.w3.org/2000/svg';
frontend/js\icons.js:132:    tpl.innerHTML = `<svg class="icon" xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${PATHS[name] || ''}</svg>`;
backend\config.py:16:DEFAULT_CUSTOM_BASE_URL = "https://openrouter.ai/api/v1"
frontend/js\modals.js:780:    accept: 'image/*,.pdf',
backend\main.py:750:    print(f"Stok v3: http://{settings.host}:{settings.port} (baza: {settings.db_path})")
```

</details>

**Polecenie** (2026-12-14 11:15:17, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'Get-Content backend/normalizer.py | Select-Object -Skip 1060 -First 125; Get-Content backend/db.py | Select-Object -Skip 300 -First 40; rg -n "UNIQUE.*sku|CREATE TABLE IF NOT EXISTS products" backend/db.py'
```

<details><summary>Wynik</summary>

```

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

            if item["sku"] in existing_map:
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
50:CREATE TABLE IF NOT EXISTS products (
78:    UNIQUE (shop_id, sku)
```

</details>

**Polecenie** (2026-12-14 11:15:26, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content tests/conftest.py; rg -n \"while sku in seen_skus|existing_map =|if item\\[\\\"sku\\\"\\] in existing_map|def _normalize_catalog_rows|def _commit_catalog\" backend/normalizer.py; rg -n \"def infer_category_icon|def delete_category|def create_category|def _format_env_value|def detect_provider_from_key|def parse_csv\" backend/db.py backend/settings_store.py backend/normalizer.py"
```

<details><summary>Wynik</summary>

```
import pytest
from fastapi.testclient import TestClient

from backend import db, main


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test_stok.db"


@pytest.fixture
def client(db_path):
    app = main.create_app(db_path=db_path)
    with TestClient(app) as tc:
        yield tc


@pytest.fixture
def conn(db_path):
    c = db.connect(db_path)
    db.init_schema(c)
    try:
        yield c
    finally:
        c.close()
rg: in: The system cannot find the file specified. (os error 2)
rg: existing_map|def: The filename, directory name, or volume label syntax is incorrect. (os error 123)
rg: _normalize_catalog_rows|def: The filename, directory name, or volume label syntax is incorrect. (os error 123)
rg: _commit_catalog backend/normalizer.py: The system cannot find the path specified. (os error 3)
backend/normalizer.py:367:def parse_csv(text: str, delimiter: str | None = None) -> ParsedSource:
backend/db.py:614:def infer_category_icon(name: str) -> str:
backend/db.py:666:def create_category(
backend/db.py:696:def delete_category(conn: sqlite3.Connection, shop_id: int, category_id: int) -> None:
backend/settings_store.py:20:def detect_provider_from_key(raw: str) -> dict:
backend/settings_store.py:94:def _format_env_value(value: str) -> str:
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 11:15:32)</summary>

**Finding test line references**

</details>

**Polecenie** (2026-12-14 11:15:35, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "git diff --unified=2 -- backend/queries.py; rg -n '\"["'^"]*[—–]|'"\\x27["'^'"\\x27]*[—–]' frontend/js backend --glob '*.js' --glob '*.py'; rg -n '("'^'"\\s*#|//|/\\*|<"'!--)'"' backend frontend/js frontend/css --glob '*.py' --glob '*.js' --glob '*.css' --glob '*.html'"
```

<details><summary>Wynik</summary>

```
warning: in the working copy of 'backend/queries.py', LF will be replaced by CRLF the next time Git touches it
diff --git a/backend/queries.py b/backend/queries.py
index 7ff0c0b..c700049 100644
--- a/backend/queries.py
+++ b/backend/queries.py
@@ -3,5 +3,5 @@ import math
 import re
 import sqlite3
-from datetime import timedelta
+from datetime import date, timedelta
 
 from . import db, forecast, outbox
@@ -306,9 +306,35 @@ def list_products(
         sids,
     ).fetchall()
-    categories = [r["category"] for r in cat_rows]
-    category_counts = [
-        {"category": r["category"], "count": int(r["cnt"]), "low_count": int(r["low_cnt"] or 0), "out_count": int(r["out_cnt"] or 0)}
+    stats_by_cat = {
+        r["category"]: (int(r["cnt"] or 0), int(r["low_cnt"] or 0), int(r["out_cnt"] or 0))
         for r in cat_rows
-    ]
+    }
+    cat_table_rows = conn.execute(
+        f"SELECT name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
+        sids,
+    ).fetchall()
+    icon_by_cat: dict[str, str] = {}
+    for r in cat_table_rows:
+        if r["name"] not in icon_by_cat:
+            icon_by_cat[r["name"]] = r["icon_key"] or db.infer_category_icon(r["name"])
+
+    all_cat_names = sorted(set(stats_by_cat.keys()) | set(icon_by_cat.keys()))
+    categories = list(all_cat_names)
+    category_counts = []
+    category_meta = []
+    for name in all_cat_names:
+        cnt, low_cnt, out_cnt = stats_by_cat.get(name, (0, 0, 0))
+        category_counts.append(
+            {"category": name, "count": cnt, "low_count": low_cnt, "out_count": out_cnt}
+        )
+        category_meta.append(
+            {
+                "name": name,
+                "icon_key": icon_by_cat.get(name) or db.infer_category_icon(name),
+                "count": cnt,
+                "low_count": low_cnt,
+                "out_count": out_cnt,
+            }
+        )
     uncat_count = sum(c["count"] for c in category_counts if fold(c["category"]) in ("", "bez kategorii"))
 
@@ -328,8 +354,75 @@ def list_products(
         "brands": brands,
         "category_counts": category_counts,
+        "category_meta": category_meta,
         "uncategorized_count": uncat_count,
     }
 
 
+def list_categories(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
+    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
+    cat_rows = conn.execute(
+        f"SELECT id, shop_id, name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
+        sids,
+    ).fetchall()
+    prod_rows = conn.execute(
+        f"SELECT category, COUNT(*) AS product_count, "
+        f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_count, "
+        f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count "
+        f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category",
+        sids,
+    ).fetchall()
+    stats = {
+        r["category"]: (
+            int(r["product_count"] or 0),
+            int(r["low_count"] or 0),
+            int(r["out_count"] or 0),
+        )
+        for r in prod_rows
+    }
+    merged: dict[str, dict] = {}
+    for r in cat_rows:
+        name = r["name"]
+        if name in merged:
+            continue
+        cnt, low_cnt, out_cnt = stats.get(name, (0, 0, 0))
+        merged[name] = {
+            "id": int(r["id"]),
+            "shop_id": int(r["shop_id"]),
+            "name": name,
+            "icon_key": r["icon_key"] or db.infer_category_icon(name),
+            "product_count": cnt,
+            "low_count": low_cnt,
+            "out_count": out_cnt,
+        }
+    items = sorted(merged.values(), key=lambda x: x["name"].lower())
+    return {"items": items}
+
+
+def get_category(conn: sqlite3.Connection, shop_ids: int | list[int], category_id: int) -> dict:
+    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
+    row = conn.execute(
+        f"SELECT id, shop_id, name, icon_key FROM categories WHERE shop_id IN ({ph}) AND id = ?",
+        [*sids, category_id],
+    ).fetchone()
+    if row is None:
+        raise db.NotFoundError(f"Kategoria {category_id} nie istnieje")
+    counts = conn.execute(
+        "SELECT COUNT(*) AS product_count, "
+        "SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_count, "
+        "SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count "
+        "FROM products WHERE shop_id = ? AND active = 1 AND category = ?",
+        (row["shop_id"], row["name"]),
+    ).fetchone()
+    return {
+        "id": int(row["id"]),
+        "shop_id": int(row["shop_id"]),
+        "name": row["name"],
+        "icon_key": row["icon_key"] or db.infer_category_icon(row["name"]),
+        "product_count": int(counts["product_count"] or 0),
+        "low_count": int(counts["low_count"] or 0),
+        "out_count": int(counts["out_count"] or 0),
+    }
+
+
 def _reps_by_supplier(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict[int, list[dict]]:
     ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
@@ -685,4 +778,91 @@ def get_sale(conn: sqlite3.Connection, shop_ids: int | list[int], sale_id: int)
 
 
+def _parse_iso_day(raw: str) -> date:
+    clean = (raw or "").strip()
+    if len(clean) != 10:
+        raise db.InputError("Nieprawidłowy format daty (oczekiwano YYYY-MM-DD)")
+    try:
+        return date.fromisoformat(clean)
+    except ValueError as exc:
+        raise db.InputError("Nieprawidłowy format daty (oczekiwano YYYY-MM-DD)") from exc
+
+
+def sales_day_drilldown(
+    conn: sqlite3.Connection,
+    shop_ids: int | list[int],
+    day_str: str,
+    register_id: int | None = None,
+) -> dict:
+    target = _parse_iso_day(day_str)
+    day_iso = target.isoformat()
+    next_day_iso = (target + timedelta(days=1)).isoformat()
+    ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
+    where = [f"s.shop_id IN ({ph})", "s.sold_at >= ?", "s.sold_at < ?"]
+    params: list = [*sids, day_iso, next_day_iso]
+    if register_id is not None:
+        where.append("s.register_id = ?")
+        params.append(register_id)
+    where_sql = " AND ".join(where)
+
+    summary_row = conn.execute(
+        f"SELECT COUNT(DISTINCT s.id) AS receipts_count, "
+        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln, "
+        f"COALESCE(SUM(si.qty), 0) AS units_sold "
+        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE {where_sql}",
+        params,
+    ).fetchone()
+    receipts_count = int(summary_row["receipts_count"] or 0)
+    total_pln = round(float(summary_row["total_pln"] or 0.0), 2)
+    units_sold = round(float(summary_row["units_sold"] or 0.0), 3)
+    avg_basket_pln = round(total_pln / receipts_count, 2) if receipts_count > 0 else 0.0
+
+    pay_rows = conn.execute(
+        f"SELECT s.payment_method AS method, "
+        f"COUNT(DISTINCT s.id) AS count, "
+        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln "
+        f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id "
+        f"WHERE {where_sql} GROUP BY s.payment_method ORDER BY total_pln DESC, count DESC, method ASC",
+        params,
+    ).fetchall()
+    payment_breakdown = [
+        {
+            "method": r["method"],
+            "count": int(r["count"] or 0),
+            "total_pln": round(float(r["total_pln"] or 0.0), 2),
+        }
+        for r in pay_rows
+    ]
+
+    top_rows = conn.execute(
+        f"SELECT si.product_id, p.name, p.unit, "
+        f"COALESCE(SUM(si.qty), 0) AS qty, "
+        f"COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln "
+        f"FROM sale_items si JOIN sales s ON s.id = si.sale_id JOIN products p ON p.id = si.product_id "
+        f"WHERE {where_sql} GROUP BY si.product_id, p.name, p.unit "
+        f"ORDER BY revenue_pln DESC, qty DESC, p.name ASC LIMIT 10",
+        params,
+    ).fetchall()
+    top_products = [
+        {
+            "product_id": int(r["product_id"]),
+            "name": r["name"],
+            "qty": round(float(r["qty"] or 0.0), 3),
+            "unit": r["unit"],
+            "revenue_pln": round(float(r["revenue_pln"] or 0.0), 2),
+        }
+        for r in top_rows
+    ]
+
+    return {
+        "date": day_iso,
+        "total_pln": total_pln,
+        "receipts_count": receipts_count,
+        "units_sold": units_sold,
+        "avg_basket_pln": avg_basket_pln,
+        "payment_breakdown": payment_breakdown,
+        "top_products": top_products,
+    }
+
+
 def list_sales(
     conn: sqlite3.Connection,
@@ -692,4 +872,5 @@ def list_sales(
     payment_method: str = "",
     q: str = "",
+    day: str = "",
     page: int = 1,
     page_size: int = 25,
@@ -699,16 +880,17 @@ def list_sales(
     start = (ref - timedelta(days=days - 1)).isoformat()
     ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
-    where = [f"s.shop_id IN ({ph})", "s.sold_at >= ?"]
-    params: list = [*sids, start]
+
+    base_where = [f"s.shop_id IN ({ph})"]
+    base_params: list = [*sids]
     if register_id is not None:
-        where.append("s.register_id = ?")
-        params.append(register_id)
+        base_where.append("s.register_id = ?")
+        base_params.append(register_id)
     if payment_method:
-        where.append("s.payment_method = ?")
-        params.append(payment_method)
+        base_where.append("s.payment_method = ?")
+        base_params.append(payment_method)
     q_folded = fold(q).strip()
     if q_folded:
         like = f"%{q_folded}%"
-        where.append(
+        base_where.append(
             "(fold_txt(s.receipt_no) LIKE ? OR fold_txt(s.fiscal_number) LIKE ? "
             "OR fold_txt(s.cashier_name) LIKE ? OR EXISTS ("
@@ -717,5 +899,19 @@ def list_sales(
             "))"
         )
-        params.extend([like, like, like, like, like])
+        base_params.extend([like, like, like, like, like])
+
+    chart_where = [*base_where, "s.sold_at >= ?"]
+    chart_params = [*base_params, start]
+    chart_where_sql = " AND ".join(chart_where)
+
+    if (day or "").strip():
+        target = _parse_iso_day(day)
+        day_iso = target.isoformat()
+        next_day_iso = (target + timedelta(days=1)).isoformat()
+        where = [*base_where, "s.sold_at >= ?", "s.sold_at < ?"]
+        params = [*base_params, day_iso, next_day_iso]
+    else:
+        where = chart_where
+        params = chart_params
     where_sql = " AND ".join(where)
 
@@ -734,6 +930,6 @@ def list_sales(
         f"COALESCE(SUM(si.qty), 0) AS units "
         f"FROM sales s JOIN sale_items si ON si.sale_id = s.id "
-        f"WHERE {where_sql} GROUP BY day ORDER BY day ASC",
-        params,
+        f"WHERE {chart_where_sql} GROUP BY day ORDER BY day ASC",
+        chart_params,
     ).fetchall()
     day_map = {r["day"]: (round(float(r["revenue_pln"]), 2), round(float(r["units"]), 1)) for r in day_rows}
rg: regex parse error:
    (?:[^]*[—–]|\x27[^\x27]*[—–])
       ^^^
error: unclosed character class
backend\settings_store.py:40:            "base_url": "https://openrouter.ai/api/v1",
backend\settings_store.py:47:            "base_url": "https://api.x.ai/v1",
backend\settings_store.py:54:            "base_url": "https://api.groq.com/openai/v1",
backend\settings_store.py:65:    if lower.startswith("http://") or lower.startswith("https://"):
backend\settings_store.py:74:        "base_url": "https://openrouter.ai/api/v1",
backend\settings_store.py:192:        is_url = quick_raw.lower().startswith(("http://", "https://"))
frontend/js\views\ustawienia.js:24:  { label: 'Ollama lokalnie', baseUrl: 'http://localhost:11434/v1', model: 'llama3.2-vision' },
frontend/js\views\ustawienia.js:25:  { label: 'OpenRouter', baseUrl: 'https://openrouter.ai/api/v1', model: 'google/gemini-2.5-flash' },
frontend/js\views\ustawienia.js:26:  { label: 'xAI / Grok', baseUrl: 'https://api.x.ai/v1', model: 'grok-2-vision-1212' },
frontend/js\views\ustawienia.js:27:  { label: 'Groq', baseUrl: 'https://api.groq.com/openai/v1', model: 'meta-llama/llama-4-scout-17b-16e-instruct' },
frontend/js\views\ustawienia.js:28:  { label: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' }
frontend/js\views\ustawienia.js:34:  if (k.startsWith('http://') || k.startsWith('https://')) {
frontend/js\views\ustawienia.js:67:      baseUrl: 'https://openrouter.ai/api/v1'
frontend/js\views\ustawienia.js:76:      baseUrl: 'https://api.x.ai/v1'
frontend/js\views\ustawienia.js:85:      baseUrl: 'https://api.groq.com/openai/v1'
frontend/js\views\ustawienia.js:124:    baseUrl: data?.providers?.custom?.base_url || 'http://localhost:11434/v1',
frontend/js\views\ustawienia.js:548:      placeholder: 'http://localhost:11434/v1',
backend\scanner.py:493:        qty = float(max(pack, ((base_qty + pack - 1) // pack) * pack)) if pack > 1 else float(base_qty)
frontend/js\modals.js:780:    accept: 'image/*,.pdf',
frontend/js\dom.js:1:const SVG_NS = 'http://www.w3.org/2000/svg';
backend\samples.py:1287:        ts = f"{day_str} {8 + (rec_idx // 3) % 12:02d}:{(rec_idx * 17) % 60:02d}:12"
backend\samples.py:1364:<JPK xmlns="http://jpk.mf.gov.pl/wzor/2016/03/09/03093/">
backend\llm_providers.py:18:GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
backend\llm_providers.py:19:ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
backend\llm_providers.py:21:OPENAI_API_BASE = "https://api.openai.com/v1"
backend\main.py:750:    print(f"Stok v3: http://{settings.host}:{settings.port} (baza: {settings.db_path})")
frontend/js\icons.js:132:    tpl.innerHTML = `<svg class="icon" xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${PATHS[name] || ''}</svg>`;
backend\config.py:16:DEFAULT_CUSTOM_BASE_URL = "https://openrouter.ai/api/v1"
```

</details>

**Polecenie** (2026-12-14 11:15:45, kod wyjścia: 1)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n \"api\\.post\\('/orders|api\\.post\\('/sales|api\\.get\\("'`/sales|api'"\\.put\\('/settings|quick_api_key|row_overrides|auto_generate_sku\" frontend/js; rg -n \"@api.post\\(\\\"/orders|def create_order|class OrderCreate|items:\" backend/main.py backend/schemas.py"
```

<details><summary>Wynik</summary>

```
The string is missing the terminator: ".
    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
    + FullyQualifiedErrorId : TerminatorExpectedAtEndOfString
```

</details>

**Polecenie** (2026-12-14 11:15:49, kod wyjścia: 0)

```
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Select-String -Path backend/normalizer.py -Pattern 'while sku in seen_skus|existing_map =|if item\\[\"sku\"\\] in existing_map'; Select-String -Path frontend/js/views/sprzedaz.js -Pattern 'api.get\\("'`/sales|day: state.day'"'; Select-String -Path frontend/js/views/ustawienia.js -Pattern 'quick_api_key|api.put\\('"
```

<details><summary>Wynik</summary>

```

backend\normalizer.py:807:        while sku in seen_skus:
backend\normalizer.py:1112:        existing_map = {r["sku"]: (r["id"], float(r["stock_qty"])) for r in existing_rows}
backend\normalizer.py:1126:            if item["sku"] in existing_map:
frontend\js\views\sprzedaz.js:256:            day: state.day,
frontend\js\views\ustawienia.js:162:      data = await api.put('/settings', { llm_provider: nextProvider });
frontend\js\views\ustawienia.js:183:      quick_api_key: cleanKey,
frontend\js\views\ustawienia.js:193:      data = await api.put('/settings', payload);
frontend\js\views\ustawienia.js:223:      data = await api.put('/settings', payload);
frontend\js\views\ustawienia.js:238:      data = await api.put('/settings', { clear_keys: [providerId] });
```

</details>

## Agent (2026-12-14 11:15:54 UTC)

## Must-fix bugs

- `backend/normalizer.py:807`, `backend/normalizer.py:1112`, `backend/normalizer.py:1126`: **auto-generated SKU can overwrite an existing product during merge.** Reproduction: import a nameless-SKU row as the first data row into a shop that already has SKU `IMP-00001`. Normalization generates that SKU, then commit finds it in `existing_map` and updates the existing product, including its stock and prices. Generate SKUs against both imported SKUs and the shop’s existing SKU set, or retry on collision.

## Contract / edge-case gaps

- I found no request or response shape mismatch in the shop, category, sales-day, settings, or import flows examined. The new tests exercise these contracts. The frontend’s sales date filter is passed through as `day`; the backend applies it to receipt listing and summary.
- Multi-supplier order wizard contract was not independently verified in this pass.

## Missing high-value behavioral tests

- Importing a row without an SKU when its generated `IMP-xxxxx` SKU already exists must not modify that existing product.
- Importing duplicate generated SKUs across multiple rows must avoid overwriting either an existing product or an earlier imported row.
- A sales-day drilldown with offset-aware timestamps should have an explicit expected-day behavior.

## Simplicity / dead-code cleanups

- No high-signal cleanup found.

`uv run pytest -v` passed: **24 tests**. No code comments or Polish UI strings containing en or em dashes were found by the checks run.
