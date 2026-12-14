# Neon Backend & Scale Data Engineer

- Narzędzie: T3 Code, dostawca `antigravity`
- Start: 2026-12-14 06:54:01 UTC
- Wątek nadrzędny: [Panel zarządzania sklepem i zapasami](01_panel_zarzadzania_sklepem_i_zapasami.md)

---

## Użytkownik (2026-12-14 06:54:01 UTC)

[Earlier output truncated]

plier-grouped batch ordering endpoints**.

You own ONLY:
- `backend/`
- `data/samples/`
- `tests/`
- `.env.example`
Do NOT touch `frontend/`, `README.md`, or run `git commit`.
STRICT RULE: ZERO code comments anywhere in Python files. ZERO em/en dashes in Polish user-facing strings.

### 1. Realistic Large-Scale Synthetic Sample Shops (`backend/samples.py` + `data/samples/`)
- Keep generation deterministic (`random.Random(seed)`) and FAST (< 1.5 seconds total using batch `executemany` inside a single SQLite transaction!). Zero real or private data.
- **Shop 1 (`grocery_small`): `Delikatesy Zielony Róg`**
  - **500-550 realistic Polish grocery SKUs** across 14 categories (`Nabiał`, `Pieczywo`, `Wędliny i mięso`, `Owoce i warzywa`, `Wody i soki`, `Napoje gazowane`, `Kawa i herbata`, `Słodycze i przekąski`, `Produkty sypkie`, `Konserwy i sosy`, `Mrożonki`, `Chemia domowa`, `Kosmetyki i higiena`, `Dla zwierząt`).
  - Generate authentic Polish product names (brand + product + variant + pack size, e.g. `"Mleko Łaciate 3,2% 1L"`, `"Jogurt naturalny Bakoma 400g"`, `"Woda Żywiec Zdrój niegaz. 1,5L"`, `"Kawa mielona Jacobs Kronung 250g"`, etc. — realistic combinations with zero duplicates, valid EAN-13 check digits, realistic VAT 5%/8%/23%, purchase/sell prices with realistic margins 18-38%).
  - **10 realistic suppliers** with realistic lead times (1-4 days) and `min_order_pln` (300-1500 zł).
  - Leave **~14 products intentionally with `category = "Bez kategorii"`** so auto-categorization can be demonstrated live!
  - Set realistic stock distribution: ~40-50 items below `min_stock`, ~6-8 items at `0` (out of stock), rest healthy.
  - Generate 30 days of realistic sales history (~900-1,200 receipts with weekend spikes), ~10 recent PZ receipts, 3 open supplier orders (1 draft, 2 sent with upcoming expected_date), 12 invoices & returns (3 unpaid, 1 overdue).
- **Shop 2 (`home_medium`): `Dom i Ogród Kwadrat`**
  - **1,000-1,100 realistic Polish hardware/home/garden SKUs** across 12 categories (`Elektronarzędzia`, `Narzędzia ręczne`, `Ogród i nawadnianie`, `Podłoża i nawozy`, `Oświetlenie LED`, `Elektryka`, `Farby i lakiery`, `Chemia budowlana`, `Hydraulika`, `Okucia i zamki`, `Przechowywanie`, `Sezonowe`).
  - **12 realistic suppliers** with 2-7 day lead times and min orders.
  - Leave **~22 products intentionally `"Bez kategorii"`**.
  - Set realistic stock distribution (~70-90 low stock, ~10 out of stock), 30 days of sales (~1,000 receipts), 4 open customer orders (for packing hints), 4 open supplier orders, 15 invoices/returns.
- **3 Realistic Raw Sample Export Files in `data/samples/`** (registered in `SAMPLE_FILES`):
  1. `pcmarket_spozywczy.csv`: ~520 rows, `cp1250`, `;` delimiter, title line + header (`Kod_kreskowy;Indeks;Nazwa_towaru;Grupa;Jm;Stan_mag;Stan_min;Cena_zakupu;Cena_detal;Stawka_VAT;Dostawca`) + `RAZEM` footer, messy ERP group codes (`NAB`, `NAPOJE GAZ.`, `CHEM.GOSP`, some blank categories), decimal commas, 1 corrupted Excel EAN, 1 negative stock.
  2. `subiekt_dom_ogrod.json`: ~600 products in nested Subiekt/BaseLinker JSON format (with ~25 blank categories so auto-categorizer triggers on import!).
  3. `subiekt_gt_towary.epp`: authentic InsERT Subiekt GT **EDI++ (`.epp`)** file (~120 products, Windows-1250, `[INFO]`, `[NAGLOWEK]` `"TOWARY"`, `[ZAWARTOSC]` comma-separated quoted fields with `.` decimals and Polish VAT).

### 2. Native InsERT `.epp` (EDI++) Parser (`backend/normalizer.py`)
- Add `parse_epp(text: str) -> ParsedSource` when text starts with `[INFO]` and contains `[NAGLOWEK]` / `[ZAWARTOSC]`.
- Extract product records cleanly (SKU/Symbol, Name, EAN, Unit, VAT, Purchase/Sell Price, Group/Category, Stock), set `detected_format = "epp"`, `detected_system = "InsERT Subiekt GT / nexo (EPP)"`.
- Integrate `backend/categorizer.py` into `preview()` and `commit()`: when an imported row has empty/`Bez kategorii` or cryptic ERP shorthand category (`NAB`, `CHEM.GOSP`, etc.), normalize/auto-categorize it and include `auto_categorized_count` in preview and commit responses!

### 3. 3-Tier Hybrid Product Categorizer (`backend/categorizer.py` + `category_rules` table in `db.py`)
- Add `category_rules` table in `backend/db.py`: `(id, shop_id, pattern, category, source, confidence, created_at)` with `UNIQUE(shop_id, pattern)`.
- Tier 1: ERP shorthand group map (`NAB` -> `Nabiał`, `PIECZ` -> `Pieczywo`, `NAPOJE GAZ.` -> `Napoje gazowane`, `CHEM.GOSP` -> `Chemia domowa`, `ELEKTRO` -> `Elektronarzędzia`, etc.) + rich Polish retail keyword/stem taxonomy (~300+ stems across all 26 grocery & home/garden categories) + saved `category_rules`.
- Tier 2: Catalog token similarity against already-categorized products in the same shop (if >= 0.45 Jaccard/token match, inherit category).
- Tier 3: Optional batched LLM call (ONLY when `LLM_API_KEY` or Ollama is active and items remain unmatched): batches up to 50 unmatched product names into ONE structured JSON request, persists learned patterns to `category_rules` so it never pays twice!
- Endpoints in `backend/main.py`:
  - `POST /api/products/auto-categorize` body `{ dry_run?: bool = False, only_uncategorized?: bool = True }` -> returns `{ categorized_count, unchanged_count, method_counts: { rules, taxonomy, similarity, llm }, breakdown: [{ category, count }], samples: [{ product_id, name, old_category, new_category, method, confidence }] }`
  - `POST /api/products/bulk-category` body `{ product_ids: list[int], category: str }` -> updates category for all selected products in one transaction, returns `{ updated_count, category }`

### 4. Real-Scale API Upgrades (`backend/queries.py`, `backend/main.py`, `backend/schemas.py`)
- **Paginated `GET /api/products`**:
  - Params: `q: str = ""`, `category: str = ""`, `stock_filter: Literal["all", "low", "out", "uncategorized"] = "all"`, `supplier_id: int | None = None`, `sort: Literal["urgency", "name", "stock_asc", "stock_desc", "sales_desc"] = "urgency"`, `page: int = 1`, `page_size: int = 50` (ge=1, le=500).
  - Returns `{ items, total, page, page_size, total_pages, categories, category_counts: [{ category, count, low_count, out_count }], uncategorized_count }`.
- **Upgraded `GET /api/dashboard`**:
  - Keep existing keys (`shop`, `kpis`, `sales_by_day`, `critical_stock`, `recent_activity`) AND add:
    - `uncategorized_count`: int
    - `category_health`: `[{ category, total_skus, low_count, out_count, inventory_value_pln, sales_7d_pln }]` (sorted by low_count desc)
    - `supplier_refills`: `[{ supplier_id, supplier_name, supplier_email, items_count, critical_count, total_pln, min_order_pln, below_min_order, lead_time_days, items: [{ product_id, sku, name, stock_qty, min_stock, qty, unit, unit_price, days_left }], email_subject, email_body }]`
    - `incoming_deliveries`: `[{ id, order_number, supplier_id, counterparty_name, status, expected_date, items_count, total_pln }]` (open supplier orders)
- **Update `.env.example`**: set recommended default `LLM_MODEL=gpt-6-luna` with short note on `claude-haiku-5-5` and `gemini-3.5-flash-lite` (still empty `LLM_API_KEY=` for keyless default).
- **Ensure `backend/agent.py` stays fast and accurate at 1,000+ SKU scale** (queries SQLite directly, handles category queries, supplier refill queries, product weekly forecasts, and uncategorized counts cleanly).

### 5. Focused Verification & Tests (`tests/`)
- Update existing tests for the new 500+/1,000+ SKU scale and add focused high-signal tests for:
  - `.epp` (EDI++) parsing & normalization
  - 3-tier categorizer (ERP shorthand, Polish keyword taxonomy, catalog similarity, bulk category update)
  - Paginated `/api/products` filtering & sorting at 500-1,000+ SKU scale
  - Seeding speed & scale verification (`>= 500` products in Shop 1, `>= 1000` in Shop 2)
- Delete any stale `data/stok.db` after testing so first real run starts fresh.
- Run `uv run pytest` and verify ALL tests pass quickly! Return a concise summary of changes, exact SKU counts, seeding time, and pytest results.

## Użytkownik (2026-12-14 06:54:01 UTC)

Upgrade the **Stok** backend in `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL` from a small 50-item demo to **real Polish retail scale (500 to 1,000+ SKUs per shop)**, add a **3-tier hybrid product categorizer**, add **InsERT `.epp` (EDI++) import support**, and add **real-scale pagination, category health, and supplier-grouped batch ordering endpoints**.

You own ONLY:
- `backend/`
- `data/samples/`
- `tests/`
- `.env.example`
Do NOT touch `frontend/`, `README.md`, or run `git commit`.
STRICT RULE: ZERO code comments anywhere in Python files. ZERO em/en dashes in Polish user-facing strings.

### 1. Realistic Large-Scale Synthetic Sample Shops (`backend/samples.py` + `data/samples/`)
- Keep generation deterministic (`random.Random(seed)`) and FAST (< 1.5 seconds total using batch `executemany` inside a single SQLite transaction!). Zero real or private data.
- **Shop 1 (`grocery_small`): `Delikatesy Zielony Róg`**
  - **500-550 realistic Polish grocery SKUs** across 14 categories (`Nabiał`, `Pieczywo`, `Wędliny i mięso`, `Owoce i warzywa`, `Wody i soki`, `Napoje gazowane`, `Kawa i herbata`, `Słodycze i przekąski`, `Produkty sypkie`, `Konserwy i sosy`, `Mrożonki`, `Chemia domowa`, `Kosmetyki i higiena`, `Dla zwierząt`).
  - Generate authentic Polish product names (brand + product + variant + pack size, e.g. `"Mleko Łaciate 3,2% 1L"`, `"Jogurt naturalny Bakoma 400g"`, `"Woda Żywiec Zdrój niegaz. 1,5L"`, `"Kawa mielona Jacobs Kronung 250g"`, etc. — realistic combinations with zero duplicates, valid EAN-13 check digits, realistic VAT 5%/8%/23%, purchase/sell prices with realistic margins 18-38%).
  - **10 realistic suppliers** with realistic lead times (1-4 days) and `min_order_pln` (300-1500 zł).
  - Leave **~14
<truncated 4559 bytes>
e_size: int = 50` (ge=1, le=500).
  - Returns `{ items, total, page, page_size, total_pages, categories, category_counts: [{ category, count, low_count, out_count }], uncategorized_count }`.
- **Upgraded `GET /api/dashboard`**:
  - Keep existing keys (`shop`, `kpis`, `sales_by_day`, `critical_stock`, `recent_activity`) AND add:
    - `uncategorized_count`: int
    - `category_health`: `[{ category, total_skus, low_count, out_count, inventory_value_pln, sales_7d_pln }]` (sorted by low_count desc)
    - `supplier_refills`: `[{ supplier_id, supplier_name, supplier_email, items_count, critical_count, total_pln, min_order_pln, below_min_order, lead_time_days, items: [{ product_id, sku, name, stock_qty, min_stock, qty, unit, unit_price, days_left }], email_subject, email_body }]`
    - `incoming_deliveries`: `[{ id, order_number, supplier_id, counterparty_name, status, expected_date, items_count, total_pln }]` (open supplier orders)
- **Update `.env.example`**: set recommended default `LLM_MODEL=gpt-6-luna` with short note on `claude-haiku-5-5` and `gemini-3.5-flash-lite` (still empty `LLM_API_KEY=` for keyless default).
- **Ensure `backend/agent.py` stays fast and accurate at 1,000+ SKU scale** (queries SQLite directly, handles category queries, supplier refill queries, product weekly forecasts, and uncategorized counts cleanly).

### 5. Focused Verification & Tests (`tests/`)
- Update existing tests for the new 500+/1,000+ SKU scale and add focused high-signal tests for:
  - `.epp` (EDI++) parsing & normalization
  - 3-tier categorizer (ERP shorthand, Polish keyword taxonomy, catalog similarity, bulk category update)
  - Paginated `/api/products` filtering & sorting at 500-1,000+ SKU scale
  - Seeding speed & scale verification (`>= 500` products in Shop 1, `>= 1000` in Shop 2)
- Delete any stale `data/stok.db` after testing so first real run starts fresh.
- Run `uv run pytest` and verify ALL tests pass quickly! Return a concise summary of changes, exact SKU counts, seeding time, and pytest results.

<details><summary>Rozumowanie agenta (2026-12-14 06:54:01)</summary>

Target path limits restrict modifications strictly to backend components, test suites, and sample data while protecting frontend files and version control history. Reviewing project layout within those boundaries to verify file structures and configurations before proceeding.

</details>

**Polecenie** (2026-12-14 06:54:06, kod wyjścia: None)

```
Get-ChildItem -Path "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL" -Recurse -Depth 2 | Select-Object FullName
```

<details><summary>Wynik</summary>

```
The tool's output was truncated due to being too long. You can find the full output in a file at file://~/.t3/userdata/providers/antigravity/ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32/antigravity-acp/brain/c05cb638-3f4a-49a3-b389-ce5de774772b/.system_generated/steps/2/output.txt.

Here is a preview with the middle of the output truncated:
Command exited with code 0.

Command output:

FullName                                                                                                               
--------                                                                                                               
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.pytest_cache                                                
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv                                                        
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend                                                      
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\data                                                         
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend                                                     
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests                                                        
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.env.example                                                 
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.gitignore                                                   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\AGENTS.md                                                    
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\pyproject.toml                                               
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\uv.lock                           
<truncated 6220 bytes>
ach\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\app.js                                           
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\dom.js                                           
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\icons.js                                         
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\labels.js                                        
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\store.js                                         
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\ui.js                                            
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\__pycache__                                            
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\conftest.py                                            
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_agent.py                                          
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_forecast.py                                       
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_ledger.py                                         
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_normalizer.py                                     
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\__pycache__\conftest.cpython-314-pytest-9.2.0.pyc      
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\__pycache__\test_agent.cpython-314-pytest-9.2.0.pyc    
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\__pycache__\test_forecast.cpython-314-pytest-9.2.0.pyc 
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\__pycache__\test_ledger.cpython-314-pytest-9.2.0.pyc   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\__pycache__\test_normalizer.cpython-314-pytest-9.2.0...
```

</details>

**Polecenie** (2026-12-14 06:54:11, kod wyjścia: None)

```
Get-ChildItem -Path "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend" -File | Select-Object Name
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:

Name         
----         
agent.py     
config.py    
db.py        
forecast.py  
llm.py       
main.py      
normalizer.py
queries.py   
samples.py   
schemas.py   
textutil.py  
__init__.py
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\AGENTS.md (2026-12-14 06:54:11)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\AGENTS.md",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\AGENTS.md"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-25 of 25
1: # SKLEP-PANEL (Stok)
2: 
3: Local-first control panel for small and medium retail/grocery shops.
4: 
5: ## Architecture
6: - `backend/`: Python 3.12 + FastAPI + SQLite (`uv` managed)
7:   - `backend/main.py`: FastAPI entrypoint + static file hosting for `frontend/`
8:   - `backend/db.py`: SQLite schema, WAL mode, shop isolation, seed helpers
9:   - `backend/normalizer.py`: Universal Polish POS/ERP CSV & JSON import normalizer (encoding/delimiter detection, fuzzy Polish/English column mapping, optional LLM fallback)
10:   - `backend/forecast.py`: Sales velocity, days-of-cover, reorder suggestion, auto-refill email draft, packing hints, email text parser
11:   - `backend/agent.py`: Shop AI agent (keyless deterministic Polish NLU + SQL analytics default, optional Ollama local LLM, optional OpenAI-compatible API)
12:   - `backend/samples.py`: Generators & raw sample export files for two synthetic shops (Delikatesy Zielony Rog, Dom i Ogrod Kwadrat)
13: - `frontend/`: Vanilla HTML/CSS/ESM JS control center served directly by FastAPI (zero build step) with 3 switchable visual directions (A, B, C) matching `scratch/design/sklep-panel/`
14: - `data/samples/`: Realistic raw messy exports (CSV/JSON) with zero real or private data
15: - `tests/`: Focused pytest tests on stock ledger invariants, normalizer edge cases, forecast math, and agent answers
16: 
17: ## Commands
18: - Run app (single command): `uv run stok`
19: - Run tests: `uv run pytest`
20: 
21: ## Rules
22: - No code comments.
23: - Keep UI labels short and clear in Polish; README stays short in English.
24: - Keep `.pen` design files outside the repository in `ANTIG/scratch/design/sklep-panel/`.
25: - Keyless mode must work out of the box with zero API keys configured.
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.env.example (2026-12-14 06:54:11)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\.env.example",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\.env.example"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-28 of 28
1: # App server
2: STOK_HOST=127.0.0.1
3: STOK_PORT=8000
4: STOK_DB_PATH=data/stok.db
5: 
6: # AI Shop Agent mode:
7: #   auto   = uses LLM_API_KEY if set, else OLLAMA_MODEL if reachable, else local keyless engine
8: #   local  = always runs without external API keys or LLM calls (default keyless mode)
9: #   ollama = local Ollama server (http://127.0.0.1:11434)
10: #   api    = OpenAI-compatible cloud API (OpenAI, OpenRouter, Groq, Anthropic proxy, etc.)
11: AGENT_MODE=auto
12: 
13: # Optional local LLM (Ollama)
14: OLLAMA_BASE_URL=http://127.0.0.1:11434
15: OLLAMA_MODEL=qwen2.5:7b
16: 
17: # Optional paid/cloud LLM API (leave empty for keyless mode)
18: LLM_API_KEY=
19: LLM_BASE_URL=https://api.openai.com/v1
20: LLM_MODEL=gpt-4o-mini
21: 
22: # Optional external integrations (leave empty to run in local simulation mode)
23: SMTP_HOST=
24: SMTP_USER=
25: SMTP_PASS=
26: COURIER_API_KEY=
27: ACCOUNTING_API_KEY=
28: PAYMENT_API_KEY=
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\pyproject.toml (2026-12-14 06:54:11)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\pyproject.toml",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\pyproject.toml"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-31 of 31
1: [project]
2: name = "stok"
3: version = "0.1.0"
4: description = "Local-first control panel for small and medium retail shops"
5: requires-python = ">=3.12"
6: dependencies = [
7:     "fastapi>=0.115",
8:     "uvicorn>=0.30",
9:     "python-multipart>=0.0.9",
10:     "pydantic>=2.7",
11:     "httpx>=0.27",
12:     "python-dotenv>=1.0",
13: ]
14: 
15: [project.scripts]
16: stok = "backend.main:run"
17: 
18: [dependency-groups]
19: dev = ["pytest>=8.2"]
20: 
21: [build-system]
22: requires = ["hatchling"]
23: build-backend = "hatchling.build"
24: 
25: [tool.hatch.build.targets.wheel]
26: packages = ["backend"]
27: 
28: [tool.pytest.ini_options]
29: testpaths = ["tests"]
30: addopts = "-q"
31: filterwarnings = ["ignore:Using .httpx. with .starlette.testclient."]
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\config.py (2026-12-14 06:54:15)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\config.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\config.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-64 of 64
1: import os
2: from dataclasses import dataclass
3: from pathlib import Path
4: 
5: from dotenv import load_dotenv
6: 
7: ROOT_DIR = Path(__file__).resolve().parent.parent
8: FRONTEND_DIR = ROOT_DIR / "frontend"
9: SAMPLES_DIR = ROOT_DIR / "data" / "samples"
10: 
11: load_dotenv(ROOT_DIR / ".env", override=False)
12: 
13: 
14: @dataclass(frozen=True)
15: class Settings:
16:     host: str
17:     port: int
18:     db_path: Path
19:     agent_mode: str
20:     ollama_base_url: str
21:     ollama_model: str
22:     llm_api_key: str
23:     llm_base_url: str
24:     llm_model: str
25:     smtp_host: str
26:     courier_api_key: str
27:     accounting_api_key: str
28:     payment_api_key: str
29: 
30: 
31: def _env(name: str, default: str = "") -> str:
32:     value = os.environ.get(name)
33:     if value is None:
34:         return default
35:     value = value.strip()
36:     return value if value else default
37: 
38: 
39: def get_settings() -> Settings:
40:     db_path = Path(_env("STOK_DB_PATH", "data/stok.db"))
41:     if not db_path.is_absolute():
42:         db_path = ROOT_DIR / db_path
43:     try:
44:         port = int(_env("STOK_PORT", "8000"))
45:     except ValueError:
46:         port = 8000
47:     mode = _env("AGENT_MODE", "auto").lower()
48:     if mode not in {"auto", "local", "ollama", "api"}:
49:         mode = "auto"
50:     return Settings(
51:         host=_env("STOK_HOST", "127.0.0.1"),
52:         port=port,
53:         db_path=db_path,
54:         agent_mode=mode,
55:         ollama_base_url=_env("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
56:         ollama_model=_env("OLLAMA_MODEL", ""),
57:         llm_api_key=_env("LLM_API_KEY", ""),
58:         llm_base_url=_env("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
59:         llm_model=_env("LLM_MODEL", "gpt-4o-mini"),
60:         smtp_host=_env("SMTP_HOST", ""),
61:         courier_api_key=_env("COURIER_API_KEY", ""),
62:         accounting_api_key=_env("ACCOUNTING_API_KEY", ""),
63:         payment_api_key=_env("PAYMENT_API_KEY", ""),
64:     )
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\db.py (2026-12-14 06:54:15)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\db.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\db.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-681 of 681
1: import json
2: import sqlite3
3: from contextlib import contextmanager
4: from datetime import date, datetime, timedelta
5: from pathlib import Path
6: 
7: SCHEMA = """
8: CREATE TABLE IF NOT EXISTS shops (
9:     id INTEGER PRIMARY KEY,
10:     code TEXT NOT NULL UNIQUE,
11:     name TEXT NOT NULL,
12:     kind TEXT NOT NULL,
13:     description TEXT NOT NULL DEFAULT '',
14:     created_at TEXT NOT NULL
15: );
16: CREATE TABLE IF NOT EXISTS suppliers (
17:     id INTEGER PRIMARY KEY,
18:     shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
19:     name TEXT NOT NULL,
20:     email TEXT NOT NULL DEFAULT '',
21:     phone TEXT NOT NULL DEFAULT '',
22:     lead_time_days INTEGER NOT NULL DEFAULT 3 CHECK (lead_time_days >= 0),
23:     min_order_pln REAL NOT NULL DEFAULT 0 CHECK (min_order_pln >= 0),
24:     notes TEXT NOT NULL DEFAULT '',
25:     UNIQUE (shop_id, name)
26: );
27: CREATE TABLE IF NOT EXISTS products (
28:     id INTEGER PRIMARY KEY,
29:     shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
30:     sku TEXT NOT NULL,
31:     ean TEXT,
32:     name TEXT NOT NULL,
33:     category TEXT NOT NULL DEFAULT 'Bez kategorii',
34:     unit TEXT NOT NULL DEFAULT 'szt',
35:     purchase_price REAL NOT NULL DEFAULT 0 CHECK (purchase_price >= 0),
36:     sell_price REAL NOT NULL DEFAULT 0 CHECK (sell_price >= 0),
37:     vat_rate REAL NOT NULL DEFAULT 23 CHECK (vat_rate >= 0 AND vat_rate <= 100),
38:     stock_qty REAL NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
39:     min_stock REAL NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
40:     supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
41:     weight_kg REAL,
42:     volume_l REAL,
43:     active INTEGER NOT NULL DEFAULT 1,
44:     created_at TEXT NOT NULL,
45:     updated_at TEXT NOT NULL,
46:     UNIQUE (shop_id, sku)
47: );
48: CREATE INDEX IF NOT EXISTS ix_products_shop ON products(shop_id, active);
49: CREATE TA
<truncated 27154 bytes>
    raise InputError("Stan nie może być ujemny")
645:             current = conn.execute("SELECT stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()["stock_qty"]
646:             change_stock(conn, shop_id, product_id, float(stock) - current, reason, "product")
647: 
648: 
649: def delete_product(conn: sqlite3.Connection, shop_id: int, product_id: int) -> None:
650:     with transaction(conn):
651:         product_row(conn, shop_id, product_id)
652:         referenced = conn.execute(
653:             "SELECT EXISTS (SELECT 1 FROM sale_items WHERE product_id = :p) "
654:             "OR EXISTS (SELECT 1 FROM order_items WHERE product_id = :p) "
655:             "OR EXISTS (SELECT 1 FROM receipt_items WHERE product_id = :p) AS used",
656:             {"p": product_id},
657:         ).fetchone()["used"]
658:         if referenced:
659:             conn.execute("UPDATE products SET active = 0, updated_at = ? WHERE id = ?", (now_iso(), product_id))
660:         else:
661:             conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
662: 
663: 
664: def create_supplier(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
665:     with transaction(conn):
666:         clash = conn.execute("SELECT id FROM suppliers WHERE shop_id = ? AND name = ?", (shop_id, data["name"])).fetchone()
667:         if clash:
668:             raise ConflictError(f"Dostawca {data['name']} już istnieje")
669:         cur = conn.execute(
670:             "INSERT INTO suppliers (shop_id, name, email, phone, lead_time_days, min_order_pln, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
671:             (
672:                 shop_id,
673:                 data["name"],
674:                 data.get("email") or "",
675:                 data.get("phone") or "",
676:                 int(3 if data.get("lead_time_days") is None else data["lead_time_days"]),
677:                 float(data.get("min_order_pln") or 0),
678:                 data.get("notes") or "",
679:             ),
680:         )
681:     return cur.lastrowid
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\schemas.py (2026-12-14 06:54:15)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\schemas.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\schemas.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-196 of 196
1: from datetime import date, datetime
2: from typing import Literal
3: 
4: from pydantic import BaseModel, Field, field_validator
5: 
6: OrderStatus = Literal["draft", "sent", "received", "cancelled"]
7: InvoiceStatus = Literal["paid", "unpaid", "overdue", "refunded"]
8: PaymentMethod = Literal["card", "cash", "blik", "transfer"]
9: 
10: 
11: def _iso_date(value: str | None) -> str | None:
12:     if value is None or value == "":
13:         return None
14:     return date.fromisoformat(str(value)[:10]).isoformat()
15: 
16: 
17: class ShopSwitch(BaseModel):
18:     shop_id: int
19: 
20: 
21: class LoadSample(BaseModel):
22:     sample_key: Literal["grocery_small", "home_medium"]
23: 
24: 
25: class ProductCreate(BaseModel):
26:     sku: str = Field(min_length=1, max_length=64)
27:     ean: str | None = Field(default=None, max_length=32)
28:     name: str = Field(min_length=1, max_length=200)
29:     category: str = Field(default="Bez kategorii", max_length=100)
30:     unit: str = Field(default="szt", max_length=16)
31:     purchase_price: float = Field(default=0, ge=0)
32:     sell_price: float = Field(default=0, ge=0)
33:     vat_rate: float = Field(default=23, ge=0, le=100)
34:     stock_qty: float = Field(default=0, ge=0)
35:     min_stock: float = Field(default=0, ge=0)
36:     supplier_id: int | None = None
37: 
38:     @field_validator("sku", "name", "category", "unit")
39:     @classmethod
40:     def strip_text(cls, value: str) -> str:
41:         value = value.strip()
42:         if not value:
43:             raise ValueError("Pole nie może być puste")
44:         return value
45: 
46: 
47: class ProductUpdate(BaseModel):
48:     sku: str | None = Field(default=None, min_length=1, max_length=64)
49:     ean: str | None = Field(default=None, max_length=32)
50:     name: str | None = Field(default=None, min_length=1, max_length=200)
51:     category: str | None = Field(default=None, min_length=1, ma
<truncated 2958 bytes>
BaseModel):
134:     product_id: int
135:     qty: float = Field(gt=0)
136: 
137: 
138: class InvoiceCreate(BaseModel):
139:     doc_type: Literal["invoice", "return"]
140:     counterparty: str = Field(min_length=1, max_length=200)
141:     issue_date: str | None = None
142:     due_date: str | None = None
143:     total_net: float | None = Field(default=None, ge=0)
144:     vat_rate: float = Field(default=23, ge=0, le=100)
145:     status: InvoiceStatus | None = None
146:     notes: str = Field(default="", max_length=1000)
147:     return_items: list[ReturnItemIn] | None = None
148: 
149:     @field_validator("issue_date", "due_date")
150:     @classmethod
151:     def valid_date(cls, value: str | None) -> str | None:
152:         return _iso_date(value)
153: 
154: 
155: class InvoicePatch(BaseModel):
156:     status: InvoiceStatus | None = None
157:     accounting_exported: bool | None = None
158: 
159: 
160: class ImportPreviewText(BaseModel):
161:     raw_text: str = Field(min_length=1)
162:     filename: str = "import.csv"
163:     delimiter: str | None = None
164: 
165: 
166: class ImportCommit(BaseModel):
167:     raw_text: str = Field(min_length=1)
168:     filename: str = "import.csv"
169:     mapping: dict[str, str]
170:     delimiter: str | None = None
171:     shop_name: str | None = Field(default=None, max_length=200)
172:     mode: Literal["merge", "new_shop"] = "merge"
173:     save_profile_name: str | None = Field(default=None, max_length=100)
174:     encoding: str | None = None
175: 
176: 
177: class SampleKey(BaseModel):
178:     key: str
179: 
180: 
181: class RefillCreate(BaseModel):
182:     supplier_id: int
183: 
184: 
185: class ParseEmail(BaseModel):
186:     email_text: str = Field(min_length=1, max_length=20000)
187: 
188: 
189: class ChatTurn(BaseModel):
190:     role: Literal["user", "assistant"]
191:     content: str
192: 
193: 
194: class AgentChat(BaseModel):
195:     message: str = Field(min_length=1, max_length=4000)
196:     history: list[ChatTurn] = Field(default_factory=list)
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\textutil.py (2026-12-14 06:54:16)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\textutil.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\textutil.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-173 of 173
1: import math
2: import re
3: import unicodedata
4: from datetime import date, datetime
5: from difflib import SequenceMatcher
6: 
7: _POLISH_L = str.maketrans({"ł": "l", "Ł": "L"})
8: _TOKEN_RE = re.compile(r"[a-z0-9]+(?:,[0-9]+)?")
9: _CURRENCY_RE = re.compile(r"(z[łl]|pln|eur|€|\$)", re.IGNORECASE)
10: _SCI_RE = re.compile(r"^-?\d+(?:[.,]\d+)?[eE][+-]?\d+$")
11: 
12: 
13: def fold(text) -> str:
14:     if text is None:
15:         return ""
16:     value = str(text).translate(_POLISH_L)
17:     value = unicodedata.normalize("NFKD", value)
18:     value = "".join(ch for ch in value if not unicodedata.combining(ch))
19:     return value.lower()
20: 
21: 
22: def tokens(text) -> list[str]:
23:     return _TOKEN_RE.findall(fold(text))
24: 
25: 
26: def slug(text) -> str:
27:     return re.sub(r"[^a-z0-9]+", "_", fold(text)).strip("_")
28: 
29: 
30: def _common_prefix(a: str, b: str) -> int:
31:     n = 0
32:     for x, y in zip(a, b):
33:         if x != y:
34:             break
35:         n += 1
36:     return n
37: 
38: 
39: def plural(n: int, one: str, few: str, many: str) -> str:
40:     if n == 1:
41:         return one
42:     if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
43:         return few
44:     return many
45: 
46: 
47: def stem(token: str) -> str:
48:     base = re.sub(r"[aeiouy]+$", "", token)
49:     return re.sub(r"i?e(?=[a-z]$)", "", base)
50: 
51: 
52: def token_similarity(a: str, b: str) -> float:
53:     if a == b:
54:         return 1.0
55:     if any(ch.isdigit() for ch in a) or any(ch.isdigit() for ch in b):
56:         return 0.0
57:     shortest = min(len(a), len(b))
58:     if shortest < 3:
59:         return 0.0
60:     prefix = _common_prefix(a, b)
61:     if prefix >= 4 or (prefix == shortest and shortest >= 3):
62:         return 0.75 + 0.25 * prefix / max(len(a), len(b))
63:     if shortest >= 4 and len(stem(a)) >= 3 and stem(a) == stem(b):
64:         return 0.85
65: 
<truncated 1775 bytes>
nite(number) else None
112: 
113: 
114: def _group_thousands(integer: int) -> str:
115:     raw = f"{integer:,}"
116:     return raw.replace(",", " ")
117: 
118: 
119: def fmt_number(value: float, decimals: int = 2, trim: bool = False) -> str:
120:     value = float(value or 0)
121:     negative = value < 0
122:     rounded = round(abs(value), decimals)
123:     integer = int(rounded)
124:     fraction = rounded - integer
125:     text = _group_thousands(integer)
126:     if decimals > 0:
127:         frac_text = f"{fraction:.{decimals}f}"[2:]
128:         if trim:
129:             frac_text = frac_text.rstrip("0")
130:         if frac_text:
131:             text = f"{text},{frac_text}"
132:     return f"-{text}" if negative and rounded else text
133: 
134: 
135: def fmt_pln(value: float) -> str:
136:     return f"{fmt_number(value, 2)} zł"
137: 
138: 
139: def fmt_qty(value: float, unit: str = "szt") -> str:
140:     return f"{fmt_number(value, 2, trim=True)} {unit}".strip()
141: 
142: 
143: def fmt_days(days: float | None, lang: str = "pl") -> str:
144:     if days is None:
145:         return "brak sprzedaży" if lang == "pl" else "no sales"
146:     if lang == "en":
147:         text = f"{days:.1f}".rstrip("0").rstrip(".")
148:         return f"{text} day" + ("" if days == 1 else "s")
149:     text = fmt_number(days, 1, trim=True)
150:     if days != int(days):
151:         return f"{text} dnia"
152:     if int(days) == 1:
153:         return "1 dzień"
154:     return f"{text} dni"
155: 
156: 
157: def fmt_date(value) -> str:
158:     if not value:
159:         return ""
160:     if isinstance(value, (date, datetime)):
161:         d = value
162:     else:
163:         try:
164:             d = datetime.fromisoformat(str(value))
165:         except ValueError:
166:             return str(value)
167:     return d.strftime("%d.%m.%Y")
168: 
169: 
170: def no_dashes(text: str) -> str:
171:     text = re.sub(r"\s*[\u2014\u2013]\s*", ", ", text)
172:     text = re.sub(r"\s+-\s+", ", ", text)
173:     return text
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\llm.py (2026-12-14 06:54:16)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\llm.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\llm.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-111 of 111
1: import json
2: import re
3: import time
4: 
5: import httpx
6: 
7: from .config import Settings
8: 
9: _OLLAMA_CACHE: dict = {"key": None, "at": 0.0, "ok": False}
10: _OLLAMA_TTL_SECONDS = 30.0
11: 
12: 
13: class LLMError(Exception):
14:     pass
15: 
16: 
17: def ollama_available(settings: Settings) -> bool:
18:     if not settings.ollama_model or not settings.ollama_base_url:
19:         return False
20:     key = (settings.ollama_base_url, settings.ollama_model)
21:     now = time.monotonic()
22:     if _OLLAMA_CACHE["key"] == key and now - _OLLAMA_CACHE["at"] < _OLLAMA_TTL_SECONDS:
23:         return _OLLAMA_CACHE["ok"]
24:     ok = False
25:     try:
26:         response = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=0.8)
27:         if response.status_code == 200:
28:             names = [m.get("name", "") for m in response.json().get("models", [])]
29:             model = settings.ollama_model
30:             ok = any(n == model or n == f"{model}:latest" for n in names)
31:     except (httpx.HTTPError, ValueError):
32:         ok = False
33:     _OLLAMA_CACHE.update({"key": key, "at": now, "ok": ok})
34:     return ok
35: 
36: 
37: def configured_providers(settings: Settings) -> dict:
38:     return {
39:         "api": bool(settings.llm_api_key),
40:         "ollama": ollama_available(settings) if settings.agent_mode in {"auto", "ollama"} else False,
41:         "local": True,
42:     }
43: 
44: 
45: def resolve_mode(settings: Settings) -> str:
46:     mode = settings.agent_mode
47:     if mode == "local":
48:         return "local"
49:     if mode == "api":
50:         return "api" if settings.llm_api_key else "local"
51:     if mode == "ollama":
52:         return "ollama" if ollama_available(settings) else "local"
53:     if settings.llm_api_key:
54:         return "api"
55:     if ollama_available(settings):
56:         return "ollama"
57:     return "local"
58: 
59: 
60: def model
<truncated 240 bytes>
list[dict], mode: str, settings: Settings, json_mode: bool = False, timeout: float = 45.0) -> str:
69:     try:
70:         if mode == "api":
71:             payload = {"model": settings.llm_model, "messages": messages, "temperature": 0.2}
72:             if json_mode:
73:                 payload["response_format"] = {"type": "json_object"}
74:             response = httpx.post(
75:                 f"{settings.llm_base_url}/chat/completions",
76:                 headers={"Authorization": f"Bearer {settings.llm_api_key}"},
77:                 json=payload,
78:                 timeout=timeout,
79:             )
80:             response.raise_for_status()
81:             return response.json()["choices"][0]["message"]["content"] or ""
82:         if mode == "ollama":
83:             payload = {
84:                 "model": settings.ollama_model,
85:                 "messages": messages,
86:                 "stream": False,
87:                 "options": {"temperature": 0.2},
88:             }
89:             if json_mode:
90:                 payload["format"] = "json"
91:             response = httpx.post(f"{settings.ollama_base_url}/api/chat", json=payload, timeout=timeout)
92:             response.raise_for_status()
93:             return response.json()["message"]["content"] or ""
94:     except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
95:         raise LLMError(str(exc)) from exc
96:     raise LLMError("No LLM provider in local mode")
97: 
98: 
99: def chat_json(messages: list[dict], mode: str, settings: Settings, timeout: float = 30.0) -> dict | None:
100:     try:
101:         content = chat(messages, mode, settings, json_mode=True, timeout=timeout)
102:     except LLMError:
103:         return None
104:     match = re.search(r"\{.*\}", content, re.DOTALL)
105:     if not match:
106:         return None
107:     try:
108:         data = json.loads(match.group(0))
109:     except json.JSONDecodeError:
110:         return None
111:     return data if isinstance(data, dict) else None
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\main.py (2026-12-14 06:54:19)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\main.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\main.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-385 of 385
1: import mimetypes
2: import sqlite3
3: from pathlib import Path
4: from typing import Literal
5: 
6: import uvicorn
7: from fastapi import APIRouter, Depends, FastAPI, Query, Request
8: from fastapi.responses import FileResponse, JSONResponse
9: from starlette.concurrency import run_in_threadpool
10: 
11: from . import agent, db, forecast, normalizer, queries, samples
12: from .config import FRONTEND_DIR, get_settings
13: from .schemas import (
14:     AgentChat,
15:     ImportCommit,
16:     ImportPreviewText,
17:     InvoiceCreate,
18:     InvoicePatch,
19:     LoadSample,
20:     OrderCreate,
21:     OrderStatusPatch,
22:     ParseEmail,
23:     ProductCreate,
24:     ProductUpdate,
25:     ReceiptCreate,
26:     RefillCreate,
27:     SaleCreate,
28:     SampleKey,
29:     ShopSwitch,
30:     StockPatch,
31:     SupplierCreate,
32: )
33: 
34: for _type, _ext in (
35:     ("application/javascript", ".js"),
36:     ("application/javascript", ".mjs"),
37:     ("text/css", ".css"),
38:     ("image/svg+xml", ".svg"),
39:     ("application/json", ".json"),
40:     ("font/woff2", ".woff2"),
41:     ("application/manifest+json", ".webmanifest"),
42: ):
43:     mimetypes.add_type(_type, _ext)
44: 
45: MAX_UPLOAD_BYTES = 10 * 1024 * 1024
46: 
47: api = APIRouter(prefix="/api")
48: 
49: 
50: def get_conn(request: Request):
51:     conn = db.connect(request.app.state.db_path)
52:     try:
53:         yield conn
54:     finally:
55:         conn.close()
56: 
57: 
58: Conn = Depends(get_conn)
59: 
60: 
61: def active(conn: sqlite3.Connection) -> int:
62:     return db.active_shop_id(conn)
63: 
64: 
65: @api.get("/health")
66: def health():
67:     return {"status": "ok"}
68: 
69: 
70: @api.get("/shops")
71: def shops(conn=Conn):
72:     return queries.list_shops(conn)
73: 
74: 
75: @api.post("/shops/switch")
76: def switch_shop(body: ShopSwitch, conn=Conn):
77:     with db.transaction(conn):
78:         db.set_active_s
<truncated 10578 bytes>
e_in_schema=False)
345:     def static_file(path: str):
346:         if path.startswith("api/") or path == "api":
347:             return JSONResponse(status_code=404, content={"detail": "Not Found"})
348:         root = app.state.frontend_dir.resolve()
349:         target = (root / path).resolve()
350:         if root in target.parents and target.is_file():
351:             return FileResponse(target, headers={"Cache-Control": "no-cache"})
352:         index_file = root / "index.html"
353:         if "." not in Path(path).name and index_file.is_file():
354:             return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
355:         return JSONResponse(status_code=404, content={"detail": "Not Found"})
356: 
357: 
358: def create_app(db_path: Path | str | None = None, frontend_dir: Path | str | None = None) -> FastAPI:
359:     settings = get_settings()
360:     path = Path(db_path) if db_path else settings.db_path
361:     path.parent.mkdir(parents=True, exist_ok=True)
362:     conn = db.connect(path)
363:     try:
364:         db.init_schema(conn)
365:         samples.ensure_seeded(conn)
366:     finally:
367:         conn.close()
368:     app = FastAPI(title="Stok", version="0.1.0")
369:     app.state.db_path = path
370:     app.state.frontend_dir = Path(frontend_dir) if frontend_dir else FRONTEND_DIR
371:     app.add_exception_handler(db.NotFoundError, _error(404))
372:     app.add_exception_handler(db.ConflictError, _error(409))
373:     app.add_exception_handler(db.InputError, _error(400))
374:     app.add_exception_handler(normalizer.ImportFormatError, _error(400))
375:     app.add_exception_handler(sqlite3.IntegrityError, _error(409))
376:     app.include_router(api)
377:     _frontend_routes(app)
378:     return app
379: 
380: 
381: def run() -> None:
382:     settings = get_settings()
383:     app = create_app()
384:     print(f"Stok: http://{settings.host}:{settings.port}  (baza: {settings.db_path})")
385:     uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\queries.py (2026-12-14 06:54:19)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\queries.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\queries.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-474 of 474
1: import json
2: import sqlite3
3: from datetime import date, timedelta
4: 
5: from . import db, forecast
6: from .config import Settings
7: from .textutil import fold
8: 
9: 
10: def shop_dict(conn: sqlite3.Connection, shop_id: int) -> dict:
11:     shop = db.get_shop(conn, shop_id)
12:     counts = conn.execute(
13:         "SELECT COUNT(*) AS n, SUM(CASE WHEN stock_qty <= min_stock THEN 1 ELSE 0 END) AS low "
14:         "FROM products WHERE shop_id = ? AND active = 1",
15:         (shop_id,),
16:     ).fetchone()
17:     return {
18:         "id": shop["id"],
19:         "code": shop["code"],
20:         "name": shop["name"],
21:         "kind": shop["kind"],
22:         "description": shop["description"],
23:         "product_count": counts["n"] or 0,
24:         "low_stock_count": counts["low"] or 0,
25:     }
26: 
27: 
28: def list_shops(conn: sqlite3.Connection) -> dict:
29:     ids = [r["id"] for r in conn.execute("SELECT id FROM shops ORDER BY id").fetchall()]
30:     return {"active_shop_id": db.active_shop_id(conn), "shops": [shop_dict(conn, i) for i in ids]}
31: 
32: 
33: def shop_stats(conn: sqlite3.Connection, shop_id: int) -> dict:
34:     def count(table: str) -> int:
35:         return conn.execute(f"SELECT COUNT(*) AS n FROM {table} WHERE shop_id = ?", (shop_id,)).fetchone()["n"]
36: 
37:     return {
38:         "products": count("products"),
39:         "suppliers": count("suppliers"),
40:         "sales": count("sales"),
41:         "orders": count("orders"),
42:         "receipts": count("receipts"),
43:         "invoices": count("invoices"),
44:     }
45: 
46: 
47: def product_dict(row: sqlite3.Row, metric: forecast.Metric | None) -> dict:
48:     return {
49:         "id": row["id"],
50:         "sku": row["sku"],
51:         "ean": row["ean"],
52:         "name": row["name"],
53:         "category": row["category"],
54:         "unit": row["unit"],
55:         "purchase_price": row["
<truncated 17957 bytes>
["total_pln"],
441:             "pending_orders_count": pending,
442:             "unpaid_invoices_count": len(unpaid_invoices(conn, shop_id)),
443:         },
444:         "sales_by_day": sales_by_day(conn, shop_id),
445:         "critical_stock": critical_stock(conn, shop_id, metrics),
446:         "recent_activity": recent_activity(conn, shop_id),
447:     }
448: 
449: 
450: def external_connectors(conn: sqlite3.Connection, shop_id: int, settings: Settings) -> list[dict]:
451:     def latest(sql: str) -> str | None:
452:         row = conn.execute(sql, (shop_id,)).fetchone()
453:         return row["at"] if row and row["at"] else None
454: 
455:     specs = [
456:         ("payments", "Płatności", "Przelewy24 / Terminal POS", settings.payment_api_key, latest("SELECT MAX(sold_at) AS at FROM sales WHERE shop_id = ?")),
457:         ("couriers", "Kurierzy i dostawcy", "InPost / DPD / Hurtownie", settings.courier_api_key, latest("SELECT MAX(received_at) AS at FROM receipts WHERE shop_id = ?")),
458:         ("accounting", "Księgowość", "JPK / KSeF CSV", settings.accounting_api_key, latest("SELECT MAX(issue_date) AS at FROM invoices WHERE shop_id = ?")),
459:         ("notifications", "Mail / SMS / Alerty", "SMTP / SMSAPI", settings.smtp_host, db.now_iso()),
460:     ]
461:     return [
462:         {"key": key, "label": label, "provider": provider, "mode": "live" if secret else "simulation", "connected": bool(secret), "last_sync": last}
463:         for key, label, provider, secret, last in specs
464:     ]
465: 
466: 
467: def automations_overview(conn: sqlite3.Connection, shop_id: int, settings: Settings) -> dict:
468:     metrics = forecast.shop_metrics(conn, shop_id)
469:     return {
470:         "forecasts": forecast.forecasts(conn, shop_id, metrics),
471:         "auto_refill_drafts": forecast.refill_drafts(conn, shop_id, metrics),
472:         "packing_suggestions": forecast.packing_suggestions(conn, shop_id),
473:         "external_connectors": external_connectors(conn, shop_id, settings),
474:     }
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py (2026-12-14 06:54:19)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\forecast.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\forecast.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-505 of 505
1: import math
2: import re
3: import sqlite3
4: from dataclasses import dataclass
5: from datetime import date, timedelta
6: 
7: from . import db, llm
8: from .config import Settings
9: from .textutil import fmt_date, fmt_number, fmt_pln, fmt_qty, fold, match_tokens, parse_number, tokens
10: 
11: DEFAULT_LEAD_TIME_DAYS = 3
12: SAFETY_DAYS = 7
13: WEIGHT_7D = 0.6
14: 
15: 
16: @dataclass
17: class Metric:
18:     product_id: int
19:     sold_7d: float
20:     sold_30d: float
21:     avg_daily: float
22:     predicted_next_7d: float
23:     days_left: float | None
24:     incoming: float
25:     lead_time_days: int
26:     recommended_order: float
27: 
28: 
29: def weighted_daily(sold_7d: float, sold_30d: float) -> float:
30:     return WEIGHT_7D * sold_7d / 7 + (1 - WEIGHT_7D) * sold_30d / 30
31: 
32: 
33: def days_of_cover(stock_qty: float, avg_daily: float) -> float | None:
34:     if avg_daily <= 0:
35:         return None
36:     return round(max(stock_qty, 0.0) / avg_daily, 1)
37: 
38: 
39: PERISHABLE_SAFETY_DAYS = (("pieczyw", 1), ("nabial", 3), ("owoc", 3), ("warzyw", 3))
40: 
41: 
42: def safety_days(category: str | None) -> int:
43:     folded = fold(category)
44:     for key, days in PERISHABLE_SAFETY_DAYS:
45:         if key in folded:
46:             return days
47:     return SAFETY_DAYS
48: 
49: 
50: def recommended_order(
51:     avg_daily: float,
52:     stock_qty: float,
53:     incoming: float,
54:     lead_time_days: int,
55:     min_stock: float,
56:     cover_days: int = SAFETY_DAYS,
57: ) -> float:
58:     target = max(avg_daily * (lead_time_days + cover_days), min_stock)
59:     need = target - max(stock_qty, 0.0) - incoming
60:     if need <= 1e-9:
61:         return 0
62:     return math.ceil(round(need, 6))
63: 
64: 
65: def sales_totals(conn: sqlite3.Connection, shop_id: int, ref_date: date) -> dict[int, tuple[float, float]]:
66:     start30 = (ref_date - timedelta(days=29)).isoforma
<truncated 19646 bytes>
[int, dict] = {}
466:     unmatched = []
467:     for segment in _SPLIT_RE.split(email_text):
468:         segment = segment.strip(" .,:-\t")
469:         if not segment:
470:             continue
471:         qty, span = _pick_qty(segment)
472:         if qty is None or qty <= 0:
473:             continue
474:         text = segment[: span[0]] + " " + segment[span[1]:]
475:         candidates = match_catalog(text, products)
476:         if not candidates:
477:             if re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3,}", text):
478:                 unmatched.append(segment)
479:             continue
480:         product, primary, total = candidates[0]
481:         confidence = round(min(0.99, 0.55 + 0.35 * primary + (0.08 if len(candidates) == 1 else 0)), 2)
482:         entry = matched.setdefault(
483:             product["id"],
484:             {"product_id": product["id"], "product_name": product["name"], "qty": 0.0, "unit": product["unit"], "confidence": confidence},
485:         )
486:         entry["qty"] = round(entry["qty"] + qty, 3)
487:         entry["confidence"] = max(entry["confidence"], confidence)
488:     if not matched and settings is not None:
489:         for product_text, qty in _llm_lines(email_text, settings):
490:             candidates = match_catalog(product_text, products)
491:             if not candidates:
492:                 unmatched.append(f"{product_text} {fmt_number(qty, 2, trim=True)}")
493:                 continue
494:             product = candidates[0][0]
495:             entry = matched.setdefault(
496:                 product["id"],
497:                 {"product_id": product["id"], "product_name": product["name"], "qty": 0.0, "unit": product["unit"], "confidence": 0.75},
498:             )
499:             entry["qty"] = round(entry["qty"] + qty, 3)
500:     return {
501:         "parsed_type": parsed_type,
502:         "counterparty": counterparty,
503:         "matched_items": list(matched.values()),
504:         "unmatched_lines": unmatched,
505:     }
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py (2026-12-14 06:54:24)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\normalizer.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\normalizer.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-626 of 626
1: import csv
2: import io
3: import json
4: import re
5: import sqlite3
6: from collections import Counter
7: from dataclasses import dataclass, field
8: from difflib import SequenceMatcher
9: 
10: from . import db, llm
11: from .config import Settings
12: from .textutil import fold, parse_number, plural, slug
13: 
14: CANONICAL_FIELDS = (
15:     "sku",
16:     "ean",
17:     "name",
18:     "category",
19:     "unit",
20:     "stock_qty",
21:     "min_stock",
22:     "purchase_price",
23:     "sell_price",
24:     "vat_rate",
25:     "supplier_name",
26: )
27: 
28: STRONG_SYNONYMS = {
29:     "sku": ["sku", "sku_code", "indeks", "index", "kod_towaru", "symbol", "kod_wewnetrzny", "product_code", "item_code", "id_towaru", "nr_katalogowy", "symbol_towaru", "kod_produktu", "article", "art_no"],
30:     "ean": ["ean", "ean13", "ean_13", "kod_kreskowy", "barcode", "gtin", "kod_ean", "ean_code", "kod_paskowy"],
31:     "name": ["nazwa", "nazwa_towaru", "nazwa_produktu", "name", "product_name", "product_title", "title", "towar", "item_name", "nazwa_pelna"],
32:     "category": ["kategoria", "grupa", "grupa_towarowa", "category", "cat_name", "category_name", "dzial", "kategoria_produktu", "product_group", "rodzaj"],
33:     "unit": ["jm", "j_m", "jednostka", "jednostka_miary", "unit", "uom", "unit_of_measure"],
34:     "stock_qty": ["stan", "stan_mag", "stan_magazynowy", "ilosc", "qty", "quantity", "stock", "qty_available", "stock_qty", "dostepne", "available", "on_hand", "stan_aktualny", "ilosc_dostepna"],
35:     "min_stock": ["stan_min", "stan_minimalny", "min_stock", "min_level", "minimum", "reorder_level", "min_qty", "stan_minimum", "zapas_min", "safety_stock"],
36:     "purchase_price": ["cena_zakupu", "cena_zak", "net_buy", "purchase_price", "cost", "koszt", "cena_zakupu_netto", "buy_price", "cena_nabycia", "purchase_net", "cost_price"],
37:     "sell_price": ["cena_detal", "cena_detaliczna", "cena_sprzedazy"
<truncated 25287 bytes>
:                     row["category"] or "Bez kategorii",
588:                     row["unit"] or "szt",
589:                     row["purchase_price"] or 0.0,
590:                     row["sell_price"] or 0.0,
591:                     23.0 if row["vat_rate"] is None else row["vat_rate"],
592:                     row["min_stock"] or 0.0,
593:                     supplier_id,
594:                     stamp,
595:                     stamp,
596:                 ),
597:             )
598:             if row["stock_qty"]:
599:                 db.change_stock(conn, shop_id, cur.lastrowid, row["stock_qty"], f"Import {filename}", "import")
600:             imported += 1
601:         if save_profile_name:
602:             conn.execute(
603:                 "INSERT INTO import_profiles (name, source_system, delimiter, encoding, mapping_json, created_at) VALUES (?, ?, ?, ?, ?, ?) "
604:                 "ON CONFLICT(name) DO UPDATE SET source_system = excluded.source_system, delimiter = excluded.delimiter, "
605:                 "encoding = excluded.encoding, mapping_json = excluded.mapping_json",
606:                 (save_profile_name, detect_system(source), source.detected_delimiter, encoding, json.dumps(mapping, ensure_ascii=False), db.now_iso()),
607:             )
608:     warnings.extend(summarize_notes(notes))
609:     return {"imported_count": imported, "updated_count": updated, "skipped_count": skipped, "warnings": warnings, "shop_id": shop_id}
610: 
611: 
612: def list_profiles(conn: sqlite3.Connection) -> dict:
613:     rows = conn.execute("SELECT * FROM import_profiles ORDER BY name").fetchall()
614:     return {
615:         "items": [
616:             {
617:                 "id": r["id"],
618:                 "name": r["name"],
619:                 "source_system": r["source_system"],
620:                 "delimiter": r["delimiter"],
621:                 "encoding": r["encoding"],
622:                 "mapping_json": r["mapping_json"],
623:             }
624:             for r in rows
625:         ]
626:     }
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py (2026-12-14 06:54:25)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\agent.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\agent.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-650 of 650
1: import json
2: import math
3: import re
4: import sqlite3
5: from dataclasses import dataclass, field
6: from datetime import timedelta
7: 
8: from . import db, forecast, llm, queries
9: from .config import Settings
10: from .textutil import fmt_date, fmt_days, fmt_number, fmt_pln, fold, no_dashes, plural, token_similarity, tokens
11: 
12: FORECAST_WORDS = (
13:     "potrzeb", "prognoz", "nastepny tydzien", "przyszly tydzien", "nastepnego tygodnia", "przyszlego tygodnia",
14:     "na tydzien", "tygodniow", "next week", "forecast", "will i need", "need for", "weekly",
15: )
16: INVOICE_WORDS = ("faktur", "invoice", "nieoplacon", "zaleg", "platnosc", "unpaid", "overdue")
17: ORDER_WORDS = ("zamowien", "orders", "pending order", "open order", "w drodze", "dostawy")
18: REORDER_WORDS = (
19:     "zamowic", "domowic", "dokupic", "uzupelnic", "zamawiac", "reorder", "should i order", "need to order",
20:     "what to order", "restock", "co kupic",
21: )
22: LOW_WORDS = (
23:     "konczy", "skoncz", "brakuje", "braki", "niski stan", "niskie stan", "niskim stan", "malo ", "alarm", "alert",
24:     "krytyczn", "running low", "low stock", "running out", "out of stock", "wyczerp",
25: )
26: CATEGORY_WORDS = ("kategori", "category", "dzial", "grupa", "grupy")
27: SALES_WORDS = ("sprzedaz", "sprzedal", "sprzedaj", "utarg", "obrot", "przychod", "revenue", "sales", "sold", "zarobil", "paragon")
28: TOP_WORDS = ("najlepiej", "najczesciej", "bestseller", " top ", "best sell", "best-sell", "most popular", "najpopularniejsz", "hity")
29: EN_WORDS = {"how", "what", "which", "show", "have", "much", "many", "stock", "need", "next", "week", "sales", "best", "open", "unpaid", "invoices", "orders", "running", "low", "the", "is", "are", "do", "my", "category"}
30: PL_WORDS = {"ile", "jak", "jaka", "jaki", "jakie", "co", "czy", "mam", "jest", "sie", "pokaz", "sprzedaz", "musze", "kategorii", "faktury", "zamowienia", "na", "w"}
31: STO
<truncated 33178 bytes>
 llm.chat(build_messages(conn, shop_id, message, history, answer), mode, settings).strip()
600:             if generated:
601:                 reply, used = generated, mode
602:         except llm.LLMError:
603:             pass
604:     return {
605:         "reply": no_dashes(reply),
606:         "mode_used": used,
607:         "data_cards": answer.data_cards,
608:         "suggested_action": answer.suggested_action,
609:     }
610: 
611: 
612: SUGGESTIONS = {
613:     "grocery_small": [
614:         "Ile mam mleka?",
615:         "Ile mleka potrzebuję na następny tydzień, biorąc pod uwagę tygodniową sprzedaż?",
616:         "Co się kończy?",
617:         "Co muszę zamówić na przyszły tydzień?",
618:         "Jaki jest stan kategorii nabiał?",
619:         "Jaka była sprzedaż w tym tygodniu?",
620:         "Czy są nieopłacone faktury?",
621:     ],
622:     "home_medium": [
623:         "Ile mam lampek choinkowych?",
624:         "Ile soli drogowej potrzebuję na następny tydzień?",
625:         "Co się kończy?",
626:         "Co muszę zamówić na przyszły tydzień?",
627:         "Pokaż kategorię sezonowe",
628:         "Jakie produkty sprzedają się najlepiej?",
629:         "Jakie mam otwarte zamówienia?",
630:     ],
631: }
632: GENERIC_SUGGESTIONS = [
633:     "Co się kończy?",
634:     "Co muszę zamówić na przyszły tydzień?",
635:     "Jaka była sprzedaż w tym tygodniu?",
636:     "Jakie produkty sprzedają się najlepiej?",
637:     "Jakie mam otwarte zamówienia?",
638:     "Czy są nieopłacone faktury?",
639: ]
640: 
641: 
642: def status(conn: sqlite3.Connection, shop_id: int, settings: Settings) -> dict:
643:     mode = llm.resolve_mode(settings)
644:     shop = db.get_shop(conn, shop_id)
645:     return {
646:         "active_mode": mode,
647:         "model": llm.model_name(settings, mode),
648:         "configured_providers": llm.configured_providers(settings),
649:         "suggested_questions": SUGGESTIONS.get(shop["kind"], GENERIC_SUGGESTIONS),
650:     }
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py (2026-12-14 06:54:25)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\samples.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\samples.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-739 of 739
1: import csv
2: import io
3: import json
4: import math
5: import random
6: import sqlite3
7: from dataclasses import dataclass, field
8: from datetime import date, datetime, time, timedelta
9: from pathlib import Path
10: 
11: from . import db
12: from .config import SAMPLES_DIR
13: 
14: SAMPLE_DAYS = 30
15: TODAY_FRACTION = 0.45
16: 
17: 
18: @dataclass
19: class Item:
20:     sku: str
21:     name: str
22:     category: str
23:     unit: str
24:     buy: float
25:     sell: float
26:     vat: float
27:     rate: float
28:     min_stock: float
29:     supplier: str
30:     ean: str
31:     stock: float | None = None
32:     trend: float = 0.0
33:     weight: float | None = None
34:     volume: float | None = None
35:     maxq: int = 3
36: 
37: 
38: @dataclass
39: class ShopSpec:
40:     key: str
41:     name: str
42:     description: str
43:     suppliers: list[tuple]
44:     catalog: list[tuple]
45:     weekday_factor: tuple
46:     hours: dict
47:     payments: tuple
48:     cover: dict
49:     supplier_orders: list[tuple]
50:     standalone_receipts: list[tuple]
51:     customer_orders: list[tuple]
52:     extra_invoices: list[tuple]
53:     items: list[Item] = field(default_factory=list)
54: 
55: 
56: def ean13(body12: str) -> str:
57:     total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(body12))
58:     return body12 + str((10 - total % 10) % 10)
59: 
60: 
61: def build_items(catalog: list[tuple]) -> list[Item]:
62:     items = []
63:     counters: dict[int, int] = {}
64:     for category, supplier, company, rows in catalog:
65:         for row in rows:
66:             counters[company] = counters.get(company, 0) + 1
67:             index = counters[company]
68:             sku, name, unit, buy, sell, vat, rate, min_stock, *rest = row
69:             opts = rest[0] if rest else {}
70:             items.append(
71:                 Item(
72:                     sku=sku,
73:            
<truncated 41477 bytes>
"para"}[item.unit],
703:             "stock": {"qty_available": str(stock) if rng.random() < 0.4 else stock, "qty_reserved": rng.choice([0, 0, 1, 2]), "min_level": item.min_stock},
704:             "prices": {"net_buy": item.buy, "gross_sell": gross, "vat": rng.choice([f"{int(item.vat)}%", int(item.vat)])},
705:             "supplier": {"name": supplier_name, "lead_days": lead},
706:             "channels": ["sklep", "allegro"] if rng.random() < 0.6 else ["sklep"],
707:         })
708:     for sku, ean, title, cat_id, cat, buy, gross, vat, supplier, min_level in SUBIEKT_NEW:
709:         lead = next(row[4] for row in HOME.suppliers if row[1] == supplier)
710:         products.append({
711:             "id": len(products) + 1001,
712:             "sku_code": sku,
713:             "ean13": ean13(ean) if ean else ean,
714:             "product_title": title,
715:             "status": "active",
716:             "category": {"cat_id": cat_id, "cat_name": cat},
717:             "unit": "szt.",
718:             "stock": {"qty_available": rng.randint(3, 25), "qty_reserved": 0, "min_level": min_level},
719:             "prices": {"net_buy": buy, "gross_sell": gross, "vat": vat},
720:             "supplier": {"name": supplier, "lead_days": lead},
721:             "channels": ["sklep", "allegro"],
722:         })
723:     feed = {
724:         "export_info": {
725:             "source": "Subiekt GT",
726:             "integration": "BaseLinker",
727:             "warehouse": "Magazyn główny",
728:             "generated_at": "2026-12-13T21:00:00",
729:             "currency": "PLN",
730:         },
731:         "products": products,
732:     }
733:     return (json.dumps(feed, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
734: 
735: 
736: def write_raw_samples(directory: Path = SAMPLES_DIR) -> None:
737:     directory.mkdir(parents=True, exist_ok=True)
738:     (directory / "pcmarket_spozywczy.csv").write_bytes(build_pcmarket_csv())
739:     (directory / "subiekt_dom_ogrod.json").write_bytes(build_subiekt_json())
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\conftest.py (2026-12-14 06:54:29)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\conftest.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\conftest.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-32 of 32
1: import pytest
2: from fastapi.testclient import TestClient
3: 
4: from backend import db
5: from backend.main import create_app
6: 
7: 
8: @pytest.fixture(autouse=True)
9: def keyless_env(monkeypatch):
10:     monkeypatch.setenv("AGENT_MODE", "local")
11:     monkeypatch.setenv("LLM_API_KEY", "")
12:     monkeypatch.setenv("OLLAMA_MODEL", "")
13: 
14: 
15: @pytest.fixture
16: def client(tmp_path):
17:     app = create_app(tmp_path / "stok.db", frontend_dir=tmp_path / "frontend")
18:     with TestClient(app) as test_client:
19:         yield test_client
20: 
21: 
22: @pytest.fixture
23: def conn(tmp_path):
24:     connection = db.connect(tmp_path / "unit.db")
25:     db.init_schema(connection)
26:     yield connection
27:     connection.close()
28: 
29: 
30: def product_by_sku(client, sku):
31:     items = client.get("/api/products").json()["items"]
32:     return next(p for p in items if p["sku"] == sku)
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_agent.py (2026-12-14 06:54:29)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_agent.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_agent.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-75 of 75
1: import math
2: 
3: from conftest import product_by_sku
4: 
5: 
6: def ask(client, message):
7:     response = client.post("/api/agent/chat", json={"message": message})
8:     assert response.status_code == 200
9:     data = response.json()
10:     assert data["mode_used"] == "local"
11:     assert "\u2014" not in data["reply"] and "\u2013" not in data["reply"]
12:     return data
13: 
14: 
15: def card_value(card, label):
16:     return next(r["value"] for r in card["rows"] if r["label"] == label)
17: 
18: 
19: def test_status_is_keyless_by_default(client):
20:     status = client.get("/api/agent/status").json()
21:     assert status["active_mode"] == "local"
22:     assert status["configured_providers"] == {"api": False, "ollama": False, "local": True}
23:     assert status["suggested_questions"]
24: 
25: 
26: def test_weekly_product_forecast_uses_real_numbers(client):
27:     milk = product_by_sku(client, "NAB-001")
28:     forecasts = client.get("/api/automations/overview").json()["forecasts"]
29:     metric = next(f for f in forecasts if f["product_id"] == milk["id"])
30:     predicted = math.ceil(metric["avg_daily"] * 7 - 1e-9)
31:     need = max(0, math.ceil(predicted - milk["stock_qty"] - metric["incoming_qty"] - 1e-9))
32: 
33:     data = ask(client, "ile mleka potrzebuje na nastepny tydzien biorac pod uwage tygodniowa sprzedaz?")
34:     card = next(c for c in data["data_cards"] if c["title"] == milk["name"])
35:     assert card_value(card, "Prognoza 7 dni") == f"{predicted} szt"
36:     assert card_value(card, "Stan") == "6 szt"
37:     assert card_value(card, "Do dokupienia") == f"{need} szt"
38:     assert f"dokupić {need} szt" in data["reply"]
39:     assert data["suggested_action"]["type"] == "create_refill_order"
40: 
41: 
42: def test_single_product_stock_question(client):
43:     data = ask(client, "Ile mam masła?")
44:     assert data["reply"].startswith("Masło ekstra 82% 200 g: 5 szt.")
45:     assert "Poniżej minimum 12 szt" in data["reply"]
46: 
47: 
48: def test_low_stock_query_lists_critical_items_and_offers_refill(client):
49:     low = client.get("/api/products?stock_filter=low").json()["items"]
50:     data = ask(client, "co sie konczy?")
51:     rows = data["data_cards"][0]["rows"]
52:     assert data["reply"].startswith(f"Kończy się {len(rows)} ")
53:     assert "Cukier biały 1 kg (brak na stanie)" in data["reply"]
54:     assert {r["label"] for r in rows} >= {p["name"] for p in low}
55:     action = data["suggested_action"]
56:     created = client.post("/api/automations/create-refill-order", json={"supplier_id": action["payload"]["supplier_id"]})
57:     assert created.status_code == 200
58: 
59: 
60: def test_category_query(client):
61:     dairy = client.get("/api/products", params={"category": "Nabiał"}).json()["items"]
62:     data = ask(client, "jaki jest stan kategorii nabial?")
63:     assert data["reply"].startswith(f"Kategoria Nabiał: {len(dairy)} produktów")
64:     value = sum(p["stock_qty"] * p["purchase_price"] for p in dairy)
65:     assert f"{value:,.2f}".replace(",", " ").replace(".", ",") in data["reply"]
66:     assert len(data["data_cards"][0]["rows"]) == len(dairy)
67: 
68: 
69: def test_intents_route_to_the_right_answers(client):
70:     assert ask(client, "co musze zamowic na przyszly tydzien?")["reply"].startswith("Zamów ")
71:     assert ask(client, "jaka byla sprzedaz w tym tygodniu?")["reply"].startswith("Sprzedaż z ostatnich 7 dni:")
72:     assert ask(client, "jakie produkty sprzedaja sie najlepiej?")["reply"].startswith("Najlepiej sprzedają się")
73:     assert ask(client, "jakie mam otwarte zamowienia?")["reply"].startswith("Masz 2 otwarte zamówienia")
74:     assert ask(client, "czy sa nieoplacone faktury?")["reply"].startswith("Masz 3 nieopłacone faktury")
75:     assert ask(client, "What is running low?")["reply"].endswith("draft order for the supplier.")
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_forecast.py (2026-12-14 06:54:29)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_forecast.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_forecast.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-87 of 87
1: from datetime import datetime, timedelta
2: 
3: import pytest
4: 
5: from backend import db, forecast
6: 
7: 
8: def make_product(conn, category="Napoje", lead_time=3, min_stock=0):
9:     shop_id = db.create_shop(conn, f"test-{category}", "Sklep testowy", "imported")
10:     supplier_id = db.create_supplier(conn, shop_id, {"name": "Hurtownia Test", "lead_time_days": lead_time})
11:     product_id = db.create_product(
12:         conn,
13:         shop_id,
14:         {"sku": "T-1", "name": "Woda 1,5 l", "category": category, "unit": "szt", "purchase_price": 1.0, "sell_price": 2.0, "stock_qty": 500, "min_stock": min_stock, "supplier_id": supplier_id},
15:     )
16:     return shop_id, supplier_id, product_id
17: 
18: 
19: def sell(conn, shop_id, product_id, days_ago, qty):
20:     stamp = (datetime.combine(db.today(), datetime.min.time()) - timedelta(days=days_ago) + timedelta(hours=12)).isoformat()
21:     db.create_sale(conn, shop_id, [{"product_id": product_id, "qty": qty}], sold_at=stamp)
22: 
23: 
24: def seed_history(conn, shop_id, product_id):
25:     for day in range(7):
26:         sell(conn, shop_id, product_id, day, 2)
27:     for day in range(7, 30):
28:         sell(conn, shop_id, product_id, day, 30 / 23)
29:     sell(conn, shop_id, product_id, 40, 99)
30:     db.adjust_stock(conn, shop_id, product_id, None, 10, "Inwentaryzacja")
31: 
32: 
33: def test_weighted_velocity_days_left_and_reorder(conn):
34:     shop_id, _, product_id = make_product(conn)
35:     seed_history(conn, shop_id, product_id)
36:     m = forecast.shop_metrics(conn, shop_id)[product_id]
37:     expected_avg = 0.6 * 14 / 7 + 0.4 * 44 / 30
38:     assert m.sold_7d == 14 and m.sold_30d == pytest.approx(44)
39:     assert m.avg_daily == round(expected_avg, 2)
40:     assert m.predicted_next_7d == round(expected_avg * 7, 1)
41:     assert m.days_left == round(10 / expected_avg, 1)
42:     assert m.recommended_order == 8
43: 
44: 

<truncated 589 bytes>
sent")
57:     m = forecast.shop_metrics(conn, shop_id)[product_id]
58:     assert (m.incoming, m.recommended_order) == (5, 3)
59:     order("draft")
60:     assert forecast.shop_metrics(conn, shop_id)[product_id].recommended_order == 0
61:     order("received")
62:     m = forecast.shop_metrics(conn, shop_id)[product_id]
63:     assert m.incoming == 10
64:     assert conn.execute("SELECT stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()["stock_qty"] == 15
65: 
66: 
67: def test_zero_velocity_and_perishable_cover(conn):
68:     shop_id, _, product_id = make_product(conn, category="Pieczywo", lead_time=1, min_stock=4)
69:     db.adjust_stock(conn, shop_id, product_id, None, 1, None)
70:     m = forecast.shop_metrics(conn, shop_id)[product_id]
71:     assert (m.avg_daily, m.days_left, m.recommended_order) == (0, None, 3)
72:     assert forecast.recommended_order(10, 5, 0, 1, 0, forecast.safety_days("Pieczywo")) == 15
73:     assert forecast.recommended_order(10, 5, 0, 1, 0, forecast.safety_days("Napoje")) == 75
74: 
75: 
76: def test_refill_order_from_plan_clears_the_draft(client):
77:     drafts = client.get("/api/automations/overview").json()["auto_refill_drafts"]
78:     draft = drafts[0]
79:     assert draft["email_subject"].startswith("Zamówienie towaru:") and draft["supplier_name"] in client.get("/api/suppliers").text
80:     assert "\u2014" not in draft["email_body"] and "\u2013" not in draft["email_body"]
81:     created = client.post("/api/automations/create-refill-order", json={"supplier_id": draft["supplier_id"]})
82:     assert created.status_code == 200
83:     order = created.json()["order"]
84:     assert order["status"] == "draft" and order["total_pln"] == pytest.approx(draft["total_pln"])
85:     remaining = client.get("/api/automations/overview").json()["auto_refill_drafts"]
86:     assert draft["supplier_id"] not in {d["supplier_id"] for d in remaining}
87:     assert client.post("/api/automations/create-refill-order", json={"supplier_id": draft["supplier_id"]}).status_code == 409
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_ledger.py (2026-12-14 06:54:29)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_ledger.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_ledger.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-82 of 82
1: from conftest import product_by_sku
2: 
3: 
4: def test_first_run_seeds_both_shops_with_grocery_active(client):
5:     data = client.get("/api/shops").json()
6:     shops = {s["code"]: s for s in data["shops"]}
7:     assert set(shops) == {"grocery_small", "home_medium"}
8:     assert data["active_shop_id"] == shops["grocery_small"]["id"]
9:     assert 6 <= shops["grocery_small"]["low_stock_count"] <= 8
10:     assert client.get("/").json()["app"] == "Stok"
11: 
12: 
13: def test_receipt_adds_stock(client):
14:     product = product_by_sku(client, "NAB-001")
15:     response = client.post("/api/receipts", json={"items": [{"product_id": product["id"], "qty": 12, "unit_cost": 2.89}]})
16:     assert response.status_code == 201
17:     assert response.json()["item"]["total_pln"] == 34.68
18:     assert product_by_sku(client, "NAB-001")["stock_qty"] == product["stock_qty"] + 12
19: 
20: 
21: def test_supplier_order_received_adds_stock_exactly_once(client):
22:     product = product_by_sku(client, "SYP-003")
23:     order = client.post(
24:         "/api/orders",
25:         json={"order_type": "supplier", "supplier_id": product["supplier_id"], "items": [{"product_id": product["id"], "qty": 20}]},
26:     ).json()["item"]
27:     assert order["items"][0]["unit_price"] == product["purchase_price"]
28:     client.patch(f"/api/orders/{order['id']}/status", json={"status": "sent"})
29:     assert product_by_sku(client, "SYP-003")["stock_qty"] == product["stock_qty"]
30: 
31:     for _ in range(2):
32:         assert client.patch(f"/api/orders/{order['id']}/status", json={"status": "received"}).status_code == 200
33:     assert product_by_sku(client, "SYP-003")["stock_qty"] == product["stock_qty"] + 20
34:     receipts = [r for r in client.get("/api/receipts").json()["items"] if r["order_id"] == order["id"]]
35:     assert len(receipts) == 1 and receipts[0]["items"][0]["qty"] == 20
36: 
37:     assert client.patch(f"/a
<truncated 673 bytes>
lient, "NAB-002")["stock_qty"] == milk["stock_qty"] - 3
49: 
50:     count_before = client.get("/api/sales?days=1").json()["summary"]["count"]
51:     rejected = client.post(
52:         "/api/sales",
53:         json={"payment_method": "cash", "items": [{"product_id": milk["id"], "qty": 1}, {"product_id": sugar["id"], "qty": 2}]},
54:     )
55:     assert rejected.status_code == 409
56:     assert product_by_sku(client, "NAB-002")["stock_qty"] == milk["stock_qty"] - 3
57:     assert product_by_sku(client, "SYP-002")["stock_qty"] == 0
58:     assert client.get("/api/sales?days=1").json()["summary"]["count"] == count_before
59: 
60: 
61: def test_return_invoice_restores_stock(client):
62:     product = product_by_sku(client, "CHE-004")
63:     response = client.post(
64:         "/api/invoices",
65:         json={"doc_type": "return", "counterparty": "Klient detaliczny", "total_net": 20.32, "return_items": [{"product_id": product["id"], "qty": 2}]},
66:     )
67:     assert response.status_code == 201
68:     item = response.json()["item"]
69:     assert item["status"] == "refunded" and item["total_gross"] == 24.99
70:     assert product_by_sku(client, "CHE-004")["stock_qty"] == product["stock_qty"] + 2
71: 
72:     plain = client.post("/api/invoices", json={"doc_type": "invoice", "counterparty": "Bistro", "total_net": 100})
73:     assert plain.json()["item"]["status"] == "unpaid"
74:     assert product_by_sku(client, "CHE-004")["stock_qty"] == product["stock_qty"] + 2
75: 
76: 
77: def test_manual_stock_patch_never_goes_negative(client):
78:     product = product_by_sku(client, "PIE-001")
79:     assert client.patch(f"/api/products/{product['id']}/stock", json={"delta": -(product["stock_qty"] + 1)}).status_code == 409
80:     response = client.patch(f"/api/products/{product['id']}/stock", json={"set_qty": 40, "reason": "Inwentaryzacja"})
81:     assert response.json()["item"]["stock_qty"] == 40
82:     assert client.patch(f"/api/products/{product['id']}/stock", json={"delta": 1, "set_qty": 2}).status_code == 400
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_normalizer.py (2026-12-14 06:54:29)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_normalizer.py",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_normalizer.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-118 of 118
1: import pytest
2: 
3: from backend.normalizer import clean_ean, decode_bytes, parse_vat, suggest_mapping
4: from backend.textutil import parse_number
5: from conftest import product_by_sku
6: 
7: PCMARKET_CP1250 = (
8:     "Raport: stany magazynowe, magazyn MAG1\r\n"
9:     "\r\n"
10:     "Kod_kreskowy;Indeks;Nazwa_towaru ;Grupa;Jm;Stan_mag ;Stan_min;Cena_zakupu;Cena_detal;Stawka_VAT;Dostawca\r\n"
11:     "5901234123457;TST-001;Masło śmietankowe 200 g   ;NABIAŁ;szt.;12,000;5,000;5,40;7,99 zł;5%;Mleczarnia Łąkowa \r\n"
12:     "5,90123E+12;TST-002;Żelki owocowe 90 g;SŁODYCZE;SZT;-3,000;2,000;1,90;3,49;8 %;Hurtownia Słodka\r\n"
13:     ";TST-003;Ręcznik kuchenny;CHEMIA;op.;4,500;1,000;1.234,50;1 999,00 PLN;A;Hurtownia Słodka\r\n"
14:     "RAZEM;;;;;13,500;;;;;\r\n"
15: )
16: 
17: 
18: @pytest.mark.parametrize(
19:     "raw, expected",
20:     [("4,59", 4.59), ("12,99 zł", 12.99), ("1 234,50", 1234.5), ("1.234,50", 1234.5), ("1,234.50", 1234.5), ("PLN 7,99", 7.99), ("12,000", 12.0), ("", None)],
21: )
22: def test_parse_number_handles_polish_formats(raw, expected):
23:     assert parse_number(raw) == expected
24: 
25: 
26: @pytest.mark.parametrize("raw, expected", [("23%", 23), ("8 %", 8), ("5", 5), ("0.23", 23), ("A", 23), ("D", 5), ("zw", 0)])
27: def test_parse_vat(raw, expected):
28:     assert parse_vat(raw) == expected
29: 
30: 
31: def test_decode_detects_cp1250_and_bom():
32:     text, encoding = decode_bytes(PCMARKET_CP1250.encode("cp1250"))
33:     assert encoding == "cp1250" and "Masło" in text
34:     assert decode_bytes("\ufeffNazwa;Ilość".encode("utf-8"))[1] == "utf-8-sig"
35:     assert clean_ean("5,90123E+12") == "5901230000000"
36: 
37: 
38: def test_preview_cp1250_upload_maps_columns_and_flags_quirks(client):
39:     response = client.post(
40:         "/api/import/preview",
41:         files={"file": ("eksport.csv", PCMARKET_CP1250.encode("cp1250"), "text/csv")},
42:     )
43: 
<truncated 2798 bytes>
     "filename": preview["filename"],
87:         "mapping": preview["suggested_mapping"],
88:         "mode": "merge",
89:         "save_profile_name": "PC-Market spożywczy",
90:     }
91:     first = client.post("/api/import/commit", json=body).json()
92:     assert (first["imported_count"], first["updated_count"], first["skipped_count"]) == (15, 32, 0)
93:     assert len(client.get("/api/products").json()["items"]) == before + 15
94:     uht = next(r for r in preview["normalized_rows"] if r["sku"] == "NAB-002")
95:     assert product_by_sku(client, "NAB-002")["stock_qty"] == uht["stock_qty"]
96:     assert product_by_sku(client, "SLO-004")["stock_qty"] == 0
97: 
98:     second = client.post("/api/import/commit", json={**body, "save_profile_name": None}).json()
99:     assert (second["imported_count"], second["updated_count"]) == (0, 47)
100:     assert len(client.get("/api/products").json()["items"]) == before + 15
101: 
102:     again = client.post("/api/import/preview-sample", json={"key": "pcmarket_spozywczy"}).json()
103:     assert again["matched_profile"]["name"] == "PC-Market spożywczy"
104:     assert [p["name"] for p in client.get("/api/import/profiles").json()["items"]] == ["PC-Market spożywczy"]
105: 
106: 
107: def test_commit_new_shop_from_json_feed(client):
108:     preview = client.post("/api/import/preview-sample", json={"key": "subiekt_dom_ogrod"}).json()
109:     result = client.post(
110:         "/api/import/commit",
111:         json={"raw_text": preview["raw_text"], "filename": preview["filename"], "mapping": preview["suggested_mapping"], "mode": "new_shop", "shop_name": "Import Subiekt"},
112:     ).json()
113:     assert result["imported_count"] == preview["row_count"] == 40
114:     shops = client.get("/api/shops").json()
115:     assert shops["active_shop_id"] == result["shop_id"]
116:     assert next(s for s in shops["shops"] if s["id"] == result["shop_id"])["product_count"] == 40
117:     suppliers = client.get("/api/suppliers").json()["items"]
118:     assert len(suppliers) == 5
```

</details>

**Narzędzie `Read`**: Read ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend\js\api.js (2026-12-14 06:54:34)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\frontend\\js\\api.js",
  "path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\frontend\\js\\api.js"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-59 of 59
1: export class ApiError extends Error {
2:   constructor(status, message, body) {
3:     super(message);
4:     this.status = status;
5:     this.body = body;
6:   }
7: }
8: 
9: function detailMessage(data) {
10:   if (!data || typeof data !== 'object') return typeof data === 'string' && data.length < 200 ? data : '';
11:   const { detail } = data;
12:   if (typeof detail === 'string') return detail;
13:   if (Array.isArray(detail) && detail.length) {
14:     const first = detail[0];
15:     const field = Array.isArray(first.loc) ? first.loc.filter((p) => p !== 'body').join('.') : '';
16:     return field ? `${field}: ${first.msg}` : first.msg || 'Niepoprawne dane';
17:   }
18:   return data.message || data.error || '';
19: }
20: 
21: async function request(method, path, body) {
22:   const init = { method, headers: { Accept: 'application/json' } };
23:   if (body instanceof FormData) init.body = body;
24:   else if (body !== undefined) {
25:     init.headers['Content-Type'] = 'application/json';
26:     init.body = JSON.stringify(body);
27:   }
28:   let res;
29:   try {
30:     res = await fetch(`/api${path}`, init);
31:   } catch {
32:     throw new ApiError(0, 'Brak połączenia z serwerem');
33:   }
34:   const text = await res.text();
35:   let data = null;
36:   if (text) {
37:     try {
38:       data = JSON.parse(text);
39:     } catch {
40:       data = text;
41:     }
42:   }
43:   if (!res.ok) throw new ApiError(res.status, detailMessage(data) || `Błąd serwera ${res.status}`, data);
44:   return data;
45: }
46: 
47: export function qs(params) {
48:   const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '');
49:   if (!entries.length) return '';
50:   return `?${new URLSearchParams(entries.map(([k, v]) => [k, String(v)]))}`;
51: }
52: 
53: export const api = {
54:   get: (path) => request('GET', path),
55:   post: (path, body = {}) => request('POST', path, body),
56:   put: (path, body = {}) => request('PUT', path, body),
57:   patch: (path, body = {}) => request('PATCH', path, body),
58:   del: (path) => request('DELETE', path)
59: };
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:54:34)</summary>

Designing the database schema requires adding a dedicated table for category rules to support bulk category updates. Configuration parameters must also be synchronized with environment templates to ensure proper database initialization.

Database cleanup order requires explicit inclusion of the new relation to prevent orphaned records during shop data removal. Performance optimization for large catalogs demands composite indexes on product identifiers and status flags.

Mapping raw ERP shorthands requires robust normalization rules to handle punctuation and spacing variations. Initial grouping assumes direct string matches, but divergent legacy abbreviations like truncated dairy or meat codes necessitate fallback mappings.

Extending the normalization dictionary to home and garden categories reveals overlapping abbreviations between chemical agents and building supplies, requiring context-aware separation. Direct substring checks risk misclassifying household chemical entries as construction materials, demanding stricter pattern boundaries.

Case-insensitive normalization encounters edge cases with uppercase variants like `"NABIAŁ"`, risking direct mapping mismatches against lowercase shorthand keys. Refining normalization logic to evaluate uppercase canonical targets ensures standard matching without altering existing test assertions.

Evaluating expanded multi-word taxomony rules to prevent false positives between overlapping item types, such as distinguishing road salt from baking salt using phrase priority. Longer phrase matches must take precedence over single-stem checks to avoid misclassifying specific household items into generic bulk food categories.

Ambiguous overlaps like water types across beverages and cosmetics require targeted keyword boundaries. Prioritizing specific multi-word tokens resolves cross-category collisions for items like frozen fish fingers versus general snack sticks.

Mapping hardware and lighting inventory reveals potential classification conflicts between general electrical acce
<truncated 4660 bytes>
sh brands like Lubella, Pudliszki, and Hortex provides realistic product variants. Expanding specific grain types, sauces, preserves, and frozen meal varieties ensures accurate categorical distribution across synthetic retail datasets.

Extending synthetic catalog generation to frozen meals, household chemicals, personal care, and pet nutrition incorporating recognizable commercial brands and standardized packaging variations. Integrating established domestic labels ensures realistic distribution profiles across diverse retail inventory categories.

Integrating ten distinct regional suppliers with tailored lead times and minimum order constraints anchors the procurement network. Designating fourteen specific inventory items as uncategorized forces live validation of the auto-categorization engine while preserving critical anchor product classifications.

Structuring the second shop profile requires defining stock distribution parameters to maintain realistic inventory levels alongside active purchase orders, invoices, and returns. Populating the home and garden catalog demands authentic Polish brands across twelve distinct categories ranging from power tools to seasonal supplies. Ensuring precise nomenclature for hand tools and mechanical accessories prevents classification drift during downstream execution.

Populating the hardware and garden catalog segments requires incorporating authentic Polish brands such as Gardena, Substral, and Osram alongside precise technical specifications like dimensions and package volumes. Expanding these product dictionaries ensures realistic distribution profiles for tools, substrates, and electrical supplies.

Populating electrical accessories, paints, building chemicals, and plumbing inventories with recognized brands like Śnieżka, Ceresit, and Grohe, alongside precise variants for cables, sockets, and piping components. Incorporating localized packaging sizes and technical specifications guarantees realistic synthetic catalog distributions across technical retail segments.

</details>
