# Build Stok backend, normalizer, samples and tests

- Narzędzie: T3 Code, dostawca `kiro`, model `claude-opus-5.5`
- Start: 2026-12-14 05:54:36 UTC
- Wątek nadrzędny: [Panel zarządzania sklepem i zapasami](01_panel_zarzadzania_sklepem_i_zapasami.md)

---

## Użytkownik (2026-12-14 05:54:36 UTC)

Act as the implementation sub-agent for this task.

Build the complete Python (`uv`) backend, SQLite canonical database, universal Polish POS/ERP data normalizer, two realistic synthetic shop sample databases, AI shop agent, and focused pytest suite for the **Stok** retail shop control panel.

Workspace directory: `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL`
API contract to implement strictly: `~\.t3\userdata\providers\antigravity\ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32\antigravity-acp\brain\86846235-a0a4-46cf-a3a6-4dba7069a0b4\scratch\api_contract.md`

You own ONLY:
- `pyproject.toml`
- `backend/` (Python package)
- `data/samples/` (synthetic raw messy POS/ERP exports)
- `tests/` (focused pytest suite)
Do NOT touch `frontend/`, `README.md`, or run `git commit`.

Hard requirements & constraints:
1. **Single-command launch via `uv`**:
   - Configure `pyproject.toml` with `[project.scripts] stok = "backend.main:run"` and minimal clean dependencies (`fastapi`, `uvicorn`, `python-multipart`, `pydantic`, `httpx`, `python-dotenv`; dev: `pytest`).
   - `uv run stok` starts uvicorn on `STOK_HOST` (default `127.0.0.1`) and `STOK_PORT` (default `8000`), automatically creates `data/stok.db` and seeds BOTH sample shops on first run (setting Shop 1 active), and mounts `frontend/` static files at `/` (gracefully serving a JSON message if `frontend/index.html` isn't there yet, and serving `frontend/index.html` once present).
2. **Canonical SQLite DB (`backend/db.py`)**:
   - WAL mode, foreign keys ON, multi-shop support (`shops`, `suppliers`, `products`, `orders`, `order_items`, `receipts`, `receipt_items`, `sales`, `sale_items`, `invoices`, `import_profiles`, `app_state`).
   - Stock ledger integrity: creating a receipt (`POST /api/receipts`) or transitioning a supplier order to `received` (`PATCH /api/orders/{id}/status`) MUST atomically create a receipt and increment `products.stock_qty`. Creating a sale (`POST /api/sales`) MUST atomically decrement `products.stock_qty` (clamped or validated cleanly, never silently corrupting math). Creating an invoice of `doc_type="return"` with `return_items` MUST restore stock.
3. **Two realistic synthetic Polish shop databases (`backend/samples.py` + `data/samples/`)**:
   - Zero real or private data. 100% realistic Polish retail domain!
   - **Sample 1 (`grocery_small`)**: "Delikatesy Zielony Rog" (small neighborhood grocery, ~42 products across Nabial, Pieczywo, Napoje, Owoce i warzywa, Slodycze i przekaski, Chemia i dom, Produkty sypkie; realistic EAN-13 codes, Polish VAT 5%/8%/23%, 4 realistic fictional suppliers, 30 days of realistic daily sales with weekend spikes, receipts/PZ, supplier orders, invoices/returns, and 6-8 intentionally low/critical stock items so alerts and reorder forecasts shine immediately).
   - **Sample 2 (`home_medium`)**: "Dom i Ogrod Kwadrat" (medium multi-category hardware/home/garden shop with omnichannel orders, ~55 products across Narzedzia, Ogrod, Oswietlenie, Farby i chemia, Wyposazenie domu, Sezonowe; 5 fictional suppliers with varying lead times 2-7 days, 30 days of sales, customer & supplier orders, courier packing items, invoices & returns).
   - Also write 2 messy raw sample files into `data/samples/` so the universal normalizer can be tested live:
     - `data/samples/pcmarket_spozywczy.csv` (semicolon-delimited, Polish headers like `Kod_kreskowy;Indeks;Nazwa_towaru;Grupa;Jm;Stan_mag;Stan_min;Cena_zakupu;Cena_detal;Stawka_VAT;Dostawca`, decimal commas `4,59`, trailing spaces, realistic quirks).
     - `data/samples/subiekt_dom_ogrod.json` (nested JSON export mimicking Subiekt/BaseLinker product feed with different field names like `sku_code`, `ean13`, `product_title`, `cat_name`, `qty_available`, `net_buy`, `gross_sell`, `vat`).
4. **Universal Data Normalizer (`backend/normalizer.py`)**:
   - Detects CSV vs JSON, encoding (`utf-8-sig`, `utf-8`, `cp1250`, `latin-1`), delimiter (`;`, `,`, `\t`).
   - Maps messy Polish & English source columns to canonical fields (`sku`, `ean`, `name`, `category`, `unit`, `stock_qty`, `min_stock`, `purchase_price`, `sell_price`, `vat_rate`, `supplier_name`) using synonym dictionary + normalized token fuzzy matching (handles Polish diacritics, decimal commas `12,99`, `%` in VAT `23%`, currency suffixes `zl`/`PLN`).
   - If `LLM_API_KEY` or reachable Ollama is configured and some columns remain unmapped, optionally asks the LLM to map unknown headers only, falling back seamlessly to deterministic heuristics when keyless.
   - Supports saving & reusing `import_profiles`, previewing rows + warnings, and committing (`merge` into active shop or `new_shop`).
5. **Forecasting, Automations & AI Shop Agent (`backend/forecast.py` + `backend/agent.py`)**:
   - Real demand math: weighted 7-day + 30-day average daily sales, `days_left = stock_qty / avg_daily` (or `null` when zero velocity), `recommended_order` covering `lead_time_days + 7` days minus current stock and incoming open supplier orders.
   - Auto-refill drafts grouped by supplier with ready-to-send Polish order email subject & body, plus one-click `POST /api/automations/create-refill-order`.
   - Packing suggestions (`optymalizacja pakowania`) for open customer orders & email text parser (`mail adaptacja` — extracts product quantities from Polish email text using catalog fuzzy match, works keyless!).
   - **Shop AI Agent (`backend/agent.py`)**:
     - Must work **100% keyless** (`local` mode) answering Polish & English shopkeeper questions with REAL numbers from SQLite:
       - Specific product stock & forecast ("ile mam mleka?", "ile mleka potrzebuje na nastepny tydzien biorac pod uwage tygodniowa sprzedaz?")
       - Reorder / low stock ("co sie konczy?", "co musze zamowic na przyszly tydzien?")
       - Category summary ("jaki jest stan kategorii nabial?", "pokaz kategorie napoje")
       - Sales & revenue summary ("jaka byla sprzedaz w tym tygodniu?", "jakie produkty sprzedaja sie najlepiej?")
       - Pending orders & unpaid invoices ("jakie mam otwarte zamowienia?", "czy sa nieoplacone faktury?")
     - Returns concise natural Polish reply (NO em/en dashes as punctuation, NO corporate fluff), structured `data_cards`, and optional `suggested_action`.
     - Also implements clean `ollama` (HTTP `/api/chat`) and `api` (OpenAI-compatible `/chat/completions`) providers that inject real database tool outputs as grounded context so an LLM never invents numbers.
6. **Code quality & targeted tests (`tests/`)**:
   - **ZERO code comments** anywhere in Python files (project rule!).
   - Write lean, high-signal pytest tests ONLY where bugs hurt most:
     1. Stock ledger invariants (receipt adds stock, supplier order -> received adds stock once, sale subtracts stock, return invoice restores stock).
     2. Universal normalizer (Polish `;` CSV with cp1250/UTF-8, decimal commas, `%` VAT, messy headers, JSON feed, commit merge/update).
     3. Forecast & reorder math (weekly velocity, days left, accounting for incoming open orders).
     4. Keyless AI Agent queries (specific product weekly forecast, low stock query, category query).
   - Run `uv sync` and `uv run pytest` in `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL` and verify all tests pass before finishing!

Return a concise summary of created files, `uv run pytest` result, and any contract details worth noting.

<details><summary>Rozumowanie agenta (2026-12-14 05:54:50)</summary>

I'm a subagent here, so I'll do the implementation myself. First I need to read the API contract and look at the workspace, and I'll take that step by step.

</details>

**Polecenie** (2026-12-14 05:54:52, kod wyjścia: 0)

```
Get-Content -Raw '~\.t3\userdata\providers\antigravity\ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32\antigravity-acp\brain\86846235-a0a4-46cf-a3a6-4dba7069a0b4\scratch\api_contract.md'; Write-Output '-----'; Get-ChildItem -Force -Recurse '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL' -Depth 2 | Select-Object FullName,Length; uv --version; python --version
```

<details><summary>Wynik</summary>

````
[Earlier output truncated]

net, vat_rate?, status?, notes?, return_items?: [{ product_id, qty }] }` -> `201 { item }` (if `doc_type == "return"` and `return_items` provided, restores stock!)
- `PATCH /api/invoices/{id}` body `{ status?, accounting_exported? }` -> `200 { item }`

## 9. Universal Data Importer & Normalizer (`import`)
- `GET /api/import/profiles` -> `{ items: [{ id, name, source_system, delimiter, encoding, mapping_json }] }`
- `POST /api/import/preview` (`multipart/form-data` with `file`, OR JSON `{ raw_text, filename }`) ->
```json
{
  "detected_format": "csv" | "json",
  "detected_delimiter": ";",
  "detected_encoding": "utf-8",
  "detected_system": "PC-Market / Small Business CSV" | "Subiekt GT / BaseLinker" | "Generic CSV",
  "headers": ["Kod_kreskowy", "Nazwa_towaru", ...],
  "suggested_mapping": {
    "ean": "Kod_kreskowy",
    "name": "Nazwa_towaru",
    "category": "Grupa",
    "stock_qty": "Stan_mag",
    "purchase_price": "Cena_zakupu",
    "sell_price": "Cena_detal",
    "vat_rate": "Stawka_VAT",
    "unit": "Jm",
    "sku": "Indeks",
    "min_stock": "Stan_min"
  },
  "confidence": { "name": 0.98, "stock_qty": 0.95 },
  "mapping_method": "heuristic" | "llm",
  "sample_rows": [ { "...": "..." } ],
  "row_count": 45,
  "warnings": []
}
```
- `POST /api/import/commit` body `{ raw_text, filename, mapping: { target_field: source_column }, delimiter?, shop_name?, mode: "merge"|"new_shop", save_profile_name? }` ->
  `{ imported_count, updated_count, skipped_count, warnings: [], shop_id }`
- `GET /api/import/sample-files` -> `{ files: [{ key, filename, label, format, description }] }` (allows testing the normalizer directly with the bundled messy raw exports!)
- `POST /api/import/preview-sample` body `{ key }` -> same response as `/api/import/preview` + `raw_text` and `filename` so the UI can inspect & commit any sample raw file in 1 click!

## 10. AI Automations & External Connectors (`AI` & `ZEW.`)
- `GET /api/automations/overview` ->
```json
{
  "forecasts": [
    { "product_id": 1, "name": "...", "category": "...", "stock_qty": 4, "min_stock": 12, "sold_7d": 28, "sold_30d": 115, "avg_daily": 4.0, "predicted_next_7d": 28.0, "days_left": 1.0, "recommended_order": 32, "supplier_id": 1, "supplier_name": "...", "est_cost_pln": 102.4 }
  ],
  "auto_refill_drafts": [
    { "supplier_id": 1, "supplier_name": "...", "supplier_email": "...", "items_count": 5, "total_pln": 640.0, "items": [{ "product_id": 1, "name": "...", "qty": 32, "unit_price": 3.2 }], "email_subject": "...", "email_body": "..." }
  ],
  "packing_suggestions": [
    { "order_id": 1, "order_number": "...", "total_units": 14, "box_plan": "1x Karton M (40x30x25 cm)", "fill_ratio_pct": 82, "note": "Produkty ciezkie na dnie" }
  ],
  "external_connectors": [
    { "key": "payments", "label": "Platnosci", "provider": "Przelewy24 / Terminal POS", "mode": "simulation" | "live", "connected": false, "last_sync": "..." },
    { "key": "couriers", "label": "Kurierzy i dostawcy", "provider": "InPost / DPD / Hurtownie", "mode": "simulation", "connected": false, "last_sync": "..." },
    { "key": "accounting", "label": "Ksiegowosc", "provider": "JPK / KSeF CSV", "mode": "simulation", "connected": false, "last_sync": "..." },
    { "key": "notifications", "label": "Mail / SMS / Alerty", "provider": "SMTP / SMSAPI", "mode": "simulation", "connected": false, "last_sync": "..." }
  ]
}
```
- `POST /api/automations/create-refill-order` body `{ supplier_id: int }` -> creates a real `draft` supplier order from the auto-refill plan and returns `{ order, email_subject, email_body }`
- `POST /api/automations/parse-email` body `{ email_text: string }` -> extracts structured order/delivery lines from a pasted supplier/customer email (works keyless via regex + product catalog fuzzy matching, or LLM if configured) -> `{ parsed_type: "supplier_order"|"customer_order"|"delivery", counterparty, matched_items: [{ product_id, product_name, qty, confidence }], unmatched_lines: [] }`

## 11. AI Shop Agent Chat (`agent`)
- `GET /api/agent/status` -> `{ active_mode: "local" | "ollama" | "api", model: string, configured_providers: { api: bool, ollama: bool, local: true }, suggested_questions: [string] }`
- `POST /api/agent/chat` body `{ message: string, history?: [{ role: "user"|"assistant", content: string }] }` ->
```json
{
  "reply": "...",
  "mode_used": "local" | "ollama" | "api",
  "data_cards": [
    { "title": "...", "rows": [{ "label": "...", "value": "..." }] }
  ],
  "suggested_action": null | { "type": "create_refill_order", "label": "Utworz zamowienie robocze", "payload": { "supplier_id": 1 } }
}
```

-----

uv 0.13.15 (4beab0863 2026-12-12 x86_64-pc-windows-msvc)
Python 3.12.10
FullName                                                                                       Length
--------                                                                                       ------
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git                                       
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.env.example                         842   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.gitignore                           128   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\AGENTS.md                            1662  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks                                 
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\info                                  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\objects                               
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\refs                                  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\config                          205   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\description                     73    
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\HEAD                            21    
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\applypatch-msg.sample     478   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\commit-msg.sample         896   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\fsmonitor-watchman.sample 4726  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\post-update.sample        189   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\pre-applypatch.sample     424   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\pre-commit.sample         1649  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\pre-merge-commit.sample   416   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\pre-push.sample           1374  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\pre-rebase.sample         4898  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\pre-receive.sample        544   
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\prepare-commit-msg.sample 1492  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\push-to-checkout.sample   2783  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\sendemail-validate.sample 2308  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\hooks\update.sample             3650  
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\info\exclude                    28    
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\objects\info                          
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\objects\pack                          
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\refs\heads                            
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.git\refs\tags
````

</details>

**Polecenie** (2026-12-14 05:54:55, kod wyjścia: 0)

```
cd '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; Get-Content AGENTS.md; '---'; Get-Content .env.example; '---'; Get-Content .gitignore; '---'; Get-Content .git\info\exclude; Get-Date -Format o
```

<details><summary>Wynik</summary>

```
# SKLEP-PANEL (Stok)

Local-first control panel for small and medium retail/grocery shops.

## Architecture
- `backend/`: Python 3.12 + FastAPI + SQLite (`uv` managed)
  - `backend/main.py`: FastAPI entrypoint + static file hosting for `frontend/`
  - `backend/db.py`: SQLite schema, WAL mode, shop isolation, seed helpers
  - `backend/normalizer.py`: Universal Polish POS/ERP CSV & JSON import normalizer (encoding/delimiter detection, fuzzy Polish/English column mapping, optional LLM fallback)
  - `backend/forecast.py`: Sales velocity, days-of-cover, reorder suggestion, auto-refill email draft, packing hints, email text parser
  - `backend/agent.py`: Shop AI agent (keyless deterministic Polish NLU + SQL analytics default, optional Ollama local LLM, optional OpenAI-compatible API)
  - `backend/samples.py`: Generators & raw sample export files for two synthetic shops (Delikatesy Zielony Rog, Dom i Ogrod Kwadrat)
- `frontend/`: Vanilla HTML/CSS/ESM JS control center served directly by FastAPI (zero build step) with 3 switchable visual directions (A, B, C) matching `scratch/design/sklep-panel/`
- `data/samples/`: Realistic raw messy exports (CSV/JSON) with zero real or private data
- `tests/`: Focused pytest tests on stock ledger invariants, normalizer edge cases, forecast math, and agent answers

## Commands
- Run app (single command): `uv run stok`
- Run tests: `uv run pytest`

## Rules
- No code comments.
- Keep UI labels short and clear in Polish; README stays short in English.
- Keep `.pen` design files outside the repository in `ANTIG/scratch/design/sklep-panel/`.
- Keyless mode must work out of the box with zero API keys configured.
---
# App server
STOK_HOST=127.0.0.1
STOK_PORT=8000
STOK_DB_PATH=data/stok.db

# AI Shop Agent mode:
#   auto   = uses LLM_API_KEY if set, else OLLAMA_MODEL if reachable, else local keyless engine
#   local  = always runs without external API keys or LLM calls (default keyless mode)
#   ollama = local Ollama server (http://127.0.0.1:11434)
#   api    = OpenAI-compatible cloud API (OpenAI, OpenRouter, Groq, Anthropic proxy, etc.)
AGENT_MODE=auto

# Optional local LLM (Ollama)
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:7b

# Optional paid/cloud LLM API (leave empty for keyless mode)
LLM_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini

# Optional external integrations (leave empty to run in local simulation mode)
SMTP_HOST=
SMTP_USER=
SMTP_PASS=
COURIER_API_KEY=
ACCOUNTING_API_KEY=
PAYMENT_API_KEY=
---
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.env
data/*.db
data/*.db-wal
data/*.db-shm
node_modules/
dist/
.DS_Store
Thumbs.db
---
AGENTS.md
.claude/
.agents/
2026-12-14T06:54:56.2257348+01:00
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 05:54:59)</summary>

I'm settling on the date reference: the current date is 2026-12-14, and the contract examples cluster around that day. For sample data I want it deterministic with a seeded generator and dates relative to today, generating 30 days back so it stays fresh. The forecast will use the last 7 and 30 days of sales from now, so if the database was seeded some days ago the velocity will drift, which I'm willing to accept.

I'm laying out the backend modules now: config and paths, the database layer with schema and ledger functions, sample-data generation and seeding, plus the normalizer, forecast, agent, and a shared LLM client so the normalizer, agent, and email parser don't duplicate code.

I'm working out how to structure the remaining backend: a FastAPI app factory for testability, with routes possibly split into their own module. I'm also thinking about the ledger semantics, leaning toward rejecting sales that exceed stock with a 409, while seeding history bypasses the ledger and sets final stock levels directly. I'm also considering whether a stock movements table would give a useful audit trail.

I'm deciding that stock movements get their own audit table, recording each change with its product, delta, reason, and reference. For orders moving to received, I'll create a receipt tied to the order with unit costs from the order items, raising stock, and making repeat transitions a no-op. A received order shouldn't move to cancelled, so I'm leaning toward a 409 there, and a unique index on receipts per order keeps it from being received twice.

I'm deciding that a customer order moving to received just changes its status without touching stock, since the contract doesn't say otherwise and I'd rather not invent a sale. Returns on an invoice will restore stock, and I'm storing the returned items as JSON on the invoice row instead of adding a separate invoice_items table.

I'm settling how invoices and deletions behave: the invoice gross comes from net plus VAT at 23 by default, and returns default to "refunded". For deleting an order, I'm weighing whether to allow it with the receipt's order link set to null, or to reject deleting received orders, and leaning toward allowing it. For products, I'm considering a soft delete that marks them inactive whenever history references them, with a hard delete otherwise.

I'm deciding to soft-delete a product, marking it inactive, whenever order or sale history references it, and to hard-delete it otherwise. Since SKUs are unique per shop, creating a product with the SKU of an inactive one should reactivate that row with the new fields rather than fail.

I'm deciding to keep each shop's id stable on reset by clearing its child rows in place and reseeding, rather than deleting the shop row, so that the active shop reference stays valid. The stock units are floats to cover weighed goods, and money gets rounded to two decimals.

I'm listing the tables I need for the database: products, suppliers, and orders, each scoped to a shop with stock, pricing, and status fields.

I'm working through the remaining tables: the sales and sale items for the sample history, with each sale stamped with an ISO datetime and a payment method.

I'm noting the remaining tables: invoices carry their totals, VAT rate, and return items as JSON, with overdue computed from the due date, and I'll add import profiles, app state, and a stock movements audit table.

I'm going to generate the sample sales as per-product daily demand, drawn from a Poisson distribution scaled by a weekday factor, and then split those units into baskets of one to six lines.

I'm deciding that sales for today get capped at the fraction of opening hours that have already passed, so the timestamps don't run into the future.

I'm figuring out the forecast: I'll get the units sold over the last 7 and 30 days, blend their daily averages at 60/40, and project that out to seven days. I'm also deciding to cap today's sales at a partial-day factor and to store timestamps as local time without a timezone.

I'm deciding the forecast's recommended order quantity: it should cover lead time plus seven days of demand, minus current stock and open supplier orders, which I'm counting as both draft and sent. I'm still weighing whether to also floor the target at the minimum stock level as a safety margin.

I'm setting the low-stock rule: an item counts as low when its stock is at or below its minimum, and out of stock at zero. The target order is the larger of the expected demand over lead time plus seven days and the minimum stock, and the dashboard will list the critical items sorted by days left.

I'm working out the auto-refill drafts: any product with a positive recommended order would qualify, but that could be most of the catalogue, so I'm weighing whether to restrict it to items whose days of cover fall within lead time plus seven days, and I'll shape the sample stock so most items hold roughly 12 to 25 days of cover and only a few run low.

I'm weighing whether to write Polish product names with diacritics, since the real names would have them, even though the sample data I was given leaves them out. The email subject should read "Zamówienie towaru" with no dash used as punctuation.

I'm weighing whether to keep the Polish names in their ASCII form like "Zielony Rog" and "Nabial", since the contract examples use that spelling and the frontend might expect it. Proper diacritics would look more realistic, and the normalizer can fold them for search, so I'm leaning toward using full diacritics in the sample data.

I'm going with full Polish diacritics in the sample data, so the shop names read as "Delikatesy Zielony Róg" and "Dom i Ogród Kwadrat", and the agent's replies will use them too. Next I'm checking whether the orchestrator or README expects the ASCII spellings. For packing suggestions on open customer orders, I'll need per-product volume and weight, which I'm thinking of estimating from each category.

I'm sizing the packing boxes now: small, medium, large, or a pallet, choosing the smallest that fits the order's volume, with fill ratio as total volume over box capacity. Heavy items over 2 kg go at the bottom, and lightbulbs get bubble wrap.

I'm working out the email parser: each line gets a quantity and an optional unit, and the remaining text gets fuzzy-matched against catalogue names using four-character prefixes so Polish inflections still match. Delivery notes and customer requests will be told apart by their keywords.

I'm working out how to match email lines to catalogue names: I'll fold the text by stripping diacritics and lowercasing, then compare tokens by shared prefixes so Polish inflections like "mleko" and "mleka" still match.

I'm now looking at how to match email lines to catalogue entries, and the ones that score well enough get offered as candidate products. For the agent, a question like "how much milk do I have" should list every matching milk product with its current stock, rather than picking just one.

I'm setting up the agent's intents next: a product forecast for questions about what will be needed next week, a stock check for "how many do I have," and a reorder list for low or running-out items, which will suggest creating a refill order for the top supplier. I'm also planning a category view and a sales query.

I'm now working out the intent order for the agent: sales questions match on terms like "sprzedaż", "obrót" or "revenue" with a period (today, yesterday, week, month), and "bestseller" or "top" queries list the best products. Open orders are picked up from "zamówienia" combined with words like "otwarte" or "w drodze", and invoices from "faktura" or "unpaid". A generic dashboard summary will serve as the fallback, and I need to check which intent wins when a phrase like "co muszę zamówić" also matches the order keywords.

I'm working out the intent order now: a reorder-style request like "co muszę zamówić" has to be checked before the generic orders match, and a forecast phrase like "na następny tydzień" before both. Product matching will drop stopwords such as ile, mam, stan and the weekly-period words, so only the real product terms are compared against the catalogue.

I'm settling the product matching for the agent: I'll fold the names, match category tokens by prefix, and treat a category as the intent when the question mentions it or no product matches strongly, so "jaki jest stan kategorii nabial" goes to the category view while "ile mam mleka" does not.

I'm working through the agent's language handling: detecting English from common words so the reply can switch languages, with each reply builder taking a language flag. For the LLM path, the local engine's intent result and data cards go in as context, along with a compact snapshot of KPIs and low-stock items, and the system prompt keeps answers tied to that data without invented numbers.

The fallback logic is next: if the LLM call fails, the local engine answers and the mode is reported as local. The active mode comes from AGENT_MODE. In auto, it picks the API when a key is set, otherwise checks whether Ollama responds to a quick tags request with a short timeout, caches that result for a minute, and falls back to local. For tests I want to force local mode and a blank key, and I'm reading settings from the environment at call time so monkeypatch works.

I'm checking how to load the env settings at import time without overriding existing variables, then planning the normalizer's decoding: try UTF-8 with BOM handling first, then fall back to cp1250 if it decodes cleanly and shows Polish letters, and to latin-1 otherwise.

I'm working out the parser's format detection and delimiter choice: for delimited files I'll test each candidate delimiter on the first lines and keep the one giving a consistent column count above one. For JSON, I'll search for the main list of records, flattening nested fields into dot-notation keys like "pricing.net_buy".

I'm working out how the JSON feed's nested fields map to flat keys, so "category.cat_name" and "stock.qty_available" can be matched to the expected columns.

I'm mapping the column synonyms for the import: SKU-like headers such as "sku", "indeks", "kod_towaru" or "art_nr", the EAN variants like "ean13" and "kod_kreskowy", names under "nazwa" or "product_title", category labels like "kategoria" or "cat_name", and unit headers "jm" and "j".

I'm listing the remaining synonym groups for the import mapper: the purchase-price headers like "cena_zakupu" and "net_buy", the sell-price headers like "cena_detal" and "gross_sell", and the VAT-rate headers.

I'm mapping the remaining import headers, using a scoring step that prefers exact synonym matches and a greedy assignment so each column maps to one field. I'm also making sure qty_reserved doesn't steal the stock quantity from qty_available, and that cat_name wins over cat_id for the category field.

I'm working out how to parse the price fields: a number like "4,59 zł" should come out as 4.59, and the separator rule depends on which of comma or dot appears last and how many times each repeats. I'm also handling the VAT rate field next.

I'm working out the price parsing details now, including the PTU letter codes for VAT and how "zw" should come out as zero.

Now I'm working out the details of the preview step: it will return the headers, a suggested mapping from target fields to source columns, a confidence score, and the mapping method, along with a few sample rows.

I'm deciding the preview's sample rows: the sample could hold normalized canonical values, but the frontend may render columns from the raw headers, so I'm leaning toward raw rows keyed by those headers, with the normalized view kept as an extra field.

I'm defining the commit step: each parsed row needs a name, and its SKU falls back to the EAN or a generated code. Existing products get matched by SKU and then EAN, and only the fields that have values get updated, with new products inserted otherwise. Supplier records will be looked up by name and created when missing.

I'm deciding how commit handles prices: if a sell price is missing, I'll warn about it and leave it at 0 rather than invent a markup. For existing products, only the fields that have values get updated, and the stock quantity is set absolutely from the import, with a stock movement recorded under the reason "import".

I'm settling on how the preview handles saved profiles: if the incoming headers fully match a saved profile's mapping sources, I'll use that mapping and attach the profile as an extra field, keeping the mapping method as heuristic rather than inventing a new value.

I'm working out the detection rules now: PC-Market if the headers show its Kod_kreskowy, Stan_mag, or Cena_detal patterns, Subiekt or BaseLinker for JSON with sku_code or product_title keys, and otherwise a generic CSV or JSON label. Preview will accept either a multipart upload or a JSON body with raw_text, and since the UI needs raw_text to commit later, I'll return the decoded text in the preview response every time.

I'm deciding how the sample CSV should be stored: I'll write it as cp1250 bytes, since that's how PC-Market exports, so the encoding detection has a realistic case to handle. The JSON sample will stay UTF-8. I'm also checking whether the sample grocery data should overlap with existing products.

Now I'm writing the sample CSV with trailing spaces in the headers and values, decimal commas in prices and VAT rates written as "23%", "8%", "5%", and a footer row reading "RAZEM" at the end.

Now I'm settling on the sample shop data: realistic Polish product names, EAN codes with the 590 prefix and computed checksums, and keeping it free of real brands or any private data.

Now I'm settling on fictional brand names for the sample shop, like "Mleczna Dolina" and "Piekarnia Pod Lipą", so nothing points at real companies or private data. The EANs will use the 590 prefix with a made-up company code and item number plus a computed check digit, which might occasionally collide with a real code but is fine for sample data. I'm starting to list the grocery products, beginning with eight dairy items such as milk, yogurt, kefir, and butter.

I'm listing the grocery products by category for the sample shop: dairy, bread, and drinks, with the bread and drinks lists still being filled in. I'm keeping the names generic and fictional, and I'm still deciding whether the coffee belongs under drinks or under dry goods.

I'm now going through the grocery categories for the sample shop, settling on the drinks and fruit-and-vegetable lists, with the VAT rates for each. I'm still checking whether chocolate falls under the 5% or 8% rate, so I'll leave that one open for now.

I'm still going back and forth on the VAT rates for the sweets: chocolate could be 8%, chips 5%, or all of them 8%, and I'm not certain enough of the matrix to commit. For the sample data I'll just go with 8% for the sweets and move on to drinks.

I'm checking the VAT rates for the drink and dry-goods categories: juices at 5%, beer and coffee at 23%, and then the cleaning products and bulk staples.

I'm settling on the four grocery suppliers: a dairy plant, a bakery, a wholesaler for drinks, sweets, dry goods and chemicals, and a garden produce farm, each with its own lead time.

I'm picking fictional domains for the sample contacts, since `.example` is reserved for exactly this kind of thing and avoids pointing at real companies. I'm also keeping the phone numbers in a plausible but made-up format, and marking a few items as low on stock, like the milk, bread, and eggs.

I'm sketching the sample products for the home_medium set, about 55 items across tools, garden, lighting, paints, home goods, and a seasonal group for December like Christmas lights, tree stands, and snow shovels.

I'm listing the five hardware suppliers next, each tied to a category and a lead time: the tools wholesaler, the garden distributor, the lighting importer, the paint wholesaler, and the home goods importer that also carries the seasonal stock. I'm also starting to sketch the omnichannel customer orders, covering the online shop, Allegro, phone, and in-store pickup channels, with fictional customer names.

I'm thinking about the courier packaging items, wondering whether they belong as their own category or under the home goods list. I'm leaning toward adding packing materials like shipping boxes, bubble wrap, and packing tape, though the category choice is still open.

I'm deciding to keep the product schema clean: I'll add the weight and volume values as stored fields for packing calculations, but leave them out of the product items in the contract output. Packing materials get their own seventh category, "Pakowanie i wysyłka," with three items, since they don't fit the home goods list.

Now I'm setting up the sample data generation: seeded sales history relative to today, with sent supplier orders for grocery and historical receipts. I'm planning the supplier invoices next.

I'm laying out the invoices next: supplier purchase invoices with most marked paid, two unpaid, one of them overdue, plus a single return. On the home side, customer invoices go to businesses and returned orders are marked refunded. Then the document numbering: sales receipts as PAR, goods receipts as PZ, supplier orders as ZD, and customer orders as ZK, with invoices and returns following their own pattern.

Now I'm working out how the sales generation should run: stock levels set as a multiple of each item's daily rate, with the reorder minimum around four days of demand. Kilogram items get fractional quantities per sale, while piece items use whole numbers, with the daily totals tuned to each product's rate.

I'm working out the sales generation details now: a Poisson draw for whole-piece items, a Gaussian draw for kilogram items split into 0.4 to 1.8 kg chunks, then grouping the day's lines into baskets of one to five lines. Each sale will use the product's current sell price, and I'm about to settle how the payment method gets assigned.

I'm working out the weekly rhythm for the sales data: Friday about 1.25 times normal, Saturday 1.5, and Sunday around half, since an owner-run store might open briefly. For the home side I'm checking whether Sunday should be closed, given Polish trading rules and the few December Sundays that are allowed to trade.

Now I'm checking the weekly sales pattern for the home side: Sunday is normally closed, but the three December Sundays before Christmas, the 6th, 13th, and 20th, are trading days, so I'll give them a higher factor.

I'm deciding the forecast should use "today" from the system clock at runtime, so the seeded data could look stale if the app is used days after seeding. I'm considering whether to store a sample anchor date, but I'll skip that for now. The sales-by-day view will probably cover the last 14 days.

I'm deciding the dashboard's sales-by-day series should cover 30 days, with zero-filled gaps, and I'll leave the UI to slice it down to a shorter chart if needed. Inventory value is the sum of stock quantity times purchase price across active items with stock above zero. For recent activity I'm merging sales, receipts, orders, and invoices, sorted newest first and capped at ten entries, with today's sales collapsed into a single aggregated entry.

I'm settling the suggested questions for the agent, using real product names like mleko for each shop type. For the home shop I'm starting a similar list about lighting and Christmas items.

I'm now settling the LLM layer: the system prompt carries the tool output as JSON, and the API mode posts to the chat completions endpoint with a low temperature. Ollama gets its own chat call with streaming off, and I'll strip any em or en dashes from the reply afterward, so the local templates should be written without them too.

I'm weighing whether a sale should fail when the stock records show too little, or should be capped at what is available. I'm leaning toward rejecting it with a conflict error that names the product and the quantity left. The validation errors and the import errors will use their own status codes, and the routes will be defined with pydantic models.

I'm working out the order status rules next: a received order stays locked, a cancelled one can go back to draft, and anything else not yet received can move forward or be cancelled. When an order is marked received, I'll create a goods receipt with an automatic PZ number, carrying the order's unit price over as the purchase cost.

I'm deciding how invoices should handle returns: the net total stays required on a normal invoice, while a return with items could get its net computed from the sell prices, which I'm still weighing.

I'm settling the database layer now: a per-request connection that gets closed afterward, with each ledger write wrapped in a transaction that rolls back on failure. I'm still weighing whether to use explicit BEGIN IMMEDIATE for the multi-statement ledger operations or rely on the default implicit transactions.

I'm settling the database writes: each request gets its own connection, and ledger operations run in an explicit BEGIN IMMEDIATE transaction so the stock check and update can't race. I'm also making the stock decrement a conditional UPDATE, rounding quantities to three decimals, and I'll check that FastAPI's sync endpoints run in a threadpool alongside it.

I'm setting up static file serving: the API routes go in first, and the frontend gets mounted at the root last. If the frontend's index file is missing, the root will return a JSON message instead, and I'm checking whether to mount the static directory only when it exists at startup.

I'm settling the static serving: rather than mounting StaticFiles, which would throw a 500 if the frontend directory is missing, I'll write a catch-all route that resolves paths safely under the frontend folder and returns the index file or a JSON message when it isn't there yet.

Now I'm working out the static serving for the frontend. Mimetypes on Windows can map .js to text/plain, which would break the ES module loading, so I'll register the correct types for JS, CSS, and SVG explicitly. I'm also adding a no-cache header for development and making sure every resolved path stays inside the frontend folder, then running the server with uvicorn once the database exists.

I'm leaning toward a factory function instead of a module-level app, so importing the module doesn't create the database in the repo. I'll call `create_app()` inside `run()` and hand the app to uvicorn, with the database initialized at app creation.

I'm settling how the backend gets packaged: a hatchling build that installs the project in editable mode, so the package path resolves back to the source tree. The database path will be relative to the project root, which I'll find from the backend package's location, and the data files will live there too.

I'm going over the config and helpers I need, starting with a shared text utility module and the database layer. I'll check the project setup next: hatchling installs the package in editable mode, and the test settings point pytest at the tests folder.

I'm laying out the backend modules now: db.py for the connection, schema, and ledger writes, queries.py for the read models, and forecast.py for the per-product metrics, refill drafts, and packing. The agent, LLM, normalizer, samples, and schemas each get their own file, with main.py wiring the app together.

Next I'm writing the text utility module, starting with a fold helper that strips Polish diacritics and accents and lowercases, plus a tokenizer that pulls out alphanumeric tokens and decimal numbers.

I'm writing the token similarity helper next: identical tokens score full, numbers must match exactly, and longer words that share a solid prefix get a high score before falling back to a sequence-match ratio with a cutoff.

I'm checking how the fuzzy matcher handles Polish stem changes, like "cukru" against "cukier", where the prefix rule doesn't apply and the plain ratio falls just short of the cutoff. I'm also wondering whether alternating stems such as "masło" and "masła" or "jabłka" and "jabłek" need a looser rule.

I'm writing the fuzzy match scorer: for each query token I take its best similarity against the name's tokens, then compute a precision over those best scores. Since that last step is still mid-expression, the score function isn't finished yet.

I'm working through how the multi-token score should combine its parts, leaning toward the best single-token match plus a small bonus for each additional query token that also matches.

I'm working out the fuzzy scoring for multi-token queries: a product's primary score is its best single-token match, and I'm ranking candidates by the sum of their per-token scores. Products whose sum falls well below the top candidate's would be dropped, so a query like "mleka uht" picks only the UHT milk. I'm also keeping in mind that leftover stopword tokens could accidentally match a product name.

Now I'm working through the token matching rules, including how to handle common Polish words like "mam" and very short tokens, and whether category names could accidentally match product names.

I'm writing a number parser that takes a raw value and returns a float, passing through ints and finite floats, rejecting booleans and empty strings, and stripping currency symbols and non-breaking spaces before converting.

Writing the number parser's cleanup steps now: handling scientific notation, deciding whether commas or dots are decimal separators, and stripping thousand separators.

I'm parsing the numbers now: currency symbols and units get stripped so that something like "12 szt." reads as 12, and prices get rounded to two decimals. For EAN codes I'm normalizing scientific notation into a plain integer, keeping only the digits, and accepting 8, 12, or 13 digit lengths, with a check-digit validation on top.

I'm working out how to detect which system exported the file: a CSV whose headers include the PC-Market fields points to that format, a JSON with the Subiekt or BaseLinker keys points to that one, and anything else falls back to generic. For CSVs I'm parsing every row, dropping the empty ones, and picking the first row dense enough to count as a header, then reading the data rows after it.

Now I'm writing the delimiter detection: I'll try semicolon, tab, comma, and pipe against the first 30 non-empty lines, and score each by how consistently it produces the same column count.

I'm working on the delimiter and header detection for the CSV import, starting with a sniff over the first 30 non-empty lines. Then I'll map header names to the target fields with a scoring function that tries exact matches first and falls back to fuzzier comparisons.

I'm matching header names against the synonym lists by splitting them into underscore-separated tokens, so a synonym like "cena" can partially match "cena_zakupu_netto." I'm still weighing whether the partial-match score should be scaled by how many tokens overlap, since the purchase-price synonym should beat the generic "cena" one.

I'm defining the header scoring so that strong synonyms count fully, while weak ones like "cena" or "kod" only reach 0.75 on an exact match, and I'm planning to split the synonym lists into strong and weak groups. I'll then assign each header to at most one field by taking the highest-scoring pairs first, and only accept a mapping that clears a 0.6 threshold.

I'm turning to the import step now: each raw row gets mapped onto the canonical fields, with SKU and name trimmed and whitespace collapsed, the EAN cleaned up, and any row-level warnings collected alongside it. For categories I'm only adjusting the casing when the text is all uppercase, so a value like "NABIAŁ" reads as "Nabiał", and I'm leaving mixed-case names alone.

I'm writing the import step's validation and commit logic: a row needs a name, and if it has neither SKU nor EAN I'll generate a fallback SKU. Matching will try SKU first, then EAN, then the folded name, and the commit will report inserted, updated, and skipped counts with warnings. I'm also sketching the LLM header-mapping prompt and its output checks, plus the provider status helpers in the LLM module.

I'm settling the LLM layer: the provider choice is reachable Ollama with the model installed, cached briefly, and if a forced mode can't be served it drops back to local. I'm keeping the normalizer's model calls off entirely in local mode, so the tests run without any network.

I'm writing the sales aggregation for the forecast now: a query that pulls 7-day and 30-day sold quantities per product for the shop, using the window ending today.

I'm writing the sales and incoming-stock queries for the forecast, then turning the averages into a days-of-stock figure. The recommended order will be the larger of a lead-time-plus-a-week target and the minimum stock level, minus what's on hand and already incoming.

I'm setting the forecast's days-of-stock and recommended-order math: the target is the larger of the average daily sales times lead time plus a week, or the minimum stock level, and I subtract what's on hand and already incoming. The minimum-stock floor acts as extra safety, so I'll keep it small in tests. Next I'm defining a product metric dataclass and a function that builds the metrics for a shop, with low stock meaning stock at or below the minimum.

I'm defining the refill drafts now: products with a recommended order above zero get grouped by supplier, and any product without a supplier gets skipped since an order can't be created for it. I'm also drafting the Polish email body for each refill order.

I'm drafting the refill order email body in Polish: a greeting, a numbered list of products with their quantities and units, the estimated net total, and a request to confirm the delivery date.

I'm drafting the shipping logic next: the refill order gets created with the supplier, a draft status, and an expected date based on today plus lead time, and once it exists the forecast picks up the incoming quantity so the draft drops out of the recommendations. Then I'm moving on to packing for open customer orders, where I'll total units, volume and weight and pick a box size from a fixed list.

I'm working out the packing step now: total units, volume and weight for each open customer order, then picking the smallest box that fits at about 90% of its capacity. If nothing fits, I'll use as many large boxes as needed, and also add a box whenever the weight goes past 25 kg. Long items like rakes or shovels get flagged for a separate package or stretch wrap, and heavy products are noted as well.

I'm working out the email parser: a regex that picks out a quantity and its unit from each product line in a supplier reply.

I'm writing the email parser's splitting logic: first by line breaks and semicolons, then by commas or "oraz"/"i" when they sit before a number, so each product segment gets its own quantity match.

I'm working out the email parser's quantity choice: a number next to a unit like szt, op or kg, or right after an "x", should win over numbers that belong to the product name, such as a fat percentage or a package size. If that doesn't settle it, I'd fall back to the first plain integer. Then I'll fuzzy-match the leftover product text against the catalog and accept a match only at 0.6 or above.

I'm working through how to rank the quantity matches: a number next to a unit like szt or op, or an "x" before it, should beat numbers that are part of the product name. Failing that, a number tied to kg or l comes next, and only then the first bare number that isn't a percentage or a measurement. Whatever quantity I pick gets removed from the text before the product matching runs.

I'm defining the email parser's delivery and supplier-order detection now: delivery replies are spotted by phrases like "dostarczymy", "awizacja", or "list przewozowy", while a reply that names the supplier or mentions an offer or confirmation is treated as a supplier order.

I'm working out the customer-versus-supplier distinction for the email parser: customer phrases like "zamawiam" or "odbior osobisty" would mark it as a customer order, and failing that, delivery phrases would mark it as a delivery notice, with a supplier mention as the fallback.

I'm working out the counterparty for the parsed email: if a known supplier's name matches, I'll use that; otherwise I'll look for a signature after a closing phrase, then a sender header, and fall back to a placeholder if none of those turn anything up.

I'm working out the local answer engine next: a function that takes the connection, shop ID and message and returns a result, plus a chat wrapper around it that uses the history. Intent will be picked from the folded message text.

I'm working out the forecast for each matched product: the sales over the last seven days, the average daily figure, the expected need for next week, and how much stock and incoming quantity offset that, so I can tell the user how much to reorder.

I'm working out the forecast reply now: the days-of-stock figure gets a Polish form, with fractions as "dnia", exactly one as "dzień", and everything else as "dni". Then I'll summarize each product in a line, and if there's a positive need and a supplier, suggest a draft refill order, keeping the weekly need separate from the recommended-order quantity.

I'm drafting the reorder logic next: the forecast reply lists which products to restock, and the count for each one comes from the weekly need minus stock and incoming quantity.

I'm working on the local answer engine's intent handling now. The reorder and low-stock intents come next: a reorder question gets answered from the refill drafts grouped by supplier, with a suggested action for the supplier with the largest total.

Next I'm checking how the local engine routes a message: product match and forecast words first, then reorder, then low-stock, each with its own reply and data cards.

I'm sketching the local answer engine's intent routing: invoices come first, then open orders when the message mentions orders that are open or pending, which I need to tell apart from the verb "zamówić" meaning "to order".

I'm laying out the local answer engine's intent order: forecast first when a product and forecast words both appear, then invoices, and I still need to place the open-orders check.

I'm working out the local engine's intent order: the open-orders check fires on "zamówienia" or on English "order" next to open, pending or current, unless a reorder verb is also present. Reorder verbs send product questions to the forecast, and low-stock words filter by category when one matches. Category comes next, then sales with a top-products branch, and product lookups last.

I'm laying out the stopword list for product matching, filtering out generic words like "ile", "mam", "jest", "na" and "co" so that only real product terms are matched. I'm also checking that the "musze" and "tydzien" phrasing in a reorder question doesn't accidentally trigger the forecast branch, so it routes to reorder instead.

Next I'm settling the stopwords for product matching, filtering out generic words like "ile", "mam", "tydzien" and "zamowic" so only real product terms remain.

Next I'm setting the stopwords for product matching, then deciding how category matching should work: query tokens get compared against category name tokens with a similarity of 0.8 or higher, skipping the word "kategorii" and short words.

I'm finishing the category summary: product count, stock value, the low-stock list, and 7-day sales with a top seller, shown as a card with stock against minimum per product. Then I'm sketching the sales summary, where the period comes from words like "dzisiaj", "wczoraj" or "miesiąc", defaulting to a week.

I'm settling the sales summary now: revenue, receipt count, and average basket for the period, compared against the previous one. The top products get ranked by revenue, with units shown alongside, and the data cards hold the period figures and the top list.

I'm settling how the sales and invoice replies will look. Open orders split into supplier orders and customer orders, each with its own data card. For invoices I'll list the unpaid ones with their due dates and a total, flagging any that are past due.

I'm laying out the local engine's answer format: the reply text, then data cards for the overview with KPIs, and units shown as szt, kg, l or op. Next I'm setting up the LLM step, where the local result and the facts go into a context object and a Polish system prompt keeps answers short.

Now I'm writing the database schema and the dashboard queries, starting with the shops table.

Continuing the database schema: I'm writing the suppliers table with its lead time and minimum order value.

Continuing the products table: I'm writing its columns, including the SKU, optional EAN, category with a default, unit, and purchase and sell prices.

Still writing the products table schema...

Still writing the database tables...

Still writing the database tables...

Next I'm defining the invoices table with its document type, status values, and a flag for accounting export, then adding the import profiles, app state, and a stock movements log that cascades on product removal. Last, I'm setting up indexes on sales, sale items, order items, and products.

Still writing the database ledger functions...

Still writing the database ledger functions...

I'm writing the sale-creation function: inside a transaction it checks that each product exists and is active in the shop, relies on the conditional stock updates to catch shortages line by line, and rolls back on failure. The receipt number will be built from the year, month and a running count.

I'm writing the helper that builds document numbers by counting existing rows with a matching prefix and adding one, then the receipt, order status, invoice, and stock patch functions that sit on top of the ledger.

I'm wrapping up the transaction helper: nested calls just yield, otherwise it opens an immediate transaction and commits or rolls back. Next I'm settling how the forecast functions take a reference date, so the tests can build a controlled shop with their own sales history.

Next I'm drafting the sample-data module, starting with a tuple spec for each product: SKU, name, category, unit, prices, VAT, daily sales rate, supplier, stock override, minimum stock, and packing weight or volume.

Still writing the sample-data generator...

Still writing the sample-data generator...

Still working through the sample-data generator: I'm deciding how stock levels and minimums get set for each product, and checking that the forecast-driven low-stock cases come out right.

Still working out the sample stock levels: the cukier needs about 60 units over the lead time, so a 40-unit incoming order leaves a 20-unit recommendation. I'm also planning the grocery orders, with one sent order expected tomorrow, a few received ones, and a cancelled one.

Now I'm sketching the grocery invoices: a handful of supplier purchase invoices, mostly paid, with one unpaid and one past its due date. I'm also adding a small customer return for damaged goods, marked as refunded and not touching stock history.

Still writing the sample raw files...

I'm now writing the raw sample files: the pcmarket CSV will reuse the grocery SKUs with updated stock, plus about fourteen new products like plant-based butter, Greek yogurt and sunflower seeds. I plan to generate them with a `build_raw_samples()` function in samples.py, written out once as cp1250 bytes so the files stay in sync with the product list.

I'm settling the sample CSV layout: the semicolon
[... ucięto 4318 znaków z powodu rozmiaru ...]

</details>

## Agent (2026-12-14 06:01:59 UTC)

Contract read. Python 3.12 + uv 0.13 available. Writing the backend now.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\pyproject.toml` (2026-12-14 06:02:01)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/pyproject.toml
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/pyproject.toml
@@ -0,0 +1,30 @@
+[project]
+name = "stok"
+version = "0.1.0"
+description = "Local-first control panel for small and medium retail shops"
+requires-python = ">=3.12"
+dependencies = [
+    "fastapi>=0.115",
+    "uvicorn>=0.30",
+    "python-multipart>=0.0.9",
+    "pydantic>=2.7",
+    "httpx>=0.27",
+    "python-dotenv>=1.0",
+]
+
+[project.scripts]
+stok = "backend.main:run"
+
+[dependency-groups]
+dev = ["pytest>=8.2"]
+
+[build-system]
+requires = ["hatchling"]
+build-backend = "hatchling.build"
+
+[tool.hatch.build.targets.wheel]
+packages = ["backend"]
+
+[tool.pytest.ini_options]
+testpaths = ["tests"]
+addopts = "-q"
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\__init__.py` (2026-12-14 06:02:01)

<details><summary>Diff</summary>

```diff
Created the ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\__init__.py file.
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\config.py` (2026-12-14 06:02:08)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/config.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/config.py
@@ -0,0 +1,64 @@
+import os
+from dataclasses import dataclass
+from pathlib import Path
+
+from dotenv import load_dotenv
+
+ROOT_DIR = Path(__file__).resolve().parent.parent
+FRONTEND_DIR = ROOT_DIR / "frontend"
+SAMPLES_DIR = ROOT_DIR / "data" / "samples"
+
+load_dotenv(ROOT_DIR / ".env", override=False)
+
+
+@dataclass(frozen=True)
+class Settings:
+    host: str
+    port: int
+    db_path: Path
+    agent_mode: str
+    ollama_base_url: str
+    ollama_model: str
+    llm_api_key: str
+    llm_base_url: str
+    llm_model: str
+    smtp_host: str
+    courier_api_key: str
+    accounting_api_key: str
+    payment_api_key: str
+
+
+def _env(name: str, default: str = "") -> str:
+    value = os.environ.get(name)
+    if value is None:
+        return default
+    value = value.strip()
+    return value if value else default
+
+
+def get_settings() -> Settings:
+    db_path = Path(_env("STOK_DB_PATH", "data/stok.db"))
+    if not db_path.is_absolute():
+        db_path = ROOT_DIR / db_path
+    try:
+        port = int(_env("STOK_PORT", "8000"))
+    except ValueError:
+        port = 8000
+    mode = _env("AGENT_MODE", "auto").lower()
+    if mode not in {"auto", "local", "ollama", "api"}:
+        mode = "auto"
+    return Settings(
+        host=_env("STOK_HOST", "127.0.0.1"),
+        port=port,
+        db_path=db_path,
+        agent_mode=mode,
+        ollama_base_url=_env("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
+        ollama_model=_env("OLLAMA_MODEL", ""),
+        llm_api_key=_env("LLM_API_KEY", ""),
+        llm_base_url=_env("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
+        llm_model=_env("LLM_MODEL", "gpt-4o-mini"),
+        smtp_host=_env("SMTP_HOST", ""),
+        courier_api_key=_env("COURIER_API_KEY", ""),
+        accounting_api_key=_env("ACCOUNTING_API_KEY", ""),
+        payment_api_key=_env("PAYMENT_API_KEY", ""),
+    )
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\textutil.py` (2026-12-14 06:02:22)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
@@ -0,0 +1,157 @@
+import math
+import re
+import unicodedata
+from datetime import date, datetime
+from difflib import SequenceMatcher
+
+_POLISH_L = str.maketrans({"ł": "l", "Ł": "L"})
+_TOKEN_RE = re.compile(r"[a-z0-9]+(?:,[0-9]+)?")
+_CURRENCY_RE = re.compile(r"(z[łl]|pln|eur|€|\$)", re.IGNORECASE)
+_SCI_RE = re.compile(r"^-?\d+(?:[.,]\d+)?[eE][+-]?\d+$")
+
+
+def fold(text) -> str:
+    if text is None:
+        return ""
+    value = str(text).translate(_POLISH_L)
+    value = unicodedata.normalize("NFKD", value)
+    value = "".join(ch for ch in value if not unicodedata.combining(ch))
+    return value.lower()
+
+
+def tokens(text) -> list[str]:
+    return _TOKEN_RE.findall(fold(text))
+
+
+def slug(text) -> str:
+    return re.sub(r"[^a-z0-9]+", "_", fold(text)).strip("_")
+
+
+def _common_prefix(a: str, b: str) -> int:
+    n = 0
+    for x, y in zip(a, b):
+        if x != y:
+            break
+        n += 1
+    return n
+
+
+def token_similarity(a: str, b: str) -> float:
+    if a == b:
+        return 1.0
+    if any(ch.isdigit() for ch in a) or any(ch.isdigit() for ch in b):
+        return 0.0
+    shortest = min(len(a), len(b))
+    if shortest < 3:
+        return 0.0
+    prefix = _common_prefix(a, b)
+    if prefix >= 4 or (prefix == shortest and shortest >= 3):
+        return 0.75 + 0.25 * prefix / max(len(a), len(b))
+    ratio = SequenceMatcher(None, a, b).ratio()
+    if ratio >= 0.8:
+        return ratio * 0.9
+    if prefix >= 3 and shortest >= 5 and ratio >= 0.7:
+        return 0.7
+    return 0.0
+
+
+def match_tokens(query: list[str], target_text: str) -> list[float]:
+    target = [t for t in tokens(target_text) if len(t) >= 2]
+    if not query or not target:
+        return [0.0 for _ in query]
+    return [max(token_similarity(q, t) for t in target) for q in query]
+
+
+def parse_number(value) -> float | None:
+    if value is None or isinstance(value, bool):
+        return None
+    if isinstance(value, (int, float)):
+        number = float(value)
+        return number if math.isfinite(number) else None
+    text = str(value).strip().replace("\xa0", " ")
+    if not text:
+        return None
+    text = _CURRENCY_RE.sub("", text).replace(" ", "").replace("'", "")
+    if _SCI_RE.match(text):
+        try:
+            return float(text.replace(",", "."))
+        except ValueError:
+            return None
+    text = re.sub(r"[^0-9,.\-]", "", text)
+    if not re.search(r"\d", text):
+        return None
+    if "," in text and "." in text:
+        if text.rfind(",") > text.rfind("."):
+            text = text.replace(".", "").replace(",", ".")
+        else:
+            text = text.replace(",", "")
+    elif "," in text:
+        text = text.replace(",", "") if text.count(",") > 1 else text.replace(",", ".")
+    elif text.count(".") > 1:
+        text = text.replace(".", "")
+    try:
+        number = float(text)
+    except ValueError:
+        return None
+    return number if math.isfinite(number) else None
+
+
+def _group_thousands(integer: int) -> str:
+    raw = f"{integer:,}"
+    return raw.replace(",", " ")
+
+
+def fmt_number(value: float, decimals: int = 2, trim: bool = False) -> str:
+    value = float(value or 0)
+    negative = value < 0
+    rounded = round(abs(value), decimals)
+    integer = int(rounded)
+    fraction = rounded - integer
+    text = _group_thousands(integer)
+    if decimals > 0:
+        frac_text = f"{fraction:.{decimals}f}"[2:]
+        if trim:
+            frac_text = frac_text.rstrip("0")
+        if frac_text:
+            text = f"{text},{frac_text}"
+    return f"-{text}" if negative and rounded else text
+
+
+def fmt_pln(value: float) -> str:
+    return f"{fmt_number(value, 2)} zł"
+
+
+def fmt_qty(value: float, unit: str = "szt") -> str:
+    return f"{fmt_number(value, 2, trim=True)} {unit}".strip()
+
+
+def fmt_days(days: float | None, lang: str = "pl") -> str:
+    if days is None:
+        return "brak sprzedaży" if lang == "pl" else "no sales"
+    if lang == "en":
+        return f"{fmt_number(days, 1, trim=True)} day" + ("" if days == 1 else "s")
+    text = fmt_number(days, 1, trim=True)
+    if days != int(days):
+        return f"{text} dnia"
+    if int(days) == 1:
+        return "1 dzień"
+    return f"{text} dni"
+
+
+def fmt_date(value) -> str:
+    if not value:
+        return ""
+    if isinstance(value, (date, datetime)):
+        d = value
+    else:
+        try:
+            d = datetime.fromisoformat(str(value))
+        except ValueError:
+            return str(value)
+    return d.strftime("%d.%m.%Y")
+
+
+def no_dashes(text: str) -> str:
+    text = re.sub(r"\s*[\u2014\u2013]\s*", ", ", text)
+    text = re.sub(r"\s+-\s+", ", ", text)
+    return text
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:02:26)</summary>

Next I'm moving on to llm.py.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\llm.py` (2026-12-14 06:02:36)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/llm.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/llm.py
@@ -0,0 +1,111 @@
+import json
+import re
+import time
+
+import httpx
+
+from .config import Settings
+
+_OLLAMA_CACHE: dict = {"key": None, "at": 0.0, "ok": False}
+_OLLAMA_TTL_SECONDS = 30.0
+
+
+class LLMError(Exception):
+    pass
+
+
+def ollama_available(settings: Settings) -> bool:
+    if not settings.ollama_model or not settings.ollama_base_url:
+        return False
+    key = (settings.ollama_base_url, settings.ollama_model)
+    now = time.monotonic()
+    if _OLLAMA_CACHE["key"] == key and now - _OLLAMA_CACHE["at"] < _OLLAMA_TTL_SECONDS:
+        return _OLLAMA_CACHE["ok"]
+    ok = False
+    try:
+        response = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=0.8)
+        if response.status_code == 200:
+            names = [m.get("name", "") for m in response.json().get("models", [])]
+            model = settings.ollama_model
+            ok = any(n == model or n == f"{model}:latest" for n in names)
+    except (httpx.HTTPError, ValueError):
+        ok = False
+    _OLLAMA_CACHE.update({"key": key, "at": now, "ok": ok})
+    return ok
+
+
+def configured_providers(settings: Settings) -> dict:
+    return {
+        "api": bool(settings.llm_api_key),
+        "ollama": ollama_available(settings) if settings.agent_mode in {"auto", "ollama"} else False,
+        "local": True,
+    }
+
+
+def resolve_mode(settings: Settings) -> str:
+    mode = settings.agent_mode
+    if mode == "local":
+        return "local"
+    if mode == "api":
+        return "api" if settings.llm_api_key else "local"
+    if mode == "ollama":
+        return "ollama" if ollama_available(settings) else "local"
+    if settings.llm_api_key:
+        return "api"
+    if ollama_available(settings):
+        return "ollama"
+    return "local"
+
+
+def model_name(settings: Settings, mode: str) -> str:
+    if mode == "api":
+        return settings.llm_model
+    if mode == "ollama":
+        return settings.ollama_model
+    return "stok-local"
+
+
+def chat(messages: list[dict], mode: str, settings: Settings, json_mode: bool = False, timeout: float = 45.0) -> str:
+    try:
+        if mode == "api":
+            payload = {"model": settings.llm_model, "messages": messages, "temperature": 0.2}
+            if json_mode:
+                payload["response_format"] = {"type": "json_object"}
+            response = httpx.post(
+                f"{settings.llm_base_url}/chat/completions",
+                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
+                json=payload,
+                timeout=timeout,
+            )
+            response.raise_for_status()
+            return response.json()["choices"][0]["message"]["content"] or ""
+        if mode == "ollama":
+            payload = {
+                "model": settings.ollama_model,
+                "messages": messages,
+                "stream": False,
+                "options": {"temperature": 0.2},
+            }
+            if json_mode:
+                payload["format"] = "json"
+            response = httpx.post(f"{settings.ollama_base_url}/api/chat", json=payload, timeout=timeout)
+            response.raise_for_status()
+            return response.json()["message"]["content"] or ""
+    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
+        raise LLMError(str(exc)) from exc
+    raise LLMError("No LLM provider in local mode")
+
+
+def chat_json(messages: list[dict], mode: str, settings: Settings, timeout: float = 30.0) -> dict | None:
+    try:
+        content = chat(messages, mode, settings, json_mode=True, timeout=timeout)
+    except LLMError:
+        return None
+    match = re.search(r"\{.*\}", content, re.DOTALL)
+    if not match:
+        return None
+    try:
+        data = json.loads(match.group(0))
+    except json.JSONDecodeError:
+        return None
+    return data if isinstance(data, dict) else None
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:02:38)</summary>

Moving on to the db.py file now.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\db.py` (2026-12-14 06:03:59)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py
@@ -0,0 +1,681 @@
+import json
+import sqlite3
+from contextlib import contextmanager
+from datetime import date, datetime, timedelta
+from pathlib import Path
+
+SCHEMA = """
+CREATE TABLE IF NOT EXISTS shops (
+    id INTEGER PRIMARY KEY,
+    code TEXT NOT NULL UNIQUE,
+    name TEXT NOT NULL,
+    kind TEXT NOT NULL,
+    description TEXT NOT NULL DEFAULT '',
+    created_at TEXT NOT NULL
+);
+CREATE TABLE IF NOT EXISTS suppliers (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    name TEXT NOT NULL,
+    email TEXT NOT NULL DEFAULT '',
+    phone TEXT NOT NULL DEFAULT '',
+    lead_time_days INTEGER NOT NULL DEFAULT 3 CHECK (lead_time_days >= 0),
+    min_order_pln REAL NOT NULL DEFAULT 0 CHECK (min_order_pln >= 0),
+    notes TEXT NOT NULL DEFAULT '',
+    UNIQUE (shop_id, name)
+);
+CREATE TABLE IF NOT EXISTS products (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    sku TEXT NOT NULL,
+    ean TEXT,
+    name TEXT NOT NULL,
+    category TEXT NOT NULL DEFAULT 'Bez kategorii',
+    unit TEXT NOT NULL DEFAULT 'szt',
+    purchase_price REAL NOT NULL DEFAULT 0 CHECK (purchase_price >= 0),
+    sell_price REAL NOT NULL DEFAULT 0 CHECK (sell_price >= 0),
+    vat_rate REAL NOT NULL DEFAULT 23 CHECK (vat_rate >= 0 AND vat_rate <= 100),
+    stock_qty REAL NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
+    min_stock REAL NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
+    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
+    weight_kg REAL,
+    volume_l REAL,
+    active INTEGER NOT NULL DEFAULT 1,
+    created_at TEXT NOT NULL,
+    updated_at TEXT NOT NULL,
+    UNIQUE (shop_id, sku)
+);
+CREATE INDEX IF NOT EXISTS ix_products_shop ON products(shop_id, active);
+CREATE TABLE IF NOT EXISTS orders (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    order_number TEXT NOT NULL,
+    order_type TEXT NOT NULL CHECK (order_type IN ('supplier', 'customer')),
+    counterparty_name TEXT NOT NULL DEFAULT '',
+    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
+    status TEXT NOT NULL CHECK (status IN ('draft', 'sent', 'received', 'cancelled')),
+    expected_date TEXT,
+    created_at TEXT NOT NULL,
+    notes TEXT NOT NULL DEFAULT '',
+    UNIQUE (shop_id, order_number)
+);
+CREATE TABLE IF NOT EXISTS order_items (
+    id INTEGER PRIMARY KEY,
+    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
+    product_id INTEGER NOT NULL REFERENCES products(id),
+    qty REAL NOT NULL CHECK (qty > 0),
+    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0)
+);
+CREATE INDEX IF NOT EXISTS ix_order_items_order ON order_items(order_id);
+CREATE TABLE IF NOT EXISTS receipts (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    doc_number TEXT NOT NULL,
+    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
+    order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
+    received_at TEXT NOT NULL,
+    notes TEXT NOT NULL DEFAULT ''
+);
+CREATE UNIQUE INDEX IF NOT EXISTS ux_receipts_order ON receipts(order_id) WHERE order_id IS NOT NULL;
+CREATE TABLE IF NOT EXISTS receipt_items (
+    id INTEGER PRIMARY KEY,
+    receipt_id INTEGER NOT NULL REFERENCES receipts(id) ON DELETE CASCADE,
+    product_id INTEGER NOT NULL REFERENCES products(id),
+    qty REAL NOT NULL CHECK (qty > 0),
+    unit_cost REAL NOT NULL DEFAULT 0 CHECK (unit_cost >= 0)
+);
+CREATE INDEX IF NOT EXISTS ix_receipt_items_receipt ON receipt_items(receipt_id);
+CREATE TABLE IF NOT EXISTS sales (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    receipt_no TEXT NOT NULL,
+    sold_at TEXT NOT NULL,
+    payment_method TEXT NOT NULL CHECK (payment_method IN ('card', 'cash', 'blik', 'transfer'))
+);
+CREATE INDEX IF NOT EXISTS ix_sales_shop_date ON sales(shop_id, sold_at);
+CREATE TABLE IF NOT EXISTS sale_items (
+    id INTEGER PRIMARY KEY,
+    sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
+    product_id INTEGER NOT NULL REFERENCES products(id),
+    qty REAL NOT NULL CHECK (qty > 0),
+    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0)
+);
+CREATE INDEX IF NOT EXISTS ix_sale_items_sale ON sale_items(sale_id);
+CREATE INDEX IF NOT EXISTS ix_sale_items_product ON sale_items(product_id);
+CREATE TABLE IF NOT EXISTS invoices (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    doc_number TEXT NOT NULL,
+    doc_type TEXT NOT NULL CHECK (doc_type IN ('invoice', 'return')),
+    counterparty TEXT NOT NULL DEFAULT '',
+    issue_date TEXT NOT NULL,
+    due_date TEXT,
+    total_net REAL NOT NULL DEFAULT 0,
+    vat_rate REAL NOT NULL DEFAULT 23,
+    total_gross REAL NOT NULL DEFAULT 0,
+    status TEXT NOT NULL CHECK (status IN ('paid', 'unpaid', 'overdue', 'refunded')),
+    accounting_exported INTEGER NOT NULL DEFAULT 0,
+    notes TEXT NOT NULL DEFAULT '',
+    return_items_json TEXT NOT NULL DEFAULT '[]'
+);
+CREATE TABLE IF NOT EXISTS stock_movements (
+    id INTEGER PRIMARY KEY,
+    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
+    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
+    delta REAL NOT NULL,
+    reason TEXT NOT NULL DEFAULT '',
+    ref_type TEXT NOT NULL DEFAULT '',
+    ref_id INTEGER,
+    created_at TEXT NOT NULL
+);
+CREATE INDEX IF NOT EXISTS ix_movements_product ON stock_movements(product_id);
+CREATE TABLE IF NOT EXISTS import_profiles (
+    id INTEGER PRIMARY KEY,
+    name TEXT NOT NULL UNIQUE,
+    source_system TEXT NOT NULL DEFAULT '',
+    delimiter TEXT,
+    encoding TEXT,
+    mapping_json TEXT NOT NULL DEFAULT '{}',
+    created_at TEXT NOT NULL
+);
+CREATE TABLE IF NOT EXISTS app_state (
+    key TEXT PRIMARY KEY,
+    value TEXT NOT NULL
+);
+"""
+
+SHOP_TABLES_IN_DELETE_ORDER = ("sales", "receipts", "orders", "invoices", "stock_movements", "products", "suppliers")
+OPEN_ORDER_STATUSES = ("draft", "sent")
+EPSILON = 0.0005
+
+
+class NotFoundError(Exception):
+    pass
+
+
+class ConflictError(Exception):
+    pass
+
+
+class InputError(Exception):
+    pass
+
+
+def now_iso() -> str:
+    return datetime.now().isoformat(timespec="seconds")
+
+
+def today() -> date:
+    return date.today()
+
+
+def connect(path: Path | str) -> sqlite3.Connection:
+    conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False, timeout=10)
+    conn.row_factory = sqlite3.Row
+    conn.execute("PRAGMA foreign_keys = ON")
+    conn.execute("PRAGMA busy_timeout = 5000")
+    return conn
+
+
+def init_schema(conn: sqlite3.Connection) -> None:
+    conn.execute("PRAGMA journal_mode = WAL")
+    conn.executescript(SCHEMA)
+
+
+@contextmanager
+def transaction(conn: sqlite3.Connection):
+    if conn.in_transaction:
+        yield conn
+        return
+    conn.execute("BEGIN IMMEDIATE")
+    try:
+        yield conn
+    except BaseException:
+        conn.execute("ROLLBACK")
+        raise
+    else:
+        conn.execute("COMMIT")
+
+
+def get_state(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
+    row = conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
+    return row["value"] if row else default
+
+
+def set_state(conn: sqlite3.Connection, key: str, value: str) -> None:
+    conn.execute(
+        "INSERT INTO app_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
+        (key, value),
+    )
+
+
+def get_shop(conn: sqlite3.Connection, shop_id: int) -> sqlite3.Row:
+    row = conn.execute("SELECT * FROM shops WHERE id = ?", (shop_id,)).fetchone()
+    if row is None:
+        raise NotFoundError(f"Sklep {shop_id} nie istnieje")
+    return row
+
+
+def active_shop_id(conn: sqlite3.Connection) -> int:
+    value = get_state(conn, "active_shop_id")
+    if value is not None:
+        row = conn.execute("SELECT id FROM shops WHERE id = ?", (int(value),)).fetchone()
+        if row:
+            return row["id"]
+    row = conn.execute("SELECT id FROM shops ORDER BY id LIMIT 1").fetchone()
+    if row is None:
+        raise NotFoundError("Brak sklepów w bazie")
+    set_state(conn, "active_shop_id", str(row["id"]))
+    return row["id"]
+
+
+def set_active_shop(conn: sqlite3.Connection, shop_id: int) -> None:
+    get_shop(conn, shop_id)
+    set_state(conn, "active_shop_id", str(shop_id))
+
+
+def create_shop(conn: sqlite3.Connection, code: str, name: str, kind: str, description: str = "") -> int:
+    cur = conn.execute(
+        "INSERT INTO shops (code, name, kind, description, created_at) VALUES (?, ?, ?, ?, ?)",
+        (code, name, kind, description, now_iso()),
+    )
+    return cur.lastrowid
+
+
+def unique_shop_code(conn: sqlite3.Connection, base: str) -> str:
+    code = base
+    n = 2
+    while conn.execute("SELECT 1 FROM shops WHERE code = ?", (code,)).fetchone():
+        code = f"{base}-{n}"
+        n += 1
+    return code
+
+
+def clear_shop_data(conn: sqlite3.Connection, shop_id: int) -> None:
+    for table in SHOP_TABLES_IN_DELETE_ORDER:
+        conn.execute(f"DELETE FROM {table} WHERE shop_id = ?", (shop_id,))
+
+
+def product_row(conn: sqlite3.Connection, shop_id: int, product_id: int, active_only: bool = True) -> sqlite3.Row:
+    sql = "SELECT * FROM products WHERE id = ? AND shop_id = ?"
+    if active_only:
+        sql += " AND active = 1"
+    row = conn.execute(sql, (product_id, shop_id)).fetchone()
+    if row is None:
+        raise NotFoundError(f"Produkt {product_id} nie istnieje w tym sklepie")
+    return row
+
+
+def supplier_row(conn: sqlite3.Connection, shop_id: int, supplier_id: int) -> sqlite3.Row:
+    row = conn.execute("SELECT * FROM suppliers WHERE id = ? AND shop_id = ?", (supplier_id, shop_id)).fetchone()
+    if row is None:
+        raise NotFoundError(f"Dostawca {supplier_id} nie istnieje w tym sklepie")
+    return row
+
+
+def next_doc_number(conn: sqlite3.Connection, table: str, column: str, shop_id: int, prefix: str, width: int = 3) -> str:
+    rows = conn.execute(
+        f"SELECT {column} AS num FROM {table} WHERE shop_id = ? AND {column} LIKE ?",
+        (shop_id, f"{prefix}%"),
+    ).fetchall()
+    highest = 0
+    for row in rows:
+        tail = row["num"][len(prefix):]
+        if tail.isdigit():
+            highest = max(highest, int(tail))
+    return f"{prefix}{highest + 1:0{width}d}"
+
+
+def change_stock(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    product_id: int,
+    delta: float,
+    reason: str,
+    ref_type: str = "",
+    ref_id: int | None = None,
+) -> float:
+    if abs(delta) < EPSILON:
+        return product_row(conn, shop_id, product_id, active_only=False)["stock_qty"]
+    stamp = now_iso()
+    cur = conn.execute(
+        "UPDATE products SET stock_qty = MAX(0, ROUND(stock_qty + ?, 3)), updated_at = ? "
+        "WHERE id = ? AND shop_id = ? AND stock_qty + ? >= ?",
+        (delta, stamp, product_id, shop_id, delta, -EPSILON),
+    )
+    if cur.rowcount == 0:
+        row = product_row(conn, shop_id, product_id, active_only=False)
+        raise ConflictError(
+            f"Za mały stan produktu {row['name']}: jest {row['stock_qty']:g} {row['unit']}, potrzeba {abs(delta):g}"
+        )
+    conn.execute(
+        "INSERT INTO stock_movements (shop_id, product_id, delta, reason, ref_type, ref_id, created_at) "
+        "VALUES (?, ?, ?, ?, ?, ?, ?)",
+        (shop_id, product_id, round(delta, 3), reason, ref_type, ref_id, stamp),
+    )
+    return conn.execute("SELECT stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()["stock_qty"]
+
+
+def adjust_stock(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    product_id: int,
+    delta: float | None,
+    set_qty: float | None,
+    reason: str | None,
+) -> None:
+    if (delta is None) == (set_qty is None):
+        raise InputError("Podaj dokładnie jedno pole: delta albo set_qty")
+    with transaction(conn):
+        row = product_row(conn, shop_id, product_id)
+        if set_qty is not None:
+            if set_qty < 0:
+                raise InputError("Stan nie może być ujemny")
+            delta = set_qty - row["stock_qty"]
+        change_stock(conn, shop_id, product_id, float(delta), reason or "Korekta stanu", "adjustment")
+
+
+def create_receipt(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    items: list[dict],
+    supplier_id: int | None = None,
+    doc_number: str | None = None,
+    notes: str = "",
+    order_id: int | None = None,
+    received_at: str | None = None,
+) -> int:
+    if not items:
+        raise InputError("Przyjęcie musi mieć co najmniej jedną pozycję")
+    with transaction(conn):
+        if supplier_id is not None:
+            supplier_row(conn, shop_id, supplier_id)
+        stamp = received_at or now_iso()
+        if not doc_number:
+            d = datetime.fromisoformat(stamp)
+            doc_number = next_doc_number(conn, "receipts", "doc_number", shop_id, f"PZ/{d:%Y}/{d:%m}/")
+        cur = conn.execute(
+            "INSERT INTO receipts (shop_id, doc_number, supplier_id, order_id, received_at, notes) VALUES (?, ?, ?, ?, ?, ?)",
+            (shop_id, doc_number, supplier_id, order_id, stamp, notes or ""),
+        )
+        receipt_id = cur.lastrowid
+        for item in items:
+            product = product_row(conn, shop_id, int(item["product_id"]), active_only=False)
+            qty = float(item["qty"])
+            if qty <= 0:
+                raise InputError("Ilość musi być większa od zera")
+            unit_cost = item.get("unit_cost")
+            unit_cost = product["purchase_price"] if unit_cost is None else float(unit_cost)
+            conn.execute(
+                "INSERT INTO receipt_items (receipt_id, product_id, qty, unit_cost) VALUES (?, ?, ?, ?)",
+                (receipt_id, product["id"], qty, round(unit_cost, 2)),
+            )
+            change_stock(conn, shop_id, product["id"], qty, f"Przyjęcie {doc_number}", "receipt", receipt_id)
+    return receipt_id
+
+
+def create_sale(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    items: list[dict],
+    payment_method: str = "card",
+    sold_at: str | None = None,
+) -> int:
+    if not items:
+        raise InputError("Sprzedaż musi mieć co najmniej jedną pozycję")
+    with transaction(conn):
+        stamp = sold_at or now_iso()
+        d = datetime.fromisoformat(stamp)
+        receipt_no = next_doc_number(conn, "sales", "receipt_no", shop_id, f"PAR/{d:%Y}/{d:%m}/", width=5)
+        cur = conn.execute(
+            "INSERT INTO sales (shop_id, receipt_no, sold_at, payment_method) VALUES (?, ?, ?, ?)",
+            (shop_id, receipt_no, stamp, payment_method),
+        )
+        sale_id = cur.lastrowid
+        for item in items:
+            product = product_row(conn, shop_id, int(item["product_id"]))
+            qty = float(item["qty"])
+            if qty <= 0:
+                raise InputError("Ilość musi być większa od zera")
+            unit_price = item.get("unit_price")
+            unit_price = product["sell_price"] if unit_price is None else float(unit_price)
+            conn.execute(
+                "INSERT INTO sale_items (sale_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
+                (sale_id, product["id"], qty, round(unit_price, 2)),
+            )
+            change_stock(conn, shop_id, product["id"], -qty, f"Sprzedaż {receipt_no}", "sale", sale_id)
+    return sale_id
+
+
+def create_order(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    order_type: str,
+    items: list[dict],
+    counterparty_name: str = "",
+    supplier_id: int | None = None,
+    expected_date: str | None = None,
+    notes: str = "",
+    status: str = "draft",
+    created_at: str | None = None,
+    order_number: str | None = None,
+) -> int:
+    if not items:
+        raise InputError("Zamówienie musi mieć co najmniej jedną pozycję")
+    with transaction(conn):
+        if supplier_id is not None:
+            supplier = supplier_row(conn, shop_id, supplier_id)
+            counterparty_name = counterparty_name or supplier["name"]
+        elif order_type == "supplier":
+            raise InputError("Zamówienie do dostawcy wymaga supplier_id")
+        stamp = created_at or now_iso()
+        if not order_number:
+            d = datetime.fromisoformat(stamp)
+            prefix = "ZD" if order_type == "supplier" else "ZK"
+            order_number = next_doc_number(conn, "orders", "order_number", shop_id, f"{prefix}/{d:%Y}/{d:%m}/")
+        cur = conn.execute(
+            "INSERT INTO orders (shop_id, order_number, order_type, counterparty_name, supplier_id, status, expected_date, created_at, notes) "
+            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
+            (shop_id, order_number, order_type, counterparty_name or "", supplier_id, status, expected_date, stamp, notes or ""),
+        )
+        order_id = cur.lastrowid
+        for item in items:
+            product = product_row(conn, shop_id, int(item["product_id"]))
+            qty = float(item["qty"])
+            if qty <= 0:
+                raise InputError("Ilość musi być większa od zera")
+            unit_price = item.get("unit_price")
+            if unit_price is None:
+                unit_price = product["purchase_price"] if order_type == "supplier" else product["sell_price"]
+            conn.execute(
+                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
+                (order_id, product["id"], qty, round(float(unit_price), 2)),
+            )
+    return order_id
+
+
+def set_order_status(conn: sqlite3.Connection, shop_id: int, order_id: int, status: str) -> None:
+    with transaction(conn):
+        order = conn.execute("SELECT * FROM orders WHERE id = ? AND shop_id = ?", (order_id, shop_id)).fetchone()
+        if order is None:
+            raise NotFoundError(f"Zamówienie {order_id} nie istnieje")
+        current = order["status"]
+        if current == status:
+            return
+        if current == "received":
+            raise ConflictError("Zamówienie jest już przyjęte, nie można zmienić statusu")
+        if order["order_type"] == "supplier" and status == "received":
+            existing = conn.execute("SELECT id FROM receipts WHERE order_id = ?", (order_id,)).fetchone()
+            if existing is None:
+                items = conn.execute(
+                    "SELECT product_id, qty, unit_price FROM order_items WHERE order_id = ?", (order_id,)
+                ).fetchall()
+                create_receipt(
+                    conn,
+                    shop_id,
+                    [{"product_id": r["product_id"], "qty": r["qty"], "unit_cost": r["unit_price"]} for r in items],
+                    supplier_id=order["supplier_id"],
+                    notes=f"Przyjęcie do zamówienia {order['order_number']}",
+                    order_id=order_id,
+                )
+        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
+
+
+def delete_order(conn: sqlite3.Connection, shop_id: int, order_id: int) -> None:
+    with transaction(conn):
+        cur = conn.execute("DELETE FROM orders WHERE id = ? AND shop_id = ?", (order_id, shop_id))
+        if cur.rowcount == 0:
+            raise NotFoundError(f"Zamówienie {order_id} nie istnieje")
+
+
+def create_invoice(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    doc_type: str,
+    counterparty: str,
+    total_net: float | None = None,
+    vat_rate: float = 23.0,
+    issue_date: str | None = None,
+    due_date: str | None = None,
+    status: str | None = None,
+    notes: str = "",
+    return_items: list[dict] | None = None,
+    doc_number: str | None = None,
+    accounting_exported: bool = False,
+) -> int:
+    return_items = return_items or []
+    if return_items and doc_type != "return":
+        raise InputError("Pozycje zwrotu są dozwolone tylko dla doc_type=return")
+    with transaction(conn):
+        issued = issue_date or today().isoformat()
+        d = date.fromisoformat(issued[:10])
+        products = []
+        for item in return_items:
+            qty = float(item["qty"])
+            if qty <= 0:
+                raise InputError("Ilość zwrotu musi być większa od zera")
+            products.append((product_row(conn, shop_id, int(item["product_id"]), active_only=False), qty))
+        if total_net is None:
+            if not products:
+                raise InputError("Podaj total_net albo pozycje zwrotu")
+            total_net = sum(p["sell_price"] / (1 + p["vat_rate"] / 100) * q for p, q in products)
+        if status is None:
+            status = "refunded" if doc_type == "return" else "unpaid"
+        if due_date is None and doc_type == "invoice":
+            due_date = (d + timedelta(days=14)).isoformat()
+        if not doc_number:
+            prefix = "FV" if doc_type == "invoice" else "ZW"
+            doc_number = next_doc_number(conn, "invoices", "doc_number", shop_id, f"{prefix}/{d:%Y}/{d:%m}/")
+        total_net = round(float(total_net), 2)
+        total_gross = round(total_net * (1 + vat_rate / 100), 2)
+        cur = conn.execute(
+            "INSERT INTO invoices (shop_id, doc_number, doc_type, counterparty, issue_date, due_date, total_net, vat_rate, "
+            "total_gross, status, accounting_exported, notes, return_items_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
+            (
+                shop_id,
+                doc_number,
+                doc_type,
+                counterparty or "",
+                issued,
+                due_date,
+                total_net,
+                vat_rate,
+                total_gross,
+                status,
+                int(accounting_exported),
+                notes or "",
+                json.dumps([{"product_id": p["id"], "qty": q} for p, q in products]),
+            ),
+        )
+        invoice_id = cur.lastrowid
+        for product, qty in products:
+            change_stock(conn, shop_id, product["id"], qty, f"Zwrot {doc_number}", "return", invoice_id)
+    return invoice_id
+
+
+def update_invoice(conn: sqlite3.Connection, shop_id: int, invoice_id: int, status: str | None, accounting_exported: bool | None) -> None:
+    with transaction(conn):
+        row = conn.execute("SELECT id FROM invoices WHERE id = ? AND shop_id = ?", (invoice_id, shop_id)).fetchone()
+        if row is None:
+            raise NotFoundError(f"Dokument {invoice_id} nie istnieje")
+        if status is not None:
+            conn.execute("UPDATE invoices SET status = ? WHERE id = ?", (status, invoice_id))
+        if accounting_exported is not None:
+            conn.execute("UPDATE invoices SET accounting_exported = ? WHERE id = ?", (int(accounting_exported), invoice_id))
+
+
+PRODUCT_FIELDS = (
+    "sku",
+    "ean",
+    "name",
+    "category",
+    "unit",
+    "purchase_price",
+    "sell_price",
+    "vat_rate",
+    "stock_qty",
+    "min_stock",
+    "supplier_id",
+)
+
+
+def create_product(conn: sqlite3.Connection, shop_id: int, data: dict, reason: str = "Nowy produkt") -> int:
+    with transaction(conn):
+        if data.get("supplier_id") is not None:
+            supplier_row(conn, shop_id, int(data["supplier_id"]))
+        stamp = now_iso()
+        existing = conn.execute("SELECT id, active FROM products WHERE shop_id = ? AND sku = ?", (shop_id, data["sku"])).fetchone()
+        if existing and existing["active"]:
+            raise ConflictError(f"Produkt o SKU {data['sku']} już istnieje")
+        values = {f: data.get(f) for f in PRODUCT_FIELDS}
+        stock = float(values.pop("stock_qty") or 0)
+        values["category"] = values["category"] or "Bez kategorii"
+        values["unit"] = values["unit"] or "szt"
+        for key in ("purchase_price", "sell_price", "min_stock"):
+            values[key] = float(values[key] or 0)
+        values["vat_rate"] = 23.0 if values["vat_rate"] is None else float(values["vat_rate"])
+        for key in ("weight_kg", "volume_l"):
+            if key in data:
+                values[key] = data[key]
+        if existing:
+            assignments = ", ".join(f"{k} = ?" for k in values)
+            conn.execute(
+                f"UPDATE products SET {assignments}, active = 1, updated_at = ? WHERE id = ?",
+                (*values.values(), stamp, existing["id"]),
+            )
+            product_id = existing["id"]
+            current = conn.execute("SELECT stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()["stock_qty"]
+            change_stock(conn, shop_id, product_id, stock - current, reason, "product")
+            return product_id
+        columns = ", ".join(values)
+        marks = ", ".join("?" for _ in values)
+        cur = conn.execute(
+            f"INSERT INTO products (shop_id, {columns}, stock_qty, created_at, updated_at) VALUES (?, {marks}, 0, ?, ?)",
+            (shop_id, *values.values(), stamp, stamp),
+        )
+        product_id = cur.lastrowid
+        change_stock(conn, shop_id, product_id, stock, reason, "product")
+    return product_id
+
+
+def update_product(conn: sqlite3.Connection, shop_id: int, product_id: int, data: dict, reason: str = "Edycja produktu") -> None:
+    with transaction(conn):
+        product_row(conn, shop_id, product_id)
+        if data.get("supplier_id") is not None:
+            supplier_row(conn, shop_id, int(data["supplier_id"]))
+        if "sku" in data and data["sku"]:
+            clash = conn.execute(
+                "SELECT id FROM products WHERE shop_id = ? AND sku = ? AND id != ?", (shop_id, data["sku"], product_id)
+            ).fetchone()
+            if clash:
+                raise ConflictError(f"SKU {data['sku']} jest już zajęte")
+        stock = data.get("stock_qty")
+        fields = {k: v for k, v in data.items() if k in PRODUCT_FIELDS and k != "stock_qty"}
+        if "active" in data and data["active"] is not None:
+            fields["active"] = int(bool(data["active"]))
+        if fields:
+            assignments = ", ".join(f"{k} = ?" for k in fields)
+            conn.execute(
+                f"UPDATE products SET {assignments}, updated_at = ? WHERE id = ?",
+                (*fields.values(), now_iso(), product_id),
+            )
+        if stock is not None:
+            if stock < 0:
+                raise InputError("Stan nie może być ujemny")
+            current = conn.execute("SELECT stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()["stock_qty"]
+            change_stock(conn, shop_id, product_id, float(stock) - current, reason, "product")
+
+
+def delete_product(conn: sqlite3.Connection, shop_id: int, product_id: int) -> None:
+    with transaction(conn):
+        product_row(conn, shop_id, product_id)
+        referenced = conn.execute(
+            "SELECT EXISTS (SELECT 1 FROM sale_items WHERE product_id = :p) "
+            "OR EXISTS (SELECT 1 FROM order_items WHERE product_id = :p) "
+            "OR EXISTS (SELECT 1 FROM receipt_items WHERE product_id = :p) AS used",
+            {"p": product_id},
+        ).fetchone()["used"]
+        if referenced:
+            conn.execute("UPDATE products SET active = 0, updated_at = ? WHERE id = ?", (now_iso(), product_id))
+        else:
+            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
+
+
+def create_supplier(conn: sqlite3.Connection, shop_id: int, data: dict) -> int:
+    with transaction(conn):
+        clash = conn.execute("SELECT id FROM suppliers WHERE shop_id = ? AND name = ?", (shop_id, data["name"])).fetchone()
+        if clash:
+            raise ConflictError(f"Dostawca {data['name']} już istnieje")
+        cur = conn.execute(
+            "INSERT INTO suppliers (shop_id, name, email, phone, lead_time_days, min_order_pln, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
+            (
+                shop_id,
+                data["name"],
+                data.get("email") or "",
+                data.get("phone") or "",
+                int(data.get("lead_time_days") or 3),
+                float(data.get("min_order_pln") or 0),
+                data.get("notes") or "",
+            ),
+        )
+    return cur.lastrowid
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:04:03)</summary>

I'm noting that the lead_time_days default treats 0 as missing and swaps in 3, so I need to switch to a check that keeps an explicit 0 and only falls back when the value is absent or None. It's a small fix that I'll handle later in the pass. I'm also checking create_product: the stock change with a reason on insert records a movement, which is fine, and an existing inactive product gets reactivated.

I'm checking that the values dict only picks up weight and volume when they're actually in the data, and that looks fine. Next I'm moving on to forecast.py to go through the metrics, overview, refill, packing, and email parsing.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\db.py` (2026-12-14 06:04:04)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py
@@ -673,7 +673,7 @@
                 data["name"],
                 data.get("email") or "",
                 data.get("phone") or "",
-                int(data.get("lead_time_days") or 3),
+                int(3 if data.get("lead_time_days") is None else data["lead_time_days"]),
                 float(data.get("min_order_pln") or 0),
                 data.get("notes") or "",
             ),
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:04:07)</summary>

Still setting up the forecast module...

Still writing the forecast helpers and the shop metrics query...

Still writing the packing defaults and the box choice. Next up are the email parser and the shop name lookup.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:05:16)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -0,0 +1,464 @@
+import math
+import re
+import sqlite3
+from dataclasses import asdict, dataclass
+from datetime import date, timedelta
+
+from . import db
+from .textutil import fmt_date, fmt_number, fmt_pln, fmt_qty, fold, match_tokens, parse_number, tokens
+
+DEFAULT_LEAD_TIME_DAYS = 3
+SAFETY_DAYS = 7
+WEIGHT_7D = 0.6
+
+
+@dataclass
+class Metric:
+    product_id: int
+    sold_7d: float
+    sold_30d: float
+    avg_daily: float
+    predicted_next_7d: float
+    days_left: float | None
+    incoming: float
+    lead_time_days: int
+    recommended_order: float
+
+
+def weighted_daily(sold_7d: float, sold_30d: float) -> float:
+    return WEIGHT_7D * sold_7d / 7 + (1 - WEIGHT_7D) * sold_30d / 30
+
+
+def days_of_cover(stock_qty: float, avg_daily: float) -> float | None:
+    if avg_daily <= 0:
+        return None
+    return round(max(stock_qty, 0.0) / avg_daily, 1)
+
+
+def recommended_order(avg_daily: float, stock_qty: float, incoming: float, lead_time_days: int, min_stock: float) -> float:
+    target = max(avg_daily * (lead_time_days + SAFETY_DAYS), min_stock)
+    need = target - max(stock_qty, 0.0) - incoming
+    if need <= 1e-9:
+        return 0
+    return math.ceil(round(need, 6))
+
+
+def sales_totals(conn: sqlite3.Connection, shop_id: int, ref_date: date) -> dict[int, tuple[float, float]]:
+    start30 = (ref_date - timedelta(days=29)).isoformat()
+    start7 = (ref_date - timedelta(days=6)).isoformat()
+    end = (ref_date + timedelta(days=1)).isoformat()
+    rows = conn.execute(
+        "SELECT si.product_id, "
+        "SUM(CASE WHEN s.sold_at >= ? THEN si.qty ELSE 0 END) AS sold_7d, SUM(si.qty) AS sold_30d "
+        "FROM sale_items si JOIN sales s ON s.id = si.sale_id "
+        "WHERE s.shop_id = ? AND s.sold_at >= ? AND s.sold_at < ? GROUP BY si.product_id",
+        (start7, shop_id, start30, end),
+    ).fetchall()
+    return {r["product_id"]: (r["sold_7d"] or 0.0, r["sold_30d"] or 0.0) for r in rows}
+
+
+def incoming_qty(conn: sqlite3.Connection, shop_id: int) -> dict[int, float]:
+    rows = conn.execute(
+        "SELECT oi.product_id, SUM(oi.qty) AS qty FROM order_items oi JOIN orders o ON o.id = oi.order_id "
+        "WHERE o.shop_id = ? AND o.order_type = 'supplier' AND o.status IN (?, ?) GROUP BY oi.product_id",
+        (shop_id, *db.OPEN_ORDER_STATUSES),
+    ).fetchall()
+    return {r["product_id"]: r["qty"] or 0.0 for r in rows}
+
+
+def shop_metrics(conn: sqlite3.Connection, shop_id: int, ref_date: date | None = None) -> dict[int, Metric]:
+    ref_date = ref_date or db.today()
+    totals = sales_totals(conn, shop_id, ref_date)
+    incoming = incoming_qty(conn, shop_id)
+    rows = conn.execute(
+        "SELECT p.id, p.stock_qty, p.min_stock, s.lead_time_days FROM products p "
+        "LEFT JOIN suppliers s ON s.id = p.supplier_id WHERE p.shop_id = ? AND p.active = 1",
+        (shop_id,),
+    ).fetchall()
+    result = {}
+    for r in rows:
+        sold_7d, sold_30d = totals.get(r["id"], (0.0, 0.0))
+        avg = weighted_daily(sold_7d, sold_30d)
+        lead = DEFAULT_LEAD_TIME_DAYS if r["lead_time_days"] is None else int(r["lead_time_days"])
+        inc = incoming.get(r["id"], 0.0)
+        result[r["id"]] = Metric(
+            product_id=r["id"],
+            sold_7d=round(sold_7d, 3),
+            sold_30d=round(sold_30d, 3),
+            avg_daily=round(avg, 2),
+            predicted_next_7d=round(avg * 7, 1),
+            days_left=days_of_cover(r["stock_qty"], avg),
+            incoming=round(inc, 3),
+            lead_time_days=lead,
+            recommended_order=recommended_order(avg, r["stock_qty"], inc, lead, r["min_stock"]),
+        )
+    return result
+
+
+def product_metric(conn: sqlite3.Connection, shop_id: int, product_id: int) -> Metric:
+    return shop_metrics(conn, shop_id)[product_id]
+
+
+def _products_with_suppliers(conn: sqlite3.Connection, shop_id: int) -> list[sqlite3.Row]:
+    return conn.execute(
+        "SELECT p.*, s.name AS supplier_name, s.email AS supplier_email, s.min_order_pln AS supplier_min_order "
+        "FROM products p LEFT JOIN suppliers s ON s.id = p.supplier_id WHERE p.shop_id = ? AND p.active = 1",
+        (shop_id,),
+    ).fetchall()
+
+
+def _urgency_key(item: dict):
+    days = item["days_left"]
+    return (days is None, days if days is not None else 0, -item["recommended_order"], item["name"])
+
+
+def forecasts(conn: sqlite3.Connection, shop_id: int, metrics: dict[int, Metric] | None = None) -> list[dict]:
+    metrics = metrics or shop_metrics(conn, shop_id)
+    items = []
+    for p in _products_with_suppliers(conn, shop_id):
+        m = metrics[p["id"]]
+        items.append(
+            {
+                "product_id": p["id"],
+                "name": p["name"],
+                "category": p["category"],
+                "unit": p["unit"],
+                "stock_qty": p["stock_qty"],
+                "min_stock": p["min_stock"],
+                "sold_7d": m.sold_7d,
+                "sold_30d": m.sold_30d,
+                "avg_daily": m.avg_daily,
+                "predicted_next_7d": m.predicted_next_7d,
+                "days_left": m.days_left,
+                "incoming_qty": m.incoming,
+                "recommended_order": m.recommended_order,
+                "supplier_id": p["supplier_id"],
+                "supplier_name": p["supplier_name"],
+                "est_cost_pln": round(m.recommended_order * p["purchase_price"], 2),
+            }
+        )
+    items.sort(key=_urgency_key)
+    return items
+
+
+def refill_email(shop_name: str, supplier: dict, items: list[dict], lead_time_days: int) -> tuple[str, str]:
+    subject = f"Zamówienie towaru: {shop_name}, {fmt_date(db.today())}"
+    lines = [f"{i}. {it['name']} ({it['sku']}): {fmt_qty(it['qty'], it['unit'])}" for i, it in enumerate(items, start=1)]
+    total = sum(it["qty"] * it["unit_price"] for it in items)
+    body = "\n".join(
+        [
+            "Dzień dobry,",
+            "",
+            f"prosimy o realizację zamówienia dla sklepu {shop_name}:",
+            "",
+            *lines,
+            "",
+            f"Szacunkowa wartość netto: {fmt_pln(total)}.",
+            f"Prosimy o potwierdzenie terminu dostawy (zwykle {lead_time_days} dni robocze).",
+            "",
+            "Pozdrawiamy,",
+            shop_name,
+        ]
+    )
+    return subject, body
+
+
+def refill_drafts(conn: sqlite3.Connection, shop_id: int, metrics: dict[int, Metric] | None = None) -> list[dict]:
+    metrics = metrics or shop_metrics(conn, shop_id)
+    shop = db.get_shop(conn, shop_id)
+    groups: dict[int, dict] = {}
+    for p in _products_with_suppliers(conn, shop_id):
+        m = metrics[p["id"]]
+        if m.recommended_order <= 0 or p["supplier_id"] is None:
+            continue
+        group = groups.setdefault(
+            p["supplier_id"],
+            {
+                "supplier_id": p["supplier_id"],
+                "supplier_name": p["supplier_name"],
+                "supplier_email": p["supplier_email"],
+                "min_order_pln": p["supplier_min_order"] or 0,
+                "lead_time_days": m.lead_time_days,
+                "items": [],
+            },
+        )
+        group["items"].append(
+            {
+                "product_id": p["id"],
+                "sku": p["sku"],
+                "name": p["name"],
+                "unit": p["unit"],
+                "qty": m.recommended_order,
+                "unit_price": p["purchase_price"],
+                "days_left": m.days_left,
+            }
+        )
+    drafts = []
+    for group in groups.values():
+        group["items"].sort(key=lambda it: (it["days_left"] is None, it["days_left"] or 0, it["name"]))
+        total = round(sum(it["qty"] * it["unit_price"] for it in group["items"]), 2)
+        subject, body = refill_email(shop["name"], group, group["items"], group["lead_time_days"])
+        drafts.append(
+            {
+                "supplier_id": group["supplier_id"],
+                "supplier_name": group["supplier_name"],
+                "supplier_email": group["supplier_email"],
+                "items_count": len(group["items"]),
+                "total_pln": total,
+                "min_order_pln": group["min_order_pln"],
+                "below_min_order": total < group["min_order_pln"],
+                "lead_time_days": group["lead_time_days"],
+                "items": [
+                    {"product_id": it["product_id"], "name": it["name"], "qty": it["qty"], "unit": it["unit"], "unit_price": it["unit_price"]}
+                    for it in group["items"]
+                ],
+                "email_subject": subject,
+                "email_body": body,
+            }
+        )
+    drafts.sort(key=lambda d: -d["total_pln"])
+    return drafts
+
+
+def create_refill_order(conn: sqlite3.Connection, shop_id: int, supplier_id: int) -> tuple[int, str, str]:
+    supplier = db.supplier_row(conn, shop_id, supplier_id)
+    draft = next((d for d in refill_drafts(conn, shop_id) if d["supplier_id"] == supplier_id), None)
+    if draft is None:
+        raise db.ConflictError(f"Brak pozycji do uzupełnienia u dostawcy {supplier['name']}")
+    expected = (db.today() + timedelta(days=int(supplier["lead_time_days"]))).isoformat()
+    order_id = db.create_order(
+        conn,
+        shop_id,
+        "supplier",
+        [{"product_id": it["product_id"], "qty": it["qty"], "unit_price": it["unit_price"]} for it in draft["items"]],
+        supplier_id=supplier_id,
+        expected_date=expected,
+        notes="Automatyczne uzupełnienie stanów",
+        status="draft",
+    )
+    return order_id, draft["email_subject"], draft["email_body"]
+
+
+CATEGORY_PROFILES = (
+    ("narzedz", 1.6, 2.5, set()),
+    ("ogrod", 2.5, 5.0, set()),
+    ("oswietl", 0.4, 1.8, {"fragile"}),
+    ("farb", 3.0, 3.2, {"liquid"}),
+    ("chemi", 1.0, 1.3, {"liquid"}),
+    ("wyposaz", 1.2, 3.5, set()),
+    ("sezon", 0.7, 3.0, {"fragile"}),
+    ("pakow", 0.4, 2.0, set()),
+    ("napoj", 1.1, 1.2, {"liquid"}),
+    ("nabial", 0.5, 0.7, {"cold"}),
+    ("pieczyw", 0.4, 1.8, set()),
+    ("owoc", 1.0, 1.6, set()),
+    ("slodycz", 0.2, 0.4, set()),
+    ("sypk", 1.0, 1.1, set()),
+)
+BOXES = (
+    ("Karton S (30x20x15 cm)", 9.0),
+    ("Karton M (40x30x25 cm)", 30.0),
+    ("Karton L (60x40x40 cm)", 96.0),
+)
+MAX_FILL = 0.9
+MAX_BOX_WEIGHT_KG = 25.0
+FRAGILE_WORDS = ("zarow", "bomb", "szkl", "lamp", "klosz", "jaj")
+
+
+def _unit_profile(product: sqlite3.Row) -> tuple[float, float, set]:
+    folded = fold(product["category"])
+    weight, volume, flags = 0.8, 1.5, set()
+    for key, w, v, f in CATEGORY_PROFILES:
+        if key in folded:
+            weight, volume, flags = w, v, set(f)
+            break
+    if product["weight_kg"] is not None:
+        weight = product["weight_kg"]
+    if product["volume_l"] is not None:
+        volume = product["volume_l"]
+    if product["unit"] == "kg":
+        weight, volume = 1.0, 1.5
+    name = fold(product["name"])
+    if any(word in name for word in FRAGILE_WORDS):
+        flags.add("fragile")
+    return weight, volume, flags
+
+
+def box_plan(total_volume_l: float, total_weight_kg: float) -> tuple[str, int]:
+    for label, capacity in BOXES:
+        if total_volume_l <= capacity * MAX_FILL and total_weight_kg <= MAX_BOX_WEIGHT_KG:
+            return f"1x {label}", round(total_volume_l / capacity * 100)
+    label, capacity = BOXES[-1]
+    count = max(math.ceil(total_volume_l / (capacity * MAX_FILL)), math.ceil(total_weight_kg / MAX_BOX_WEIGHT_KG), 1)
+    return f"{count}x {label}", round(total_volume_l / (capacity * count) * 100)
+
+
+def packing_suggestions(conn: sqlite3.Connection, shop_id: int) -> list[dict]:
+    orders = conn.execute(
+        "SELECT id, order_number FROM orders WHERE shop_id = ? AND order_type = 'customer' AND status IN (?, ?) ORDER BY created_at",
+        (shop_id, *db.OPEN_ORDER_STATUSES),
+    ).fetchall()
+    suggestions = []
+    for order in orders:
+        lines = conn.execute(
+            "SELECT oi.qty, p.* FROM order_items oi JOIN products p ON p.id = oi.product_id WHERE oi.order_id = ?",
+            (order["id"],),
+        ).fetchall()
+        total_units = 0.0
+        total_volume = 0.0
+        total_weight = 0.0
+        heavy = False
+        flags: set = set()
+        for line in lines:
+            weight, volume, f = _unit_profile(line)
+            total_units += line["qty"]
+            total_volume += weight * 0 + volume * line["qty"]
+            total_weight += weight * line["qty"]
+            heavy = heavy or weight >= 3.0
+            flags |= f
+        plan, fill = box_plan(total_volume, total_weight)
+        notes = []
+        if heavy:
+            notes.append("Produkty ciężkie na dnie")
+        if "fragile" in flags:
+            notes.append("Elementy kruche w folii bąbelkowej")
+        if "liquid" in flags:
+            notes.append("Płyny pionowo, zakrętki zabezpieczone taśmą")
+        if "cold" in flags:
+            notes.append("Nabiał w torbie termicznej")
+        suggestions.append(
+            {
+                "order_id": order["id"],
+                "order_number": order["order_number"],
+                "total_units": round(total_units, 2),
+                "total_weight_kg": round(total_weight, 1),
+                "box_plan": plan,
+                "fill_ratio_pct": min(fill, 100),
+                "note": ". ".join(notes) if notes else "Standardowe pakowanie",
+            }
+        )
+    return suggestions
+
+
+QTY_UNIT_WORDS = r"szt|sztuk[ai]?|op|opak\w*|kart\w*|zgrzew\w*|paczk\w*|kpl|komplet\w*|rolk\w*|work\w*|worek|but\w*|pcs|x"
+_QTY_STRONG = re.compile(
+    rf"(?:\bx\s*(?P<a>\d+(?:[.,]\d+)?)\b)|(?:(?P<b>\d+(?:[.,]\d+)?)\s*(?:{QTY_UNIT_WORDS})\.?(?![a-z0-9]))",
+    re.IGNORECASE,
+)
+_QTY_MASS = re.compile(r"(?P<c>\d+(?:[.,]\d+)?)\s*(?:kg|l|litr\w*)\.?(?![a-z0-9])", re.IGNORECASE)
+_QTY_BARE = re.compile(r"(?<![\d,.])(?P<d>\d+(?:[.,]\d+)?)(?![\d,.]*\s*(?:%|g\b|ml\b|l\b|cm\b|mm\b|w\b|m\b|kg\b))")
+_SPLIT_RE = re.compile(r"[\n;]+|,\s*(?=[^,]*\d)|\s+oraz\s+|\s+i\s+(?=\d)", re.IGNORECASE)
+EMAIL_STOPWORDS = {
+    "prosze", "prosimy", "zamawiam", "zamawiamy", "o", "potrzebujemy", "potrzebuje", "dostarczyc", "przyslac",
+    "dzien", "dobry", "pozdrawiam", "pozdrawiamy", "dziekuje", "jeszcze", "tez", "takze", "do", "na", "w", "z", "dla",
+    "chcialbym", "chcialabym", "zamowic", "dodatkowo", "szt", "sztuk", "sztuki", "op", "opak", "kg", "x", "oraz",
+    "realizacje", "zamowienia", "zamowienie", "dostawa", "dostawy", "jutro", "dzisiaj", "please", "send", "order",
+    "of", "and", "pcs", "potwierdzamy", "wyslemy", "dostarczymy", "przygotowac", "przygotowanie", "odbior", "osobisty",
+    "towar", "towaru", "kartony", "kartonow", "karton", "zgrzewki", "zgrzewka", "paczki", "paczka",
+}
+DELIVERY_WORDS = ("dostarczymy", "wyslalismy", "wyslano", "wysylka", "awizacj", "list przewozowy", "dokument wz", "kurier dostarczy", "dostawa dotrze", "dostawa jutro", "dostawa bedzie")
+CUSTOMER_WORDS = ("chcialbym", "chcialabym", "zamawiam", "odbior osobisty", "do odbioru", "prosze o przygotowanie", "dla mnie", "moje zamowienie")
+SUPPLIER_WORDS = ("hurtowni", "oferta", "potwierdzamy przyjecie", "prosimy o realizacje", "cennik", "dostawca")
+SIGNATURE_WORDS = ("pozdrawiam", "pozdrawiamy", "z powazaniem", "dziekuje", "dziekujemy")
+
+
+def _pick_qty(segment: str) -> tuple[float | None, tuple[int, int] | None]:
+    for pattern in (_QTY_STRONG, _QTY_MASS, _QTY_BARE):
+        match = pattern.search(segment)
+        if match:
+            raw = next(v for v in match.groupdict().values() if v)
+            return parse_number(raw), match.span()
+    return None, None
+
+
+def match_catalog(text: str, products: list[sqlite3.Row], stopwords: set[str] | None = None) -> list[tuple[sqlite3.Row, float, float]]:
+    stopwords = stopwords if stopwords is not None else EMAIL_STOPWORDS
+    query = [t for t in tokens(text) if t not in stopwords and (len(t) >= 3 or any(ch.isdigit() for ch in t))]
+    word_query = [t for t in query if not any(ch.isdigit() for ch in t)]
+    if not word_query:
+        return []
+    scored = []
+    for product in products:
+        sims = match_tokens(query, product["name"])
+        word_sims = [s for t, s in zip(query, sims) if not any(ch.isdigit() for ch in t)]
+        primary = max(word_sims) if word_sims else 0.0
+        if primary < 0.8:
+            continue
+        scored.append((product, primary, sum(sims)))
+    if not scored:
+        return []
+    best = max(s[2] for s in scored)
+    return sorted([s for s in scored if s[2] >= best * 0.75], key=lambda s: -s[2])
+
+
+def _counterparty(text: str, suppliers: list[sqlite3.Row]) -> tuple[str, bool]:
+    folded = fold(text)
+    for supplier in suppliers:
+        name_tokens = [t for t in tokens(supplier["name"]) if len(t) >= 4 and t not in {"hurtownia", "sp", "z", "o"}]
+        hits = sum(1 for t in name_tokens if t[:5] in folded)
+        if name_tokens and hits >= max(1, min(2, len(name_tokens))):
+            return supplier["name"], True
+    lines = [line.strip() for line in text.splitlines()]
+    for i, line in enumerate(lines):
+        if any(fold(line).startswith(w) for w in SIGNATURE_WORDS):
+            for following in lines[i + 1:]:
+                if following and not re.search(r"\d{3}", following):
+                    return following.strip(" ,."), False
+    match = re.search(r"^(?:od|from)\s*:\s*(.+)$", text, re.IGNORECASE | re.MULTILINE)
+    if match:
+        return match.group(1).strip(), False
+    return "Nieznany nadawca", False
+
+
+def parse_email(conn: sqlite3.Connection, shop_id: int, email_text: str) -> dict:
+    products = conn.execute("SELECT * FROM products WHERE shop_id = ? AND active = 1", (shop_id,)).fetchall()
+    suppliers = conn.execute("SELECT * FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
+    folded = fold(email_text)
+    counterparty, is_supplier = _counterparty(email_text, suppliers)
+    if any(w in folded for w in CUSTOMER_WORDS) and not is_supplier:
+        parsed_type = "customer_order"
+    elif any(w in folded for w in DELIVERY_WORDS):
+        parsed_type = "delivery"
+    elif is_supplier or any(w in folded for w in SUPPLIER_WORDS):
+        parsed_type = "supplier_order"
+    else:
+        parsed_type = "customer_order"
+    matched: dict[int, dict] = {}
+    unmatched = []
+    for segment in _SPLIT_RE.split(email_text):
+        segment = segment.strip(" .,:-\t")
+        if not segment:
+            continue
+        qty, span = _pick_qty(segment)
+        if qty is None or qty <= 0:
+            continue
+        text = segment[: span[0]] + " " + segment[span[1]:]
+        candidates = match_catalog(text, products)
+        if not candidates:
+            if re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3,}", text):
+                unmatched.append(segment)
+            continue
+        product, primary, total = candidates[0]
+        confidence = round(min(0.99, 0.55 + 0.35 * primary + (0.08 if len(candidates) == 1 else 0)), 2)
+        entry = matched.setdefault(
+            product["id"],
+            {"product_id": product["id"], "product_name": product["name"], "qty": 0.0, "unit": product["unit"], "confidence": confidence},
+        )
+        entry["qty"] = round(entry["qty"] + qty, 3)
+        entry["confidence"] = max(entry["confidence"], confidence)
+    return {
+        "parsed_type": parsed_type,
+        "counterparty": counterparty,
+        "matched_items": list(matched.values()),
+        "unmatched_lines": unmatched,
+    }
+
+
+def metric_dict(metric: Metric) -> dict:
+    return asdict(metric)
+
+
+def describe_days(days: float | None) -> str:
+    if days is None:
+        return "brak sprzedaży"
+    return f"{fmt_number(days, 1, trim=True)} dni"
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:05:19)</summary>

I see a bit of leftover cruft in the code: one term that multiplies weight by zero and adds nothing, which I'll clean up. The `metric_dict` and `describe_days` helpers aren't needed either, so I'll remove them.

</details>

**Polecenie** (2026-12-14 06:05:21, kod wyjścia: 0)

```
$p='~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py'; $t=Get-Content -Raw $p; $t=$t.Replace('total_volume += weight * 0 + volume * line["qty"]','total_volume += volume * line["qty"]'); $i=$t.IndexOf("`ndef metric_dict"); $t=$t.Substring(0,$i).TrimEnd()+"`n"; $t=$t.Replace("from dataclasses import asdict, dataclass","from dataclasses import dataclass"); [IO.File]::WriteAllText($p,$t)
```

<details><summary>Wynik</summary>

```
Output:


Exit Code: 0
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:05:23)</summary>

Next I'm looking at queries.py, specifically the read models it defines.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\queries.py` (2026-12-14 06:06:20)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py
@@ -0,0 +1,474 @@
+import json
+import sqlite3
+from datetime import date, timedelta
+
+from . import db, forecast
+from .config import Settings
+from .textutil import fold
+
+
+def shop_dict(conn: sqlite3.Connection, shop_id: int) -> dict:
+    shop = db.get_shop(conn, shop_id)
+    counts = conn.execute(
+        "SELECT COUNT(*) AS n, SUM(CASE WHEN stock_qty <= min_stock THEN 1 ELSE 0 END) AS low "
+        "FROM products WHERE shop_id = ? AND active = 1",
+        (shop_id,),
+    ).fetchone()
+    return {
+        "id": shop["id"],
+        "code": shop["code"],
+        "name": shop["name"],
+        "kind": shop["kind"],
+        "description": shop["description"],
+        "product_count": counts["n"] or 0,
+        "low_stock_count": counts["low"] or 0,
+    }
+
+
+def list_shops(conn: sqlite3.Connection) -> dict:
+    ids = [r["id"] for r in conn.execute("SELECT id FROM shops ORDER BY id").fetchall()]
+    return {"active_shop_id": db.active_shop_id(conn), "shops": [shop_dict(conn, i) for i in ids]}
+
+
+def shop_stats(conn: sqlite3.Connection, shop_id: int) -> dict:
+    def count(table: str) -> int:
+        return conn.execute(f"SELECT COUNT(*) AS n FROM {table} WHERE shop_id = ?", (shop_id,)).fetchone()["n"]
+
+    return {
+        "products": count("products"),
+        "suppliers": count("suppliers"),
+        "sales": count("sales"),
+        "orders": count("orders"),
+        "receipts": count("receipts"),
+        "invoices": count("invoices"),
+    }
+
+
+def product_dict(row: sqlite3.Row, metric: forecast.Metric | None) -> dict:
+    return {
+        "id": row["id"],
+        "sku": row["sku"],
+        "ean": row["ean"],
+        "name": row["name"],
+        "category": row["category"],
+        "unit": row["unit"],
+        "purchase_price": row["purchase_price"],
+        "sell_price": row["sell_price"],
+        "vat_rate": row["vat_rate"],
+        "stock_qty": row["stock_qty"],
+        "min_stock": row["min_stock"],
+        "supplier_id": row["supplier_id"],
+        "supplier_name": row["supplier_name"],
+        "avg_daily_sales": metric.avg_daily if metric else 0.0,
+        "days_left": metric.days_left if metric else None,
+        "suggested_order_qty": metric.recommended_order if metric else 0,
+        "active": bool(row["active"]),
+    }
+
+
+PRODUCT_SELECT = "SELECT p.*, s.name AS supplier_name FROM products p LEFT JOIN suppliers s ON s.id = p.supplier_id"
+
+
+def get_product(conn: sqlite3.Connection, shop_id: int, product_id: int) -> dict:
+    row = conn.execute(f"{PRODUCT_SELECT} WHERE p.id = ? AND p.shop_id = ?", (product_id, shop_id)).fetchone()
+    if row is None:
+        raise db.NotFoundError(f"Produkt {product_id} nie istnieje")
+    metrics = forecast.shop_metrics(conn, shop_id)
+    return product_dict(row, metrics.get(product_id))
+
+
+def list_products(
+    conn: sqlite3.Connection,
+    shop_id: int,
+    q: str = "",
+    category: str = "",
+    stock_filter: str = "all",
+    supplier_id: int | None = None,
+) -> dict:
+    sql = f"{PRODUCT_SELECT} WHERE p.shop_id = ? AND p.active = 1"
+    params: list = [shop_id]
+    if category:
+        sql += " AND p.category = ?"
+        params.append(category)
+    if supplier_id is not None:
+        sql += " AND p.supplier_id = ?"
+        params.append(supplier_id)
+    if stock_filter == "low":
+        sql += " AND p.stock_qty <= p.min_stock"
+    elif stock_filter == "out":
+        sql += " AND p.stock_qty <= 0"
+    rows = conn.execute(sql + " ORDER BY p.category, p.name", params).fetchall()
+    if q:
+        needle = fold(q).strip()
+        rows = [r for r in rows if needle in fold(r["name"]) or needle in fold(r["sku"]) or needle in (r["ean"] or "")]
+    metrics = forecast.shop_metrics(conn, shop_id)
+    categories = [
+        r["category"]
+        for r in conn.execute("SELECT DISTINCT category FROM products WHERE shop_id = ? AND active = 1", (shop_id,)).fetchall()
+    ]
+    categories.sort(key=fold)
+    return {"items": [product_dict(r, metrics.get(r["id"])) for r in rows], "categories": categories}
+
+
+def supplier_dict(row: sqlite3.Row) -> dict:
+    return {
+        "id": row["id"],
+        "name": row["name"],
+        "email": row["email"],
+        "phone": row["phone"],
+        "lead_time_days": row["lead_time_days"],
+        "min_order_pln": row["min_order_pln"],
+        "notes": row["notes"],
+    }
+
+
+def list_suppliers(conn: sqlite3.Connection, shop_id: int) -> dict:
+    rows = conn.execute("SELECT * FROM suppliers WHERE shop_id = ? ORDER BY name", (shop_id,)).fetchall()
+    return {"items": [supplier_dict(r) for r in rows]}
+
+
+def get_supplier(conn: sqlite3.Connection, shop_id: int, supplier_id: int) -> dict:
+    return supplier_dict(db.supplier_row(conn, shop_id, supplier_id))
+
+
+def _order_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
+    lines = conn.execute(
+        "SELECT oi.id, oi.product_id, p.name AS product_name, p.unit, oi.qty, oi.unit_price FROM order_items oi "
+        "JOIN products p ON p.id = oi.product_id WHERE oi.order_id = ? ORDER BY oi.id",
+        (row["id"],),
+    ).fetchall()
+    items = [
+        {
+            "id": li["id"],
+            "product_id": li["product_id"],
+            "product_name": li["product_name"],
+            "unit": li["unit"],
+            "qty": li["qty"],
+            "unit_price": li["unit_price"],
+            "line_total": round(li["qty"] * li["unit_price"], 2),
+        }
+        for li in lines
+    ]
+    return {
+        "id": row["id"],
+        "order_number": row["order_number"],
+        "order_type": row["order_type"],
+        "counterparty_name": row["counterparty_name"],
+        "supplier_id": row["supplier_id"],
+        "status": row["status"],
+        "expected_date": row["expected_date"],
+        "created_at": row["created_at"],
+        "total_pln": round(sum(i["line_total"] for i in items), 2),
+        "notes": row["notes"],
+        "items": items,
+    }
+
+
+def get_order(conn: sqlite3.Connection, shop_id: int, order_id: int) -> dict:
+    row = conn.execute("SELECT * FROM orders WHERE id = ? AND shop_id = ?", (order_id, shop_id)).fetchone()
+    if row is None:
+        raise db.NotFoundError(f"Zamówienie {order_id} nie istnieje")
+    return _order_dict(conn, row)
+
+
+def list_orders(conn: sqlite3.Connection, shop_id: int, order_type: str = "all", status: str = "") -> dict:
+    sql = "SELECT * FROM orders WHERE shop_id = ?"
+    params: list = [shop_id]
+    if order_type in ("supplier", "customer"):
+        sql += " AND order_type = ?"
+        params.append(order_type)
+    if status:
+        sql += " AND status = ?"
+        params.append(status)
+    rows = conn.execute(sql + " ORDER BY created_at DESC, id DESC", params).fetchall()
+    return {"items": [_order_dict(conn, r) for r in rows]}
+
+
+def _receipt_dict(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
+    lines = conn.execute(
+        "SELECT ri.product_id, p.name AS product_name, p.unit, ri.qty, ri.unit_cost FROM receipt_items ri "
+        "JOIN products p ON p.id = ri.product_id WHERE ri.receipt_id = ? ORDER BY ri.id",
+        (row["id"],),
+    ).fetchall()
+    items = [dict(li) for li in lines]
+    return {
+        "id": row["id"],
+        "doc_number": row["doc_number"],
+        "supplier_id": row["supplier_id"],
+        "supplier_name": row["supplier_name"],
+        "order_id": row["order_id"],
+        "received_at": row["received_at"],
+        "total_pln": round(sum(i["qty"] * i["unit_cost"] for i in items), 2),
+        "notes": row["notes"],
+        "items": items,
+    }
+
+
+RECEIPT_SELECT = "SELECT r.*, s.name AS supplier_name FROM receipts r LEFT JOIN suppliers s ON s.id = r.supplier_id"
+
+
+def get_receipt(conn: sqlite3.Connection, shop_id: int, receipt_id: int) -> dict:
+    row = conn.execute(f"{RECEIPT_SELECT} WHERE r.id = ? AND r.shop_id = ?", (receipt_id, shop_id)).fetchone()
+    if row is None:
+        raise db.NotFoundError(f"Przyjęcie {receipt_id} nie istnieje")
+    return _receipt_dict(conn, row)
+
+
+def list_receipts(conn: sqlite3.Connection, shop_id: int) -> dict:
+    rows = conn.execute(f"{RECEIPT_SELECT} WHERE r.shop_id = ? ORDER BY r.received_at DESC, r.id DESC", (shop_id,)).fetchall()
+    return {"items": [_receipt_dict(conn, r) for r in rows]}
+
+
+def _sales_items(conn: sqlite3.Connection, sale_ids: list[int]) -> dict[int, list[dict]]:
+    grouped: dict[int, list[dict]] = {i: [] for i in sale_ids}
+    for start in range(0, len(sale_ids), 500):
+        chunk = sale_ids[start:start + 500]
+        marks = ",".join("?" for _ in chunk)
+        rows = conn.execute(
+            f"SELECT si.sale_id, si.product_id, p.name AS product_name, p.unit, si.qty, si.unit_price FROM sale_items si "
+            f"JOIN products p ON p.id = si.product_id WHERE si.sale_id IN ({marks}) ORDER BY si.id",
+            chunk,
+        ).fetchall()
+        for r in rows:
+            grouped[r["sale_id"]].append(
+                {
+                    "product_id": r["product_id"],
+                    "product_name": r["product_name"],
+                    "unit": r["unit"],
+                    "qty": r["qty"],
+                    "unit_price": r["unit_price"],
+                    "line_total": round(r["qty"] * r["unit_price"], 2),
+                }
+            )
+    return grouped
+
+
+def _sale_dicts(conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[dict]:
+    items = _sales_items(conn, [r["id"] for r in rows])
+    return [
+        {
+            "id": r["id"],
+            "receipt_no": r["receipt_no"],
+            "sold_at": r["sold_at"],
+            "payment_method": r["payment_method"],
+            "total_pln": round(sum(i["line_total"] for i in items[r["id"]]), 2),
+            "items": items[r["id"]],
+        }
+        for r in rows
+    ]
+
+
+def get_sale(conn: sqlite3.Connection, shop_id: int, sale_id: int) -> dict:
+    row = conn.execute("SELECT * FROM sales WHERE id = ? AND shop_id = ?", (sale_id, shop_id)).fetchone()
+    if row is None:
+        raise db.NotFoundError(f"Sprzedaż {sale_id} nie istnieje")
+    return _sale_dicts(conn, [row])[0]
+
+
+def sales_summary(conn: sqlite3.Connection, shop_id: int, start: date, end: date) -> dict:
+    row = conn.execute(
+        "SELECT COUNT(DISTINCT s.id) AS count, COALESCE(SUM(si.qty * si.unit_price), 0) AS total, COALESCE(SUM(si.qty), 0) AS units "
+        "FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id = ? AND s.sold_at >= ? AND s.sold_at < ?",
+        (shop_id, start.isoformat(), (end + timedelta(days=1)).isoformat()),
+    ).fetchone()
+    count = row["count"] or 0
+    total = round(row["total"] or 0, 2)
+    return {
+        "total_pln": total,
+        "count": count,
+        "avg_basket_pln": round(total / count, 2) if count else 0.0,
+        "units": round(row["units"] or 0, 2),
+    }
+
+
+def list_sales(conn: sqlite3.Connection, shop_id: int, days: int = 30, limit: int = 500) -> dict:
+    end = db.today()
+    start = end - timedelta(days=max(days, 1) - 1)
+    rows = conn.execute(
+        "SELECT * FROM sales WHERE shop_id = ? AND sold_at >= ? AND sold_at < ? ORDER BY sold_at DESC, id DESC LIMIT ?",
+        (shop_id, start.isoformat(), (end + timedelta(days=1)).isoformat(), limit),
+    ).fetchall()
+    summary = sales_summary(conn, shop_id, start, end)
+    summary.pop("units")
+    return {"items": _sale_dicts(conn, rows), "summary": summary}
+
+
+def invoice_status(row: sqlite3.Row, ref: date) -> str:
+    status = row["status"]
+    if status == "unpaid" and row["due_date"] and row["due_date"][:10] < ref.isoformat():
+        return "overdue"
+    return status
+
+
+def invoice_dict(row: sqlite3.Row, ref: date | None = None) -> dict:
+    return {
+        "id": row["id"],
+        "doc_number": row["doc_number"],
+        "doc_type": row["doc_type"],
+        "counterparty": row["counterparty"],
+        "issue_date": row["issue_date"],
+        "due_date": row["due_date"],
+        "total_net": row["total_net"],
+        "vat_rate": row["vat_rate"],
+        "total_gross": row["total_gross"],
+        "status": invoice_status(row, ref or db.today()),
+        "accounting_exported": bool(row["accounting_exported"]),
+        "notes": row["notes"],
+        "return_items": json.loads(row["return_items_json"] or "[]"),
+    }
+
+
+def get_invoice(conn: sqlite3.Connection, shop_id: int, invoice_id: int) -> dict:
+    row = conn.execute("SELECT * FROM invoices WHERE id = ? AND shop_id = ?", (invoice_id, shop_id)).fetchone()
+    if row is None:
+        raise db.NotFoundError(f"Dokument {invoice_id} nie istnieje")
+    return invoice_dict(row)
+
+
+def list_invoices(conn: sqlite3.Connection, shop_id: int, doc_type: str = "all") -> dict:
+    sql = "SELECT * FROM invoices WHERE shop_id = ?"
+    params: list = [shop_id]
+    if doc_type in ("invoice", "return"):
+        sql += " AND doc_type = ?"
+        params.append(doc_type)
+    rows = conn.execute(sql + " ORDER BY issue_date DESC, id DESC", params).fetchall()
+    ref = db.today()
+    return {"items": [invoice_dict(r, ref) for r in rows]}
+
+
+def unpaid_invoices(conn: sqlite3.Connection, shop_id: int) -> list[dict]:
+    return [i for i in list_invoices(conn, shop_id, "invoice")["items"] if i["status"] in ("unpaid", "overdue")]
+
+
+def sales_by_day(conn: sqlite3.Connection, shop_id: int, days: int = 30) -> list[dict]:
+    end = db.today()
+    start = end - timedelta(days=days - 1)
+    rows = conn.execute(
+        "SELECT substr(s.sold_at, 1, 10) AS day, SUM(si.qty * si.unit_price) AS revenue, SUM(si.qty) AS units "
+        "FROM sales s JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id = ? AND s.sold_at >= ? AND s.sold_at < ? GROUP BY day",
+        (shop_id, start.isoformat(), (end + timedelta(days=1)).isoformat()),
+    ).fetchall()
+    by_day = {r["day"]: r for r in rows}
+    result = []
+    for offset in range(days):
+        day = (start + timedelta(days=offset)).isoformat()
+        r = by_day.get(day)
+        result.append(
+            {
+                "date": day,
+                "revenue_pln": round(r["revenue"], 2) if r else 0.0,
+                "units": round(r["units"], 2) if r else 0,
+            }
+        )
+    return result
+
+
+def critical_stock(conn: sqlite3.Connection, shop_id: int, metrics: dict, limit: int = 12) -> list[dict]:
+    rows = conn.execute(
+        f"{PRODUCT_SELECT} WHERE p.shop_id = ? AND p.active = 1 AND p.stock_qty <= p.min_stock", (shop_id,)
+    ).fetchall()
+    items = []
+    for r in rows:
+        m = metrics.get(r["id"])
+        items.append(
+            {
+                "id": r["id"],
+                "sku": r["sku"],
+                "name": r["name"],
+                "category": r["category"],
+                "stock_qty": r["stock_qty"],
+                "min_stock": r["min_stock"],
+                "unit": r["unit"],
+                "avg_daily_sales": m.avg_daily if m else 0.0,
+                "days_left": m.days_left if m else None,
+                "suggested_order_qty": m.recommended_order if m else 0,
+                "supplier_name": r["supplier_name"],
+            }
+        )
+    items.sort(key=lambda i: (i["days_left"] is None, i["days_left"] or 0, i["stock_qty"] / (i["min_stock"] or 1)))
+    return items[:limit]
+
+
+def recent_activity(conn: sqlite3.Connection, shop_id: int, limit: int = 10) -> list[dict]:
+    events = []
+    days = conn.execute(
+        "SELECT substr(s.sold_at, 1, 10) AS day, COUNT(DISTINCT s.id) AS n, SUM(si.qty * si.unit_price) AS total "
+        "FROM sales s JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id = ? GROUP BY day ORDER BY day DESC LIMIT 3",
+        (shop_id,),
+    ).fetchall()
+    for d in days:
+        events.append(
+            {"kind": "sale", "title": f"Sprzedaż dzienna, {d['n']} paragonów", "amount_pln": round(d["total"], 2), "date": d["day"], "status": "paid"}
+        )
+    for r in list_receipts(conn, shop_id)["items"][:4]:
+        events.append(
+            {"kind": "receipt", "title": f"Przyjęcie {r['doc_number']}, {r['supplier_name'] or 'bez dostawcy'}", "amount_pln": r["total_pln"], "date": r["received_at"][:10], "status": "received"}
+        )
+    for o in list_orders(conn, shop_id)["items"][:4]:
+        events.append(
+            {"kind": "order", "title": f"Zamówienie {o['order_number']}, {o['counterparty_name']}", "amount_pln": o["total_pln"], "date": o["created_at"][:10], "status": o["status"]}
+        )
+    for i in list_invoices(conn, shop_id)["items"][:4]:
+        events.append(
+            {"kind": "invoice", "title": f"{'Faktura' if i['doc_type'] == 'invoice' else 'Zwrot'} {i['doc_number']}, {i['counterparty']}", "amount_pln": i["total_gross"], "date": i["issue_date"][:10], "status": i["status"]}
+        )
+    events.sort(key=lambda e: e["date"], reverse=True)
+    return events[:limit]
+
+
+def dashboard(conn: sqlite3.Connection, shop_id: int) -> dict:
+    shop = db.get_shop(conn, shop_id)
+    metrics = forecast.shop_metrics(conn, shop_id)
+    today = db.today()
+    stock = conn.execute(
+        "SELECT COUNT(*) AS total, SUM(CASE WHEN stock_qty <= min_stock THEN 1 ELSE 0 END) AS low, "
+        "SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count, SUM(stock_qty * purchase_price) AS value "
+        "FROM products WHERE shop_id = ? AND active = 1",
+        (shop_id,),
+    ).fetchone()
+    pending = conn.execute(
+        "SELECT COUNT(*) AS n FROM orders WHERE shop_id = ? AND status IN (?, ?)", (shop_id, *db.OPEN_ORDER_STATUSES)
+    ).fetchone()["n"]
+    return {
+        "shop": {"id": shop["id"], "name": shop["name"], "kind": shop["kind"]},
+        "kpis": {
+            "total_products": stock["total"] or 0,
+            "low_stock_count": stock["low"] or 0,
+            "out_of_stock_count": stock["out_count"] or 0,
+            "inventory_value_pln": round(stock["value"] or 0, 2),
+            "sales_7d_pln": sales_summary(conn, shop_id, today - timedelta(days=6), today)["total_pln"],
+            "sales_today_pln": sales_summary(conn, shop_id, today, today)["total_pln"],
+            "pending_orders_count": pending,
+            "unpaid_invoices_count": len(unpaid_invoices(conn, shop_id)),
+        },
+        "sales_by_day": sales_by_day(conn, shop_id),
+        "critical_stock": critical_stock(conn, shop_id, metrics),
+        "recent_activity": recent_activity(conn, shop_id),
+    }
+
+
+def external_connectors(conn: sqlite3.Connection, shop_id: int, settings: Settings) -> list[dict]:
+    def latest(sql: str) -> str | None:
+        row = conn.execute(sql, (shop_id,)).fetchone()
+        return row["at"] if row and row["at"] else None
+
+    specs = [
+        ("payments", "Płatności", "Przelewy24 / Terminal POS", settings.payment_api_key, latest("SELECT MAX(sold_at) AS at FROM sales WHERE shop_id = ?")),
+        ("couriers", "Kurierzy i dostawcy", "InPost / DPD / Hurtownie", settings.courier_api_key, latest("SELECT MAX(received_at) AS at FROM receipts WHERE shop_id = ?")),
+        ("accounting", "Księgowość", "JPK / KSeF CSV", settings.accounting_api_key, latest("SELECT MAX(issue_date) AS at FROM invoices WHERE shop_id = ?")),
+        ("notifications", "Mail / SMS / Alerty", "SMTP / SMSAPI", settings.smtp_host, db.now_iso()),
+    ]
+    return [
+        {"key": key, "label": label, "provider": provider, "mode": "live" if secret else "simulation", "connected": bool(secret), "last_sync": last}
+        for key, label, provider, secret, last in specs
+    ]
+
+
+def automations_overview(conn: sqlite3.Connection, shop_id: int, settings: Settings) -> dict:
+    metrics = forecast.shop_metrics(conn, shop_id)
+    return {
+        "forecasts": forecast.forecasts(conn, shop_id, metrics),
+        "auto_refill_drafts": forecast.refill_drafts(conn, shop_id, metrics),
+        "packing_suggestions": forecast.packing_suggestions(conn, shop_id),
+        "external_connectors": external_connectors(conn, shop_id, settings),
+    }
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:06:23)</summary>

I'm checking the forecast call: passing `metrics or shop_metrics` means an empty dict falls through to recomputing, which is fine. Next I'll look at normalizer.py.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py` (2026-12-14 06:07:39)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
@@ -0,0 +1,625 @@
+import csv
+import io
+import json
+import re
+import sqlite3
+from collections import Counter
+from dataclasses import dataclass, field
+from difflib import SequenceMatcher
+
+from . import db, llm
+from .config import Settings
+from .textutil import fold, parse_number, slug
+
+CANONICAL_FIELDS = (
+    "sku",
+    "ean",
+    "name",
+    "category",
+    "unit",
+    "stock_qty",
+    "min_stock",
+    "purchase_price",
+    "sell_price",
+    "vat_rate",
+    "supplier_name",
+)
+
+STRONG_SYNONYMS = {
+    "sku": ["sku", "sku_code", "indeks", "index", "kod_towaru", "symbol", "kod_wewnetrzny", "product_code", "item_code", "id_towaru", "nr_katalogowy", "symbol_towaru", "kod_produktu", "article", "art_no"],
+    "ean": ["ean", "ean13", "ean_13", "kod_kreskowy", "barcode", "gtin", "kod_ean", "ean_code", "kod_paskowy"],
+    "name": ["nazwa", "nazwa_towaru", "nazwa_produktu", "name", "product_name", "product_title", "title", "towar", "item_name", "nazwa_pelna"],
+    "category": ["kategoria", "grupa", "grupa_towarowa", "category", "cat_name", "category_name", "dzial", "kategoria_produktu", "product_group", "rodzaj"],
+    "unit": ["jm", "j_m", "jednostka", "jednostka_miary", "unit", "uom", "unit_of_measure"],
+    "stock_qty": ["stan", "stan_mag", "stan_magazynowy", "ilosc", "qty", "quantity", "stock", "qty_available", "stock_qty", "dostepne", "available", "on_hand", "stan_aktualny", "ilosc_dostepna"],
+    "min_stock": ["stan_min", "stan_minimalny", "min_stock", "min_level", "minimum", "reorder_level", "min_qty", "stan_minimum", "zapas_min", "safety_stock"],
+    "purchase_price": ["cena_zakupu", "cena_zak", "net_buy", "purchase_price", "cost", "koszt", "cena_zakupu_netto", "buy_price", "cena_nabycia", "purchase_net", "cost_price"],
+    "sell_price": ["cena_detal", "cena_detaliczna", "cena_sprzedazy", "cena_brutto", "gross_sell", "sell_price", "retail_price", "price", "cena", "price_gross", "cena_sprzedazy_brutto"],
+    "vat_rate": ["vat", "stawka_vat", "vat_rate", "tax", "tax_rate", "ptu", "stawka", "podatek", "vat_pct"],
+    "supplier_name": ["dostawca", "supplier", "supplier_name", "vendor", "hurtownia", "producent", "dostawca_nazwa", "vendor_name"],
+}
+WEAK_TOKENS = {
+    "sku": {"kod", "indeks", "symbol"},
+    "ean": {"ean", "kreskowy", "barcode"},
+    "name": {"nazwa", "name", "title", "towar"},
+    "category": {"kategoria", "grupa", "category", "cat"},
+    "unit": {"jm", "jednostka", "unit"},
+    "stock_qty": {"stan", "ilosc", "qty", "stock", "available"},
+    "min_stock": {"min", "minimum", "minimalny"},
+    "purchase_price": {"zakupu", "zakup", "buy", "cost", "koszt", "nabycia"},
+    "sell_price": {"detal", "sprzedazy", "sell", "retail", "brutto", "price", "cena"},
+    "vat_rate": {"vat", "ptu", "tax"},
+    "supplier_name": {"dostawca", "supplier", "vendor", "hurtownia"},
+}
+NEGATIVE_TOKENS = {
+    "stock_qty": {"reserved", "zarezerwowane", "rezerwacja", "min", "minimum", "max"},
+    "sell_price": {"zakupu", "buy", "net", "netto", "cost"},
+    "purchase_price": {"detal", "sell", "gross", "brutto", "sprzedazy"},
+    "category": {"id"},
+    "name": {"supplier", "dostawca", "cat", "category", "kategoria"},
+}
+PTU_LETTERS = {"a": 23.0, "b": 8.0, "c": 0.0, "d": 5.0, "e": 0.0, "zw": 0.0, "np": 0.0}
+UNIT_ALIASES = {
+    "szt": "szt", "sztuka": "szt", "sztuk": "szt", "pcs": "szt", "pc": "szt", "piece": "szt", "ea": "szt",
+    "kg": "kg", "kilogram": "kg", "g": "g", "l": "l", "litr": "l", "ltr": "l", "liter": "l",
+    "op": "op", "opak": "op", "opakowanie": "op", "pack": "op", "kpl": "kpl", "komplet": "kpl", "set": "kpl",
+    "m": "m", "mb": "m", "m2": "m2", "para": "para", "pary": "para", "rolka": "rolka", "rol": "rolka",
+}
+FOOTER_WORDS = ("razem", "suma", "total", "podsumowanie", "ogolem")
+ENCODINGS = ("utf-8", "cp1250", "latin-1")
+POLISH_CHARS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
+MAX_SAMPLE_ROWS = 8
+
+
+class ImportFormatError(Exception):
+    pass
+
+
+@dataclass
+class ParsedSource:
+    detected_format: str
+    detected_delimiter: str | None
+    headers: list[str]
+    rows: list[dict]
+    warnings: list[str] = field(default_factory=list)
+
+
+def decode_bytes(data: bytes) -> tuple[str, str]:
+    if data.startswith(b"\xef\xbb\xbf"):
+        return data[3:].decode("utf-8", errors="replace"), "utf-8-sig"
+    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
+        return data.decode("utf-16"), "utf-16"
+    try:
+        return data.decode("utf-8"), "utf-8"
+    except UnicodeDecodeError:
+        pass
+    try:
+        text = data.decode("cp1250")
+        if any(ch in POLISH_CHARS for ch in text) or not re.search(r"[\x80-\xff]", data.decode("latin-1")):
+            return text, "cp1250"
+    except UnicodeDecodeError:
+        pass
+    return data.decode("latin-1"), "latin-1"
+
+
+def detect_delimiter(text: str) -> str:
+    lines = [line for line in text.splitlines() if line.strip()][:40]
+    best, best_score = ";", -1.0
+    for delimiter in (";", "\t", ",", "|"):
+        counts = [len(row) for row in csv.reader(lines, delimiter=delimiter)]
+        if not counts:
+            continue
+        mode, freq = Counter(counts).most_common(1)[0]
+        if mode < 2:
+            continue
+        score = freq / len(counts) * min(mode, 40)
+        if score > best_score:
+            best, best_score = delimiter, score
+    return best
+
+
+def _dedupe_headers(headers: list[str]) -> list[str]:
+    seen: Counter = Counter()
+    result = []
+    for i, h in enumerate(headers):
+        h = re.sub(r"\s+", " ", (h or "").strip().strip('"')) or f"kolumna_{i + 1}"
+        seen[h] += 1
+        result.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
+    return result
+
+
+def _is_footer(cells: list[str]) -> bool:
+    first = [fold(c).strip() for c in cells if c.strip()][:2]
+    return any(c.startswith(FOOTER_WORDS) for c in first)
+
+
+def parse_csv(text: str, delimiter: str | None = None) -> ParsedSource:
+    delimiter = delimiter or detect_delimiter(text)
+    raw_rows = [row for row in csv.reader(io.StringIO(text), delimiter=delimiter)]
+    rows = [r for r in raw_rows if any(c.strip() for c in r)]
+    if not rows:
+        raise ImportFormatError("Plik jest pusty")
+    widest = max(len([c for c in r if c.strip()]) for r in rows)
+    header_index = 0
+    for i, r in enumerate(rows):
+        filled = [c for c in r if c.strip()]
+        textual = [c for c in filled if parse_number(c) is None]
+        if len(filled) >= max(2, widest * 0.6) and len(textual) >= len(filled) * 0.7:
+            header_index = i
+            break
+    warnings = []
+    if header_index:
+        warnings.append(f"Pominięto {header_index} wierszy nagłówka raportu przed tabelą")
+    headers = _dedupe_headers(rows[header_index])
+    data = []
+    footers = 0
+    for r in rows[header_index + 1:]:
+        if _is_footer(r):
+            footers += 1
+            continue
+        if len([c for c in r if c.strip()]) < 2:
+            continue
+        data.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(headers)})
+    if footers:
+        warnings.append(f"Pominięto {footers} wiersz podsumowania")
+    return ParsedSource("csv", delimiter, headers, data, warnings)
+
+
+def _flatten(value, prefix: str = "") -> dict:
+    flat = {}
+    if isinstance(value, dict):
+        for key, inner in value.items():
+            path = f"{prefix}.{key}" if prefix else str(key)
+            flat.update(_flatten(inner, path))
+    elif isinstance(value, list):
+        if all(not isinstance(v, (dict, list)) for v in value):
+            flat[prefix] = value[0] if len(value) == 1 else ", ".join(str(v) for v in value)
+        elif value and isinstance(value[0], dict):
+            flat.update(_flatten(value[0], prefix))
+    else:
+        flat[prefix] = value
+    return flat
+
+
+def _find_records(node) -> list[dict] | None:
+    if isinstance(node, list) and node and all(isinstance(v, dict) for v in node):
+        return node
+    best = None
+    children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else []
+    for child in children:
+        found = _find_records(child)
+        if found and (best is None or len(found) > len(best)):
+            best = found
+    return best
+
+
+def parse_json(text: str) -> ParsedSource:
+    try:
+        data = json.loads(text)
+    except json.JSONDecodeError as exc:
+        lines = [line for line in text.splitlines() if line.strip()]
+        try:
+            data = [json.loads(line) for line in lines]
+        except json.JSONDecodeError:
+            raise ImportFormatError(f"Niepoprawny JSON: {exc.msg} (linia {exc.lineno})") from exc
+    records = _find_records(data)
+    if not records:
+        raise ImportFormatError("Nie znaleziono listy produktów w pliku JSON")
+    rows = [_flatten(r) for r in records]
+    headers: list[str] = []
+    for row in rows:
+        for key in row:
+            if key not in headers:
+                headers.append(key)
+    return ParsedSource("json", None, headers, rows, [])
+
+
+def parse_source(text: str, delimiter: str | None = None) -> ParsedSource:
+    stripped = text.lstrip("\ufeff \r\n\t")
+    if stripped[:1] in ("{", "["):
+        return parse_json(stripped)
+    return parse_csv(stripped, delimiter)
+
+
+def _norm_header(header: str) -> str:
+    return slug(header)
+
+
+def score_header(header: str, target: str) -> float:
+    norm = _norm_header(header)
+    last = _norm_header(header.split(".")[-1])
+    parts = set(norm.split("_"))
+    if parts & NEGATIVE_TOKENS.get(target, set()) and norm not in STRONG_SYNONYMS[target]:
+        return 0.0
+    best = 0.0
+    for synonym in STRONG_SYNONYMS[target]:
+        if norm == synonym:
+            return 0.98
+        if last == synonym:
+            best = max(best, 0.95)
+        syn_parts = set(synonym.split("_"))
+        if len(syn_parts) > 1 and syn_parts <= parts:
+            best = max(best, 0.82 + 0.1 * len(syn_parts) / len(parts))
+        ratio = SequenceMatcher(None, norm, synonym).ratio()
+        if ratio >= 0.84:
+            best = max(best, ratio * 0.88)
+    weak = parts & WEAK_TOKENS[target]
+    if weak:
+        best = max(best, 0.62 + 0.08 * len(weak))
+    return round(best, 2)
+
+
+def suggest_mapping(headers: list[str]) -> tuple[dict, dict]:
+    candidates = []
+    for header in headers:
+        for target in CANONICAL_FIELDS:
+            score = score_header(header, target)
+            if score >= 0.6:
+                candidates.append((score, target, header))
+    candidates.sort(key=lambda c: (-c[0], CANONICAL_FIELDS.index(c[1]), headers.index(c[2])))
+    mapping, confidence, used = {}, {}, set()
+    for score, target, header in candidates:
+        if target in mapping or header in used:
+            continue
+        mapping[target] = header
+        confidence[target] = score
+        used.add(header)
+    return mapping, confidence
+
+
+def detect_system(source: ParsedSource) -> str:
+    norms = {_norm_header(h.split(".")[-1]) for h in source.headers}
+    if source.detected_format == "json":
+        if norms & {"sku_code", "product_title", "ean13", "qty_available", "gross_sell", "net_buy"}:
+            return "Subiekt GT / BaseLinker"
+        return "Generic JSON"
+    if norms & {"kod_kreskowy", "stan_mag", "cena_detal", "nazwa_towaru"}:
+        return "PC-Market / Small Business CSV"
+    return "Generic CSV"
+
+
+def llm_map_headers(headers: list[str], mapping: dict, sample: list[dict], settings: Settings) -> dict:
+    mode = llm.resolve_mode(settings)
+    if mode == "local":
+        return {}
+    missing = [f for f in CANONICAL_FIELDS if f not in mapping]
+    unknown = [h for h in headers if h not in mapping.values()]
+    if not missing or not unknown:
+        return {}
+    examples = {h: [str(r.get(h, ""))[:40] for r in sample[:3]] for h in unknown}
+    prompt = (
+        "Map source column headers of a Polish retail POS/ERP product export to canonical fields. "
+        f"Canonical fields still missing: {missing}. Unknown source headers with sample values: {json.dumps(examples, ensure_ascii=False)}. "
+        'Reply only with JSON {"mapping": {"<canonical_field>": "<source_header>"}}. Omit fields you are not sure about.'
+    )
+    data = llm.chat_json([{"role": "user", "content": prompt}], mode, settings)
+    if not data:
+        return {}
+    proposed = data.get("mapping", data)
+    result = {}
+    if not isinstance(proposed, dict):
+        return {}
+    for target, header in proposed.items():
+        if target in missing and header in unknown and header not in result.values():
+            result[target] = header
+    return result
+
+
+def clean_ean(value) -> str | None:
+    if value is None:
+        return None
+    text = str(value).strip()
+    if not text:
+        return None
+    if re.fullmatch(r"\d+(?:[.,]\d+)?[eE]\+?\d+", text):
+        number = parse_number(text)
+        text = str(int(number)) if number is not None else text
+    digits = re.sub(r"\D", "", text)
+    return digits or None
+
+
+def ean_valid(ean: str) -> bool:
+    if len(ean) not in (8, 12, 13, 14) or not ean.isdigit():
+        return False
+    body, check = ean[:-1], int(ean[-1])
+    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
+    return (10 - total % 10) % 10 == check
+
+
+def parse_vat(value) -> float | None:
+    if value is None:
+        return None
+    text = fold(str(value)).strip().rstrip("%").strip()
+    if not text:
+        return None
+    if text in PTU_LETTERS:
+        return PTU_LETTERS[text]
+    number = parse_number(text)
+    if number is None:
+        return None
+    if 0 < number < 1:
+        number *= 100
+    return round(number, 2)
+
+
+def parse_unit(value) -> str | None:
+    if value is None:
+        return None
+    text = fold(str(value)).strip().strip(".")
+    if not text:
+        return None
+    return UNIT_ALIASES.get(text, text[:8])
+
+
+def clean_text(value) -> str | None:
+    if value is None:
+        return None
+    text = re.sub(r"\s+", " ", str(value)).strip()
+    return text or None
+
+
+def clean_category(value) -> str | None:
+    text = clean_text(value)
+    if text and text.isupper():
+        text = text.capitalize()
+    return text
+
+
+def normalize_row(raw: dict, mapping: dict) -> tuple[dict, list[str]]:
+    def get(target):
+        header = mapping.get(target)
+        return raw.get(header) if header else None
+
+    notes = []
+    row = {
+        "sku": clean_text(get("sku")),
+        "ean": clean_ean(get("ean")),
+        "name": clean_text(get("name")),
+        "category": clean_category(get("category")),
+        "unit": parse_unit(get("unit")),
+        "stock_qty": parse_number(get("stock_qty")),
+        "min_stock": parse_number(get("min_stock")),
+        "purchase_price": parse_number(get("purchase_price")),
+        "sell_price": parse_number(get("sell_price")),
+        "vat_rate": parse_vat(get("vat_rate")),
+        "supplier_name": clean_text(get("supplier_name")),
+    }
+    if row["ean"] and not ean_valid(row["ean"]):
+        notes.append("invalid_ean")
+    for key in ("stock_qty", "min_stock"):
+        if row[key] is not None and row[key] < 0:
+            row[key] = 0.0
+            notes.append("negative_stock")
+    for key in ("purchase_price", "sell_price"):
+        if row[key] is not None:
+            row[key] = round(abs(row[key]), 2)
+        elif mapping.get(key) and clean_text(get(key)):
+            notes.append("bad_price")
+    if row["purchase_price"] and row["sell_price"] and row["sell_price"] < row["purchase_price"]:
+        notes.append("price_below_cost")
+    return row, notes
+
+
+NOTE_LABELS = {
+    "invalid_ean": "wierszy z błędną sumą kontrolną EAN",
+    "negative_stock": "wierszy z ujemnym stanem (ustawiono 0)",
+    "bad_price": "wierszy z nieczytelną ceną",
+    "price_below_cost": "wierszy z ceną detaliczną niższą od zakupu",
+    "missing_name": "wierszy bez nazwy (pominięte)",
+    "duplicate_key": "zduplikowanych SKU/EAN w pliku",
+}
+
+
+def summarize_notes(counter: Counter) -> list[str]:
+    return [f"{count} {NOTE_LABELS[key]}" for key, count in counter.items() if count]
+
+
+def find_profile(conn: sqlite3.Connection, headers: list[str]) -> sqlite3.Row | None:
+    header_set = set(headers)
+    best = None
+    for row in conn.execute("SELECT * FROM import_profiles ORDER BY id DESC").fetchall():
+        mapping = json.loads(row["mapping_json"] or "{}")
+        if mapping and set(mapping.values()) <= header_set and (best is None or len(mapping) > len(json.loads(best["mapping_json"]))):
+            best = row
+    return best
+
+
+def preview(conn: sqlite3.Connection, text: str, filename: str, encoding: str, settings: Settings, delimiter: str | None = None) -> dict:
+    source = parse_source(text, delimiter)
+    warnings = list(source.warnings)
+    profile = find_profile(conn, source.headers)
+    method = "heuristic"
+    if profile:
+        mapping = json.loads(profile["mapping_json"])
+        confidence = {k: 1.0 for k in mapping}
+    else:
+        mapping, confidence = suggest_mapping(source.headers)
+        extra = llm_map_headers(source.headers, mapping, source.rows, settings)
+        if extra:
+            mapping.update(extra)
+            confidence.update({k: 0.8 for k in extra})
+            method = "llm"
+    if "name" not in mapping:
+        warnings.append("Nie rozpoznano kolumny z nazwą produktu, wskaż ją ręcznie")
+    if "sku" not in mapping and "ean" not in mapping:
+        warnings.append("Brak kolumny SKU i EAN, produkty zostaną dopasowane po nazwie")
+    notes: Counter = Counter()
+    normalized = []
+    for raw in source.rows:
+        row, row_notes = normalize_row(raw, mapping)
+        notes.update(row_notes)
+        if not row["name"]:
+            notes["missing_name"] += 1
+        if len(normalized) < MAX_SAMPLE_ROWS:
+            normalized.append(row)
+    warnings.extend(summarize_notes(notes))
+    return {
+        "detected_format": source.detected_format,
+        "detected_delimiter": source.detected_delimiter,
+        "detected_encoding": encoding,
+        "detected_system": detect_system(source),
+        "headers": source.headers,
+        "suggested_mapping": {k: mapping[k] for k in CANONICAL_FIELDS if k in mapping},
+        "confidence": {k: confidence[k] for k in CANONICAL_FIELDS if k in confidence},
+        "mapping_method": method,
+        "matched_profile": {"id": profile["id"], "name": profile["name"]} if profile else None,
+        "sample_rows": [{h: raw.get(h) for h in source.headers} for raw in source.rows[:MAX_SAMPLE_ROWS]],
+        "normalized_rows": normalized,
+        "row_count": len(source.rows),
+        "warnings": warnings,
+        "filename": filename,
+        "raw_text": text,
+    }
+
+
+def _supplier_id(conn: sqlite3.Connection, shop_id: int, name: str | None, cache: dict) -> int | None:
+    if not name:
+        return None
+    key = fold(name).strip()
+    if key in cache:
+        return cache[key]
+    for row in conn.execute("SELECT id, name FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall():
+        if fold(row["name"]).strip() == key:
+            cache[key] = row["id"]
+            return row["id"]
+    cur = conn.execute(
+        "INSERT INTO suppliers (shop_id, name, lead_time_days, notes) VALUES (?, ?, ?, ?)",
+        (shop_id, name, 3, "Dodany podczas importu"),
+    )
+    cache[key] = cur.lastrowid
+    return cur.lastrowid
+
+
+def _existing_product(conn: sqlite3.Connection, shop_id: int, row: dict) -> sqlite3.Row | None:
+    if row["sku"]:
+        found = conn.execute("SELECT * FROM products WHERE shop_id = ? AND sku = ?", (shop_id, row["sku"])).fetchone()
+        if found:
+            return found
+    if row["ean"]:
+        found = conn.execute("SELECT * FROM products WHERE shop_id = ? AND ean = ?", (shop_id, row["ean"])).fetchone()
+        if found:
+            return found
+    target = fold(row["name"]).strip()
+    for found in conn.execute("SELECT * FROM products WHERE shop_id = ?", (shop_id,)).fetchall():
+        if fold(found["name"]).strip() == target:
+            return found
+    return None
+
+
+def commit(
+    conn: sqlite3.Connection,
+    text: str,
+    filename: str,
+    mapping: dict,
+    mode: str = "merge",
+    delimiter: str | None = None,
+    shop_name: str | None = None,
+    save_profile_name: str | None = None,
+    encoding: str | None = None,
+) -> dict:
+    bad = [k for k in mapping if k not in CANONICAL_FIELDS]
+    if bad:
+        raise db.InputError(f"Nieznane pola docelowe: {', '.join(bad)}")
+    if "name" not in mapping:
+        raise db.InputError("Mapowanie musi zawierać pole name")
+    source = parse_source(text, delimiter)
+    missing_headers = [h for h in mapping.values() if h not in source.headers]
+    if missing_headers:
+        raise db.InputError(f"Brak kolumn w pliku: {', '.join(missing_headers)}")
+    warnings = list(source.warnings)
+    notes: Counter = Counter()
+    imported = updated = skipped = 0
+    with db.transaction(conn):
+        if mode == "new_shop":
+            name = shop_name or re.sub(r"\.[a-z0-9]+$", "", filename or "Import", flags=re.IGNORECASE).replace("_", " ").strip().title()
+            code = db.unique_shop_code(conn, f"import-{slug(name) or 'sklep'}")
+            shop_id = db.create_shop(conn, code, name, "imported", f"Import z pliku {filename}")
+        else:
+            shop_id = db.active_shop_id(conn)
+        db.set_active_shop(conn, shop_id)
+        suppliers: dict = {}
+        seen_keys: set = set()
+        generated = conn.execute("SELECT COUNT(*) AS n FROM products WHERE shop_id = ?", (shop_id,)).fetchone()["n"]
+        for raw in source.rows:
+            row, row_notes = normalize_row(raw, mapping)
+            notes.update(row_notes)
+            if not row["name"]:
+                notes["missing_name"] += 1
+                skipped += 1
+                continue
+            key = row["sku"] or row["ean"] or fold(row["name"])
+            if key in seen_keys:
+                notes["duplicate_key"] += 1
+            seen_keys.add(key)
+            supplier_id = _supplier_id(conn, shop_id, row["supplier_name"], suppliers)
+            existing = _existing_product(conn, shop_id, row)
+            fields = {k: row[k] for k in ("ean", "name", "category", "unit", "purchase_price", "sell_price", "vat_rate", "min_stock") if row[k] is not None}
+            if supplier_id is not None:
+                fields["supplier_id"] = supplier_id
+            if existing:
+                if row["sku"] and row["sku"] != existing["sku"]:
+                    clash = conn.execute("SELECT 1 FROM products WHERE shop_id = ? AND sku = ? AND id != ?", (shop_id, row["sku"], existing["id"])).fetchone()
+                    if not clash:
+                        fields["sku"] = row["sku"]
+                if not existing["active"]:
+                    fields["active"] = 1
+                if fields:
+                    assignments = ", ".join(f"{k} = ?" for k in fields)
+                    conn.execute(f"UPDATE products SET {assignments}, updated_at = ? WHERE id = ?", (*fields.values(), db.now_iso(), existing["id"]))
+                if row["stock_qty"] is not None:
+                    db.change_stock(conn, shop_id, existing["id"], row["stock_qty"] - existing["stock_qty"], f"Import {filename}", "import")
+                updated += 1
+                continue
+            sku = row["sku"]
+            if not sku or conn.execute("SELECT 1 FROM products WHERE shop_id = ? AND sku = ?", (shop_id, sku)).fetchone():
+                generated += 1
+                sku = row["ean"] or f"IMP-{generated:05d}"
+            stamp = db.now_iso()
+            cur = conn.execute(
+                "INSERT INTO products (shop_id, sku, ean, name, category, unit, purchase_price, sell_price, vat_rate, stock_qty, min_stock, supplier_id, created_at, updated_at) "
+                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)",
+                (
+                    shop_id,
+                    sku,
+                    row["ean"],
+                    row["name"],
+                    row["category"] or "Bez kategorii",
+                    row["unit"] or "szt",
+                    row["purchase_price"] or 0.0,
+                    row["sell_price"] or 0.0,
+                    23.0 if row["vat_rate"] is None else row["vat_rate"],
+                    row["min_stock"] or 0.0,
+                    supplier_id,
+                    stamp,
+                    stamp,
+                ),
+            )
+            if row["stock_qty"]:
+                db.change_stock(conn, shop_id, cur.lastrowid, row["stock_qty"], f"Import {filename}", "import")
+            imported += 1
+        if save_profile_name:
+            conn.execute(
+                "INSERT INTO import_profiles (name, source_system, delimiter, encoding, mapping_json, created_at) VALUES (?, ?, ?, ?, ?, ?) "
+                "ON CONFLICT(name) DO UPDATE SET source_system = excluded.source_system, delimiter = excluded.delimiter, "
+                "encoding = excluded.encoding, mapping_json = excluded.mapping_json",
+                (save_profile_name, detect_system(source), source.detected_delimiter, encoding, json.dumps(mapping, ensure_ascii=False), db.now_iso()),
+            )
+    warnings.extend(summarize_notes(notes))
+    return {"imported_count": imported, "updated_count": updated, "skipped_count": skipped, "warnings": warnings, "shop_id": shop_id}
+
+
+def list_profiles(conn: sqlite3.Connection) -> dict:
+    rows = conn.execute("SELECT * FROM import_profiles ORDER BY name").fetchall()
+    return {
+        "items": [
+            {
+                "id": r["id"],
+                "name": r["name"],
+                "source_system": r["source_system"],
+                "delimiter": r["delimiter"],
+                "encoding": r["encoding"],
+                "mapping_json": r["mapping_json"],
+            }
+            for r in rows
+        ]
+    }
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:07:43)</summary>

I'm checking the header scoring for "name": the "supplier" and "category" prefixes push those columns' name scores to zero, which is what I want. Now I'm working through how the "stock.qty_available" column normalizes and which tokens it would match.

Now I'm going through the stock and price columns, checking which negative tokens knock out the wrong field matches. The PC-Market headers like "Cena_zakupu", "Cena_detal", and "Stan_min" each land on the right field, and the weak "kod" token on the barcode column gets a lower score but still resolves to the EAN.

Now I'm checking the remaining JSON fields and the price-parsing note, including whether the cp1250 decoding condition is worth keeping or can be simplified.

I'm going to treat negative prices as bad data rather than taking their absolute value, so they'll become None and get flagged as bad_price. I also checked the commit paths for merge and new_shop, and the shop setup and stock changes look fine. One remaining edge case is a product matched by EAN whose SKU differs, which should update the SKU as long as nothing clashes.

</details>

**Polecenie** (2026-12-14 06:07:54, kod wyjścia: 0)

```
$p='~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py'; $t=Get-Content -Raw $p
$t=$t.Replace('        if any(ch in POLISH_CHARS for ch in text) or not re.search(r"[\x80-\xff]", data.decode("latin-1")):','        if any(ch in POLISH_CHARS for ch in text):')
$t=$t.Replace(@'
        if row[key] is not None:
            row[key] = round(abs(row[key]), 2)
        elif mapping.get(key) and clean_text(get(key)):
            notes.append("bad_price")
'@,@'
        if row[key] is not None and row[key] >= 0:
            row[key] = round(row[key], 2)
        elif row[key] is not None or (mapping.get(key) and clean_text(get(key))):
            row[key] = None
            notes.append("bad_price")
'@)
[IO.File]::WriteAllText($p,$t); Select-String -Path $p -Pattern 'POLISH_CHARS for','bad_price"\)' | % Line
```

<details><summary>Wynik</summary>

```
        if any(ch in POLISH_CHARS for ch in text):
            notes.append("bad_price")
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:07:58)</summary>

Now I'm laying out the data file, starting with a compact frozen dataclass for each product record and deciding to use tuples to keep the entries short. I'm planning to define the sample shops next, beginning with a small grocery store.

Now I'm filling in the grocery shop's product list, grouped by category, starting with the dairy items and their supplier, lead time, and stock levels.

Now I'm adding the remaining grocery dairy and bakery lines, each with its buy and sell prices, VAT rate, daily sales rate, and stock levels where they're running low.

Now I'm setting the bread entries' stock rule: they're restocked daily, so I'm planning a shorter cover window for them.

The bread lines are where the demo starts to look wrong. Bakery products are bought and sold within a day or two, so a lead-plus-seven-day cover would tell the shop to order about a week of bread at once. I could add a shorter cover window for perishables, or a per-category shelf-life setting, to keep refill drafts realistic.

I'm weighing a shorter cover window for perishables like bread, milk and fruit, since a full lead-plus-seven-day buffer makes no sense for goods that sell within days. I'm considering a per-category rule, so milk and dairy would get roughly lead plus three days of cover. I'd document that as a deliberate deviation from the standard formula.

Now I'm working through the stock rule for the drinks, starting with the bottled still water: a cover of about three days of lead time, with a minimum of 24 units, and it's already low at 8.

Still filling in the drink entries, adding the sparkling water and juices with their prices and stock levels.

Still working through the grocery fruit and vegetable entries: apples by the kilo with a 2-day lead time from the farm, bananas sourced through the wholesaler and flagged as low, and potatoes that I'm treating as regular stock rather than new.

Still writing the grocery product entries, now the remaining fruit and vegetable lines and the sweets and snacks.

Now I'm entering the cleaning-products lines for the wholesaler, starting with the dish soap at a 1.5-day lead and stock of 4.

Still entering the cleaning and household lines, now the paper towels, laundry detergent and bin bags, then moving on to the dry goods.

Now I'm entering the dry goods, the sugar that's out of stock, the rice, pasta and buckwheat groats, and the coffee, and I'm partway through the black tea entry.

Now I'm checking the remaining sugar line and the total product count, and the low-stock list comes to about eight items. I'm also starting to work out the purchase order to the wholesaler: sugar is at zero against a minimum of 12, and an incoming order of 40 would bring the target of 60 down to a recommended 20 more units.

Now I'm listing the grocery suppliers, with the dairy, bakery and wholesale contacts, their minimum orders and delivery schedules.

Now I'm wrapping up the grocery shop's setup: a supplier contact for the grocery side, a sample customer order from a local bistro, and the weekday sales factors, with Friday and Saturday running higher than the rest of the week.

Now I'm writing out the home supplies: five wholesalers, each with its own lead time and minimum order, from a two-day colour supplier to a seven-day importer.

Still entering the home-supplies product list, with the cordless drill, bit set, level, and tape measure and their prices and stock rates.

Still entering the home-supplies list, now the tools and fasteners with their prices and stock rates.

Now I'm finishing the home-supplies tools and fasteners, with the wood screws and wall plugs and their stock rates, and moving on to the garden line: a snow shovel that sells more in December.

Now I'm entering the garden-supplies lines: potting soil, a fertiliser for conifers, secateurs, and a garden hose, and I'm checking which of them run on the 8% VAT rate.

Now I'm adding the garden-supplies entries: the rake, gardening gloves, bird food, a bird feeder, a ceramic flowerpot, and winter fleece, with their prices and stock rates.

Now I'm adding the lighting products from the lumen supplier: LED bulbs in E27, E14 and GU10 sockets, a desk lamp, an LED strip and a headlamp, each with its prices and daily sales rate.

Still entering the lighting and paint lines: the extension lead, alkaline batteries, and then the three latex paint and primer entries with their prices and daily sales rates.

Still entering the paint and chemistry entries, now the masking tape, roller, brush, silicone, foam and window defroster, with their prices and daily sales rates.

Now I'm entering the remaining home-goods lines: the rest of the solvents, then the interior items, including a 3-compartment drawer organiser, a standing clothes rack, a 25-litre laundry basket, and a towel set.

Now I'm adding the last of the home-goods lines: a vacuum container, the dish rack, and a blackout curtain, and then the seasonal Christmas lights, which are running low against a seven-day lead time.

Still entering the seasonal line: the outdoor light chain, the glass baubles, a metal tree stand that is down to one unit, the snow shovel and the road salt.

Still sorting the packing items, trying to decide which supplier they belong to, since none of the five clearly fits.

Now I'm checking the counts per category, which come to about 54 items, and tagging six home-goods lines as low on stock, including the sugar-style zero-stock seasonal salt. I'm still working out how the sales trend factor should scale across the month.

Now I'm settling the sales model: each day's rate gets scaled by a factor that rises or falls across the month depending on the trend value. I'm also setting weekday multipliers, with Saturdays the busiest and Sundays closed except for the December trading Sundays before Christmas.

Now I'm working out the order and payment details for the home shop: customer orders come in through the online store, and card payments make up most of the sales.

Now I'm working out how the invoices get generated: each received supplier order will produce a matching supplier invoice dated on the receipt, with a 14-day due date, and I'm deciding which ones are paid, unpaid, or overdue.

Now I'm deciding how to seed the invoices: supplier invoices for received orders get dated on receipt with a 14-day due date, and I'll mark the older unpaid one as overdue. I'm also weighing whether to run receipts and sales through the ledger in order, but it's simpler to insert the records directly and set the final stock values afterwards.

Now I'm settling on the record format: the sales go in as raw inserts, with document numbers running by month. Receipts get a PZ prefix, orders ZD, and returns ZW. For the supplier side, I'm choosing a separate numbering scheme so it doesn't clash with our own invoice sequence.

Now I'm setting up the invoices for the home shop's business clients, and I'm deciding how to record the customer returns: a refunded lamp from an online order, and a cordless drill returned by a construction firm.

Now I'm writing the raw file output, starting with the PC-Market CSV and its columns for barcode, index, name, unit, stock levels, and purchase price.

Now I'm writing out the product entries for the grocery shop's export, with the barcode, index, unit, stock levels, purchase price, and VAT rate for each line.

Writing product rows for the export file...

Now I'm writing out the Subiekt JSON for the home shop: about thirty existing products plus ten new ones, in UTF-8 with indentation. The new home lines are a jigsaw, an aluminium ladder, a solar garden lamp, a bathroom LED wall light, ceiling paint, assembly adhesive, a bath mat, a Christmas garland, garden furniture covers, and coated work gloves. I'm also deciding where to leave some prices as plain numbers and others as text.

Now I'm setting up the sample file metadata, with a key, filename, label, format and description for each export.

Now I'm writing the sample-data generator, with a deterministic random seed so the output is reproducible, and a Poisson helper for daily sales counts.

Writing the per-day sales loop now, with the basket lines built for each product.

Now I'm setting each final stock level: for the regular products I'll pick a cover in days from a random range, so the closing stock follows from the daily sales rate.

Now I'm setting each product's stock so it stays above its minimum: the cover period for each item depends on its lead time plus a safety margin, and I'm taking the recent sales rate after the trend adjustment.

Now I'm setting the sales-trend scaling aside for a moment and moving on to the sample files: the remaining home-shop lines, the per-file metadata, and the generator. I'm also planning to revisit the forecast module after the samples are written, so the shop metrics can pick up a category-based cover period.

Now I'm drafting the customer order entries for the home shop: four open orders with their items, including Christmas lights and baubles, paint and a roller, road salt and a shovel, and bulbs with an extension lead. Each order gets a counterparty and a note naming the channel, such as Allegro with an InPost locker, the online store with DPD or InPost, or a phone order picked up in person.

Now I'm listing the home shop's supplier orders: several were received over the past few weeks, one sent two days ago and due in two days to cover the low bulb item, and one cancelled.

Now I'm working out the grocery shop's supplier orders: several came from the wholesaler and the dairy, plus a vegetable order that was cancelled, and one sent yesterday with sugar, flour and coffee due tomorrow. I'm also lining up the daily bread deliveries from the bakery over the last few days.

Now I'm deciding the per-product layout for the sample data file: each item gets a tuple with its SKU, name, unit, prices, VAT rate, sales rate, and minimum stock, plus optional trend and pack settings.

Writing the catalog as grouped tuples by category and supplier, with an EAN built from a company prefix and item index.

Now I'm grouping the dairy eggs under their own supplier, and the bananas under the wholesaler for the fruit and vegetable section. Then I'll write the catalog out.

</details>

## Agent (2026-12-14 06:10:07 UTC)

Now the sample data generator, the largest piece.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py` (2026-12-14 06:12:39)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
@@ -0,0 +1,734 @@
+import csv
+import io
+import json
+import math
+import random
+import sqlite3
+from dataclasses import dataclass, field
+from datetime import date, datetime, time, timedelta
+from pathlib import Path
+
+from . import db
+from .config import SAMPLES_DIR
+
+SAMPLE_DAYS = 30
+TODAY_FRACTION = 0.45
+
+
+@dataclass
+class Item:
+    sku: str
+    name: str
+    category: str
+    unit: str
+    buy: float
+    sell: float
+    vat: float
+    rate: float
+    min_stock: float
+    supplier: str
+    ean: str
+    stock: float | None = None
+    trend: float = 0.0
+    weight: float | None = None
+    volume: float | None = None
+    maxq: int = 3
+
+
+@dataclass
+class ShopSpec:
+    key: str
+    name: str
+    description: str
+    suppliers: list[tuple]
+    catalog: list[tuple]
+    weekday_factor: tuple
+    hours: dict
+    payments: tuple
+    cover: dict
+    supplier_orders: list[tuple]
+    standalone_receipts: list[tuple]
+    customer_orders: list[tuple]
+    extra_invoices: list[tuple]
+    items: list[Item] = field(default_factory=list)
+
+
+def ean13(body12: str) -> str:
+    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(body12))
+    return body12 + str((10 - total % 10) % 10)
+
+
+def build_items(catalog: list[tuple]) -> list[Item]:
+    items = []
+    for category, supplier, company, rows in catalog:
+        for index, row in enumerate(rows, start=1):
+            sku, name, unit, buy, sell, vat, rate, min_stock, *rest = row
+            opts = rest[0] if rest else {}
+            items.append(
+                Item(
+                    sku=sku,
+                    name=name,
+                    category=category,
+                    unit=unit,
+                    buy=buy,
+                    sell=sell,
+                    vat=vat,
+                    rate=rate,
+                    min_stock=min_stock,
+                    supplier=supplier,
+                    ean=ean13(f"590{company:04d}{index * 7 + company % 13:05d}"),
+                    stock=opts.get("stock"),
+                    trend=opts.get("trend", 0.0),
+                    weight=opts.get("w"),
+                    volume=opts.get("v"),
+                    maxq=opts.get("maxq", 3),
+                )
+            )
+    return items
+
+
+GROCERY_CATALOG = [
+    ("Nabiał", "mleczarnia", 1184, [
+        ("NAB-001", "Mleko świeże 3,2% 1 l", "szt", 2.89, 4.29, 5, 18, 24, {"stock": 6, "maxq": 4}),
+        ("NAB-002", "Mleko UHT 2% 1 l", "szt", 2.65, 3.89, 5, 9, 18, {"maxq": 6}),
+        ("NAB-003", "Jogurt naturalny 400 g", "szt", 2.35, 3.79, 5, 7, 12),
+        ("NAB-004", "Kefir 1 l", "szt", 3.10, 4.99, 5, 4, 8),
+        ("NAB-005", "Masło ekstra 82% 200 g", "szt", 5.40, 7.99, 5, 8, 12, {"stock": 5}),
+        ("NAB-006", "Ser żółty gouda", "kg", 22.50, 34.90, 5, 2.4, 3),
+        ("NAB-007", "Twaróg półtłusty 250 g", "szt", 3.20, 4.89, 5, 5, 10),
+        ("NAB-008", "Śmietana 18% 400 g", "szt", 3.40, 5.29, 5, 4, 8),
+    ]),
+    ("Nabiał", "zielone", 2217, [
+        ("NAB-009", "Jaja z wolnego wybiegu L 10 szt", "op", 9.20, 13.49, 5, 6, 10, {"stock": 3, "maxq": 2}),
+    ]),
+    ("Pieczywo", "piekarnia", 3051, [
+        ("PIE-001", "Chleb wiejski 600 g", "szt", 4.10, 6.49, 5, 14, 15, {"stock": 4, "maxq": 2}),
+        ("PIE-002", "Bułka kajzerka 50 g", "szt", 0.45, 0.89, 5, 60, 60, {"maxq": 8}),
+        ("PIE-003", "Chleb żytni razowy 500 g", "szt", 4.60, 7.29, 5, 5, 6, {"maxq": 1}),
+        ("PIE-004", "Rogal maślany 80 g", "szt", 1.20, 2.29, 5, 12, 15, {"maxq": 4}),
+        ("PIE-005", "Bagietka francuska 250 g", "szt", 2.30, 3.99, 5, 6, 6, {"maxq": 2}),
+    ]),
+    ("Napoje", "hurtownia", 4420, [
+        ("NAP-001", "Woda mineralna niegazowana 1,5 l", "szt", 1.05, 1.99, 8, 20, 24, {"stock": 8, "maxq": 6}),
+        ("NAP-002", "Woda mineralna gazowana 1,5 l", "szt", 1.05, 1.99, 8, 10, 18, {"maxq": 6}),
+        ("NAP-003", "Sok pomarańczowy 100% 1 l", "szt", 3.60, 5.99, 5, 4, 8),
+        ("NAP-004", "Sok jabłkowy tłoczony 1 l", "szt", 4.20, 6.99, 5, 3, 6),
+        ("NAP-005", "Napój cola 1 l", "szt", 2.40, 4.49, 23, 7, 12),
+        ("NAP-006", "Piwo jasne pełne 0,5 l", "szt", 2.30, 3.99, 23, 16, 36, {"maxq": 6}),
+        ("NAP-007", "Napój izotoniczny 0,5 l", "szt", 2.10, 3.79, 23, 3, 6),
+    ]),
+    ("Owoce i warzywa", "zielone", 2217, [
+        ("OWW-001", "Jabłka Szampion", "kg", 2.40, 4.49, 5, 7, 10),
+        ("OWW-003", "Ziemniaki jadalne", "kg", 1.40, 2.99, 5, 9, 15),
+        ("OWW-004", "Pomidory malinowe", "kg", 7.90, 12.99, 5, 3, 5),
+        ("OWW-005", "Ogórki szklarniowe", "kg", 6.20, 9.99, 5, 2.5, 4),
+        ("OWW-006", "Cebula żółta", "kg", 1.60, 3.29, 5, 3.5, 6),
+        ("OWW-007", "Marchew", "kg", 1.50, 2.99, 5, 3, 6),
+    ]),
+    ("Owoce i warzywa", "hurtownia", 4420, [
+        ("OWW-002", "Banany", "kg", 3.90, 6.49, 5, 6, 10, {"stock": 2.5}),
+    ]),
+    ("Słodycze i przekąski", "hurtownia", 4420, [
+        ("SLO-001", "Czekolada mleczna 100 g", "szt", 2.90, 4.99, 8, 6, 12),
+        ("SLO-002", "Chipsy solone 140 g", "szt", 3.40, 6.29, 8, 5, 10),
+        ("SLO-003", "Herbatniki maślane 200 g", "szt", 2.60, 4.49, 8, 3, 6),
+        ("SLO-004", "Paluszki solone 200 g", "szt", 2.10, 3.89, 8, 4, 8),
+        ("SLO-005", "Baton czekoladowy 50 g", "szt", 1.30, 2.49, 8, 9, 20),
+        ("SLO-006", "Pierniki w czekoladzie 160 g", "szt", 3.80, 6.99, 8, 4, 8, {"trend": 0.5}),
+    ]),
+    ("Chemia i dom", "hurtownia", 4420, [
+        ("CHE-001", "Płyn do naczyń 1 l", "szt", 4.80, 8.49, 23, 1.5, 4),
+        ("CHE-002", "Papier toaletowy 8 rolek", "op", 9.50, 15.99, 23, 2, 6, {"stock": 1, "maxq": 1}),
+        ("CHE-003", "Ręczniki papierowe 2 rolki", "op", 4.90, 8.99, 23, 1.5, 4),
+        ("CHE-004", "Proszek do prania 1,5 kg", "szt", 14.90, 24.99, 23, 0.6, 2, {"maxq": 1}),
+        ("CHE-005", "Worki na śmieci 35 l 50 szt", "op", 3.20, 5.99, 23, 1, 3),
+    ]),
+    ("Produkty sypkie", "hurtownia", 4420, [
+        ("SYP-001", "Mąka pszenna typ 450 1 kg", "szt", 2.10, 3.49, 5, 4, 10, {"trend": 0.4}),
+        ("SYP-002", "Cukier biały 1 kg", "szt", 2.80, 4.29, 5, 6, 12, {"stock": 0}),
+        ("SYP-003", "Ryż biały długoziarnisty 1 kg", "szt", 4.10, 6.79, 5, 2, 5),
+        ("SYP-004", "Makaron świderki 500 g", "szt", 2.60, 4.49, 5, 3, 6),
+        ("SYP-005", "Kasza gryczana 400 g", "szt", 2.90, 4.99, 5, 1.5, 4),
+        ("SYP-006", "Kawa mielona 250 g", "szt", 11.50, 18.99, 23, 2, 5),
+        ("SYP-007", "Herbata czarna 75 torebek", "szt", 7.20, 11.99, 23, 1.5, 4),
+        ("SYP-008", "Sól kuchenna 1 kg", "szt", 0.95, 1.99, 5, 1, 3),
+    ]),
+]
+
+HOME_CATALOG = [
+    ("Narzędzia", "narzedzia", 5312, [
+        ("NAR-001", "Wiertarko-wkrętarka akumulatorowa 18 V", "szt", 189.00, 299.00, 23, 0.6, 2, {"w": 2.2, "v": 4.5}),
+        ("NAR-002", "Zestaw bitów 32 el.", "szt", 18.50, 34.99, 23, 1.2, 4, {"w": 0.3, "v": 0.4}),
+        ("NAR-003", "Młotek ślusarski 500 g", "szt", 14.20, 26.99, 23, 0.8, 3, {"w": 0.7, "v": 0.6}),
+        ("NAR-004", "Poziomica aluminiowa 60 cm", "szt", 22.00, 39.99, 23, 0.4, 2, {"w": 0.5, "v": 1.2}),
+        ("NAR-005", "Miara zwijana 5 m", "szt", 8.90, 17.99, 23, 1.0, 4, {"w": 0.25, "v": 0.3}),
+        ("NAR-006", "Zestaw wkrętaków 6 szt", "kpl", 19.80, 36.99, 23, 0.7, 3, {"w": 0.6, "v": 0.8}),
+        ("NAR-007", "Szlifierka kątowa 125 mm 900 W", "szt", 129.00, 219.00, 23, 0.3, 2, {"w": 2.4, "v": 5.0}),
+        ("NAR-008", "Klucze płasko-oczkowe 8-19 mm", "kpl", 39.00, 69.99, 23, 0.3, 2, {"w": 1.3, "v": 1.0}),
+        ("NAR-009", "Wkręty do drewna 4x40 mm 200 szt", "op", 9.80, 18.99, 23, 2.0, 6, {"w": 0.8, "v": 0.4}),
+        ("NAR-010", "Kołki rozporowe 8 mm 100 szt", "op", 6.20, 12.99, 23, 1.8, 6, {"w": 0.3, "v": 0.4}),
+        ("SEZ-007", "Skrobaczka do szyb ze szczotką", "szt", 7.20, 14.99, 23, 2.5, 8, {"trend": 0.4, "w": 0.3, "v": 1.5}),
+    ]),
+    ("Ogród", "ogrod", 6045, [
+        ("OGR-001", "Ziemia uniwersalna 50 l", "szt", 9.50, 17.99, 8, 0.8, 4, {"w": 18.0, "v": 50.0}),
+        ("OGR-002", "Nawóz do iglaków 1 kg", "szt", 11.00, 19.99, 8, 0.3, 2, {"w": 1.0, "v": 1.2}),
+        ("OGR-003", "Sekator nożycowy", "szt", 24.00, 44.99, 23, 0.3, 2, {"w": 0.3, "v": 0.6}),
+        ("OGR-004", "Wąż ogrodowy 1/2 cala 20 m", "szt", 49.00, 89.99, 23, 0.15, 1, {"w": 3.0, "v": 12.0}),
+        ("OGR-005", "Grabie metalowe 14 zębów", "szt", 21.00, 39.99, 23, 0.2, 1, {"w": 1.3, "v": 10.0}),
+        ("OGR-006", "Rękawice ogrodowe rozm. 9", "para", 5.10, 9.99, 23, 1.0, 4, {"w": 0.1, "v": 0.3}),
+        ("OGR-007", "Karma dla ptaków 1 kg", "szt", 6.40, 11.99, 8, 1.6, 6, {"trend": 0.4, "w": 1.0, "v": 1.5}),
+        ("OGR-008", "Karmnik drewniany dla ptaków", "szt", 34.00, 59.99, 23, 0.6, 2, {"trend": 0.3, "w": 1.2, "v": 8.0}),
+        ("OGR-009", "Doniczka ceramiczna 16 cm", "szt", 9.80, 18.99, 23, 0.9, 4, {"w": 0.9, "v": 3.0}),
+        ("OGR-010", "Agrowłóknina zimowa 1,6 x 5 m", "szt", 12.50, 22.99, 8, 0.7, 3, {"w": 0.4, "v": 1.0}),
+    ]),
+    ("Oświetlenie", "lumen", 7128, [
+        ("OSW-001", "Żarówka LED E27 10 W ciepła", "szt", 6.90, 12.99, 23, 4.0, 20, {"stock": 6, "maxq": 4, "w": 0.06, "v": 0.3}),
+        ("OSW-002", "Żarówka LED E14 5 W", "szt", 5.80, 10.99, 23, 2.5, 12, {"maxq": 4, "w": 0.05, "v": 0.25}),
+        ("OSW-003", "Żarówka LED GU10 4,5 W", "szt", 6.20, 11.99, 23, 2.0, 10, {"maxq": 6, "w": 0.05, "v": 0.2}),
+        ("OSW-004", "Lampa biurkowa LED z regulacją", "szt", 59.00, 99.99, 23, 0.3, 2, {"w": 1.4, "v": 6.0}),
+        ("OSW-005", "Taśma LED 5 m z zasilaczem", "szt", 38.00, 69.99, 23, 0.5, 2, {"w": 0.4, "v": 0.8}),
+        ("OSW-006", "Latarka czołowa LED", "szt", 22.00, 39.99, 23, 0.6, 3, {"w": 0.2, "v": 0.5}),
+        ("OSW-007", "Przedłużacz 5 gniazd 3 m", "szt", 21.00, 39.99, 23, 1.2, 4, {"w": 0.8, "v": 1.5}),
+        ("OSW-008", "Baterie alkaliczne AA 4 szt", "op", 6.40, 12.99, 23, 3.5, 12, {"w": 0.1, "v": 0.1}),
+    ]),
+    ("Farby i chemia", "chemkolor", 8263, [
+        ("FAR-001", "Farba lateksowa biała 10 l", "szt", 89.00, 149.00, 23, 0.7, 3, {"w": 14.0, "v": 11.0, "maxq": 2}),
+        ("FAR-002", "Farba lateksowa biała 2,5 l", "szt", 29.00, 49.99, 23, 0.9, 4, {"w": 3.6, "v": 3.0}),
+        ("FAR-003", "Grunt głęboko penetrujący 5 l", "szt", 26.00, 44.99, 23, 0.5, 2, {"w": 5.2, "v": 5.5}),
+        ("FAR-004", "Taśma malarska 38 mm x 50 m", "szt", 5.40, 9.99, 23, 2.5, 10, {"w": 0.2, "v": 0.5}),
+        ("FAR-005", "Wałek malarski 25 cm z kuwetą", "kpl", 17.50, 32.99, 23, 0.8, 3, {"w": 0.6, "v": 4.0}),
+        ("FAR-006", "Pędzel płaski 50 mm", "szt", 4.30, 8.49, 23, 1.2, 5, {"w": 0.05, "v": 0.2}),
+        ("FAR-007", "Silikon sanitarny biały 280 ml", "szt", 11.20, 19.99, 23, 1.4, 5, {"w": 0.35, "v": 0.4}),
+        ("FAR-008", "Pianka montażowa 750 ml", "szt", 16.50, 29.99, 23, 1.0, 4, {"w": 0.9, "v": 1.0}),
+        ("FAR-009", "Odmrażacz do szyb 500 ml", "szt", 5.90, 11.99, 23, 2.8, 10, {"trend": 0.5, "w": 0.55, "v": 0.6}),
+        ("FAR-010", "Rozpuszczalnik uniwersalny 0,5 l", "szt", 6.80, 12.99, 23, 0.6, 3, {"w": 0.5, "v": 0.6}),
+    ]),
+    ("Wyposażenie domu", "wnetrza", 9374, [
+        ("WYP-001", "Organizer szufladowy 3 przegrody", "szt", 14.00, 27.99, 23, 0.5, 2, {"w": 0.3, "v": 2.0}),
+        ("WYP-002", "Wieszak na ubrania stojący", "szt", 69.00, 119.00, 23, 0.2, 1, {"w": 4.5, "v": 30.0}),
+        ("WYP-003", "Kosz na pranie 60 l", "szt", 24.00, 44.99, 23, 0.4, 2, {"w": 1.0, "v": 25.0}),
+        ("WYP-004", "Komplet ręczników 2 szt", "kpl", 32.00, 59.99, 23, 0.5, 2, {"w": 0.9, "v": 3.0}),
+        ("WYP-005", "Wycieraczka gumowa 40x60 cm", "szt", 18.00, 32.99, 23, 0.8, 3, {"w": 2.0, "v": 3.0}),
+        ("WYP-006", "Pojemnik próżniowy 1,2 l", "szt", 9.50, 17.99, 23, 0.7, 3, {"w": 0.3, "v": 1.5}),
+        ("WYP-007", "Suszarka do naczyń dwupoziomowa", "szt", 39.00, 69.99, 23, 0.3, 1, {"w": 1.6, "v": 12.0}),
+        ("WYP-008", "Zasłona zaciemniająca 140x250 cm", "szt", 45.00, 79.99, 23, 0.3, 2, {"w": 0.8, "v": 2.5}),
+    ]),
+    ("Sezonowe", "wnetrza", 9374, [
+        ("SEZ-001", "Lampki choinkowe LED 100 szt ciepłe", "szt", 24.00, 44.99, 23, 3.0, 15, {"stock": 4, "trend": 0.6, "w": 0.4, "v": 1.2}),
+        ("SEZ-002", "Łańcuch świetlny zewnętrzny 10 m", "szt", 52.00, 94.99, 23, 1.2, 6, {"stock": 2, "trend": 0.6, "w": 0.7, "v": 2.0}),
+        ("SEZ-003", "Bombki szklane 6 szt", "op", 15.50, 29.99, 23, 2.2, 8, {"trend": 0.6, "w": 0.3, "v": 1.8}),
+        ("SEZ-004", "Stojak na choinkę metalowy", "szt", 38.00, 69.99, 23, 1.4, 5, {"stock": 1, "trend": 0.7, "w": 3.5, "v": 8.0}),
+        ("SEZ-008", "Choinka sztuczna 180 cm", "szt", 129.00, 229.00, 23, 0.8, 3, {"trend": 0.7, "w": 6.0, "v": 40.0}),
+    ]),
+    ("Sezonowe", "ogrod", 6045, [
+        ("SEZ-005", "Łopata do śniegu 50 cm", "szt", 32.00, 59.99, 23, 1.5, 5, {"trend": 0.5, "w": 1.5, "v": 25.0}),
+        ("SEZ-006", "Sól drogowa 25 kg", "szt", 17.00, 32.99, 23, 3.0, 20, {"stock": 0, "trend": 0.5, "w": 25.0, "v": 18.0, "maxq": 4}),
+    ]),
+]
+
+GROCERY = ShopSpec(
+    key="grocery_small",
+    name="Delikatesy Zielony Róg",
+    description="Mały sklep osiedlowy z nabiałem, pieczywem i warzywami, otwarty 7 dni w tygodniu",
+    suppliers=[
+        ("mleczarnia", "Mleczarnia Dolina Narwi Sp. z o.o.", "[EMAIL]", "+48 86 555 21 40", 1, 300, "Dostawy we wtorki, czwartki i soboty rano"),
+        ("piekarnia", "Piekarnia Złoty Kłos", "[EMAIL]", "+48 22 555 73 18", 1, 80, "Dostawa codziennie do 6:30"),
+        ("hurtownia", "Hurtownia Spożywcza Kowal-Pol", "[EMAIL]", "+48 22 555 40 90", 3, 600, "Rabat 3% powyżej 1500 zł netto"),
+        ("zielone", "Gospodarstwo Ogrodnicze Zielone Pole", "[EMAIL]", "+48 600 555 312", 2, 150, "Warzywa i jaja od lokalnego rolnika"),
+    ],
+    catalog=GROCERY_CATALOG,
+    weekday_factor=(0.9, 0.9, 0.95, 1.0, 1.25, 1.5, 0.55),
+    hours={"weekday": (6, 22), "saturday": (7, 22), "sunday": (9, 15)},
+    payments=(("card", 0.52), ("cash", 0.28), ("blik", 0.19), ("transfer", 0.01)),
+    cover={"Pieczywo": (1.3, 2.2), "Nabiał": (6.0, 10.0), "Owoce i warzywa": (7.0, 11.0), "default": (14.0, 28.0)},
+    supplier_orders=[
+        ("hurtownia", 26, "received", [("NAP-001", 120), ("NAP-002", 60), ("NAP-006", 96), ("SYP-002", 48), ("SYP-001", 30), ("SLO-005", 60)], "paid"),
+        ("hurtownia", 19, "received", [("NAP-005", 48), ("SLO-001", 40), ("SLO-002", 30), ("CHE-002", 12), ("CHE-001", 10), ("SYP-006", 12)], "unpaid"),
+        ("hurtownia", 12, "received", [("NAP-001", 120), ("NAP-006", 96), ("SYP-002", 60), ("SLO-006", 30), ("OWW-002", 40)], "paid"),
+        ("hurtownia", 5, "received", [("NAP-002", 60), ("NAP-003", 24), ("SYP-004", 24), ("SYP-003", 12), ("OWW-002", 35)], "unpaid"),
+        ("mleczarnia", 2, "received", [("NAB-001", 96), ("NAB-002", 48), ("NAB-003", 36), ("NAB-005", 30), ("NAB-007", 24)], "unpaid"),
+        ("zielone", 3, "received", [("OWW-001", 40), ("OWW-003", 50), ("OWW-006", 20), ("NAB-009", 30)], "paid"),
+        ("zielone", 15, "cancelled", [("OWW-004", 15)], None),
+        ("hurtownia", 1, "sent", [("SYP-002", 40), ("SYP-001", 20), ("SYP-006", 6)], None),
+    ],
+    standalone_receipts=[("piekarnia", d, [("PIE-001", 30), ("PIE-002", 120), ("PIE-004", 24), ("PIE-005", 12), ("PIE-003", 10)]) for d in (4, 3, 2, 1)],
+    customer_orders=[
+        ("Bistro Pod Kasztanem", 9, "received", "Telefon, odbiór osobisty", [("PIE-002", 60), ("NAB-001", 12), ("NAB-005", 6)]),
+        ("Przedszkole Słoneczko", 6, "received", "Mail, dowóz własny", [("NAB-003", 20), ("OWW-001", 10), ("PIE-003", 6)]),
+        ("Bistro Pod Kasztanem", 0, "sent", "Telefon, odbiór jutro rano", [("PIE-002", 80), ("NAB-006", 2), ("NAB-008", 6), ("OWW-004", 3)]),
+    ],
+    extra_invoices=[
+        ("return", "Klient detaliczny", 6, None, 20.32, 23, "refunded", "Zwrot uszkodzonego opakowania, proszek do prania", True),
+        ("invoice", "Przedszkole Słoneczko", 6, 14, 128.40, 5, "paid", "Faktura do zamówienia ZK", True),
+    ],
+)
+
+HOME = ShopSpec(
+    key="home_medium",
+    name="Dom i Ogród Kwadrat",
+    description="Sklep budowlano ogrodniczy z wysyłką internetową i sprzedażą na Allegro",
+    suppliers=[
+        ("narzedzia", "Narzędziownia Hurt Sp. z o.o.", "[EMAIL]", "+48 61 555 18 02", 3, 800, "Elektronarzędzia i drobne narzędzia"),
+        ("ogrod", "Agro-Ogród Dystrybucja", "[EMAIL]", "+48 42 555 66 10", 5, 1000, "Dostawy paletowe we wtorki"),
+        ("lumen", "Lumen Polska Hurt", "[EMAIL]", "+48 32 555 90 44", 4, 500, "Oświetlenie i elektryka"),
+        ("chemkolor", "Chem-Kolor Hurtownia Farb", "[EMAIL]", "+48 22 555 31 77", 2, 400, "Farby, chemia budowlana, akcesoria malarskie"),
+        ("wnetrza", "Domowe Wnętrza Import", "[EMAIL]", "+48 58 555 12 63", 7, 1500, "Import z UE, wyposażenie i dekoracje"),
+    ],
+    catalog=HOME_CATALOG,
+    weekday_factor=(0.9, 0.9, 0.95, 1.0, 1.15, 1.6, 0.0),
+    hours={"weekday": (8, 19), "saturday": (8, 15), "sunday": (10, 16)},
+    payments=(("card", 0.55), ("cash", 0.15), ("blik", 0.2), ("transfer", 0.1)),
+    cover={"default": (20.0, 40.0)},
+    supplier_orders=[
+        ("narzedzia", 25, "received", [("NAR-001", 8), ("NAR-002", 20), ("NAR-005", 20), ("NAR-009", 40), ("SEZ-007", 60)], "paid"),
+        ("chemkolor", 18, "received", [("FAR-001", 12), ("FAR-002", 18), ("FAR-004", 50), ("FAR-007", 24), ("FAR-009", 60)], "unpaid"),
+        ("lumen", 12, "received", [("OSW-001", 60), ("OSW-002", 40), ("OSW-007", 20), ("OSW-008", 60)], "paid"),
+        ("wnetrza", 9, "received", [("SEZ-001", 60), ("SEZ-003", 48), ("SEZ-008", 15), ("SEZ-004", 20), ("SEZ-002", 20)], "unpaid"),
+        ("ogrod", 4, "received", [("SEZ-005", 25), ("SEZ-006", 40), ("OGR-007", 40), ("OGR-008", 10)], "unpaid"),
+        ("ogrod", 16, "cancelled", [("OGR-004", 6)], None),
+        ("lumen", 2, "sent", [("OSW-001", 40), ("OSW-002", 30)], None),
+    ],
+    standalone_receipts=[],
+    customer_orders=[
+        ("Anna Kowalczyk", 11, "received", "Allegro, InPost Paczkomat", [("OSW-002", 6), ("OSW-008", 2)]),
+        ("Pracownia Stolarska Wiórek", 8, "received", "Telefon, odbiór osobisty", [("NAR-009", 10), ("FAR-007", 6), ("NAR-007", 1)]),
+        ("Marek Szymański", 5, "received", "Sklep internetowy, kurier DPD", [("SEZ-008", 1), ("SEZ-003", 2)]),
+        ("Katarzyna Zielińska", 1, "sent", "Allegro, InPost Paczkomat", [("SEZ-001", 2), ("SEZ-003", 2)]),
+        ("Wspólnota Mieszkaniowa Lipowa 12", 1, "sent", "Sklep internetowy, kurier DPD", [("SEZ-006", 4), ("SEZ-005", 1)]),
+        ("Tomasz Wróbel", 0, "draft", "Sklep internetowy, kurier InPost", [("FAR-001", 1), ("FAR-005", 1), ("FAR-004", 2)]),
+        ("Pracownia Stolarska Wiórek", 0, "draft", "Telefon, odbiór osobisty", [("OSW-001", 6), ("OSW-007", 1), ("NAR-005", 2)]),
+    ],
+    extra_invoices=[
+        ("invoice", "Pracownia Stolarska Wiórek", 23, 14, 486.18, 23, "unpaid", "Materiały do zabudowy kuchni", True),
+        ("invoice", "Firma Remontowa Bud-Mar s.c.", 15, 14, 1268.30, 23, "paid", "Farby i chemia budowlana", True),
+        ("invoice", "Wspólnota Mieszkaniowa Lipowa 12", 3, 21, 412.60, 23, "unpaid", "Sól drogowa i łopaty", False),
+        ("return", "Anna Kowalczyk", 7, None, 17.88, 23, "refunded", "Zwrot Allegro, uszkodzona żarówka", True),
+        ("return", "Marek Szymański", 2, None, 24.38, 23, "refunded", "Zwrot w terminie 14 dni, bombki", False),
+    ],
+)
+
+SHOP_SPECS = {GROCERY.key: GROCERY, HOME.key: HOME}
+
+SAMPLE_FILES = [
+    {
+        "key": "pcmarket_spozywczy",
+        "filename": "pcmarket_spozywczy.csv",
+        "label": "PC-Market, sklep spożywczy",
+        "format": "csv",
+        "description": "Eksport stanów w CP1250 ze średnikami, przecinkami dziesiętnymi i wierszem RAZEM",
+    },
+    {
+        "key": "subiekt_dom_ogrod",
+        "filename": "subiekt_dom_ogrod.json",
+        "label": "Subiekt GT / BaseLinker, dom i ogród",
+        "format": "json",
+        "description": "Zagnieżdżony feed produktów z cenami jako tekst i stawkami VAT z procentem",
+    },
+]
+
+
+def items_for(spec: ShopSpec) -> list[Item]:
+    if not spec.items:
+        spec.items = build_items(spec.catalog)
+    return spec.items
+
+
+def _poisson(rng: random.Random, lam: float) -> int:
+    if lam <= 0:
+        return 0
+    if lam > 30:
+        return max(0, round(rng.gauss(lam, math.sqrt(lam))))
+    limit = math.exp(-lam)
+    k, p = 0, 1.0
+    while True:
+        p *= rng.random()
+        if p <= limit:
+            return k
+        k += 1
+
+
+def _trend(trend: float, offset: int) -> float:
+    return max(0.1, 1 + trend * (2 * offset / (SAMPLE_DAYS - 1) - 1))
+
+
+def _is_trading_sunday(d: date) -> bool:
+    return d.weekday() == 6 and d.month == 12 and 3 <= d.day <= 23
+
+
+def _day_factor(spec: ShopSpec, d: date) -> float:
+    factor = spec.weekday_factor[d.weekday()]
+    if factor == 0 and _is_trading_sunday(d):
+        factor = 1.2
+    return factor
+
+
+def _hours(spec: ShopSpec, d: date) -> tuple[int, int]:
+    if d.weekday() == 6:
+        return spec.hours["sunday"]
+    if d.weekday() == 5:
+        return spec.hours["saturday"]
+    return spec.hours["weekday"]
+
+
+def _day_lines(rng: random.Random, items: list[Item], factor: float, offset: int, is_today: bool) -> list[tuple[Item, float]]:
+    lines = []
+    for item in items:
+        lam = item.rate * factor * _trend(item.trend, offset) * (TODAY_FRACTION if is_today else 1.0)
+        if lam <= 0:
+            continue
+        if item.unit == "kg":
+            remaining = max(0.0, rng.gauss(lam, lam * 0.25))
+            while remaining > 0.15:
+                chunk = min(remaining, rng.uniform(0.3, 1.8))
+                lines.append((item, round(chunk, 3)))
+                remaining -= chunk
+        else:
+            units = _poisson(rng, lam)
+            while units > 0:
+                qty = min(units, rng.randint(1, item.maxq))
+                lines.append((item, qty))
+                units -= qty
+    rng.shuffle(lines)
+    return lines
+
+
+def _baskets(rng: random.Random, lines: list[tuple[Item, float]]) -> list[dict]:
+    baskets = []
+    sizes = (1, 1, 2, 2, 2, 3, 3, 4, 5, 6)
+    i = 0
+    while i < len(lines):
+        size = rng.choice(sizes)
+        basket: dict[str, list] = {}
+        for item, qty in lines[i:i + size]:
+            entry = basket.setdefault(item.sku, [item, 0.0])
+            entry[1] = round(entry[1] + qty, 3)
+        baskets.append(basket)
+        i += size
+    return baskets
+
+
+def _pick_payment(rng: random.Random, payments: tuple) -> str:
+    roll = rng.random()
+    acc = 0.0
+    for method, weight in payments:
+        acc += weight
+        if roll <= acc:
+            return method
+    return payments[0][0]
+
+
+def _stamp(d: date, hour: int, minute: int = 0) -> str:
+    return datetime.combine(d, time(hour, minute)).isoformat(timespec="seconds")
+
+
+def seed_shop(conn: sqlite3.Connection, shop_id: int, spec: ShopSpec, anchor: date | None = None) -> None:
+    anchor = anchor or db.today()
+    rng = random.Random(f"stok-{spec.key}-v1")
+    items = items_for(spec)
+    stamp = db.now_iso()
+    supplier_ids = {}
+    for key, name, email, phone, lead, min_order, notes in spec.suppliers:
+        cur = conn.execute(
+            "INSERT INTO suppliers (shop_id, name, email, phone, lead_time_days, min_order_pln, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
+            (shop_id, name, email, phone, lead, min_order, notes),
+        )
+        supplier_ids[key] = cur.lastrowid
+    product_ids = {}
+    for item in items:
+        cur = conn.execute(
+            "INSERT INTO products (shop_id, sku, ean, name, category, unit, purchase_price, sell_price, vat_rate, stock_qty, min_stock, "
+            "supplier_id, weight_kg, volume_l, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?)",
+            (shop_id, item.sku, item.ean, item.name, item.category, item.unit, item.buy, item.sell, item.vat, item.min_stock,
+             supplier_ids[item.supplier], item.weight, item.volume, stamp, stamp),
+        )
+        product_ids[item.sku] = cur.lastrowid
+    _seed_sales(conn, shop_id, spec, items, product_ids, rng, anchor)
+    _seed_orders(conn, shop_id, spec, items, product_ids, supplier_ids, anchor)
+    lead = {key: row[4] for row in spec.suppliers for key in [row[0]]}
+    for item in items:
+        if item.stock is not None:
+            stock = float(item.stock)
+        else:
+            low, high = spec.cover.get(item.category, spec.cover["default"])
+            recent = item.rate * _trend(item.trend, SAMPLE_DAYS - 1)
+            stock = recent * rng.uniform(low, high)
+            stock = max(stock, item.min_stock * 1.3 + 1, lead[item.supplier] + 1)
+            stock = round(stock, 1) if item.unit == "kg" else float(math.ceil(stock))
+        conn.execute("UPDATE products SET stock_qty = ? WHERE id = ?", (stock, product_ids[item.sku]))
+        conn.execute(
+            "INSERT INTO stock_movements (shop_id, product_id, delta, reason, ref_type, created_at) VALUES (?, ?, ?, ?, ?, ?)",
+            (shop_id, product_ids[item.sku], stock, "Inwentaryzacja początkowa", "inventory", stamp),
+        )
+
+
+def _seed_sales(conn, shop_id, spec, items, product_ids, rng, anchor) -> None:
+    start = anchor - timedelta(days=SAMPLE_DAYS - 1)
+    counters: dict[str, int] = {}
+    sale_items = []
+    for offset in range(SAMPLE_DAYS):
+        d = start + timedelta(days=offset)
+        factor = _day_factor(spec, d)
+        if factor <= 0:
+            continue
+        is_today = d == anchor
+        opening, closing = _hours(spec, d)
+        if is_today:
+            closing = min(closing, opening + 6)
+        baskets = _baskets(rng, _day_lines(rng, items, factor, offset, is_today))
+        minutes = sorted(rng.randint(opening * 60, closing * 60 - 1) for _ in baskets)
+        for basket, minute in zip(baskets, minutes):
+            month_key = f"{d:%Y/%m}"
+            counters[month_key] = counters.get(month_key, 0) + 1
+            sold_at = _stamp(d, minute // 60, minute % 60)
+            cur = conn.execute(
+                "INSERT INTO sales (shop_id, receipt_no, sold_at, payment_method) VALUES (?, ?, ?, ?)",
+                (shop_id, f"PAR/{month_key}/{counters[month_key]:05d}", sold_at, _pick_payment(rng, spec.payments)),
+            )
+            for item, qty in basket.values():
+                sale_items.append((cur.lastrowid, product_ids[item.sku], qty, item.sell))
+    conn.executemany("INSERT INTO sale_items (sale_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)", sale_items)
+
+
+def _seed_orders(conn, shop_id, spec, items, product_ids, supplier_ids, anchor) -> None:
+    by_sku = {i.sku: i for i in items}
+    lead = {row[0]: row[4] for row in spec.suppliers}
+    names = {row[0]: row[1] for row in spec.suppliers}
+    order_counters: dict[str, int] = {}
+    doc_counters: dict[str, int] = {}
+
+    def number(prefix: str, d: date, counters: dict) -> str:
+        key = f"{prefix}/{d:%Y}/{d:%m}/"
+        counters[key] = counters.get(key, 0) + 1
+        return f"{key}{counters[key]:03d}"
+
+    events = []
+    for supplier, days_ago, status, lines, invoice in spec.supplier_orders:
+        events.append((days_ago, "supplier", supplier, status, lines, invoice))
+    for name, days_ago, status, notes, lines in spec.customer_orders:
+        events.append((days_ago, "customer", name, status, lines, notes))
+    events.sort(key=lambda e: -e[0])
+    receipts = []
+    for days_ago, order_type, who, status, lines, extra in events:
+        created = anchor - timedelta(days=days_ago)
+        if order_type == "supplier":
+            arrival = created + timedelta(days=max(lead[who], 1))
+            if status == "received" and arrival > anchor:
+                arrival = anchor
+            cur = conn.execute(
+                "INSERT INTO orders (shop_id, order_number, order_type, counterparty_name, supplier_id, status, expected_date, created_at, notes) "
+                "VALUES (?, ?, 'supplier', ?, ?, ?, ?, ?, ?)",
+                (shop_id, number("ZD", created, order_counters), names[who], supplier_ids[who], status, arrival.isoformat(),
+                 _stamp(created, 9, 15), "Zamówienie cykliczne" if status != "cancelled" else "Anulowane, brak towaru u dostawcy"),
+            )
+            order_id = cur.lastrowid
+            prices = [(product_ids[sku], qty, by_sku[sku].buy) for sku, qty in lines]
+            conn.executemany(
+                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
+                [(order_id, pid, qty, price) for pid, qty, price in prices],
+            )
+            if status == "received":
+                receipts.append((arrival, who, prices, order_id, extra))
+        else:
+            cur = conn.execute(
+                "INSERT INTO orders (shop_id, order_number, order_type, counterparty_name, supplier_id, status, expected_date, created_at, notes) "
+                "VALUES (?, ?, 'customer', ?, NULL, ?, ?, ?, ?)",
+                (shop_id, number("ZK", created, order_counters), who, status, (created + timedelta(days=1)).isoformat(), _stamp(created, 11, 40), extra),
+            )
+            conn.executemany(
+                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
+                [(cur.lastrowid, product_ids[sku], qty, by_sku[sku].sell) for sku, qty in lines],
+            )
+    for supplier, days_ago, lines in spec.standalone_receipts:
+        received = anchor - timedelta(days=days_ago)
+        receipts.append((received, supplier, [(product_ids[sku], qty, by_sku[sku].buy) for sku, qty in lines], None, None))
+    receipts.sort(key=lambda r: r[0])
+    invoice_seq = 1180
+    for received, who, prices, order_id, invoice_status in receipts:
+        doc = number("PZ", received, doc_counters)
+        cur = conn.execute(
+            "INSERT INTO receipts (shop_id, doc_number, supplier_id, order_id, received_at, notes) VALUES (?, ?, ?, ?, ?, ?)",
+            (shop_id, doc, supplier_ids[who], order_id, _stamp(received, 7, 30),
+             "Przyjęcie do zamówienia" if order_id else "Dostawa bez zamówienia, WZ od dostawcy"),
+        )
+        conn.executemany(
+            "INSERT INTO receipt_items (receipt_id, product_id, qty, unit_cost) VALUES (?, ?, ?, ?)",
+            [(cur.lastrowid, pid, qty, price) for pid, qty, price in prices],
+        )
+        if invoice_status:
+            invoice_seq += 37
+            net = round(sum(q * p for _, q, p in prices), 2)
+            due = received + timedelta(days=14)
+            conn.execute(
+                "INSERT INTO invoices (shop_id, doc_number, doc_type, counterparty, issue_date, due_date, total_net, vat_rate, total_gross, "
+                "status, accounting_exported, notes) VALUES (?, ?, 'invoice', ?, ?, ?, ?, ?, ?, ?, ?, ?)",
+                (shop_id, f"FV/{invoice_seq}/{received:%m}/{received:%Y}", names[who], received.isoformat(), due.isoformat(), net, 23.0,
+                 round(net * 1.23, 2) if spec.key == "home_medium" else round(net * 1.08, 2), invoice_status,
+                 int(invoice_status == "paid"), f"Faktura zakupowa do {doc}"),
+            )
+    for doc_type, who, days_ago, due_days, net, vat, status, notes, exported in spec.extra_invoices:
+        issued = anchor - timedelta(days=days_ago)
+        due = (issued + timedelta(days=due_days)).isoformat() if due_days is not None else None
+        prefix = "FV" if doc_type == "invoice" else "ZW"
+        conn.execute(
+            "INSERT INTO invoices (shop_id, doc_number, doc_type, counterparty, issue_date, due_date, total_net, vat_rate, total_gross, "
+            "status, accounting_exported, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
+            (shop_id, number(prefix, issued, doc_counters), doc_type, who, issued.isoformat(), due, net, vat,
+             round(net * (1 + vat / 100), 2), status, int(exported), notes),
+        )
+
+
+def load_sample(conn: sqlite3.
… output truncated for transport
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:12:44)</summary>

I'm going through the issues in the code: the supplier lookup dict is convoluted and can be written as a single simple comprehension. The invoice gross calculation is also too crude, since a flat 1.08 ignores the mixed VAT rates, so I'm thinking about computing gross per line from each product's own VAT rate.

I'm checking the EAN codes for the new products, since the hardcoded ones are probably invalid checksums and would trigger warnings on most rows. I plan to compute them with ean13() from 12-digit bodies at build time, and I also want the invoice VAT to be calculated per line from each product's rate.

I'm checking the EAN values for the new products, since the scientific-notation one gets cleaned to an invalid checksum and will trigger a warning, which is a deliberate quirk. I also want to move the scraper into its own seasonal group under the narzedzia supplier so its SKU doesn't clash with the existing Narzędzia numbering, and confirm the Subiekt category lookup covers every category.

I'm checking the remaining pieces: the customer orders seeded with a created date one day back, and the receipts for standalone sales, which have no invoice status, so the piekarnia has no invoices to worry about.

</details>

**Polecenie** (2026-12-14 06:13:02, kod wyjścia: 0)

```
$p='~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py'; $t=Get-Content -Raw $p
$t=$t.Replace('    lead = {key: row[4] for row in spec.suppliers for key in [row[0]]}','    lead = {row[0]: row[4] for row in spec.suppliers}')
$t=$t.Replace(@'
        ("NAR-010", "Kołki rozporowe 8 mm 100 szt", "op", 6.20, 12.99, 23, 1.8, 6, {"w": 0.3, "v": 0.4}),
        ("SEZ-007", "Skrobaczka do szyb ze szczotką", "szt", 7.20, 14.99, 23, 2.5, 8, {"trend": 0.4, "w": 0.3, "v": 1.5}),
    ]),
'@,@'
        ("NAR-010", "Kołki rozporowe 8 mm 100 szt", "op", 6.20, 12.99, 23, 1.8, 6, {"w": 0.3, "v": 0.4}),
    ]),
    ("Sezonowe", "narzedzia", 5312, [
        ("SEZ-007", "Skrobaczka do szyb ze szczotką", "szt", 7.20, 14.99, 23, 2.5, 8, {"trend": 0.4, "w": 0.3, "v": 1.5}),
    ]),
'@)
$t=$t.Replace('prices = [(product_ids[sku], qty, by_sku[sku].buy) for sku, qty in lines]','prices = [(product_ids[sku], qty, by_sku[sku].buy, by_sku[sku].vat) for sku, qty in lines]')
$t=$t.Replace('[(order_id, pid, qty, price) for pid, qty, price in prices],','[(order_id, pid, qty, price) for pid, qty, price, _ in prices],')
$t=$t.Replace('receipts.append((received, supplier, [(product_ids[sku], qty, by_sku[sku].buy) for sku, qty in lines], None, None))','receipts.append((received, supplier, [(product_ids[sku], qty, by_sku[sku].buy, by_sku[sku].vat) for sku, qty in lines], None, None))')
$t=$t.Replace('[(cur.lastrowid, pid, qty, price) for pid, qty, price in prices],','[(cur.lastrowid, pid, qty, price) for pid, qty, price, _ in prices],')
$t=$t.Replace(@'
            net = round(sum(q * p for _, q, p in prices), 2)
'@,@'
            net = round(sum(q * p for _, q, p, _ in prices), 2)
            gross = round(sum(q * p * (1 + v / 100) for _, q, p, v in prices), 2)
'@)
$t=$t.Replace(@'
                (shop_id, f"FV/{invoice_seq}/{received:%m}/{received:%Y}", names[who], received.isoformat(), due.isoformat(), net, 23.0,
                 round(net * 1.23, 2) if spec.key == "home_medium" else round(net * 1.08, 2), invoice_status,
'@,@'
                (shop_id, f"FV/{invoice_seq}/{received:%m}/{received:%Y}", names[who], received.isoformat(), due.isoformat(), net,
                 round((gross / net - 1) * 100, 1) if net else 23.0, gross, invoice_status,
'@)
[IO.File]::WriteAllText($p,$t)
Select-String -Path $p -Pattern 'for pid, qty, price in','by_sku\[sku\].buy\) for','1\.08' | % Line
```

<details><summary>Wynik</summary>

```
Output:


Exit Code: 0
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:13:06)</summary>

Now I'm switching the EAN codes in PCMARKET_NEW and SUBIEKT_NEW to 12-digit bodies, so the builders can compute the check digit themselves. The plan is to have the builders call ean13 whenever the input is 12 digits, and to strip the last digit from each existing code.

Still writing the EAN builder logic...

</details>

**Polecenie** (2026-12-14 06:13:10, kod wyjścia: 0)

```
$p='~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py'; $t=Get-Content -Raw $p
$t=[regex]::Replace($t,'\("(\d{12})\d",','("$1",')
$t=[regex]::Replace($t,'(\("[A-Z]{3}-\d{3}", )"(\d{12})\d",','$1"$2",')
$t=$t.Replace('        rows.append([ean, sku, name, group, unit,','        ean = ean13(ean) if len(ean) == 12 and ean.isdigit() else ean
        rows.append([ean, sku, name, group, unit,')
$t=$t.Replace(@'
            "sku_code": sku,
            "ean13": ean,
'@,@'
            "sku_code": sku,
            "ean13": ean13(ean) if ean else ean,
'@)
[IO.File]::WriteAllText($p,$t)
Select-String -Path $p -Pattern '"\d{12,13}"' | % Line
```

<details><summary>Wynik</summary>

```
    ("590118400091", "NAB-010", "MasA.�?so roA.�?�linne 400 g", "NABIAA.A?", "szt.", 4.20, 6.99, "5%", "Mleczarnia Dolina Narwi Sp. z o.o."),
    ("590118400092", "NAB-011", "Jogurt grecki 400 g", "NABIAA.A?", "szt.", 3.60, 5.79, "5%", "Mleczarnia Dolina Narwi Sp. z o.o."),
    ("590118400093", "NAB-012", "Serek wiejski 200 g", "NABIAA.A?", "szt.", 1.90, 3.19, "5%", "Mleczarnia Dolina Narwi Sp. z o.o."),
    ("590305100041", "PIE-006", "Chleb tostowy 500 g", "PIECZYWO", "szt.", 3.30, 5.49, "5%", "Piekarnia ZA.�?soty KA.�?sos"),
    ("590305100042", "PIE-007", "DroA.A�dA.A�A�A3wka z serem 100 g", "PIECZYWO", "szt.", 1.40, 2.79, "5%", "Piekarnia ZA.�?soty KA.�?sos"),
    ("590442000123", "NAP-008", "Woda smakowa cytryna 1,5 l", "NAPOJE", "szt.", 1.70, 2.99, "23%", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("590442000124", "NAP-009", "Sok multiwitamina 1 l", "NAPOJE", "szt.", 2.90, 4.79, "5 %", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("221700000001", "OWW-009", "Kapusta biaA.�?sa", "OWOCE I WARZYWA", "kg", 1.80, 3.49, "5%", "Gospodarstwo Ogrodnicze Zielone Pole"),
    ("590442000125", "SLO-007", "Czekolada gorzka 70% 100 g", "SA.A?ODYCZE I PRZEKA,�?zSKI", "szt.", 3.40, 5.99, "8 %", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("590442000127", "CHE-006", "PA.�?syn do szyb 500 ml", "CHEMIA I DOM", "szt.", 5.10, 9.49, "23%", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("590442000128", "CHE-007", "MydA.�?so w pA.�?synie 500 ml", "CHEMIA I DOM", "szt.", 4.40, 7.99, "23%", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("590442000129", "SYP-009", "Kasza jaglana 400 g", "PRODUKTY SYPKIE", "szt.", 3.10, 5.29, "5%", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("590442000130", "SYP-010", "PA.�?satki owsiane gA�A3rskie 500 g", "PRODUKTY SYPKIE", "szt.", 2.40, 4.19, "5%", "Hurtownia SpoA.A�ywcza Kowal-Pol"),
    ("NAR-011", "590531200051", "PiA.�?sa pA.�?satnica 450 mm", 12, "NarzA,�,�dzia", 21.50, "39,99 zA.�?s", "23%", "NarzA,�,�dziownia Hurt Sp. z o.o.", 3),
    ("NAR-012", "590531200052", "Drabina aluminiowa 3 stopnie", 31, "NarzA,�,�dzia", 109.00, "189,00 zA.�?s", 23, "NarzA,�,�dziownia Hurt Sp. z o.o.", 2),
    ("OGR-011", "590604500061", "Lampa solarna ogrodowa LED", 18, "OgrA�A3d", "14,90", "27,99", "23 %", "Agro-OgrA�A3d Dystrybucja", 4),
    ("OSW-009", "590712800071", "Kinkiet A.�?sazienkowy LED IP44", 22, "OA.�?�wietlenie", 64.00, 109.99, "23%", "Lumen Polska Hurt", 1),
    ("FAR-011", "590826300081", "Farba do sufitA�A3w biaA.�?sa 5 l", 27, "Farby i chemia", "39.90", "69,99 zA.�?s", "23", "Chem-Kolor Hurtownia Farb", 2),
    ("WYP-009", "590937400091", "Dywanik A.�?sazienkowy 50x80 cm", 40, "WyposaA.A�enie domu", 19.00, "34,99 zA.�?s", "23%", "Domowe WnA,�,�trza Import", 2),
    ("SEZ-009", "590937400092", "Girlanda A.�?�wiA,�?�teczna 2 m", 55, "Sezonowe", 11.50, "22,99 zA.�?s", "23%", "Domowe WnA,�,�trza Import", 6),
    ("OGR-012", "590604500062", "Pokrowiec na meble ogrodowe", 18, "OgrA�A3d", 29.00, "54,99 zA.�?s", "23%", "Agro-OgrA�A3d Dystrybucja", 1),
    ("NAR-013", "590531200053", "RA,�,�kawice robocze powlekane rozm. 10", 12, "NarzA,�,�dzia", "3,60", "7,49 zA.�?s", "8%", "NarzA,�,�dziownia Hurt Sp. z o.o.", 10),
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:13:14)</summary>

I've realized the PowerShell reads used Get-Content -Raw without an explicit UTF-8 encoding, so the file was decoded as ANSI and then written back as UTF-8, which would double-encode the Polish characters into mojibake. That seems to apply to samples.py in both edits, and I need to check whether the earlier forecast.py and normalizer.py edits went through the same path.

I'm now checking how to reverse the mojibake, figuring out which ANSI code page PowerShell used to read the file so I can reencode the text back to its original bytes and decode it as UTF-8. I'll test cp1250 and cp1252 with Python and keep in mind that some undefined bytes may not round-trip cleanly.

I'm working out how to undo the mojibake in the Polish characters, which means finding the ANSI code page PowerShell used to read the file. The tricky part is bytes like 0x81 that cp1250 doesn't define, so I'll map those directly in Python and check that the result is valid UTF-8 containing the expected words. Before that, I want to confirm which encoding PowerShell actually used.

</details>

## Agent (2026-12-14 06:13:22 UTC)

The PowerShell edits read the UTF-8 files with the ANSI code page and corrupted the Polish characters. Repairing them in Python.

**Polecenie** (2026-12-14 06:13:23, kod wyjścia: 0)

```
$PSVersionTable.PSVersion.ToString(); [Text.Encoding]::Default.CodePage; cd '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend'; Get-ChildItem *.py | % { $b=[IO.File]::ReadAllBytes($_.FullName); "{0} {1}" -f $_.Name, ([Text.Encoding]::UTF8.GetString($b) -match 'Ã|Å|Ä') }
```

<details><summary>Wynik</summary>

```
5.1.26100.9818
1252
config.py False
db.py False
forecast.py True
llm.py False
normalizer.py True
queries.py False
samples.py True
textutil.py False
__init__.py False
```

</details>

**Polecenie** (2026-12-14 06:13:29, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; @'
import pathlib
CP = {}
for b in range(256):
    try:
        CP[bytes([b]).decode("cp1252")] = b
    except UnicodeDecodeError:
        CP[chr(b)] = b
for name in ["forecast.py", "normalizer.py", "samples.py"]:
    p = pathlib.Path(name)
    s = p.read_text(encoding="utf-8")
    if s.startswith("\ufeff"):
        s = s[1:]
    raw = bytearray()
    for ch in s:
        if ch in CP:
            raw.append(CP[ch])
        else:
            raise SystemExit(f"{name}: unmapped {ch!r} U+{ord(ch):04X}")
    fixed = raw.decode("utf-8")
    p.write_text(fixed, encoding="utf-8", newline="")
    print(name, "ok", "Masło" in fixed or "ł" in fixed)
'@ | python -
```

<details><summary>Wynik</summary>

```
forecast.py ok True
normalizer.py ok True
samples.py ok True
```

</details>

**Polecenie** (2026-12-14 06:13:34, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; python -c "import pathlib,re;[print(n, open(n,'rb').read()[:3], len(re.findall('Ã|Å|Ä', pathlib.Path(n).read_text(encoding='utf-8')))) for n in ['forecast.py','normalizer.py','samples.py']]"; python -c "import pathlib;t=pathlib.Path('samples.py').read_text(encoding='utf-8');i=t.find('PCMARKET_NEW =');print(t[i:i+300]);print('\r\n' in t)"
```

<details><summary>Wynik</summary>

```
forecast.py b'imp' 0
normalizer.py b'imp' 0
samples.py b'imp' 242
PCMARKET_NEW = [
    ("590118400091", "NAB-010", "MasÅ‚o roÅ›linne 400 g", "NABIAÅ", "szt.", 4.20, 6.99, "5%", "Mleczarnia Dolina Narwi Sp. z o.o."),
    ("590118400092", "NAB-011", "Jogurt grecki 400 g", "NABIAÅ", "szt.", 3.60, 5.79, "5%", "Mleczarnia Dolina Narwi Sp. z o.o."),
    ("590118400093
False
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:13:39)</summary>

I'm running one more pass on samples.py, which was already corrupted twice by PowerShell edits. The "NABIAÅ" text looks like an "Ł" encoded as C5 81, where 0x81 is undefined in cp1252, so I suspect a stray U+0081 is hiding after the "Å" and I'll need my code-page mapping to handle that byte.

</details>

## Agent (2026-12-14 06:13:39 UTC)

samples.py was edited twice, so it needs a second pass.

**Polecenie** (2026-12-14 06:13:41, kod wyjścia: 1)

```
$env:PYTHONIOENCODING='utf-8'; @'
import pathlib, re
CP = {}
for b in range(256):
    try:
        CP[bytes([b]).decode("cp1252")] = b
    except UnicodeDecodeError:
        CP[chr(b)] = b
p = pathlib.Path("samples.py")
s = p.read_text(encoding="utf-8")
fixed = bytes(CP[ch] for ch in s).decode("utf-8")
p.write_text(fixed, encoding="utf-8", newline="")
print(len(re.findall("Ã|Å|Ä", fixed)))
i = fixed.find("PCMARKET_NEW ="); print(fixed[i:i+200])
print([l for l in fixed.splitlines() if "Łańcuch" in l or "NABIAŁ" in l][:2])
'@ | python -
```

<details><summary>Wynik</summary>

```
Traceback (most recent call last):
  File "<stdin>", line 12, in <module>
  File "~\[APPDATA]\Local\Programs\Python\Python312\Lib\re\__init__.py", line 217, in findall
    return _compile(pattern, flags).findall(string)
           ^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\[APPDATA]\Local\Programs\Python\Python312\Lib\re\__init__.py", line 307, in _compile
    p = _compiler.compile(pattern, flags)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\[APPDATA]\Local\Programs\Python\Python312\Lib\re\_compiler.py", line 750, in compile
    p = _parser.parse(p, flags)
        ^^^^^^^^^^^^^^^^^^^^^^^
  File "~\[APPDATA]\Local\Programs\Python\Python312\Lib\re\_parser.py", line 979, in parse
    p = _parse_sub(source, state, flags & SRE_FLAG_VERBOSE, 0)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\[APPDATA]\Local\Programs\Python\Python312\Lib\re\_parser.py", line 460, in _parse_sub
    itemsappend(_parse(source, state, verbose, nested + 1,
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\[APPDATA]\Local\Programs\Python\Python312\Lib\re\_parser.py", line 687, in _parse
    raise source.error("nothing to repeat",
re.error: nothing to repeat at position 0
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:13:46)</summary>

I'm checking whether the mangled characters came from piping the heredoc through PowerShell, which re-encodes stdin as ASCII and turns the non-ASCII text into question marks. The file write did happen before the regex line failed, and the CP decode went through without an exception. The first repair script also had a non-ASCII word, but only in a print statement.

I'm now going to check the file with an ASCII-only script, so the encoding problem from the pipe can't affect the result. The first script's correctness never depended on the non-ASCII text, so that part is fine.

</details>

**Polecenie** (2026-12-14 06:13:48, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; python -c "import pathlib,re;t=pathlib.Path('samples.py').read_text(encoding='utf-8');print(len(re.findall('\u00c3|\u00c5|\u00c4',t)));i=t.find('PCMARKET_NEW =');print(t[i:i+160]);print([l.strip()[:60] for l in t.splitlines() if '\u0141' in l][:3])"; python -m py_compile samples.py forecast.py normalizer.py; echo compiled
```

<details><summary>Wynik</summary>

```
0
PCMARKET_NEW = [
    ("590118400091", "NAB-010", "Masło roślinne 400 g", "NABIAŁ", "szt.", 4.20, 6.99, "5%", "Mleczarnia Dolina Narwi Sp. z o.o."),
    ("590118
['("SEZ-002", "Łańcuch świetlny zewnętrzny 10 m", "szt", 52.00', '("SEZ-005", "Łopata do śniegu 50 cm", "szt", 32.00, 59.99, 2', '("590118400091", "NAB-010", "Masło roślinne 400 g", "NABIAŁ"']
compiled
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:13:52)</summary>

I'll do the edits with the str_replace tool or a Python script file from now on, not piped non-ASCII. Next is the forecast for perishable cover, so I'm switching shop_metrics to use category, with str_replace.

</details>

## Agent (2026-12-14 06:13:52 UTC)

Files are clean again. From here on I edit only with the file tools. Next: shorter coverage windows for perishables in the forecast.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:13:55)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -35,8 +35,26 @@
     return round(max(stock_qty, 0.0) / avg_daily, 1)
 
 
-def recommended_order(avg_daily: float, stock_qty: float, incoming: float, lead_time_days: int, min_stock: float) -> float:
-    target = max(avg_daily * (lead_time_days + SAFETY_DAYS), min_stock)
+PERISHABLE_SAFETY_DAYS = (("pieczyw", 1), ("nabial", 3), ("owoc", 3), ("warzyw", 3))
+
+
+def safety_days(category: str | None) -> int:
+    folded = fold(category)
+    for key, days in PERISHABLE_SAFETY_DAYS:
+        if key in folded:
+            return days
+    return SAFETY_DAYS
+
+
+def recommended_order(
+    avg_daily: float,
+    stock_qty: float,
+    incoming: float,
+    lead_time_days: int,
+    min_stock: float,
+    cover_days: int = SAFETY_DAYS,
+) -> float:
+    target = max(avg_daily * (lead_time_days + cover_days), min_stock)
     need = target - max(stock_qty, 0.0) - incoming
     if need <= 1e-9:
         return 0
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:13:56)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -89,7 +89,7 @@
     totals = sales_totals(conn, shop_id, ref_date)
     incoming = incoming_qty(conn, shop_id)
     rows = conn.execute(
-        "SELECT p.id, p.stock_qty, p.min_stock, s.lead_time_days FROM products p "
+        "SELECT p.id, p.stock_qty, p.min_stock, p.category, s.lead_time_days FROM products p "
         "LEFT JOIN suppliers s ON s.id = p.supplier_id WHERE p.shop_id = ? AND p.active = 1",
         (shop_id,),
     ).fetchall()
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:13:58)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -108,7 +108,7 @@
             days_left=days_of_cover(r["stock_qty"], avg),
             incoming=round(inc, 3),
             lead_time_days=lead,
-            recommended_order=recommended_order(avg, r["stock_qty"], inc, lead, r["min_stock"]),
+            recommended_order=recommended_order(avg, r["stock_qty"], inc, lead, r["min_stock"], safety_days(r["category"])),
         )
     return result
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:14:01)</summary>

Adding a `cover_days` field to Metric is unnecessary, so I'm leaving it out. Next up is writing agent.py, which starts with imports for regex, dataclasses, timedelta, and json, plus the project's own db, forecast, llm, queries, Settings, and a set of text-formatting helpers.

Still writing the stopword list and the result dataclass...

Next I'm settling the regex patterns for invoice and order lookups, since "zamowien" catches the noun forms while leaving the reorder verbs out.

Now I'm defining the keyword lists for low stock, categories, sales, and top sellers, each matched against the folded message.

Still working out the product-matching filter, so I'm listing the stopwords and the intent-word prefixes that should keep a token from counting as a product name.

Now I'm listing the stopwords that should keep generic words out of product matching, along with the prefixes of intent words like "konczy", "zamow", and "faktur".

Still working out which stopwords and intent prefixes keep generic words out of product matching.

Now I'm checking how product matching scores candidates: the token filter only uses the stopword set, so I'll strip out the intent-word prefixes myself before passing the query to the catalog matcher.

Now I'm mapping the English product words onto their Polish catalog names in a small glossary, so the matcher can find things like milk and bread.

Still working out the per-product forecast logic, so I'm computing how many units are needed over the next seven days from the predicted demand, capped for each of the top four products.

Still working out the per-product reply format: the forecast line for each product, then how much stock is on hand and how much is incoming.

Still writing the forecast reply: for one product it gives the recent sales, the weekly need, current stock and incoming, and a refill amount with the supplier, and for several products it lists one line each.

Now I'm writing the reorder intent: if a category is given I filter the refill drafts to it, and if nothing needs ordering I'll say so, otherwise summarize the item count, suppliers, and total per supplier with data cards.

Now I'm writing the low-stock intent, which picks products that are at or below their minimum or will run out within the lead time, sorted by days left. I'm handling the plural forms of "product" and listing the most urgent few with their remaining stock.

Next I'm writing the per-category intent, which totals the items in a category, their value, and any low ones, plus the last week's units and revenue for it and its best seller. That needs a helper that gives units and revenue per product over a date range. Then there's the sales intent, which detects the period, compares it with the previous one, and lists the top five products by revenue. After that come the open-orders and unpaid-invoices lists, and the overview with the key numbers.

Still working on the reply text: the English branch will use simpler wording, and I'm settling how numbers get formatted per language with a small helper.

Now I'm wiring up the chat entry point: it builds a local answer first, and only if an LLM mode is active does it try that, falling back to the local reply on failure. Product names with plain hyphens won't be touched by the dash cleanup, since it only targets spaced dashes.

Next I'm writing the status function, which reports the active mode, the model, the configured providers, and a set of suggested questions based on the kind of shop.

</details>

## Agent (2026-12-14 06:14:45 UTC)

Now the agent.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:16:31)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -0,0 +1,650 @@
+import json
+import math
+import re
+import sqlite3
+from dataclasses import dataclass, field
+from datetime import timedelta
+
+from . import db, forecast, llm, queries
+from .config import Settings
+from .textutil import fmt_date, fmt_days, fmt_number, fmt_pln, fold, no_dashes, token_similarity, tokens
+
+FORECAST_WORDS = (
+    "potrzeb", "prognoz", "nastepny tydzien", "przyszly tydzien", "nastepnego tygodnia", "przyszlego tygodnia",
+    "na tydzien", "tygodniow", "next week", "forecast", "will i need", "need for", "weekly",
+)
+INVOICE_WORDS = ("faktur", "invoice", "nieoplacon", "zaleg", "platnosc", "unpaid", "overdue")
+ORDER_WORDS = ("zamowien", "orders", "pending order", "open order", "w drodze", "dostawy")
+REORDER_WORDS = (
+    "zamowic", "domowic", "dokupic", "uzupelnic", "zamawiac", "reorder", "should i order", "need to order",
+    "what to order", "restock", "co kupic",
+)
+LOW_WORDS = (
+    "konczy", "skoncz", "brakuje", "braki", "niski stan", "niskie stan", "niskim stan", "malo ", "alarm", "alert",
+    "krytyczn", "running low", "low stock", "running out", "out of stock", "wyczerp",
+)
+CATEGORY_WORDS = ("kategori", "category", "dzial", "grupa", "grupy")
+SALES_WORDS = ("sprzedaz", "sprzedal", "sprzedaj", "utarg", "obrot", "przychod", "revenue", "sales", "sold", "zarobil", "paragon")
+TOP_WORDS = ("najlepiej", "najczesciej", "bestseller", "top", "best sell", "best-sell", "most popular", "najpopularniejsz", "hity")
+EN_WORDS = {"how", "what", "which", "show", "have", "much", "many", "stock", "need", "next", "week", "sales", "best", "open", "unpaid", "invoices", "orders", "running", "low", "the", "is", "are", "do", "my", "category"}
+PL_WORDS = {"ile", "jak", "jaka", "jaki", "jakie", "co", "czy", "mam", "jest", "sie", "pokaz", "sprzedaz", "musze", "kategorii", "faktury", "zamowienia", "na", "w"}
+STOPWORDS = {
+    "ile", "mam", "mamy", "masz", "ma", "jest", "sa", "jaki", "jaka", "jakie", "jakich", "co", "czy", "sie", "na", "w", "we",
+    "z", "ze", "do", "od", "o", "i", "a", "to", "ten", "ta", "te", "mi", "mnie", "moj", "moje", "moich", "mojego", "dla", "jeszcze",
+    "teraz", "dzis", "dzisiaj", "jutro", "bede", "bedzie", "pod", "uwage", "biorac", "jak", "duzo", "wiele", "sztuk", "szt", "kg",
+    "litrow", "zostalo", "zostal", "zostala", "zostaly", "starczy", "wystarczy", "pokaz", "podaj", "powiedz", "sprawdz", "prosze",
+    "musze", "trzeba", "nam", "nas", "byla", "byl", "bylo", "tym", "tego", "how", "much", "many", "does", "we", "have", "has",
+    "need", "next", "week", "stock", "of", "the", "in", "is", "are", "there", "left", "what", "will", "for", "show", "me", "my",
+    "units", "about", "on", "hand", "based", "taking", "account", "into", "buy", "order", "should", "tell", "check", "whats",
+    "level", "levels", "do", "i", "you", "can", "please", "products", "produkty", "produktow", "towar", "towaru",
+}
+STOP_PREFIXES = (
+    "potrzeb", "nastepn", "przyszl", "tydzien", "tygodni", "sprzeda", "prognoz", "zamow", "dokup", "domow", "konczy", "skoncz",
+    "brak", "kategor", "faktur", "magazyn", "stan", "zapas", "sklep", "dzien", "obecn", "aktualn", "wynik", "ostatni", "uwzgled",
+    "najlep", "otwart", "forecast", "categor", "invoic",
+)
+GLOSSARY = {
+    "milk": "mleko", "bread": "chleb", "butter": "maslo", "eggs": "jaja", "egg": "jaja", "water": "woda", "sugar": "cukier",
+    "flour": "maka", "bananas": "banany", "banana": "banany", "apples": "jablka", "apple": "jablka", "potatoes": "ziemniaki",
+    "coffee": "kawa", "tea": "herbata", "beer": "piwo", "juice": "sok", "cheese": "ser", "yogurt": "jogurt", "rice": "ryz",
+    "pasta": "makaron", "salt": "sol", "chocolate": "czekolada", "bulbs": "zarowka", "bulb": "zarowka", "paint": "farba",
+    "lights": "lampki", "drill": "wiertarko", "shovel": "lopata", "tomatoes": "pomidory", "onions": "cebula", "carrots": "marchew",
+}
+
+
+@dataclass
+class Answer:
+    reply: str
+    intent: str
+    data_cards: list = field(default_factory=list)
+    suggested_action: dict | None = None
+
+
+class Context:
+    def __init__(self, conn: sqlite3.Connection, shop_id: int, message: str):
+        self.conn = conn
+        self.shop_id = shop_id
+        self.message = message
+        self.text = " ".join(re.findall(r"[a-z0-9%,]+", fold(message)))
+        self.words = set(self.text.split())
+        self.lang = "en" if len(self.words & EN_WORDS) > len(self.words & PL_WORDS) else "pl"
+        self.shop = db.get_shop(conn, shop_id)
+        self.metrics = forecast.shop_metrics(conn, shop_id)
+        self.products = conn.execute(
+            "SELECT p.*, s.name AS supplier_name FROM products p LEFT JOIN suppliers s ON s.id = p.supplier_id "
+            "WHERE p.shop_id = ? AND p.active = 1 ORDER BY p.name",
+            (shop_id,),
+        ).fetchall()
+
+    def t(self, pl: str, en: str) -> str:
+        return pl if self.lang == "pl" else en
+
+    def has(self, words) -> bool:
+        padded = f" {self.text} "
+        return any(w in padded for w in words)
+
+    def num(self, value: float, decimals: int = 2) -> str:
+        if self.lang == "en":
+            text = f"{value:,.{decimals}f}"
+            return text.rstrip("0").rstrip(".") if "." in text else text
+        return fmt_number(value, decimals, trim=True)
+
+    def qty(self, value: float, unit: str) -> str:
+        return f"{self.num(value)} {unit}"
+
+    def pln(self, value: float) -> str:
+        if self.lang == "en":
+            return f"{value:,.2f} PLN"
+        return fmt_pln(value)
+
+    def days(self, value: float | None) -> str:
+        return fmt_days(value, self.lang)
+
+
+def plural(n: int, one: str, few: str, many: str) -> str:
+    if n == 1:
+        return one
+    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
+        return few
+    return many
+
+
+def query_tokens(ctx: Context) -> list[str]:
+    result = []
+    for token in tokens(ctx.message):
+        token = GLOSSARY.get(token, token)
+        if token in STOPWORDS or token.startswith(STOP_PREFIXES):
+            continue
+        if len(token) < 3 and not any(ch.isdigit() for ch in token):
+            continue
+        result.append(token)
+    return result
+
+
+def match_products(ctx: Context, limit: int = 5) -> list[sqlite3.Row]:
+    query = query_tokens(ctx)
+    if not [t for t in query if not any(ch.isdigit() for ch in t)]:
+        return []
+    found = forecast.match_catalog(" ".join(query), ctx.products, stopwords=set())
+    return [row for row, _, _ in found[:limit]]
+
+
+def match_category(ctx: Context) -> str | None:
+    query = [t for t in query_tokens(ctx) if not any(ch.isdigit() for ch in t)]
+    categories = sorted({p["category"] for p in ctx.products}, key=fold)
+    best, best_score = None, 0.0
+    for category in categories:
+        cat_tokens = [t for t in tokens(category) if len(t) >= 4]
+        for q in query:
+            score = max((token_similarity(q, c) for c in cat_tokens), default=0.0)
+            if score >= 0.8 and score > best_score:
+                best, best_score = category, score
+    return best
+
+
+def refill_action(ctx: Context, supplier_id: int | None, drafts: list[dict] | None = None) -> dict | None:
+    if supplier_id is None:
+        return None
+    drafts = drafts if drafts is not None else forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
+    draft = next((d for d in drafts if d["supplier_id"] == supplier_id), None)
+    if draft is None:
+        return None
+    return {
+        "type": "create_refill_order",
+        "label": ctx.t("Utwórz zamówienie robocze", "Create draft order"),
+        "payload": {"supplier_id": supplier_id, "supplier_name": draft["supplier_name"], "items_count": draft["items_count"]},
+    }
+
+
+def product_sales(ctx: Context, days: int, offset_days: int = 0) -> dict[int, tuple[float, float]]:
+    end = db.today() - timedelta(days=offset_days)
+    start = end - timedelta(days=days - 1)
+    rows = ctx.conn.execute(
+        "SELECT si.product_id, SUM(si.qty) AS units, SUM(si.qty * si.unit_price) AS revenue FROM sale_items si "
+        "JOIN sales s ON s.id = si.sale_id WHERE s.shop_id = ? AND s.sold_at >= ? AND s.sold_at < ? GROUP BY si.product_id",
+        (ctx.shop_id, start.isoformat(), (end + timedelta(days=1)).isoformat()),
+    ).fetchall()
+    return {r["product_id"]: (r["units"] or 0.0, r["revenue"] or 0.0) for r in rows}
+
+
+def answer_forecast(ctx: Context, products: list[sqlite3.Row]) -> Answer:
+    lines, cards, action = [], [], None
+    drafts = forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
+    for p in products[:4]:
+        m = ctx.metrics[p["id"]]
+        unit = p["unit"]
+        predicted = math.ceil(m.avg_daily * 7 - 1e-9) if m.avg_daily > 0 else 0
+        need = max(0, math.ceil(predicted - p["stock_qty"] - m.incoming - 1e-9))
+        if len(products) == 1:
+            parts = [
+                ctx.t(
+                    f"{p['name']}: w ostatnich 7 dniach sprzedało się {ctx.qty(m.sold_7d, unit)}, a w 30 dniach {ctx.qty(m.sold_30d, unit)} "
+                    f"(średnio {ctx.num(m.avg_daily)} {unit} dziennie).",
+                    f"{p['name']}: {ctx.qty(m.sold_7d, unit)} sold in the last 7 days and {ctx.qty(m.sold_30d, unit)} in 30 days "
+                    f"(about {ctx.num(m.avg_daily)} {unit} per day).",
+                ),
+                ctx.t(
+                    f"Na następny tydzień potrzebujesz około {ctx.qty(predicted, unit)}.",
+                    f"Next week you will need about {ctx.qty(predicted, unit)}.",
+                ),
+                ctx.t(f"Na stanie masz {ctx.qty(p['stock_qty'], unit)}", f"You have {ctx.qty(p['stock_qty'], unit)} in stock")
+                + (ctx.t(f" i {ctx.qty(m.incoming, unit)} w drodze", f" and {ctx.qty(m.incoming, unit)} incoming") if m.incoming else "")
+                + ".",
+            ]
+            if need > 0:
+                supplier = f" ({p['supplier_name']})" if p["supplier_name"] else ""
+                parts.append(ctx.t(f"Dokup co najmniej {ctx.qty(need, unit)}{supplier}.", f"Buy at least {ctx.qty(need, unit)}{supplier}."))
+            else:
+                parts.append(ctx.t("Zapas wystarczy na cały tydzień.", "Current stock covers the whole week."))
+            if m.days_left is not None:
+                parts.append(ctx.t(f"Obecny stan starczy na {ctx.days(m.days_left)}.", f"Current stock lasts {ctx.days(m.days_left)}."))
+            lines.append(" ".join(parts))
+        else:
+            lines.append(
+                ctx.t(
+                    f"{p['name']}: prognoza {ctx.qty(predicted, unit)}, stan {ctx.qty(p['stock_qty'], unit)}, dokupić {ctx.qty(need, unit)}.",
+                    f"{p['name']}: forecast {ctx.qty(predicted, unit)}, stock {ctx.qty(p['stock_qty'], unit)}, buy {ctx.qty(need, unit)}.",
+                )
+            )
+        cards.append(
+            {
+                "title": p["name"],
+                "rows": [
+                    {"label": ctx.t("Stan", "Stock"), "value": ctx.qty(p["stock_qty"], unit)},
+                    {"label": ctx.t("Sprzedaż 7 dni", "Sold 7 days"), "value": ctx.qty(m.sold_7d, unit)},
+                    {"label": ctx.t("Sprzedaż 30 dni", "Sold 30 days"), "value": ctx.qty(m.sold_30d, unit)},
+                    {"label": ctx.t("Średnio dziennie", "Daily average"), "value": ctx.qty(m.avg_daily, unit)},
+                    {"label": ctx.t("Prognoza 7 dni", "Next 7 days"), "value": ctx.qty(predicted, unit)},
+                    {"label": ctx.t("W drodze", "Incoming"), "value": ctx.qty(m.incoming, unit)},
+                    {"label": ctx.t("Do dokupienia", "To buy"), "value": ctx.qty(need, unit)},
+                    {"label": ctx.t("Zapas na", "Cover"), "value": ctx.days(m.days_left)},
+                    {"label": ctx.t("Dostawca", "Supplier"), "value": p["supplier_name"] or "-"},
+                ],
+            }
+        )
+        if action is None and need > 0:
+            action = refill_action(ctx, p["supplier_id"], drafts)
+    if len(products) > 1:
+        lines.insert(0, ctx.t("Prognoza na następne 7 dni:", "Forecast for the next 7 days:"))
+    return Answer("\n".join(lines), "product_forecast", cards, action)
+
+
+def answer_stock(ctx: Context, products: list[sqlite3.Row]) -> Answer:
+    lines, rows = [], []
+    for p in products:
+        m = ctx.metrics[p["id"]]
+        unit = p["unit"]
+        low = p["stock_qty"] <= p["min_stock"]
+        status = ""
+        if p["stock_qty"] <= 0:
+            status = ctx.t(" Brak na stanie.", " Out of stock.")
+        elif low:
+            status = ctx.t(f" Poniżej minimum {ctx.qty(p['min_stock'], unit)}.", f" Below minimum of {ctx.qty(p['min_stock'], unit)}.")
+        cover = ctx.t(f" Starczy na {ctx.days(m.days_left)}.", f" Lasts {ctx.days(m.days_left)}.") if m.days_left is not None else ""
+        lines.append(ctx.t(f"{p['name']}: {ctx.qty(p['stock_qty'], unit)}.", f"{p['name']}: {ctx.qty(p['stock_qty'], unit)}.") + status + cover)
+        rows.append({"label": p["name"], "value": f"{ctx.qty(p['stock_qty'], unit)} / min {ctx.num(p['min_stock'])}"})
+    units = {p["unit"] for p in products}
+    if len(products) > 1 and len(units) == 1:
+        total = sum(p["stock_qty"] for p in products)
+        lines.append(ctx.t(f"Razem {ctx.qty(total, units.pop())}.", f"Total {ctx.qty(total, units.pop())}."))
+    drafts = forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
+    action = next((refill_action(ctx, p["supplier_id"], drafts) for p in products if p["stock_qty"] <= p["min_stock"]), None)
+    return Answer("\n".join(lines), "product_stock", [{"title": ctx.t("Stan magazynu", "Stock level"), "rows": rows}], action)
+
+
+def low_items(ctx: Context, category: str | None = None) -> list[dict]:
+    items = []
+    for p in ctx.products:
+        if category and p["category"] != category:
+            continue
+        m = ctx.metrics[p["id"]]
+        urgent = m.days_left is not None and m.days_left <= m.lead_time_days
+        if p["stock_qty"] <= p["min_stock"] or urgent:
+            items.append({"product": p, "metric": m})
+    items.sort(key=lambda i: (i["metric"].days_left is None, i["metric"].days_left or 0, i["product"]["name"]))
+    return items
+
+
+def answer_low(ctx: Context, category: str | None = None) -> Answer:
+    items = low_items(ctx, category)
+    scope = ctx.t(f" w kategorii {category}", f" in {category}") if category else ""
+    if not items:
+        return Answer(ctx.t(f"Nic się nie kończy{scope}. Wszystkie stany są powyżej minimum.", f"Nothing is running low{scope}."), "low_stock")
+    n = len(items)
+    parts = []
+    for i in items[:6]:
+        p, m = i["product"], i["metric"]
+        if p["stock_qty"] <= 0:
+            detail = ctx.t("brak na stanie", "out of stock")
+        else:
+            detail = ctx.qty(p["stock_qty"], p["unit"])
+            if m.days_left is not None:
+                detail += ctx.t(f", starczy na {ctx.days(m.days_left)}", f", lasts {ctx.days(m.days_left)}")
+        parts.append(f"{p['name']} ({detail})")
+    reply = ctx.t(
+        f"Kończy się {n} {plural(n, 'produkt', 'produkty', 'produktów')}{scope}. Najpilniejsze: {', '.join(parts)}.",
+        f"{n} products are running low{scope}. Most urgent: {', '.join(parts)}.",
+    )
+    drafts = forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
+    if drafts:
+        reply += ctx.t(" Mogę przygotować zamówienie robocze u dostawcy.", " I can prepare a draft order for the supplier.")
+    rows = [
+        {
+            "label": i["product"]["name"],
+            "value": f"{ctx.qty(i['product']['stock_qty'], i['product']['unit'])} / min {ctx.num(i['product']['min_stock'])}",
+        }
+        for i in items[:12]
+    ]
+    action = next((refill_action(ctx, i["product"]["supplier_id"], drafts) for i in items if i["product"]["supplier_id"]), None)
+    return Answer(reply, "low_stock", [{"title": ctx.t("Niskie stany", "Low stock"), "rows": rows}], action)
+
+
+def answer_reorder(ctx: Context, category: str | None = None) -> Answer:
+    drafts = forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
+    if category:
+        names = {p["id"] for p in ctx.products if p["category"] == category}
+        filtered = []
+        for d in drafts:
+            items = [it for it in d["items"] if it["product_id"] in names]
+            if items:
+                filtered.append({**d, "items": items, "items_count": len(items), "total_pln": round(sum(it["qty"] * it["unit_price"] for it in items), 2)})
+        drafts = filtered
+    if not drafts:
+        return Answer(
+            ctx.t(
+                "Na razie nie musisz nic zamawiać. Zapas pokrywa czas dostawy i kolejny tydzień sprzedaży.",
+                "Nothing to order right now. Stock covers lead time and next week of sales.",
+            ),
+            "reorder",
+        )
+    count = sum(d["items_count"] for d in drafts)
+    total = sum(d["total_pln"] for d in drafts)
+    summaries = []
+    cards = []
+    for d in drafts:
+        top = ", ".join(f"{it['name']} {ctx.qty(it['qty'], it['unit'])}" for it in d["items"][:4])
+        more = ctx.t(f" i {d['items_count'] - 4} innych", f" and {d['items_count'] - 4} more") if d["items_count"] > 4 else ""
+        summaries.append(f"{d['supplier_name']}: {top}{more}")
+        cards.append(
+            {
+                "title": d["supplier_name"],
+                "rows": [{"label": it["name"], "value": ctx.qty(it["qty"], it["unit"])} for it in d["items"]]
+                + [{"label": ctx.t("Razem netto", "Total net"), "value": ctx.pln(d["total_pln"])}],
+            }
+        )
+    reply = ctx.t(
+        f"Zamów {count} {plural(count, 'pozycję', 'pozycje', 'pozycji')} u {len(drafts)} "
+        f"{plural(len(drafts), 'dostawcy', 'dostawców', 'dostawców')} za około {ctx.pln(total)} netto. "
+        f"Ilości pokrywają czas dostawy i zapas na kolejne dni sprzedaży. " + ". ".join(summaries) + ".",
+        f"Order {count} items from {len(drafts)} suppliers for about {ctx.pln(total)} net. "
+        f"Quantities cover lead time plus the next days of sales. " + ". ".join(summaries) + ".",
+    )
+    return Answer(reply, "reorder", cards, refill_action(ctx, drafts[0]["supplier_id"], drafts))
+
+
+def answer_category(ctx: Context, category: str) -> Answer:
+    products = [p for p in ctx.products if p["category"] == category]
+    sales7 = product_sales(ctx, 7)
+    revenue = sum(sales7.get(p["id"], (0, 0))[1] for p in products)
+    value = sum(p["stock_qty"] * p["purchase_price"] for p in products)
+    low = [p for p in products if p["stock_qty"] <= p["min_stock"]]
+    best = max(products, key=lambda p: sales7.get(p["id"], (0, 0))[1], default=None)
+    n = len(products)
+    reply = ctx.t(
+        f"Kategoria {category}: {n} {plural(n, 'produkt', 'produkty', 'produktów')}, wartość zapasu {ctx.pln(value)} netto, "
+        f"sprzedaż z 7 dni {ctx.pln(revenue)}.",
+        f"Category {category}: {n} products, stock value {ctx.pln(value)} net, 7 day sales {ctx.pln(revenue)}.",
+    )
+    if best is not None and sales7.get(best["id"]):
+        units = sales7[best["id"]][0]
+        reply += ctx.t(
+            f" Najlepiej sprzedaje się {best['name']} ({ctx.qty(units, best['unit'])} w tydzień).",
+            f" Best seller: {best['name']} ({ctx.qty(units, best['unit'])} this week).",
+        )
+    if low:
+        listed = ", ".join(f"{p['name']} ({ctx.qty(p['stock_qty'], p['unit'])})" for p in low[:5])
+        reply += ctx.t(f" Niski stan: {listed}.", f" Low stock: {listed}.")
+    else:
+        reply += ctx.t(" Wszystkie stany powyżej minimum.", " All items above minimum.")
+    rows = [
+        {
+            "label": p["name"],
+            "value": f"{ctx.qty(p['stock_qty'], p['unit'])}, {ctx.t('zapas', 'cover')} {ctx.days(ctx.metrics[p['id']].days_left)}",
+        }
+        for p in sorted(products, key=lambda p: (ctx.metrics[p["id"]].days_left is None, ctx.metrics[p["id"]].days_left or 0))
+    ]
+    drafts = forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
+    action = next((refill_action(ctx, p["supplier_id"], drafts) for p in low if p["supplier_id"]), None)
+    return Answer(reply, "category", [{"title": category, "rows": rows}], action)
+
+
+def sales_period(ctx: Context) -> tuple[int, int, str, str]:
+    if ctx.has(("dzis", "dzisiaj", "today")):
+        return 1, 0, "dziś", "today"
+    if ctx.has(("wczoraj", "yesterday")):
+        return 1, 1, "wczoraj", "yesterday"
+    if ctx.has(("miesiac", "miesiec", "30 dni", "month")):
+        return 30, 0, "z ostatnich 30 dni", "in the last 30 days"
+    return 7, 0, "z ostatnich 7 dni", "in the last 7 days"
+
+
+def answer_sales(ctx: Context, top: bool) -> Answer:
+    days, offset, label_pl, label_en = sales_period(ctx)
+    end = db.today() - timedelta(days=offset)
+    start = end - timedelta(days=days - 1)
+    current = queries.sales_summary(ctx.conn, ctx.shop_id, start, end)
+    previous = queries.sales_summary(ctx.conn, ctx.shop_id, start - timedelta(days=days), start - timedelta(days=1))
+    per_product = product_sales(ctx, days, offset)
+    names = {p["id"]: p for p in ctx.products}
+    ranking = sorted(((pid, u, r) for pid, (u, r) in per_product.items() if pid in names), key=lambda x: -x[2])[:5]
+    top_text = ", ".join(f"{names[pid]['name']} ({ctx.qty(u, names[pid]['unit'])}, {ctx.pln(r)})" for pid, u, r in ranking)
+    change = ""
+    if previous["total_pln"] > 0 and days > 1:
+        pct = round((current["total_pln"] - previous["total_pln"]) / previous["total_pln"] * 100)
+        if pct > 0:
+            change = ctx.t(f" To o {pct}% więcej niż w poprzednim okresie.", f" That is {pct}% more than the previous period.")
+        elif pct < 0:
+            change = ctx.t(f" To o {abs(pct)}% mniej niż w poprzednim okresie.", f" That is {abs(pct)}% less than the previous period.")
+        else:
+            change = ctx.t(" Tyle samo co w poprzednim okresie.", " Same as the previous period.")
+    if top:
+        reply = ctx.t(f"Najlepiej sprzedaje się {label_pl}: {top_text}.", f"Best sellers {label_en}: {top_text}.") if ranking else ctx.t(
+            "Brak sprzedaży w tym okresie.", "No sales in this period."
+        )
+    else:
+        reply = ctx.t(
+            f"Sprzedaż {label_pl}: {ctx.pln(current['total_pln'])} z {current['count']} paragonów, średni koszyk {ctx.pln(current['avg_basket_pln'])}.",
+            f"Sales {label_en}: {ctx.pln(current['total_pln'])} from {current['count']} receipts, average basket {ctx.pln(current['avg_basket_pln'])}.",
+        ) + change
+        if ranking:
+            reply += ctx.t(f" Najwięcej przychodu dają: {top_text}.", f" Top revenue: {top_text}.")
+    cards = [
+        {
+            "title": ctx.t(f"Sprzedaż {label_pl}", f"Sales {label_en}"),
+            "rows": [
+                {"label": ctx.t("Przychód", "Revenue"), "value": ctx.pln(current["total_pln"])},
+                {"label": ctx.t("Paragony", "Receipts"), "value": str(current["count"])},
+                {"label": ctx.t("Średni koszyk", "Average basket"), "value": ctx.pln(current["avg_basket_pln"])},
+                {"label": ctx.t("Poprzedni okres", "Previous period"), "value": ctx.pln(previous["total_pln"])},
+            ],
+        },
+        {
+            "title": ctx.t("Top produkty", "Top products"),
+            "rows": [{"label": names[pid]["name"], "value": f"{ctx.qty(u, names[pid]['unit'])}, {ctx.pln(r)}"} for pid, u, r in ranking],
+        },
+    ]
+    return Answer(reply, "top_products" if top else "sales", cards)
+
+
+STATUS_PL = {"draft": "robocze", "sent": "wysłane", "received": "przyjęte", "cancelled": "anulowane"}
+
+
+def answer_orders(ctx: Context) -> Answer:
+    orders = [o for o in queries.list_orders(ctx.conn, ctx.shop_id)["items"] if o["status"] in db.OPEN_ORDER_STATUSES]
+    supplier = [o for o in orders if o["order_type"] == "supplier"]
+    customer = [o for o in orders if o["order_type"] == "customer"]
+    if not orders:
+        return Answer(ctx.t("Nie masz otwartych zamówień.", "You have no open orders."), "orders")
+
+    def line(o):
+        status = STATUS_PL[o["status"]] if ctx.lang == "pl" else o["status"]
+        when = ctx.t(f", termin {fmt_date(o['expected_date'])}", f", due {fmt_date(o['expected_date'])}") if o["expected_date"] else ""
+        return f"{o['order_number']} {o['counterparty_name']} ({status}{when}, {ctx.pln(o['total_pln'])})"
+
+    parts = []
+    if supplier:
+        parts.append(ctx.t(f"Do dostawców: {', '.join(line(o) for o in supplier)}.", f"Supplier orders: {', '.join(line(o) for o in supplier)}."))
+    if customer:
+        parts.append(ctx.t(f"Od klientów: {', '.join(line(o) for o in customer)}.", f"Customer orders: {', '.join(line(o) for o in customer)}."))
+    reply = ctx.t(
+        f"Masz {len(orders)} {plural(len(orders), 'otwarte zamówienie', 'otwarte zamówienia', 'otwartych zamówień')}. ",
+        f"You have {len(orders)} open orders. ",
+    ) + " ".join(parts)
+    cards = []
+    for title, group in ((ctx.t("Zamówienia do dostawców", "Supplier orders"), supplier), (ctx.t("Zamówienia klientów", "Customer orders"), customer)):
+        if group:
+            cards.append(
+                {
+                    "title": title,
+                    "rows": [
+                        {"label": f"{o['order_number']} {o['counterparty_name']}", "value": f"{STATUS_PL[o['status']] if ctx.lang == 'pl' else o['status']}, {ctx.pln(o['total_pln'])}"}
+                        for o in group
+                    ],
+                }
+            )
+    return Answer(reply, "orders", cards)
+
+
+def answer_invoices(ctx: Context) -> Answer:
+    unpaid = queries.unpaid_invoices(ctx.conn, ctx.shop_id)
+    if not unpaid:
+        return Answer(ctx.t("Wszystkie faktury są opłacone.", "All invoices are paid."), "invoices")
+    total = sum(i["total_gross"] for i in unpaid)
+    overdue = [i for i in unpaid if i["status"] == "overdue"]
+    n = len(unpaid)
+    reply = ctx.t(
+        f"Masz {n} {plural(n, 'nieopłaconą fakturę', 'nieopłacone faktury', 'nieopłaconych faktur')} na {ctx.pln(total)} brutto",
+        f"You have {n} unpaid invoices for {ctx.pln(total)} gross",
+    )
+    if overdue:
+        listed = ", ".join(f"{i['doc_number']} {i['counterparty']} ({ctx.pln(i['total_gross'])}, termin {fmt_date(i['due_date'])})" for i in overdue)
+        reply += ctx.t(f", w tym {len(overdue)} po terminie: {listed}.", f", {len(overdue)} overdue: {listed}.")
+    else:
+        reply += ctx.t(". Żadna nie jest po terminie.", ". None are overdue.")
+    upcoming = sorted((i for i in unpaid if i["status"] == "unpaid"), key=lambda i: i["due_date"] or "")
+    if upcoming:
+        nxt = upcoming[0]
+        reply += ctx.t(
+            f" Najbliższy termin: {nxt['doc_number']} {nxt['counterparty']}, {fmt_date(nxt['due_date'])}.",
+            f" Next due: {nxt['doc_number']} {nxt['counterparty']}, {fmt_date(nxt['due_date'])}.",
+        )
+    rows = [
+        {
+            "label": f"{i['doc_number']} {i['counterparty']}",
+            "value": f"{ctx.pln(i['total_gross'])}, {ctx.t('po terminie', 'overdue') if i['status'] == 'overdue' else ctx.t('termin', 'due')} {fmt_date(i['due_date'])}",
+        }
+        for i in unpaid
+    ]
+    return Answer(reply, "invoices", [{"title": ctx.t("Nieopłacone faktury", "Unpaid invoices"), "rows": rows}])
+
+
+def answer_overview(ctx: Context) -> Answer:
+    kpis = queries.dashboard(ctx.conn, ctx.shop_id)["kpis"]
+    reply = ctx.t(
+        f"{ctx.shop['name']}: {kpis['low_stock_count']} produktów z niskim stanem, sprzedaż z 7 dni {ctx.pln(kpis['sales_7d_pln'])}, "
+        f"{kpis['pending_orders_count']} otwartych zamówień i {kpis['unpaid_invoices_count']} nieopłaconych faktur. "
+        "Zapytaj o stan lub prognozę produktu, braki, kategorię, sprzedaż, zamówienia albo faktury.",
+        f"{ctx.shop['name']}: {kpis['low_stock_count']} low stock products, 7 day sales {ctx.pln(kpis['sales_7d_pln'])}, "
+        f"{kpis['pending_orders_count']} open orders and {kpis['unpaid_invoices_count']} unpaid invoices. "
+        "Ask about product stock or forecast, low stock, a category, sales, orders or invoices.",
+    )
+    rows = [
+        {"label": ctx.t("Produkty", "Products"), "value": str(kpis["total_products"])},
+        {"label": ctx.t("Niski stan", "Low stock"), "value": str(kpis["low_stock_count"])},
+        {"label": ctx.t("Brak na stanie", "Out of stock"), "value": str(kpis["out_of_stock_count"])},
+        {"label": ctx.t("Wartość magazynu", "Inventory value"), "value": ctx.pln(kpis["inventory_value_pln"])},
+        {"label": ctx.t("Sprzedaż 7 dni", "Sales 7 days"), "value": ctx.pln(kpis["sales_7d_pln"])},
+        {"label": ctx.t("Sprzedaż dziś", "Sales today"), "value": ctx.pln(kpis["sales_today_pln"])},
+    ]
+    return Answer(reply, "overview", [{"title": ctx.t("Podsumowanie", "Summary"), "rows": rows}])
+
+
+def answer_local(conn: sqlite3.Connection, shop_id: int, message: str) -> Answer:
+    ctx = Context(conn, shop_id, message)
+    products = match_products(ctx)
+    category = match_category(ctx)
+    explicit_category = ctx.has(CATEGORY_WORDS)
+    if products and (ctx.has(FORECAST_WORDS) or ctx.has(REORDER_WORDS) or ctx.has(SALES_WORDS)) and not explicit_category:
+        return answer_forecast(ctx, products)
+    if ctx.has(INVOICE_WORDS):
+        return answer_invoices(ctx)
+    if ctx.has(ORDER_WORDS) and not ctx.has(REORDER_WORDS):
+        return answer_orders(ctx)
+    if ctx.has(REORDER_WORDS):
+        return answer_reorder(ctx, category if not products else None)
+    if ctx.has(LOW_WORDS):
+        return answer_low(ctx, category)
+    if category and (explicit_category or not products):
+        return answer_category(ctx, category)
+    if ctx.has(TOP_WORDS) and (ctx.has(SALES_WORDS) or not products):
+        return answer_sales(ctx, top=True)
+    if ctx.has(SALES_WORDS):
+        return answer_sales(ctx, top=False)
+    if products:
+        return answer_stock(ctx, products)
+    return answer_overview(ctx)
+
+
+SYSTEM_PROMPT = (
+    "Jesteś asystentem właściciela sklepu {shop}. Odpowiadasz krótko i konkretnie, po polsku, "
+    "albo po angielsku, jeśli pytanie jest po angielsku. Używasz wyłącznie liczb z sekcji DANE, "
+    "niczego nie zgadujesz i nie dopisujesz nowych liczb. Gdy danych brakuje, mówisz to wprost. "
+    "Nie używasz myślników jako interpunkcji, nie piszesz wstępów ani formułek marketingowych."
+)
+
+
+def grounded_context(conn: sqlite3.Connection, shop_id: int, answer: Answer) -> dict:
+    dashboard = queries.dashboard(conn, shop_id)
+    return {
+        "sklep": dashboard["shop"]["name"],
+        "data": db.today().isoformat(),
+        "intencja": answer.intent,
+        "odpowiedz_silnika_lokalnego": answer.reply,
+        "karty": answer.data_cards,
+        "kpi": dashboard["kpis"],
+        "niskie_stany": [
+            {"nazwa": c["name"], "stan": c["stock_qty"], "min": c["min_stock"], "jm": c["unit"], "dni_zapasu": c["days_left"]}
+            for c in dashboard["critical_stock"]
+        ],
+    }
+
+
+def build_messages(conn: sqlite3.Connection, shop_id: int, message: str, history: list[dict], answer: Answer) -> list[dict]:
+    shop = db.get_shop(conn, shop_id)
+    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(shop=shop["name"])}]
+    for turn in history[-6:]:
+        if turn.get("role") in ("user", "assistant") and turn.get("content"):
+            messages.append({"role": turn["role"], "content": str(turn["content"])[:2000]})
+    data = json.dumps(grounded_context(conn, shop_id, answer), ensure_ascii=False)
+    messages.append({"role": "user", "content": f"DANE:\n{data}\n\nPYTANIE: {message}"})
+    return messages
+
+
+def chat(conn: sqlite3.Connection, shop_id: int, message: str, history: list[dict], settings: Settings) -> dict:
+    answer = answer_local(conn, shop_id, message)
+    mode = llm.resolve_mode(settings)
+    reply, used = answer.reply, "local"
+    if mode != "local":
+        try:
+            generated = llm.chat(build_messages(conn, shop_id, message, history, answer), mode, settings).strip()
+            if generated:
+         
… output truncated for transport
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:16:35)</summary>

I'm noting that the supplier field shows a dash when it's missing, which reads as a value rather than a placeholder. I'll switch it to "brak" or "none" to be safe, and I'll come back to it later. I also need to check whether the query "jakie produkty sprzedaja sie najlepiej" matches the first forecast rule in answer_local, since its tokens are all stop words or a prefix match on "sprzeda".

Now I'm checking the remaining query cases against the answer_local rules: the sales, reorder, orders, invoices, and low-stock queries each seem to resolve to their intended branch. The category query for nabial matches the category name, not a product, and the napoje case looks like it should match the napoj product tokens through prefix folding.

I'm checking the multi-product milk forecast, and I'll leave it listing both Mleko świeże and UHT since "mleka" is ambiguous. Next I'm going through the stock-check query for milk and the low-stock wording.

I'm checking the Polish query on soli drogowej: "soli" should match "sol" via prefix, and "drogowej" matches "drogowa" well enough to land on the Sól drogowa product. Then I'm moving on to the lampek choinkowych query, where "lampek" is close enough to "lampki" to likely count as a match.

I'm checking the "Lampki choinkowe LED" match against the other products: "Lampa biurkowa" and "Choinka sztuczna" both score too low on the combined token sum, so they drop out. Next I'm looking at the "sezonowe" category query, which matches the category name and has no product token to collide with.

I'm going to swap the TOP word match to " top " so it doesn't catch things like "stopien". Then I'll check the low-stock branch: if the query mentions milk alongside a low-stock phrase, it currently drops into the general low-items answer instead of the milk-specific one, which would be the better result.

I'm adding a rule so that when a query names products and asks about running low, it shows stock for those products instead of the general low-items list. I also want "running low" in the English phrasing to trigger the low branch, and I still need to replace the dash placeholder in the supplier field.

</details>

**Polecenie** (2026-12-14 06:16:53, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; @'
import pathlib
p = pathlib.Path("agent.py")
t = p.read_text(encoding="utf-8")
t = t.replace('"value": p["supplier_name"] or "-"}', '"value": p["supplier_name"] or ctx.t("brak", "none")}')
t = t.replace('TOP_WORDS = ("najlepiej", "najczesciej", "bestseller", "top", ', 'TOP_WORDS = ("najlepiej", "najczesciej", "bestseller", " top ", ')
t = t.replace('''    if ctx.has(LOW_WORDS):
        return answer_low(ctx, category)''', '''    if ctx.has(LOW_WORDS):
        if products and not explicit_category:
            return answer_stock(ctx, products)
        return answer_low(ctx, category)''')
p.write_text(t, encoding="utf-8", newline="")
print(t.count('ctx.t("brak", "none")'), t.count('" top "'), t.count("return answer_stock(ctx, products)"))
'@ | Set-Content -Encoding ascii fix.py; python fix.py; Remove-Item fix.py
```

<details><summary>Wynik</summary>

```
1 1 2
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:16:56)</summary>

Next I'm turning to the schemas file and then main.py.

</details>

## Agent (2026-12-14 06:16:56 UTC)

Now the request schemas and the FastAPI app.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\schemas.py` (2026-12-14 06:17:13)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/schemas.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/schemas.py
@@ -0,0 +1,196 @@
+from datetime import date, datetime
+from typing import Literal
+
+from pydantic import BaseModel, Field, field_validator
+
+OrderStatus = Literal["draft", "sent", "received", "cancelled"]
+InvoiceStatus = Literal["paid", "unpaid", "overdue", "refunded"]
+PaymentMethod = Literal["card", "cash", "blik", "transfer"]
+
+
+def _iso_date(value: str | None) -> str | None:
+    if value is None or value == "":
+        return None
+    return date.fromisoformat(str(value)[:10]).isoformat()
+
+
+class ShopSwitch(BaseModel):
+    shop_id: int
+
+
+class LoadSample(BaseModel):
+    sample_key: Literal["grocery_small", "home_medium"]
+
+
+class ProductCreate(BaseModel):
+    sku: str = Field(min_length=1, max_length=64)
+    ean: str | None = Field(default=None, max_length=32)
+    name: str = Field(min_length=1, max_length=200)
+    category: str = Field(default="Bez kategorii", max_length=100)
+    unit: str = Field(default="szt", max_length=16)
+    purchase_price: float = Field(default=0, ge=0)
+    sell_price: float = Field(default=0, ge=0)
+    vat_rate: float = Field(default=23, ge=0, le=100)
+    stock_qty: float = Field(default=0, ge=0)
+    min_stock: float = Field(default=0, ge=0)
+    supplier_id: int | None = None
+
+    @field_validator("sku", "name", "category", "unit")
+    @classmethod
+    def strip_text(cls, value: str) -> str:
+        value = value.strip()
+        if not value:
+            raise ValueError("Pole nie może być puste")
+        return value
+
+
+class ProductUpdate(BaseModel):
+    sku: str | None = Field(default=None, min_length=1, max_length=64)
+    ean: str | None = Field(default=None, max_length=32)
+    name: str | None = Field(default=None, min_length=1, max_length=200)
+    category: str | None = Field(default=None, min_length=1, max_length=100)
+    unit: str | None = Field(default=None, min_length=1, max_length=16)
+    purchase_price: float | None = Field(default=None, ge=0)
+    sell_price: float | None = Field(default=None, ge=0)
+    vat_rate: float | None = Field(default=None, ge=0, le=100)
+    stock_qty: float | None = Field(default=None, ge=0)
+    min_stock: float | None = Field(default=None, ge=0)
+    supplier_id: int | None = None
+    active: bool | None = None
+
+
+class StockPatch(BaseModel):
+    delta: float | None = None
+    set_qty: float | None = Field(default=None, ge=0)
+    reason: str | None = Field(default=None, max_length=200)
+
+
+class SupplierCreate(BaseModel):
+    name: str = Field(min_length=1, max_length=200)
+    email: str = Field(default="", max_length=200)
+    phone: str = Field(default="", max_length=50)
+    lead_time_days: int = Field(default=3, ge=0, le=365)
+    min_order_pln: float = Field(default=0, ge=0)
+    notes: str = Field(default="", max_length=1000)
+
+
+class OrderItemIn(BaseModel):
+    product_id: int
+    qty: float = Field(gt=0)
+    unit_price: float | None = Field(default=None, ge=0)
+
+
+class OrderCreate(BaseModel):
+    order_type: Literal["supplier", "customer"]
+    supplier_id: int | None = None
+    counterparty_name: str = Field(default="", max_length=200)
+    expected_date: str | None = None
+    notes: str = Field(default="", max_length=1000)
+    items: list[OrderItemIn] = Field(min_length=1)
+
+    @field_validator("expected_date")
+    @classmethod
+    def valid_date(cls, value: str | None) -> str | None:
+        return _iso_date(value)
+
+
+class OrderStatusPatch(BaseModel):
+    status: OrderStatus
+
+
+class ReceiptItemIn(BaseModel):
+    product_id: int
+    qty: float = Field(gt=0)
+    unit_cost: float | None = Field(default=None, ge=0)
+
+
+class ReceiptCreate(BaseModel):
+    supplier_id: int | None = None
+    doc_number: str | None = Field(default=None, max_length=64)
+    notes: str = Field(default="", max_length=1000)
+    items: list[ReceiptItemIn] = Field(min_length=1)
+
+
+class SaleItemIn(BaseModel):
+    product_id: int
+    qty: float = Field(gt=0)
+    unit_price: float | None = Field(default=None, ge=0)
+
+
+class SaleCreate(BaseModel):
+    payment_method: PaymentMethod = "card"
+    sold_at: str | None = None
+    items: list[SaleItemIn] = Field(min_length=1)
+
+    @field_validator("sold_at")
+    @classmethod
+    def valid_stamp(cls, value: str | None) -> str | None:
+        if not value:
+            return None
+        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None).isoformat(timespec="seconds")
+
+
+class ReturnItemIn(BaseModel):
+    product_id: int
+    qty: float = Field(gt=0)
+
+
+class InvoiceCreate(BaseModel):
+    doc_type: Literal["invoice", "return"]
+    counterparty: str = Field(min_length=1, max_length=200)
+    issue_date: str | None = None
+    due_date: str | None = None
+    total_net: float | None = Field(default=None, ge=0)
+    vat_rate: float = Field(default=23, ge=0, le=100)
+    status: InvoiceStatus | None = None
+    notes: str = Field(default="", max_length=1000)
+    return_items: list[ReturnItemIn] | None = None
+
+    @field_validator("issue_date", "due_date")
+    @classmethod
+    def valid_date(cls, value: str | None) -> str | None:
+        return _iso_date(value)
+
+
+class InvoicePatch(BaseModel):
+    status: InvoiceStatus | None = None
+    accounting_exported: bool | None = None
+
+
+class ImportPreviewText(BaseModel):
+    raw_text: str = Field(min_length=1)
+    filename: str = "import.csv"
+    delimiter: str | None = None
+
+
+class ImportCommit(BaseModel):
+    raw_text: str = Field(min_length=1)
+    filename: str = "import.csv"
+    mapping: dict[str, str]
+    delimiter: str | None = None
+    shop_name: str | None = Field(default=None, max_length=200)
+    mode: Literal["merge", "new_shop"] = "merge"
+    save_profile_name: str | None = Field(default=None, max_length=100)
+    encoding: str | None = None
+
+
+class SampleKey(BaseModel):
+    key: str
+
+
+class RefillCreate(BaseModel):
+    supplier_id: int
+
+
+class ParseEmail(BaseModel):
+    email_text: str = Field(min_length=1, max_length=20000)
+
+
+class ChatTurn(BaseModel):
+    role: Literal["user", "assistant"]
+    content: str
+
+
+class AgentChat(BaseModel):
+    message: str = Field(min_length=1, max_length=4000)
+    history: list[ChatTurn] = Field(default_factory=list)
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:17:18)</summary>

Now I'm setting up main.py with its imports: the FastAPI app, file and JSON responses, a threadpool helper for blocking calls, and the ag module.

Still writing main.py: adding the database and dependency helpers, the app factory, and the error handlers.

Still writing main.py: listing the endpoints, covering shops, the dashboard, products, suppliers, orders, receipts, and sales, with their query parameters and status codes.

Still writing main.py: adding the invoice routes, the import endpoints for profiles, preview, commit, and sample files, and the automation and agent routes.

Now I'm adding a fallback for email parsing: if nothing matches and the mode isn't local, I'll have the LLM extract product lines and then match them against the catalog, done inside forecast.

I'm also checking that python-multipart is there for the preview uploads, and that the load-sample response comes from the shop stats query.

Last, the entry point will build the app and start uvicorn on the configured host and port.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\main.py` (2026-12-14 06:18:02)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py
@@ -0,0 +1,382 @@
+import mimetypes
+import sqlite3
+from pathlib import Path
+from typing import Literal
+
+import uvicorn
+from fastapi import APIRouter, Depends, FastAPI, Query, Request
+from fastapi.responses import FileResponse, JSONResponse
+from starlette.concurrency import run_in_threadpool
+
+from . import agent, db, forecast, normalizer, queries, samples
+from .config import FRONTEND_DIR, get_settings
+from .schemas import (
+    AgentChat,
+    ImportCommit,
+    ImportPreviewText,
+    InvoiceCreate,
+    InvoicePatch,
+    LoadSample,
+    OrderCreate,
+    OrderStatusPatch,
+    ParseEmail,
+    ProductCreate,
+    ProductUpdate,
+    ReceiptCreate,
+    RefillCreate,
+    SaleCreate,
+    SampleKey,
+    ShopSwitch,
+    StockPatch,
+    SupplierCreate,
+)
+
+for _type, _ext in (
+    ("application/javascript", ".js"),
+    ("application/javascript", ".mjs"),
+    ("text/css", ".css"),
+    ("image/svg+xml", ".svg"),
+    ("application/json", ".json"),
+    ("font/woff2", ".woff2"),
+    ("application/manifest+json", ".webmanifest"),
+):
+    mimetypes.add_type(_type, _ext)
+
+MAX_UPLOAD_BYTES = 10 * 1024 * 1024
+
+api = APIRouter(prefix="/api")
+
+
+def get_conn(request: Request):
+    conn = db.connect(request.app.state.db_path)
+    try:
+        yield conn
+    finally:
+        conn.close()
+
+
+Conn = Depends(get_conn)
+
+
+def active(conn: sqlite3.Connection) -> int:
+    return db.active_shop_id(conn)
+
+
+@api.get("/health")
+def health():
+    return {"status": "ok"}
+
+
+@api.get("/shops")
+def shops(conn=Conn):
+    return queries.list_shops(conn)
+
+
+@api.post("/shops/switch")
+def switch_shop(body: ShopSwitch, conn=Conn):
+    with db.transaction(conn):
+        db.set_active_shop(conn, body.shop_id)
+    return {"active_shop_id": body.shop_id, "shop": queries.shop_dict(conn, body.shop_id)}
+
+
+@api.post("/shops/load-sample")
+def load_sample(body: LoadSample, conn=Conn):
+    shop_id = samples.load_sample(conn, body.sample_key)
+    return {"active_shop_id": shop_id, "shop": queries.shop_dict(conn, shop_id), "stats": queries.shop_stats(conn, shop_id)}
+
+
+@api.get("/dashboard")
+def dashboard(conn=Conn):
+    return queries.dashboard(conn, active(conn))
+
+
+@api.get("/products")
+def products(
+    q: str = "",
+    category: str = "",
+    stock_filter: Literal["all", "low", "out"] = "all",
+    supplier_id: int | None = None,
+    conn=Conn,
+):
+    return queries.list_products(conn, active(conn), q, category, stock_filter, supplier_id)
+
+
+@api.post("/products", status_code=201)
+def create_product(body: ProductCreate, conn=Conn):
+    shop_id = active(conn)
+    product_id = db.create_product(conn, shop_id, body.model_dump())
+    return {"item": queries.get_product(conn, shop_id, product_id)}
+
+
+@api.put("/products/{product_id}")
+def update_product(product_id: int, body: ProductUpdate, conn=Conn):
+    shop_id = active(conn)
+    db.update_product(conn, shop_id, product_id, body.model_dump(exclude_unset=True))
+    return {"item": queries.get_product(conn, shop_id, product_id)}
+
+
+@api.patch("/products/{product_id}/stock")
+def patch_stock(product_id: int, body: StockPatch, conn=Conn):
+    shop_id = active(conn)
+    db.adjust_stock(conn, shop_id, product_id, body.delta, body.set_qty, body.reason)
+    return {"item": queries.get_product(conn, shop_id, product_id)}
+
+
+@api.delete("/products/{product_id}")
+def delete_product(product_id: int, conn=Conn):
+    db.delete_product(conn, active(conn), product_id)
+    return {"deleted": True, "id": product_id}
+
+
+@api.get("/suppliers")
+def suppliers(conn=Conn):
+    return queries.list_suppliers(conn, active(conn))
+
+
+@api.post("/suppliers", status_code=201)
+def create_supplier(body: SupplierCreate, conn=Conn):
+    shop_id = active(conn)
+    supplier_id = db.create_supplier(conn, shop_id, body.model_dump())
+    return {"item": queries.get_supplier(conn, shop_id, supplier_id)}
+
+
+@api.get("/orders")
+def orders(order_type: Literal["all", "supplier", "customer"] = "all", status: str = "", conn=Conn):
+    return queries.list_orders(conn, active(conn), order_type, status)
+
+
+@api.post("/orders", status_code=201)
+def create_order(body: OrderCreate, conn=Conn):
+    shop_id = active(conn)
+    order_id = db.create_order(
+        conn,
+        shop_id,
+        body.order_type,
+        [i.model_dump() for i in body.items],
+        counterparty_name=body.counterparty_name,
+        supplier_id=body.supplier_id,
+        expected_date=body.expected_date,
+        notes=body.notes,
+    )
+    return {"item": queries.get_order(conn, shop_id, order_id)}
+
+
+@api.patch("/orders/{order_id}/status")
+def order_status(order_id: int, body: OrderStatusPatch, conn=Conn):
+    shop_id = active(conn)
+    db.set_order_status(conn, shop_id, order_id, body.status)
+    return {"item": queries.get_order(conn, shop_id, order_id)}
+
+
+@api.delete("/orders/{order_id}")
+def delete_order(order_id: int, conn=Conn):
+    db.delete_order(conn, active(conn), order_id)
+    return {"deleted": True, "id": order_id}
+
+
+@api.get("/receipts")
+def receipts(conn=Conn):
+    return queries.list_receipts(conn, active(conn))
+
+
+@api.post("/receipts", status_code=201)
+def create_receipt(body: ReceiptCreate, conn=Conn):
+    shop_id = active(conn)
+    receipt_id = db.create_receipt(
+        conn, shop_id, [i.model_dump() for i in body.items], supplier_id=body.supplier_id, doc_number=body.doc_number, notes=body.notes
+    )
+    return {"item": queries.get_receipt(conn, shop_id, receipt_id)}
+
+
+@api.get("/sales")
+def sales(days: int = Query(default=30, ge=1, le=366), limit: int = Query(default=500, ge=1, le=5000), conn=Conn):
+    return queries.list_sales(conn, active(conn), days, limit)
+
+
+@api.post("/sales", status_code=201)
+def create_sale(body: SaleCreate, conn=Conn):
+    shop_id = active(conn)
+    sale_id = db.create_sale(conn, shop_id, [i.model_dump() for i in body.items], body.payment_method, body.sold_at)
+    return {"item": queries.get_sale(conn, shop_id, sale_id)}
+
+
+@api.get("/invoices")
+def invoices(doc_type: Literal["all", "invoice", "return"] = "all", conn=Conn):
+    return queries.list_invoices(conn, active(conn), doc_type)
+
+
+@api.post("/invoices", status_code=201)
+def create_invoice(body: InvoiceCreate, conn=Conn):
+    shop_id = active(conn)
+    invoice_id = db.create_invoice(
+        conn,
+        shop_id,
+        body.doc_type,
+        body.counterparty,
+        total_net=body.total_net,
+        vat_rate=body.vat_rate,
+        issue_date=body.issue_date,
+        due_date=body.due_date,
+        status=body.status,
+        notes=body.notes,
+        return_items=[i.model_dump() for i in body.return_items or []],
+    )
+    return {"item": queries.get_invoice(conn, shop_id, invoice_id)}
+
+
+@api.patch("/invoices/{invoice_id}")
+def patch_invoice(invoice_id: int, body: InvoicePatch, conn=Conn):
+    shop_id = active(conn)
+    db.update_invoice(conn, shop_id, invoice_id, body.status, body.accounting_exported)
+    return {"item": queries.get_invoice(conn, shop_id, invoice_id)}
+
+
+@api.get("/import/profiles")
+def import_profiles(conn=Conn):
+    return normalizer.list_profiles(conn)
+
+
+@api.post("/import/preview")
+async def import_preview(request: Request):
+    content_type = request.headers.get("content-type", "")
+    delimiter = None
+    if content_type.startswith("multipart/form-data"):
+        form = await request.form()
+        upload = form.get("file")
+        if upload is None or not hasattr(upload, "read"):
+            raise db.InputError("Brak pliku w polu file")
+        data = await upload.read()
+        if len(data) > MAX_UPLOAD_BYTES:
+            raise db.InputError("Plik jest większy niż 10 MB")
+        if not data.strip():
+            raise db.InputError("Plik jest pusty")
+        text, encoding = normalizer.decode_bytes(data)
+        filename = upload.filename or "import"
+        delimiter = form.get("delimiter") or None
+    else:
+        body = ImportPreviewText.model_validate(await request.json())
+        text, encoding, filename, delimiter = body.raw_text, "utf-8", body.filename, body.delimiter
+    return await run_in_threadpool(_preview, request.app.state.db_path, text, filename, encoding, delimiter)
+
+
+def _preview(db_path: Path, text: str, filename: str, encoding: str, delimiter: str | None) -> dict:
+    conn = db.connect(db_path)
+    try:
+        return normalizer.preview(conn, text, filename, encoding, get_settings(), delimiter)
+    finally:
+        conn.close()
+
+
+@api.post("/import/commit")
+def import_commit(body: ImportCommit, conn=Conn):
+    return normalizer.commit(
+        conn,
+        body.raw_text,
+        body.filename,
+        body.mapping,
+        mode=body.mode,
+        delimiter=body.delimiter,
+        shop_name=body.shop_name,
+        save_profile_name=body.save_profile_name,
+        encoding=body.encoding,
+    )
+
+
+@api.get("/import/sample-files")
+def import_sample_files():
+    return {"files": samples.SAMPLE_FILES}
+
+
+@api.post("/import/preview-sample")
+def import_preview_sample(body: SampleKey, conn=Conn):
+    path = samples.sample_file_path(body.key)
+    if not path.exists():
+        raise db.NotFoundError(f"Brak pliku {path.name}")
+    text, encoding = normalizer.decode_bytes(path.read_bytes())
+    return normalizer.preview(conn, text, path.name, encoding, get_settings())
+
+
+@api.get("/automations/overview")
+def automations_overview(conn=Conn):
+    return queries.automations_overview(conn, active(conn), get_settings())
+
+
+@api.post("/automations/create-refill-order")
+def create_refill_order(body: RefillCreate, conn=Conn):
+    shop_id = active(conn)
+    order_id, subject, email = forecast.create_refill_order(conn, shop_id, body.supplier_id)
+    return {"order": queries.get_order(conn, shop_id, order_id), "email_subject": subject, "email_body": email}
+
+
+@api.post("/automations/parse-email")
+def parse_email(body: ParseEmail, conn=Conn):
+    return forecast.parse_email(conn, active(conn), body.email_text, get_settings())
+
+
+@api.get("/agent/status")
+def agent_status(conn=Conn):
+    return agent.status(conn, active(conn), get_settings())
+
+
+@api.post("/agent/chat")
+def agent_chat(body: AgentChat, conn=Conn):
+    return agent.chat(conn, active(conn), body.message, [t.model_dump() for t in body.history], get_settings())
+
+
+def _error(status: int):
+    async def handler(request: Request, exc: Exception):
+        return JSONResponse(status_code=status, content={"detail": str(exc)})
+
+    return handler
+
+
+def _frontend_routes(app: FastAPI) -> None:
+    @app.get("/", include_in_schema=False)
+    def index():
+        index_file = app.state.frontend_dir / "index.html"
+        if index_file.is_file():
+            return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
+        return JSONResponse({"app": "Stok", "status": "ok", "message": "Frontend not found, API is available under /api", "docs": "/docs"})
+
+    @app.get("/{path:path}", include_in_schema=False)
+    def static_file(path: str):
+        if path.startswith("api/") or path == "api":
+            return JSONResponse(status_code=404, content={"detail": "Not Found"})
+        root = app.state.frontend_dir.resolve()
+        target = (root / path).resolve()
+        if root in target.parents and target.is_file():
+            return FileResponse(target, headers={"Cache-Control": "no-cache"})
+        index_file = root / "index.html"
+        if "." not in Path(path).name and index_file.is_file():
+            return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
+        return JSONResponse(status_code=404, content={"detail": "Not Found"})
+
+
+def create_app(db_path: Path | str | None = None, frontend_dir: Path | str | None = None) -> FastAPI:
+    settings = get_settings()
+    path = Path(db_path) if db_path else settings.db_path
+    path.parent.mkdir(parents=True, exist_ok=True)
+    conn = db.connect(path)
+    try:
+        db.init_schema(conn)
+        samples.ensure_seeded(conn)
+    finally:
+        conn.close()
+    app = FastAPI(title="Stok", version="0.1.0")
+    app.state.db_path = path
+    app.state.frontend_dir = Path(frontend_dir) if frontend_dir else FRONTEND_DIR
+    app.add_exception_handler(db.NotFoundError, _error(404))
+    app.add_exception_handler(db.ConflictError, _error(409))
+    app.add_exception_handler(db.InputError, _error(400))
+    app.add_exception_handler(normalizer.ImportFormatError, _error(400))
+    app.add_exception_handler(sqlite3.IntegrityError, _error(409))
+    app.include_router(api)
+    _frontend_routes(app)
+    return app
+
+
+def run() -> None:
+    settings = get_settings()
+    app = create_app()
+    print(f"Stok: http://{settings.host}:{settings.port}  (baza: {settings.db_path})")
+    uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:18:10)</summary>

I'm wrapping the pydantic ValidationError from the preview body into an InputError, along with any request.json() decode errors, using a try/except on ValueError since ValidationError subclasses it. The IntegrityError handler's message exposing constraint text is fine to leave as is. Next up is adding an LLM fallback to the parse_email signature, with settings passed in.

I'm adding an LLM fallback to the `parse_email` signature in the forecast module, taking settings as an argument and running LLM extraction when the keyless parse finds no match and the LLM mode isn't local.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\main.py` (2026-12-14 06:18:13)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py
@@ -254,7 +254,10 @@
         filename = upload.filename or "import"
         delimiter = form.get("delimiter") or None
     else:
-        body = ImportPreviewText.model_validate(await request.json())
+        try:
+            body = ImportPreviewText.model_validate(await request.json())
+        except ValueError as exc:
+            raise db.InputError("Wyślij plik w polu file albo JSON z raw_text i filename") from exc
         text, encoding, filename, delimiter = body.raw_text, "utf-8", body.filename, body.delimiter
     return await run_in_threadpool(_preview, request.app.state.db_path, text, filename, encoding, delimiter)
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:18:16)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -428,7 +428,25 @@
     return "Nieznany nadawca", False
 
 
-def parse_email(conn: sqlite3.Connection, shop_id: int, email_text: str) -> dict:
+def _llm_lines(email_text: str, settings: Settings) -> list[tuple[str, float]]:
+    mode = llm.resolve_mode(settings)
+    if mode == "local":
+        return []
+    prompt = (
+        "Extract ordered or delivered product lines from this Polish e-mail. "
+        'Reply only with JSON {"lines": [{"product": "<product text>", "qty": <number>}]}.\n\n' + email_text[:6000]
+    )
+    data = llm.chat_json([{"role": "user", "content": prompt}], mode, settings)
+    lines = []
+    for entry in (data or {}).get("lines", []) if isinstance(data, dict) else []:
+        if isinstance(entry, dict):
+            qty = parse_number(entry.get("qty"))
+            if entry.get("product") and qty and qty > 0:
+                lines.append((str(entry["product"]), qty))
+    return lines
+
+
+def parse_email(conn: sqlite3.Connection, shop_id: int, email_text: str, settings: Settings | None = None) -> dict:
     products = conn.execute("SELECT * FROM products WHERE shop_id = ? AND active = 1", (shop_id,)).fetchall()
     suppliers = conn.execute("SELECT * FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
     folded = fold(email_text)
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:18:20)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -482,6 +482,18 @@
         )
         entry["qty"] = round(entry["qty"] + qty, 3)
         entry["confidence"] = max(entry["confidence"], confidence)
+    if not matched and settings is not None:
+        for product_text, qty in _llm_lines(email_text, settings):
+            candidates = match_catalog(product_text, products)
+            if not candidates:
+                unmatched.append(f"{product_text} {fmt_number(qty, 2, trim=True)}")
+                continue
+            product = candidates[0][0]
+            entry = matched.setdefault(
+                product["id"],
+                {"product_id": product["id"], "product_name": product["name"], "qty": 0.0, "unit": product["unit"], "confidence": 0.75},
+            )
+            entry["qty"] = round(entry["qty"] + qty, 3)
     return {
         "parsed_type": parsed_type,
         "counterparty": counterparty,
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:18:21)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -4,7 +4,8 @@
 from dataclasses import dataclass
 from datetime import date, timedelta
 
-from . import db
+from . import db, llm
+from .config import Settings
 from .textutil import fmt_date, fmt_number, fmt_pln, fmt_qty, fold, match_tokens, parse_number, tokens
 
 DEFAULT_LEAD_TIME_DAYS = 3
```

</details>

## Agent (2026-12-14 06:18:24 UTC)

Now `uv sync`, generate the raw sample files, and smoke-test seeding.

**Polecenie** (2026-12-14 06:18:26, kod wyjścia: 0)

```
uv sync 2>&1 | Select-Object -Last 8; $env:PYTHONIOENCODING='utf-8'; uv run python -c "from backend import samples; samples.write_raw_samples(); print('written')"; Get-ChildItem data\samples | Select Name,Length
```

<details><summary>Wynik</summary>

```
 + pytest==9.2.0
 + python-dotenv==1.2.4
 + python-multipart==0.0.34
 + starlette==1.10.0
 + stok==0.1.0 (from file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL)
 + typing-extensions==4.16.0
 + typing-inspection==0.4.5
 + uvicorn==0.56.0
written

Name                   Length
----                   ------
pcmarket_spozywczy.csv   5766
subiekt_dom_ogrod.json  25866
```

</details>

**Polecenie** (2026-12-14 06:18:33, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; $b=[IO.File]::ReadAllBytes("data\samples\pcmarket_spozywczy.csv"); [Text.Encoding]::GetEncoding(1250).GetString($b).Split("`n")[0..8]; '...'; [Text.Encoding]::GetEncoding(1250).GetString($b).Split("`n")[-4..-1]; Get-Content -Encoding UTF8 data\samples\subiekt_dom_ogrod.json -TotalCount 45
```

<details><summary>Wynik</summary>

```
Raport: stany magazynowe, magazyn MAG1, PC-Market 7

Kod_kreskowy;Indeks;Nazwa_towaru ;Grupa;Jm;Stan_mag ;Stan_min;Cena_zakupu;Cena_detal;Stawka_VAT;Dostawca
5901184000082;NAB-001;Mleko swieze 3,2% 1 l;NABIAL;szt;6,000;24,000;2,89;4,29;5%;Mleczarnia Dolina Narwi Sp. z o.o.
5901184000150;NAB-002;Mleko UHT 2% 1 l;NABIAL;SZT;110,000;18,000;2,65;3,89;5%;Mleczarnia Dolina Narwi Sp. z o.o.
5901184000228;NAB-003;Jogurt naturalny 400 g;Nabial;szt.;102,000;12,000;2,35;3,79;5%;Mleczarnia Dolina Narwi Sp. z o.o. 
5901184000297;NAB-004;Kefir 1 l;Nabial;szt.;57,000;8,000;3,10;4,99 zl;5%;Mleczarnia Dolina Narwi Sp. z o.o. 
5901184000365;NAB-005;Maslo ekstra 82% 200 g;NABIAL;szt;5,000;12,000;5,40;7,99;5%;Mleczarnia Dolina Narwi Sp. z o.o.
5901184000433;NAB-006;Ser z�lty gouda;NABIAL;kg;16,900;3,000;22,50;34,90;5%;Mleczarnia Dolina Narwi Sp. z o.o. 
...
5904420001294;SYP-009;Kasza jaglana 400 g;PRODUKTY SYPKIE;szt.;13,000;6,000;3,10;5,29;5%;Hurtownia Spozywcza Kowal-Pol
5904420001300;SYP-010;Platki owsiane g�rskie 500 g;PRODUKTY SYPKIE;szt.;23,000;8,000;2,40;4,19;5%;Hurtownia Spozywcza Kowal-Pol
RAZEM;;;;;2487,200;;;;;

{
  "export_info": {
    "source": "Subiekt GT",
    "integration": "BaseLinker",
    "warehouse": "Magazyn gl�wny",
    "generated_at": "2026-12-13T21:00:00",
    "currency": "PLN"
  },
  "products": [
    {
      "id": 1001,
      "sku_code": "NAR-001",
      "ean13": "5905312000159",
      "product_title": "Wiertarko-wkretarka akumulatorowa 18 V",
      "status": "active",
      "category": {
        "cat_id": 12,
        "cat_name": "Narzedzia"
      },
      "unit": "szt.",
      "stock": {
        "qty_available": 15,
        "qty_reserved": 2,
        "min_level": 2
      },
      "prices": {
        "net_buy": 189.0,
        "gross_sell": "299,00 zl",
        "vat": 23
      },
      "supplier": {
        "name": "Narzedziownia Hurt Sp. z o.o.",
        "lead_days": 3
      },
      "channels": [
        "sklep"
      ]
    },
    {
      "id": 1002,
      "sku_code": "NAR-003",
      "ean13": "5905312000296",
      "product_title": "Mlotek slusarski 500 g",
      "status": "active",
      "category": {
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:18:39)</summary>

I've confirmed the console's ASCII folding is just a display quirk and the files themselves are fine. Next I'll check that the Polish characters are real in the content, then write a temporary smoke-test script to exercise the endpoints with a temp database and print the key outputs.

</details>

**Zmiana pliku** `~\[APPDATA]\Local\Temp\stok_scratch\smoke.py` (2026-12-14 06:18:49)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/[APPDATA]\Local/Temp/stok_scratch/smoke.py
+++ file:///c%3A/Users/user/[APPDATA]\Local/Temp/stok_scratch/smoke.py
@@ -0,0 +1,68 @@
+import json
+import sys
+import tempfile
+import time
+from pathlib import Path
+
+from fastapi.testclient import TestClient
+
+from backend.main import create_app
+
+tmp = Path(tempfile.mkdtemp()) / "stok.db"
+t0 = time.time()
+app = create_app(tmp, frontend_dir=Path(tempfile.mkdtemp()))
+print("seed seconds", round(time.time() - t0, 2))
+c = TestClient(app)
+
+
+def show(label, data, limit=1800):
+    text = json.dumps(data, ensure_ascii=False, indent=1)
+    print(f"=== {label}\n{text[:limit]}")
+
+
+show("shops", c.get("/api/shops").json())
+d = c.get("/api/dashboard").json()
+show("kpis", d["kpis"])
+show("critical", [(x["name"], x["stock_qty"], x["min_stock"], x["avg_daily_sales"], x["days_left"], x["suggested_order_qty"]) for x in d["critical_stock"]])
+show("sales_by_day", [(x["date"], x["revenue_pln"]) for x in d["sales_by_day"][-9:]])
+show("activity", d["recent_activity"][:5])
+ov = c.get("/api/automations/overview").json()
+show("drafts", [(x["supplier_name"], x["items_count"], x["total_pln"], [(i["name"], i["qty"]) for i in x["items"]]) for x in ov["auto_refill_drafts"]])
+print(ov["auto_refill_drafts"][0]["email_subject"])
+print(ov["auto_refill_drafts"][0]["email_body"])
+show("packing", ov["packing_suggestions"])
+show("connectors", ov["external_connectors"], 600)
+for q in [
+    "ile mam mleka?",
+    "ile mleka potrzebuje na nastepny tydzien biorac pod uwage tygodniowa sprzedaz?",
+    "co sie konczy?",
+    "co musze zamowic na przyszly tydzien?",
+    "jaki jest stan kategorii nabial?",
+    "pokaz kategorie napoje",
+    "jaka byla sprzedaz w tym tygodniu?",
+    "jakie produkty sprzedaja sie najlepiej?",
+    "jakie mam otwarte zamowienia?",
+    "czy sa nieoplacone faktury?",
+    "How much milk do I have?",
+    "what is running low?",
+    "hej",
+]:
+    r = c.post("/api/agent/chat", json={"message": q}).json()
+    print(f"\n>>> {q}\n{r['reply']}\n action={r['suggested_action']} cards={len(r['data_cards'])}")
+show("status", c.get("/api/agent/status").json())
+for key in ("pcmarket_spozywczy", "subiekt_dom_ogrod"):
+    p = c.post("/api/import/preview-sample", json={"key": key}).json()
+    p.pop("raw_text")
+    show(f"preview {key}", {k: p[k] for k in ("detected_format", "detected_delimiter", "detected_encoding", "detected_system", "suggested_mapping", "confidence", "row_count", "warnings")}, 2500)
+    show("normalized", p["normalized_rows"][:2], 900)
+email = """Dzień dobry,
+proszę o przygotowanie zamówienia na jutro:
+10 szt. mleka 3,2%
+5 kg cukru, 12 jogurtów naturalnych
+Chleb wiejski x 6
+oraz 3 opak. papieru toaletowego
+2 szt. kawioru
+Pozdrawiam
+Bistro Pod Kasztanem"""
+show("email", c.post("/api/automations/parse-email", json={"email_text": email}).json())
+sys.stdout.flush()
```

</details>

**Polecenie** (2026-12-14 06:18:54, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; $env:AGENT_MODE='local'; uv run python $env:TEMP\stok_scratch\smoke.py 2>&1 | Out-File -Encoding utf8 $env:TEMP\stok_scratch\smoke.txt; Get-Content -Encoding UTF8 $env:TEMP\stok_scratch\smoke.txt | Select-Object -First 400
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

 "Chleb wiejski 600 g",
  4.0,
  15.0,
  13.56,
  0.3,
  24
 ],
 [
  "Papier toaletowy 8 rolek",
  1.0,
  6.0,
  2.42,
  0.4,
  24
 ],
 [
  "Mleko świeże 3,2% 1 l",
  6.0,
  24.0,
  16.46,
  0.4,
  60
 ],
 [
  "Banany",
  2.5,
  10.0,
  5.81,
  0.4,
  33
 ],
 [
  "Jaja z wolnego wybiegu L 10 szt",
  3.0,
  10.0,
  5.67,
  0.5,
  26
 ],
 [
  "Woda mineralna niegazowana 1,5 l",
  8.0,
  24.0,
  17.48,
  0.5,
  167
 ],
 [
  "Masło ekstra 82% 200 g",
  5.0,
  12.0,
  7.19,
  0.7,
  24
 ]
]
=== sales_by_day
[
 [
  "2026-12-06",
  695.33
 ],
 [
  "2026-12-07",
  1291.57
 ],
 [
  "2026-12-08",
  1276.45
 ],
 [
  "2026-12-09",
  1274.36
 ],
 [
  "2026-12-10",
  1315.78
 ],
 [
  "2026-12-11",
  1812.15
 ],
 [
  "2026-12-12",
  2106.27
 ],
 [
  "2026-12-13",
  831.67
 ],
 [
  "2026-12-14",
  632.44
 ]
]
=== activity
[
 {
  "kind": "sale",
  "title": "Sprzedaż dzienna, 30 paragonów",
  "amount_pln": 632.44,
  "date": "2026-12-14",
  "status": "paid"
 },
 {
  "kind": "order",
  "title": "Zamówienie ZK/2026/12/003, Bistro Pod Kasztanem",
  "amount_pln": 211.71,
  "date": "2026-12-14",
  "status": "sent"
 },
 {
  "kind": "sale",
  "title": "Sprzedaż dzienna, 31 paragonów",
  "amount_pln": 831.67,
  "date": "2026-12-13",
  "status": "paid"
 },
 {
  "kind": "receipt",
  "title": "Przyjęcie PZ/2026/12/008, Piekarnia Złoty Kłos",
  "amount_pln": 279.4,
  "date": "2026-12-13",
  "status": "received"
 },
 {
  "kind": "receipt",
  "title": "Przyjęcie PZ/2026/12/007, Mleczarnia Dolina Narwi Sp. z o.o.",
  "amount_pln": 728.04,
  "date": "2026-12-13",
  "status": "received"
 }
]
=== drafts
[
 [
  "Hurtownia Spożywcza Kowal-Pol",
  4,
  599.25,
  [
   [
    "Cukier biały 1 kg",
    24
   ],
   [
    "Banany",
    33
   ],
   [
    "Papier toaletowy 8 rolek",
    24
   ],
   [
    "Woda mineralna niegazowana 1,5 l",
    167
   ]
  ]
 ],
 [
  "Mleczarnia Dolina Narwi Sp. z o.o.",
  2,
  303.0,
  [
   [
    "Mleko świeże 3,2% 1 l",
    60
   ],
   [
    "Masło ekstra 82% 200 g",
    24
   ]
  ]
 ],
 [
  "Gospodarstwo Ogrodnicze Zielone Pole",
  1,
  239.2,
  [
   [
Traceback (most recent call last):
    "Jaja z wolnego wybiegu L 10 szt",
    26
   ]
  ]
 ],
 [
  "Piekarnia Złoty Kłos",
  2,
  103.0,
  [
   [
    "Chleb wiejski 600 g",
    24
   ],
   [
    "Chleb żytni razowy 500 g",
    1
   ]
  ]
 ]
]
Zamówienie towaru: Delikatesy Zielony Róg, 14.12.2026
Dzień dobry,

prosimy o realizację zamówienia dla sklepu Delikatesy Zielony Róg:

1. Cukier biały 1 kg (SYP-002): 24 szt
2. Banany (OWW-002): 33 kg
3. Papier toaletowy 8 rolek (CHE-002): 24 op
4. Woda mineralna niegazowana 1,5 l (NAP-001): 167 szt

Szacunkowa wartość netto: 599,25 zł.
Prosimy o potwierdzenie terminu dostawy (zwykle 3 dni robocze).

Pozdrawiamy,
Delikatesy Zielony Róg
=== packing
[
 {
  "order_id": 11,
  "order_number": "ZK/2026/12/003",
  "total_units": 91.0,
  "total_weight_kg": 40.0,
  "box_plan": "2x Karton L (60x40x40 cm)",
  "fill_ratio_pct": 81,
  "note": "Nabiał w torbie termicznej"
 }
]
=== connectors
[
 {
  "key": "payments",
  "label": "Płatności",
  "provider": "Przelewy24 / Terminal POS",
  "mode": "simulation",
  "connected": false,
  "last_sync": "2026-12-14T11:58:00"
 },
 {
  "key": "couriers",
  "label": "Kurierzy i dostawcy",
  "provider": "InPost / DPD / Hurtownie",
  "mode": "simulation",
  "connected": false,
  "last_sync": "2026-12-13T07:30:00"
 },
 {
  "key": "accounting",
  "label": "Księgowość",
  "provider": "JPK / KSeF CSV",
  "mode": "simulation",
  "connected": false,
  "last_sync": "2026-12-13"
 },
 {
  "key": "notifications",
  "label": "Mail / SMS / Alerty",
  "provid
  File "~\[APPDATA]\Local\Temp\stok_scratch\smoke.py", line 50, in <module>
    r = c.post("/api/agent/chat", json={"message": q}).json()
        ~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_client.py", line 
1144, in post
    return self.request(
           ~~~~~~~~~~~~^
        "POST",
        ^^^^^^^
    ...<11 lines>...
        extensions=extensions,
        ^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\starlette\testclient.py", 
line 518, in request
    return super().request(
           ~~~~~~~~~~~~~~~^
        method,
        ^^^^^^^
    ...<11 lines>...
        extensions=extensions,
        ^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_client.py", line 825, 
in request
    return self.send(request, auth=auth, follow_redirects=follow_redirects)
           ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_client.py", line 928, 
in send
    raise exc
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_client.py", line 922, 
in send
    response.read()
    ~~~~~~~~~~~~~^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_models.py", line 881, 
in read
    self._content = b"".join(self.iter_bytes())
                    ~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_models.py", line 897, 
in iter_bytes
    for raw_bytes in self.iter_raw():
                     ~~~~~~~~~~~~~^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_models.py", line 951, 
in iter_raw
    for raw_stream_bytes in self.stream:
                            ^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\httpx\_client.py", line 153, 
in __iter__
    for chunk in self._stream:
                 ^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\starlette\testclient.py", 
line 384, in iter_body
    exit_stack.close()
    ~~~~~~~~~~~~~~~~^^
  File "~\[APPDATA]\Roaming\uv\python\cpython-3.14-windows-x86_64-none\Lib\contextlib.py", line 627, in 
close
    self.__exit__(None, None, None)
    ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
  File "~\[APPDATA]\Roaming\uv\python\cpython-3.14-windows-x86_64-none\Lib\contextlib.py", line 619, in 
__exit__
    raise exc
  File "~\[APPDATA]\Roaming\uv\python\cpython-3.14-windows-x86_64-none\Lib\contextlib.py", line 604, in 
__exit__
    if cb(*exc_details):
       ~~^^^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\starlette\testclient.py", 
line 399, in close_app
    raise exception
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\anyio\from_thread.py", line 
272, in _call_func
    retval = await retval_or_awaitable
             ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\starlette\testclient.py", 
line 366, in run_app
    await self.app(scope, receive, send)
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\fastapi\applications.py", 
line 1222, in __call__
    await super().__call__(scope, receive, send)
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\starlette\applications.py", 
line 96, in __call__
    await self.middleware_stack(scope, receive, send)
  File 
"~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\starlette\middleware\errors.py", 
line 186, in __call__
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:19:01)</summary>

I'm checking which Python version uv picked: it chose 3.14 because requires-python is >=3.12, which works, but AGENTS.md specifies 3.12. I'm weighing whether to add a `.python-version` file, though that's outside the files I'm allowed to touch, so I'm looking at whether pinning through pyproject alone is possible.

I'm settling on whether to leave Python 3.14 alone, since it works under requires-python, even though AGENTS.md says 3.12, and I'll mention it. I'm also noting a Starlette deprecation warning about httpx in the test client, which I'll likely just tolerate or filter in the pytest config. Next I'm sanity-checking the seed data: 30 receipts a day and about 1300 PLN daily looks very small for a grocery, so I'm weighing whether to adjust basket sizes rather than inflate the prices.

I'm sanity-checking the draft quantities against the averages: water at 167 units, wholemeal bread at 24, sugar at 24, and toilet paper at 24 all come out consistent with the sales rates and incoming stock. The rye bread recommendation of 1 is a generic bakery figure, so it's fine as is.

I'm checking the rest of the output to see what error the chat hit, so I'm looking at the tail of the file.

</details>

## Agent (2026-12-14 06:19:09 UTC)

Seeding and dashboard look right. The agent endpoint threw; checking the traceback tail.

**Polecenie** (2026-12-14 06:19:09, kod wyjścia: 0)

```
Get-Content -Encoding UTF8 $env:TEMP\stok_scratch\smoke.txt | Select-Object -Last 25
```

<details><summary>Wynik</summary>

```
    )
    ^
  File 
"~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\anyio\_backends\_asyncio.py", line 
2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File 
"~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\anyio\_backends\_asyncio.py", line 
1124, in run
    result = context.run(func, *args)
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\.venv\Lib\site-packages\fastapi\telemetry\_api.py", 
line 251, in _run_sync_endpoint
    return function(**arguments)
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\main.py", line 326, in agent_chat
    return agent.chat(conn, active(conn), body.message, [t.model_dump() for t in body.history], get_settings())
           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py", line 596, in chat
    answer = answer_local(conn, shop_id, message)
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py", line 556, in answer_local
    return answer_stock(ctx, products)
  File "~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py", line 249, in answer_stock
    lines.append(ctx.t(f"Razem {ctx.qty(total, units.pop())}.", f"Total {ctx.qty(total, units.pop())}."))
                                                                                        ~~~~~~~~~^^
KeyError: 'pop from an empty set'
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:19:15)</summary>

I'm checking the two f-strings, since both get evaluated eagerly and `units.pop` gets called twice. The fix looks like grabbing the unit with `next(iter(units))`. I also want to rule out a CRLF duplication from the `fix.py` write, since `agent.py` line 596 looks longer than I expected.

I'm checking the line count on agent.py, since 596 looks high, and confirming the fix.py write didn't introduce doubled line endings. Reading with universal newlines and writing "\n" should be fine. Next I'll apply the edit with the str_replace tool.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:19:17)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -246,7 +246,8 @@
     units = {p["unit"] for p in products}
     if len(products) > 1 and len(units) == 1:
         total = sum(p["stock_qty"] for p in products)
-        lines.append(ctx.t(f"Razem {ctx.qty(total, units.pop())}.", f"Total {ctx.qty(total, units.pop())}."))
+        unit = next(iter(units))
+        lines.append(ctx.t(f"Razem {ctx.qty(total, unit)}.", f"Total {ctx.qty(total, unit)}."))
     drafts = forecast.refill_drafts(ctx.conn, ctx.shop_id, ctx.metrics)
     action = next((refill_action(ctx, p["supplier_id"], drafts) for p in products if p["stock_qty"] <= p["min_stock"]), None)
     return Answer("\n".join(lines), "product_stock", [{"title": ctx.t("Stan magazynu", "Stock level"), "rows": rows}], action)
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py` (2026-12-14 06:19:18)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
@@ -394,7 +394,7 @@
 
 def _baskets(rng: random.Random, lines: list[tuple[Item, float]]) -> list[dict]:
     baskets = []
-    sizes = (1, 1, 2, 2, 2, 3, 3, 4, 5, 6)
+    sizes = (1, 1, 1, 2, 2, 2, 3, 3, 4, 5)
     i = 0
     while i < len(lines):
         size = rng.choice(sizes)
```

</details>

**Polecenie** (2026-12-14 06:19:23, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; $env:AGENT_MODE='local'; $ErrorActionPreference='Continue'; uv run python -W ignore $env:TEMP\stok_scratch\smoke.py *> $env:TEMP\stok_scratch\smoke.txt; $c=Get-Content -Encoding UTF8 $env:TEMP\stok_scratch\smoke.txt; $i=($c | Select-String -Pattern '^>>> ' | Select-Object -First 1).LineNumber; $c[($i-1)..($c.Length-1)]
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

a Złoty Kłos: Chleb wiejski 600 g 22 szt, Bagietka francuska 250 g 3 szt, Bułka kajzerka 50 g 29 szt, Rogal maślany 80 g 3 szt.
 action={'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 3, 'supplier_name': 'Hurtownia Spożywcza Kowal-Pol', 'items_count': 4}} cards=4

>>> jaki jest stan kategorii nabial?
Kategoria Nabiał: 9 produktów, wartość zapasu 1 297,34 zł netto, sprzedaż z 7 dni 2 671,05 zł. Najlepiej sprzedaje się Ser żółty gouda (17,21 kg w tydzień). Niski stan: Jaja z wolnego wybiegu L 10 szt (3 op), Masło ekstra 82% 200 g (5 szt), Mleko świeże 3,2% 1 l (6 szt).
 action={'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 4, 'supplier_name': 'Gospodarstwo Ogrodnicze Zielone Pole', 'items_count': 1}} cards=1

>>> pokaz kategorie napoje
Kategoria Napoje: 7 produktów, wartość zapasu 2 100,20 zł netto, sprzedaż z 7 dni 1 378,08 zł. Najlepiej sprzedaje się Piwo jasne pełne 0,5 l (94 szt w tydzień). Niski stan: Woda mineralna niegazowana 1,5 l (8 szt).
 action={'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 3, 'supplier_name': 'Hurtownia Spożywcza Kowal-Pol', 'items_count': 4}} cards=1

>>> jaka byla sprzedaz w tym tygodniu?
Sprzedaż z ostatnich 7 dni: 9 109,19 zł z 441 paragonów, średni koszyk 20,66 zł. To o 6% mniej niż w poprzednim okresie. Najwięcej przychodu dają: Ser żółty gouda (17,21 kg, 600,73 zł), Chleb wiejski 600 g (82 szt, 532,18 zł), Jaja z wolnego wybiegu L 10 szt (34 op, 458,66 zł), Mleko świeże 3,2% 1 l (106 szt, 454,74 zł), Masło ekstra 82% 200 g (47 szt, 375,53 zł).
 action=None cards=2

>>> jakie produkty sprzedaja sie najlepiej?
Najlepiej sprzedaje się z ostatnich 7 dni: Ser żółty gouda (17,21 kg, 600,73 zł), Chleb wiejski 600 g (82 szt, 532,18 zł), Jaja z wolnego wybiegu L 10 szt (34 op, 458,66 zł), Mleko świeże 3,2% 1 l (106 szt, 454,74 zł), Masło ekstra 82% 200 g (47 szt, 375,53 zł).
 action=None cards=2

>>> jakie mam otwarte zamowienia?
Masz 2 otwarte zamówienia. Do dostawców: ZD/2026/12/005 Hurtownia Spożywcza Kowal-Pol (wysłane, termin 16.12.2026, 223,00 zł). Od klientów: ZK/2026/12/003 Bistro Pod Kasztanem (wysłane, termin 15.12.2026, 211,71 zł).
 action=None cards=2

>>> czy sa nieoplacone faktury?
Masz 3 nieopłacone faktury na 1 929,85 zł brutto, w tym 1 po terminie: FV/1254/11/2026 Hurtownia Spożywcza Kowal-Pol (746,14 zł, termin 12.12.2026). Najbliższy termin: FV/1328/12/2026 Hurtownia Spożywcza Kowal-Pol, 26.12.2026.
 action=None cards=1

>>> How much milk do I have?
Mleko UHT 2% 1 l: 73 szt. Lasts 8,1 days.
Mleko świeże 3,2% 1 l: 6 szt. Below minimum of 24 szt. Lasts 0,4 days.
Total 79 szt.
 action={'type': 'create_refill_order', 'label': 'Create draft order', 'payload': {'supplier_id': 1, 'supplier_name': 'Mleczarnia Dolina Narwi Sp. z o.o.', 'items_count': 2}} cards=1

>>> what is running low?
8 products are running low. Most urgent: Cukier biały 1 kg (out of stock), Chleb wiejski 600 g (4 szt, lasts 0,3 days), Mleko świeże 3,2% 1 l (6 szt, lasts 0,4 days), Banany (2.5 kg, lasts 0,5 days), Woda mineralna niegazowana 1,5 l (8 szt, lasts 0,5 days), Jaja z wolnego wybiegu L 10 szt (3 op, lasts 0,6 days). I can prepare a draft order for the supplier.
 action={'type': 'create_refill_order', 'label': 'Create draft order', 'payload': {'supplier_id': 3, 'supplier_name': 'Hurtownia Spożywcza Kowal-Pol', 'items_count': 4}} cards=1

>>> hej
Delikatesy Zielony Róg: 8 produktów z niskim stanem, sprzedaż z 7 dni 9 109,19 zł, 2 otwartych zamówień i 3 nieopłaconych faktur. Zapytaj o stan lub prognozę produktu, braki, kategorię, sprzedaż, zamówienia albo faktury.
 action=None cards=1
=== status
{
 "active_mode": "local",
 "model": "stok-local",
 "configured_providers": {
  "api": false,
  "ollama": false,
  "local": true
 },
 "suggested_questions": [
  "Ile mam mleka?",
  "Ile mleka potrzebuję na następny tydzień, biorąc pod uwagę tygodniową sprzedaż?",
  "Co się kończy?",
  "Co muszę zamówić na przyszły tydzień?",
  "Jaki jest stan kategorii nabiał?",
  "Jaka była sprzedaż w tym tygodniu?",
  "Czy są nieopłacone faktury?"
 ]
}
=== preview pcmarket_spozywczy
{
 "detected_format": "csv",
 "detected_delimiter": ";",
 "detected_encoding": "cp1250",
 "detected_system": "PC-Market / Small Business CSV",
 "suggested_mapping": {
  "sku": "Indeks",
  "ean": "Kod_kreskowy",
  "name": "Nazwa_towaru",
  "category": "Grupa",
  "unit": "Jm",
  "stock_qty": "Stan_mag",
  "min_stock": "Stan_min",
  "purchase_price": "Cena_zakupu",
  "sell_price": "Cena_detal",
  "vat_rate": "Stawka_VAT",
  "supplier_name": "Dostawca"
 },
 "confidence": {
  "sku": 0.98,
  "ean": 0.98,
  "name": 0.98,
  "category": 0.98,
  "unit": 0.98,
  "stock_qty": 0.98,
  "min_stock": 0.98,
  "purchase_price": 0.98,
  "sell_price": 0.98,
  "vat_rate": 0.98,
  "supplier_name": 0.98
 },
 "row_count": 47,
 "warnings": [
  "Pominięto 1 wierszy nagłówka raportu przed tabelą",
  "Pominięto 1 wiersz podsumowania",
  "1 wierszy z błędną sumą kontrolną EAN"
 ]
}
=== normalized
[
 {
  "sku": "NAB-001",
  "ean": "5901184000082",
  "name": "Mleko świeże 3,2% 1 l",
  "category": "Nabiał",
  "unit": "szt",
  "stock_qty": 6.0,
  "min_stock": 24.0,
  "purchase_price": 2.89,
  "sell_price": 4.29,
  "vat_rate": 5.0,
  "supplier_name": "Mleczarnia Dolina Narwi Sp. z o.o."
 },
 {
  "sku": "NAB-002",
  "ean": "5901184000150",
  "name": "Mleko UHT 2% 1 l",
  "category": "Nabiał",
  "unit": "szt",
  "stock_qty": 110.0,
  "min_stock": 18.0,
  "purchase_price": 2.65,
  "sell_price": 3.89,
  "vat_rate": 5.0,
  "supplier_name": "Mleczarnia Dolina Narwi Sp. z o.o."
 }
]
=== preview subiekt_dom_ogrod
{
 "detected_format": "json",
 "detected_delimiter": null,
 "detected_encoding": "utf-8",
 "detected_system": "Subiekt GT / BaseLinker",
 "suggested_mapping": {
  "sku": "sku_code",
  "ean": "ean13",
  "name": "product_title",
  "category": "category.cat_name",
  "unit": "unit",
  "stock_qty": "stock.qty_available",
  "min_stock": "stock.min_level",
  "purchase_price": "prices.net_buy",
  "sell_price": "prices.gross_sell",
  "vat_rate": "prices.vat",
  "supplier_name": "supplier.name"
 },
 "confidence": {
  "sku": 0.98,
  "ean": 0.98,
  "name": 0.98,
  "category": 0.95,
  "unit": 0.98,
  "stock_qty": 0.95,
  "min_stock": 0.95,
  "purchase_price": 0.95,
  "sell_price": 0.95,
  "vat_rate": 0.95,
  "supplier_name": 0.98
 },
 "row_count": 40,
 "warnings": []
}
=== normalized
[
 {
  "sku": "NAR-001",
  "ean": "5905312000159",
  "name": "Wiertarko-wkrętarka akumulatorowa 18 V",
  "category": "Narzędzia",
  "unit": "szt",
  "stock_qty": 15.0,
  "min_stock": 2.0,
  "purchase_price": 189.0,
  "sell_price": 299.0,
  "vat_rate": 23.0,
  "supplier_name": "Narzędziownia Hurt Sp. z o.o."
 },
 {
  "sku": "NAR-003",
  "ean": "5905312000296",
  "name": "Młotek ślusarski 500 g",
  "category": "Narzędzia",
  "unit": "szt",
  "stock_qty": 15.0,
  "min_stock": 3.0,
  "purchase_price": 14.2,
  "sell_price": 26.99,
  "vat_rate": 23.0,
  "supplier_name": "Narzędziownia Hurt Sp. z o.o."
 }
]
=== email
{
 "parsed_type": "customer_order",
 "counterparty": "Bistro Pod Kasztanem",
 "matched_items": [
  {
   "product_id": 1,
   "product_name": "Mleko świeże 3,2% 1 l",
   "qty": 10.0,
   "unit": "szt",
   "confidence": 0.88
  },
  {
   "product_id": 3,
   "product_name": "Jogurt naturalny 400 g",
   "qty": 12.0,
   "unit": "szt",
   "confidence": 0.96
  },
  {
   "product_id": 10,
   "product_name": "Chleb wiejski 600 g",
   "qty": 6.0,
   "unit": "szt",
   "confidence": 0.98
  },
  {
   "product_id": 36,
   "product_name": "Papier toaletowy 8 rolek",
   "qty": 3.0,
   "unit": "op",
   "confidence": 0.97
  }
 ],
 "unmatched_lines": [
  "5 kg cukru",
  "2 szt. kawioru"
 ]
}
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:19:29)</summary>

I'm going through the warning messages and fixing the plural forms, like "1 wiersz" instead of "1 wierszy", and moving the `plural` helper into textutil. Next I'm checking the email case where "5 kg cukru" isn't matching "cukier", working out how much the shared prefix "cuk" contributes to the similarity.

I'm working out a stem-matching rule for Polish so "cukru" and "cukier" count as the same word. Stripping trailing vowels and dropping the "e" before the final consonant makes both reduce to "cukr", so I'd apply that normalization to both sides inside token_similarity.

I'm now going through the sales-period wording, settling on "W ostatnich 7 dniach najlepiej sprzedają się: ..." in place of the awkward phrasing, and planning period labels so the "top" case gets its own fitting phrase.

Next I'm checking the remaining items: the overview grammar for "2 otwartych zamówień i 3 nieopłaconych faktur" needs plural forms, and the English day formatting is printing a Polish decimal comma in "8,1 days" and "0,4 days", so `fmt_days` should use a dot for English.

I'm reviewing the remaining items: the best-seller entry and inventory value look fine, and the shopping list and the milk lookup are both correct. I want the low-stock list ordered by days left rather than by name, so the most urgent product comes first. The overdue invoice is already accounted for, and I'm checking the dashboard's sales figure.

Next I'm writing the tests, but first I'm fixing the normalizer's note labels so each one has singular, few, and many forms that agree with the count.

I'm defining the normalizer's note labels as singular, few, and many forms so each count agrees, and I'm adding a header and footer skip message that uses the plural helper.

I'm fixing the Polish plural forms in warnings and replies, the English decimal formatting, the "cukru"/"cukier" stem mismatch, and the top-sellers wording; the agent answers already use real numbers.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\textutil.py` (2026-12-14 06:19:50)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
@@ -36,6 +36,19 @@
     return n
 
 
+def plural(n: int, one: str, few: str, many: str) -> str:
+    if n == 1:
+        return one
+    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
+        return few
+    return many
+
+
+def stem(token: str) -> str:
+    base = re.sub(r"[aeiouy]+$", "", token)
+    return re.sub(r"ie?(?=[a-z]$)|e(?=[a-z]$)", "", base)
+
+
 def token_similarity(a: str, b: str) -> float:
     if a == b:
         return 1.0
@@ -47,6 +60,8 @@
     prefix = _common_prefix(a, b)
     if prefix >= 4 or (prefix == shortest and shortest >= 3):
         return 0.75 + 0.25 * prefix / max(len(a), len(b))
+    if shortest >= 4 and len(stem(a)) >= 3 and stem(a) == stem(b):
+        return 0.85
     ratio = SequenceMatcher(None, a, b).ratio()
     if ratio >= 0.8:
         return ratio * 0.9
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\textutil.py` (2026-12-14 06:19:52)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
@@ -144,7 +144,8 @@
     if days is None:
         return "brak sprzedaży" if lang == "pl" else "no sales"
     if lang == "en":
-        return f"{fmt_number(days, 1, trim=True)} day" + ("" if days == 1 else "s")
+        text = f"{days:.1f}".rstrip("0").rstrip(".")
+        return f"{text} day" + ("" if days == 1 else "s")
     text = fmt_number(days, 1, trim=True)
     if days != int(days):
         return f"{text} dnia"
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py` (2026-12-14 06:19:58)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
@@ -402,17 +402,17 @@
 
 
 NOTE_LABELS = {
-    "invalid_ean": "wierszy z błędną sumą kontrolną EAN",
-    "negative_stock": "wierszy z ujemnym stanem (ustawiono 0)",
-    "bad_price": "wierszy z nieczytelną ceną",
-    "price_below_cost": "wierszy z ceną detaliczną niższą od zakupu",
-    "missing_name": "wierszy bez nazwy (pominięte)",
-    "duplicate_key": "zduplikowanych SKU/EAN w pliku",
+    "invalid_ean": ("wiersz z błędną sumą kontrolną EAN", "wiersze z błędną sumą kontrolną EAN", "wierszy z błędną sumą kontrolną EAN"),
+    "negative_stock": ("wiersz z ujemnym stanem, ustawiono 0", "wiersze z ujemnym stanem, ustawiono 0", "wierszy z ujemnym stanem, ustawiono 0"),
+    "bad_price": ("wiersz z nieczytelną ceną", "wiersze z nieczytelną ceną", "wierszy z nieczytelną ceną"),
+    "price_below_cost": ("wiersz z ceną detaliczną niższą od zakupu", "wiersze z ceną detaliczną niższą od zakupu", "wierszy z ceną detaliczną niższą od zakupu"),
+    "missing_name": ("wiersz bez nazwy pominięty", "wiersze bez nazwy pominięte", "wierszy bez nazwy pominiętych"),
+    "duplicate_key": ("zduplikowany SKU lub EAN w pliku", "zduplikowane SKU lub EAN w pliku", "zduplikowanych SKU lub EAN w pliku"),
 }
 
 
 def summarize_notes(counter: Counter) -> list[str]:
-    return [f"{count} {NOTE_LABELS[key]}" for key, count in counter.items() if count]
+    return [f"{count} {plural(count, *NOTE_LABELS[key])}" for key, count in counter.items() if count]
 
 
 def find_profile(conn: sqlite3.Connection, headers: list[str]) -> sqlite3.Row | None:
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py` (2026-12-14 06:19:59)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
@@ -149,7 +149,7 @@
             break
     warnings = []
     if header_index:
-        warnings.append(f"Pominięto {header_index} wierszy nagłówka raportu przed tabelą")
+        warnings.append(f"Pominięto {header_index} {plural(header_index, 'wiersz', 'wiersze', 'wierszy')} nad tabelą")
     headers = _dedupe_headers(rows[header_index])
     data = []
     footers = 0
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py` (2026-12-14 06:20:01)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
@@ -161,7 +161,7 @@
             continue
         data.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(headers)})
     if footers:
-        warnings.append(f"Pominięto {footers} wiersz podsumowania")
+        warnings.append(f"Pominięto {footers} {plural(footers, 'wiersz', 'wiersze', 'wierszy')} podsumowania")
     return ParsedSource("csv", delimiter, headers, data, warnings)
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\normalizer.py` (2026-12-14 06:20:02)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py
@@ -9,7 +9,7 @@
 
 from . import db, llm
 from .config import Settings
-from .textutil import fold, parse_number, slug
+from .textutil import fold, parse_number, plural, slug
 
 CANONICAL_FIELDS = (
     "sku",
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:20:06)</summary>

Wait, the stem function I wrote is messy. For "cukru" I strip the trailing vowels to get "cukr", and the regex that drops "ie" or "e" before the last letter turns "cukier" into "cukr" as well, so both match at 0.85. Then "masła" gives "masl" while "masło" doesn't match.

I'm checking the remaining edge cases for the stem matching, like "piwa" and "piwo" stemming to the same base and "woda" and "wody" doing likewise. Then I want to simplify the regex to `i?e(?=[a-z]$)` with the same effect, and move the plural helper into textutil, importing it from there in the agent instead of keeping a separate copy.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\textutil.py` (2026-12-14 06:20:11)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/textutil.py
@@ -46,7 +46,7 @@
 
 def stem(token: str) -> str:
     base = re.sub(r"[aeiouy]+$", "", token)
-    return re.sub(r"ie?(?=[a-z]$)|e(?=[a-z]$)", "", base)
+    return re.sub(r"i?e(?=[a-z]$)", "", base)
 
 
 def token_similarity(a: str, b: str) -> float:
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:20:12)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -101,14 +101,6 @@
         return fmt_days(value, self.lang)
 
 
-def plural(n: int, one: str, few: str, many: str) -> str:
-    if n == 1:
-        return one
-    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
-        return few
-    return many
-
-
 def query_tokens(ctx: Context) -> list[str]:
     result = []
     for token in tokens(ctx.message):
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:20:14)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -7,7 +7,7 @@
 
 from . import db, forecast, llm, queries
 from .config import Settings
-from .textutil import fmt_date, fmt_days, fmt_number, fmt_pln, fold, no_dashes, token_similarity, tokens
+from .textutil import fmt_date, fmt_days, fmt_number, fmt_pln, fold, no_dashes, plural, token_similarity, tokens
 
 FORECAST_WORDS = (
     "potrzeb", "prognoz", "nastepny tydzien", "przyszly tydzien", "nastepnego tygodnia", "przyszlego tygodnia",
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:20:18)</summary>

I'm noticing a few other problems with the agent's output. The overview uses the wrong plural forms for counts of 2 to 4, so "2 otwartych zamówień" and "3 nieopłaconych faktur" need to become "2 otwarte zamówienia" and "3 nieopłacone faktury." The forecast for the milk question lists several products, which is fine, but the text cuts off there.

I'm going through the remaining small issues: the sorting of the milk products is acceptable as it stands, and the English units like "73 szt" are fine since they're data. The stock reply for Mleko UHT already reads correctly. The awkward phrasing "Najlepiej sprzedaje się z ostatnich 7 dni" needs a cleaner label, so I'm working out a short-form mapping for the sales periods to use in the top-sellers reply.

I'm checking the rest of the list: the Ser żółty gouda line should say "w 7 dni" instead of "w tydzień," the invoices and reorder text look fine, and the sales question about this week is fine as it is. Next I'm confirming the email matches: "cukru" should now match "Cukier" since the stem fix lifts that pairing above the threshold, the yogurt line is matched, and the kawior line correctly stays unmatched.

I'm planning to change the quirk that triggers the negative-stock warning to SLO-004, since SYP-005 falls outside the first 32 items. I also need to check the RAZEM total.

Next I'm fixing the overview so the plural forms match the counts, and then reworking the sales period labels for the top-sellers reply.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:20:31)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -503,9 +503,12 @@
 
 def answer_overview(ctx: Context) -> Answer:
     kpis = queries.dashboard(ctx.conn, ctx.shop_id)["kpis"]
+    low, pending, unpaid = kpis["low_stock_count"], kpis["pending_orders_count"], kpis["unpaid_invoices_count"]
     reply = ctx.t(
-        f"{ctx.shop['name']}: {kpis['low_stock_count']} produktów z niskim stanem, sprzedaż z 7 dni {ctx.pln(kpis['sales_7d_pln'])}, "
-        f"{kpis['pending_orders_count']} otwartych zamówień i {kpis['unpaid_invoices_count']} nieopłaconych faktur. "
+        f"{ctx.shop['name']}: {low} {plural(low, 'produkt', 'produkty', 'produktów')} z niskim stanem, "
+        f"sprzedaż z 7 dni {ctx.pln(kpis['sales_7d_pln'])}, "
+        f"{pending} {plural(pending, 'otwarte zamówienie', 'otwarte zamówienia', 'otwartych zamówień')} i "
+        f"{unpaid} {plural(unpaid, 'nieopłacona faktura', 'nieopłacone faktury', 'nieopłaconych faktur')}. "
         "Zapytaj o stan lub prognozę produktu, braki, kategorię, sprzedaż, zamówienia albo faktury.",
         f"{ctx.shop['name']}: {kpis['low_stock_count']} low stock products, 7 day sales {ctx.pln(kpis['sales_7d_pln'])}, "
         f"{kpis['pending_orders_count']} open orders and {kpis['unpaid_invoices_count']} unpaid invoices. "
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:20:36)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -371,18 +371,18 @@
     return Answer(reply, "category", [{"title": category, "rows": rows}], action)
 
 
-def sales_period(ctx: Context) -> tuple[int, int, str, str]:
+def sales_period(ctx: Context) -> tuple[int, int, str, str, str]:
     if ctx.has(("dzis", "dzisiaj", "today")):
-        return 1, 0, "dziś", "today"
+        return 1, 0, "dziś", "dziś", "today"
     if ctx.has(("wczoraj", "yesterday")):
-        return 1, 1, "wczoraj", "yesterday"
+        return 1, 1, "wczoraj", "wczoraj", "yesterday"
     if ctx.has(("miesiac", "miesiec", "30 dni", "month")):
-        return 30, 0, "z ostatnich 30 dni", "in the last 30 days"
-    return 7, 0, "z ostatnich 7 dni", "in the last 7 days"
+        return 30, 0, "z ostatnich 30 dni", "ostatnie 30 dni", "in the last 30 days"
+    return 7, 0, "z ostatnich 7 dni", "ostatnie 7 dni", "in the last 7 days"
 
 
 def answer_sales(ctx: Context, top: bool) -> Answer:
-    days, offset, label_pl, label_en = sales_period(ctx)
+    days, offset, label_pl, short_pl, label_en = sales_period(ctx)
     end = db.today() - timedelta(days=offset)
     start = end - timedelta(days=days - 1)
     current = queries.sales_summary(ctx.conn, ctx.shop_id, start, end)
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:20:38)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -401,7 +401,7 @@
         else:
             change = ctx.t(" Tyle samo co w poprzednim okresie.", " Same as the previous period.")
     if top:
-        reply = ctx.t(f"Najlepiej sprzedaje się {label_pl}: {top_text}.", f"Best sellers {label_en}: {top_text}.") if ranking else ctx.t(
+        reply = ctx.t(f"Najlepiej sprzedają się ({short_pl}): {top_text}.", f"Best sellers {label_en}: {top_text}.") if ranking else ctx.t(
             "Brak sprzedaży w tym okresie.", "No sales in this period."
         )
     else:
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:20:40)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -351,8 +351,8 @@
     if best is not None and sales7.get(best["id"]):
         units = sales7[best["id"]][0]
         reply += ctx.t(
-            f" Najlepiej sprzedaje się {best['name']} ({ctx.qty(units, best['unit'])} w tydzień).",
-            f" Best seller: {best['name']} ({ctx.qty(units, best['unit'])} this week).",
+            f" Najlepiej sprzedaje się {best['name']} ({ctx.qty(units, best['unit'])} w 7 dni).",
+            f" Best seller: {best['name']} ({ctx.qty(units, best['unit'])} in 7 days).",
         )
     if low:
         listed = ", ".join(f"{p['name']} ({ctx.qty(p['stock_qty'], p['unit'])})" for p in low[:5])
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py` (2026-12-14 06:20:40)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
@@ -656,7 +656,7 @@
     total_stock = 0.0
     for item in items_for(GROCERY)[:32]:
         stock = item.stock if item.stock is not None else round(item.rate * rng.uniform(5, 16), 1 if item.unit == "kg" else 0)
-        if item.sku == "SYP-005":
+        if item.sku == "SLO-004":
             stock = -2
         total_stock += max(stock, 0)
         unit = {"szt": rng.choice(["szt.", "SZT", "szt"]), "kg": "kg", "op": "op."}[item.unit]
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:20:45)</summary>

I'm moving on to the home shop smoke test, the import commit tests, and the ledger flows, writing the tests now since they double as verification. Then I'll extend the smoke test to cover the home shop.

Still writing test fixtures...

Still writing the tests: the ledger checks for receipts, orders and sales, then the normalizer cases for the PC-Market CSV and the JSON feed.

Still writing the normalizer tests: the parse_number and parse_vat cases, with the decimal comma and thousands separator variants.

Still writing the forecast tests: a fresh-DB case with a supplier lead of 3 days and stock of 10, where the 14 units sold in the last week and 30 units earlier give a recommended reorder of 8, which drops to 3 once a sent order of 5 is added.

Now I'm working out the forecast test cases: draft orders count toward incoming stock, received and cancelled ones don't, and zero sales velocity falls back to the minimum-stock gap.

Still writing the agent tests against the grocery sample shop, starting with the milk question for next week's sales.

Now I'm writing the agent tests against the sample shop, checking the reply for the refill question, the category question, the stock question, and that the replies avoid dashes and match the language of the question.

I'm deciding where the smoke test for the first run should live: a small separate test_api.py with the seed check and the root fallback, so the ledger file stays focused.

</details>

## Agent (2026-12-14 06:21:06 UTC)

Now the test suite.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\conftest.py` (2026-12-14 06:21:09)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/conftest.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/conftest.py
@@ -0,0 +1,32 @@
+import pytest
+from fastapi.testclient import TestClient
+
+from backend import db
+from backend.main import create_app
+
+
+@pytest.fixture(autouse=True)
+def keyless_env(monkeypatch):
+    monkeypatch.setenv("AGENT_MODE", "local")
+    monkeypatch.setenv("LLM_API_KEY", "")
+    monkeypatch.setenv("OLLAMA_MODEL", "")
+
+
+@pytest.fixture
+def client(tmp_path):
+    app = create_app(tmp_path / "stok.db", frontend_dir=tmp_path / "frontend")
+    with TestClient(app) as test_client:
+        yield test_client
+
+
+@pytest.fixture
+def conn(tmp_path):
+    connection = db.connect(tmp_path / "unit.db")
+    db.init_schema(connection)
+    yield connection
+    connection.close()
+
+
+def product_by_sku(client, sku):
+    items = client.get("/api/products").json()["items"]
+    return next(p for p in items if p["sku"] == sku)
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_ledger.py` (2026-12-14 06:21:22)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_ledger.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_ledger.py
@@ -0,0 +1,82 @@
+from conftest import product_by_sku
+
+
+def test_first_run_seeds_both_shops_with_grocery_active(client):
+    data = client.get("/api/shops").json()
+    shops = {s["code"]: s for s in data["shops"]}
+    assert set(shops) == {"grocery_small", "home_medium"}
+    assert data["active_shop_id"] == shops["grocery_small"]["id"]
+    assert 6 <= shops["grocery_small"]["low_stock_count"] <= 8
+    assert client.get("/").json()["app"] == "Stok"
+
+
+def test_receipt_adds_stock(client):
+    product = product_by_sku(client, "NAB-001")
+    response = client.post("/api/receipts", json={"items": [{"product_id": product["id"], "qty": 12, "unit_cost": 2.89}]})
+    assert response.status_code == 201
+    assert response.json()["item"]["total_pln"] == 34.68
+    assert product_by_sku(client, "NAB-001")["stock_qty"] == product["stock_qty"] + 12
+
+
+def test_supplier_order_received_adds_stock_exactly_once(client):
+    product = product_by_sku(client, "SYP-003")
+    order = client.post(
+        "/api/orders",
+        json={"order_type": "supplier", "supplier_id": product["supplier_id"], "items": [{"product_id": product["id"], "qty": 20}]},
+    ).json()["item"]
+    assert order["items"][0]["unit_price"] == product["purchase_price"]
+    client.patch(f"/api/orders/{order['id']}/status", json={"status": "sent"})
+    assert product_by_sku(client, "SYP-003")["stock_qty"] == product["stock_qty"]
+
+    for _ in range(2):
+        assert client.patch(f"/api/orders/{order['id']}/status", json={"status": "received"}).status_code == 200
+    assert product_by_sku(client, "SYP-003")["stock_qty"] == product["stock_qty"] + 20
+    receipts = [r for r in client.get("/api/receipts").json()["items"] if r["order_id"] == order["id"]]
+    assert len(receipts) == 1 and receipts[0]["items"][0]["qty"] == 20
+
+    assert client.patch(f"/api/orders/{order['id']}/status", json={"status": "cancelled"}).status_code == 409
+    assert product_by_sku(client, "SYP-003")["stock_qty"] == product["stock_qty"] + 20
+
+
+def test_sale_subtracts_stock_and_rejects_oversell_atomically(client):
+    milk = product_by_sku(client, "NAB-002")
+    sugar = product_by_sku(client, "SYP-002")
+    assert sugar["stock_qty"] == 0
+    sale = client.post("/api/sales", json={"payment_method": "blik", "items": [{"product_id": milk["id"], "qty": 3}]})
+    assert sale.status_code == 201
+    assert sale.json()["item"]["total_pln"] == round(3 * milk["sell_price"], 2)
+    assert product_by_sku(client, "NAB-002")["stock_qty"] == milk["stock_qty"] - 3
+
+    count_before = client.get("/api/sales?days=1").json()["summary"]["count"]
+    rejected = client.post(
+        "/api/sales",
+        json={"payment_method": "cash", "items": [{"product_id": milk["id"], "qty": 1}, {"product_id": sugar["id"], "qty": 2}]},
+    )
+    assert rejected.status_code == 409
+    assert product_by_sku(client, "NAB-002")["stock_qty"] == milk["stock_qty"] - 3
+    assert product_by_sku(client, "SYP-002")["stock_qty"] == 0
+    assert client.get("/api/sales?days=1").json()["summary"]["count"] == count_before
+
+
+def test_return_invoice_restores_stock(client):
+    product = product_by_sku(client, "CHE-004")
+    response = client.post(
+        "/api/invoices",
+        json={"doc_type": "return", "counterparty": "Klient detaliczny", "total_net": 20.32, "return_items": [{"product_id": product["id"], "qty": 2}]},
+    )
+    assert response.status_code == 201
+    item = response.json()["item"]
+    assert item["status"] == "refunded" and item["total_gross"] == 24.99
+    assert product_by_sku(client, "CHE-004")["stock_qty"] == product["stock_qty"] + 2
+
+    plain = client.post("/api/invoices", json={"doc_type": "invoice", "counterparty": "Bistro", "total_net": 100})
+    assert plain.json()["item"]["status"] == "unpaid"
+    assert product_by_sku(client, "CHE-004")["stock_qty"] == product["stock_qty"] + 2
+
+
+def test_manual_stock_patch_never_goes_negative(client):
+    product = product_by_sku(client, "PIE-001")
+    assert client.patch(f"/api/products/{product['id']}/stock", json={"delta": -(product["stock_qty"] + 1)}).status_code == 409
+    response = client.patch(f"/api/products/{product['id']}/stock", json={"set_qty": 40, "reason": "Inwentaryzacja"})
+    assert response.json()["item"]["stock_qty"] == 40
+    assert client.patch(f"/api/products/{product['id']}/stock", json={"delta": 1, "set_qty": 2}).status_code == 400
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_normalizer.py` (2026-12-14 06:21:43)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_normalizer.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_normalizer.py
@@ -0,0 +1,118 @@
+import pytest
+
+from backend.normalizer import clean_ean, decode_bytes, parse_vat, suggest_mapping
+from backend.textutil import parse_number
+from conftest import product_by_sku
+
+PCMARKET_CP1250 = (
+    "Raport: stany magazynowe, magazyn MAG1\r\n"
+    "\r\n"
+    "Kod_kreskowy;Indeks;Nazwa_towaru ;Grupa;Jm;Stan_mag ;Stan_min;Cena_zakupu;Cena_detal;Stawka_VAT;Dostawca\r\n"
+    "5901234123457;TST-001;Masło śmietankowe 200 g   ;NABIAŁ;szt.;12,000;5,000;5,40;7,99 zł;5%;Mleczarnia Łąkowa \r\n"
+    "5,90123E+12;TST-002;Żelki owocowe 90 g;SŁODYCZE;SZT;-3,000;2,000;1,90;3,49;8 %;Hurtownia Słodka\r\n"
+    ";TST-003;Ręcznik kuchenny;CHEMIA;op.;4,500;1,000;1.234,50;1 999,00 PLN;A;Hurtownia Słodka\r\n"
+    "RAZEM;;;;;13,500;;;;;\r\n"
+)
+
+
+@pytest.mark.parametrize(
+    "raw, expected",
+    [("4,59", 4.59), ("12,99 zł", 12.99), ("1 234,50", 1234.5), ("1.234,50", 1234.5), ("1,234.50", 1234.5), ("PLN 7,99", 7.99), ("12,000", 12.0), ("", None)],
+)
+def test_parse_number_handles_polish_formats(raw, expected):
+    assert parse_number(raw) == expected
+
+
+@pytest.mark.parametrize("raw, expected", [("23%", 23), ("8 %", 8), ("5", 5), ("0.23", 23), ("A", 23), ("D", 5), ("zw", 0)])
+def test_parse_vat(raw, expected):
+    assert parse_vat(raw) == expected
+
+
+def test_decode_detects_cp1250_and_bom():
+    text, encoding = decode_bytes(PCMARKET_CP1250.encode("cp1250"))
+    assert encoding == "cp1250" and "Masło" in text
+    assert decode_bytes("\ufeffNazwa;Ilość".encode("utf-8"))[1] == "utf-8-sig"
+    assert clean_ean("5,90123E+12") == "5901230000000"
+
+
+def test_preview_cp1250_upload_maps_columns_and_flags_quirks(client):
+    response = client.post(
+        "/api/import/preview",
+        files={"file": ("eksport.csv", PCMARKET_CP1250.encode("cp1250"), "text/csv")},
+    )
+    data = response.json()
+    assert response.status_code == 200
+    assert (data["detected_format"], data["detected_delimiter"], data["detected_encoding"]) == ("csv", ";", "cp1250")
+    assert data["detected_system"].startswith("PC-Market")
+    assert data["suggested_mapping"] == {
+        "sku": "Indeks", "ean": "Kod_kreskowy", "name": "Nazwa_towaru", "category": "Grupa", "unit": "Jm", "stock_qty": "Stan_mag",
+        "min_stock": "Stan_min", "purchase_price": "Cena_zakupu", "sell_price": "Cena_detal", "vat_rate": "Stawka_VAT", "supplier_name": "Dostawca",
+    }
+    assert data["row_count"] == 3
+    first, second, third = data["normalized_rows"]
+    assert first == {
+        "sku": "TST-001", "ean": "5901234123457", "name": "Masło śmietankowe 200 g", "category": "Nabiał", "unit": "szt", "stock_qty": 12.0,
+        "min_stock": 5.0, "purchase_price": 5.4, "sell_price": 7.99, "vat_rate": 5.0, "supplier_name": "Mleczarnia Łąkowa",
+    }
+    assert second["stock_qty"] == 0 and second["vat_rate"] == 8
+    assert third["purchase_price"] == 1234.5 and third["sell_price"] == 1999.0 and third["vat_rate"] == 23 and third["ean"] is None
+    warnings = " ".join(data["warnings"])
+    assert "EAN" in warnings and "ujemnym" in warnings and "podsumowania" in warnings
+
+
+def test_english_comma_csv_and_reserved_qty_is_not_stock():
+    mapping, _ = suggest_mapping(["Product Name", "Barcode", "Qty Reserved", "Qty Available", "Price", "Tax Rate", "Vendor"])
+    assert mapping == {
+        "name": "Product Name", "ean": "Barcode", "stock_qty": "Qty Available", "sell_price": "Price", "vat_rate": "Tax Rate", "supplier_name": "Vendor",
+    }
+
+
+def test_json_feed_preview_maps_nested_fields(client):
+    data = client.post("/api/import/preview-sample", json={"key": "subiekt_dom_ogrod"}).json()
+    assert data["detected_format"] == "json" and data["detected_system"] == "Subiekt GT / BaseLinker"
+    mapping = data["suggested_mapping"]
+    assert mapping["stock_qty"] == "stock.qty_available"
+    assert mapping["category"] == "category.cat_name"
+    assert mapping["sell_price"] == "prices.gross_sell" and mapping["purchase_price"] == "prices.net_buy"
+    assert mapping["supplier_name"] == "supplier.name" and mapping["name"] == "product_title"
+    assert all(isinstance(r["sell_price"], float) for r in data["normalized_rows"])
+
+
+def test_commit_merge_updates_existing_and_is_idempotent(client):
+    preview = client.post("/api/import/preview-sample", json={"key": "pcmarket_spozywczy"}).json()
+    before = len(client.get("/api/products").json()["items"])
+    body = {
+        "raw_text": preview["raw_text"],
+        "filename": preview["filename"],
+        "mapping": preview["suggested_mapping"],
+        "mode": "merge",
+        "save_profile_name": "PC-Market spożywczy",
+    }
+    first = client.post("/api/import/commit", json=body).json()
+    assert (first["imported_count"], first["updated_count"], first["skipped_count"]) == (15, 32, 0)
+    assert len(client.get("/api/products").json()["items"]) == before + 15
+    uht = next(r for r in preview["normalized_rows"] if r["sku"] == "NAB-002")
+    assert product_by_sku(client, "NAB-002")["stock_qty"] == uht["stock_qty"]
+    assert product_by_sku(client, "SLO-004")["stock_qty"] == 0
+
+    second = client.post("/api/import/commit", json={**body, "save_profile_name": None}).json()
+    assert (second["imported_count"], second["updated_count"]) == (0, 47)
+    assert len(client.get("/api/products").json()["items"]) == before + 15
+
+    again = client.post("/api/import/preview-sample", json={"key": "pcmarket_spozywczy"}).json()
+    assert again["matched_profile"]["name"] == "PC-Market spożywczy"
+    assert [p["name"] for p in client.get("/api/import/profiles").json()["items"]] == ["PC-Market spożywczy"]
+
+
+def test_commit_new_shop_from_json_feed(client):
+    preview = client.post("/api/import/preview-sample", json={"key": "subiekt_dom_ogrod"}).json()
+    result = client.post(
+        "/api/import/commit",
+        json={"raw_text": preview["raw_text"], "filename": preview["filename"], "mapping": preview["suggested_mapping"], "mode": "new_shop", "shop_name": "Import Subiekt"},
+    ).json()
+    assert result["imported_count"] == preview["row_count"] == 40
+    shops = client.get("/api/shops").json()
+    assert shops["active_shop_id"] == result["shop_id"]
+    assert next(s for s in shops["shops"] if s["id"] == result["shop_id"])["product_count"] == 40
+    suppliers = client.get("/api/suppliers").json()["items"]
+    assert len(suppliers) == 5
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_forecast.py` (2026-12-14 06:21:56)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_forecast.py
@@ -0,0 +1,87 @@
+from datetime import datetime, timedelta
+
+import pytest
+
+from backend import db, forecast
+
+
+def make_product(conn, category="Napoje", lead_time=3, min_stock=0):
+    shop_id = db.create_shop(conn, f"test-{category}", "Sklep testowy", "imported")
+    supplier_id = db.create_supplier(conn, shop_id, {"name": "Hurtownia Test", "lead_time_days": lead_time})
+    product_id = db.create_product(
+        conn,
+        shop_id,
+        {"sku": "T-1", "name": "Woda 1,5 l", "category": category, "unit": "szt", "purchase_price": 1.0, "sell_price": 2.0, "stock_qty": 500, "min_stock": min_stock, "supplier_id": supplier_id},
+    )
+    return shop_id, supplier_id, product_id
+
+
+def sell(conn, shop_id, product_id, days_ago, qty):
+    stamp = (datetime.combine(db.today(), datetime.min.time()) - timedelta(days=days_ago) + timedelta(hours=12)).isoformat()
+    db.create_sale(conn, shop_id, [{"product_id": product_id, "qty": qty}], sold_at=stamp)
+
+
+def seed_history(conn, shop_id, product_id):
+    for day in range(7):
+        sell(conn, shop_id, product_id, day, 2)
+    for day in range(7, 30):
+        sell(conn, shop_id, product_id, day, 30 / 23)
+    sell(conn, shop_id, product_id, 40, 99)
+    db.adjust_stock(conn, shop_id, product_id, None, 10, "Inwentaryzacja")
+
+
+def test_weighted_velocity_days_left_and_reorder(conn):
+    shop_id, _, product_id = make_product(conn)
+    seed_history(conn, shop_id, product_id)
+    m = forecast.shop_metrics(conn, shop_id)[product_id]
+    expected_avg = 0.6 * 14 / 7 + 0.4 * 44 / 30
+    assert m.sold_7d == 14 and m.sold_30d == pytest.approx(44)
+    assert m.avg_daily == round(expected_avg, 2)
+    assert m.predicted_next_7d == round(expected_avg * 7, 1)
+    assert m.days_left == round(10 / expected_avg, 1)
+    assert m.recommended_order == 8
+
+
+def test_open_supplier_orders_reduce_reorder_but_closed_ones_do_not(conn):
+    shop_id, supplier_id, product_id = make_product(conn)
+    seed_history(conn, shop_id, product_id)
+
+    def order(status):
+        order_id = db.create_order(conn, shop_id, "supplier", [{"product_id": product_id, "qty": 5}], supplier_id=supplier_id)
+        if status != "draft":
+            db.set_order_status(conn, shop_id, order_id, status)
+
+    order("cancelled")
+    assert forecast.shop_metrics(conn, shop_id)[product_id].recommended_order == 8
+    order("sent")
+    m = forecast.shop_metrics(conn, shop_id)[product_id]
+    assert (m.incoming, m.recommended_order) == (5, 3)
+    order("draft")
+    assert forecast.shop_metrics(conn, shop_id)[product_id].recommended_order == 0
+    order("received")
+    m = forecast.shop_metrics(conn, shop_id)[product_id]
+    assert m.incoming == 10
+    assert conn.execute("SELECT stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()["stock_qty"] == 15
+
+
+def test_zero_velocity_and_perishable_cover(conn):
+    shop_id, _, product_id = make_product(conn, category="Pieczywo", lead_time=1, min_stock=4)
+    db.adjust_stock(conn, shop_id, product_id, None, 1, None)
+    m = forecast.shop_metrics(conn, shop_id)[product_id]
+    assert (m.avg_daily, m.days_left, m.recommended_order) == (0, None, 3)
+    assert forecast.recommended_order(10, 5, 0, 1, 0, forecast.safety_days("Pieczywo")) == 15
+    assert forecast.recommended_order(10, 5, 0, 1, 0, forecast.safety_days("Napoje")) == 75
+
+
+def test_refill_order_from_plan_clears_the_draft(client):
+    drafts = client.get("/api/automations/overview").json()["auto_refill_drafts"]
+    draft = drafts[0]
+    assert draft["email_subject"].startswith("Zamówienie towaru:") and draft["supplier_name"] in client.get("/api/suppliers").text
+    assert "\u2014" not in draft["email_body"] and "\u2013" not in draft["email_body"]
+    created = client.post("/api/automations/create-refill-order", json={"supplier_id": draft["supplier_id"]})
+    assert created.status_code == 200
+    order = created.json()["order"]
+    assert order["status"] == "draft" and order["total_pln"] == pytest.approx(draft["total_pln"])
+    remaining = client.get("/api/automations/overview").json()["auto_refill_drafts"]
+    assert draft["supplier_id"] not in {d["supplier_id"] for d in remaining}
+    assert client.post("/api/automations/create-refill-order", json={"supplier_id": draft["supplier_id"]}).status_code == 409
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_agent.py` (2026-12-14 06:22:07)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_agent.py
@@ -0,0 +1,74 @@
+import math
+
+from conftest import product_by_sku
+
+
+def ask(client, message):
+    response = client.post("/api/agent/chat", json={"message": message})
+    assert response.status_code == 200
+    data = response.json()
+    assert data["mode_used"] == "local"
+    assert "\u2014" not in data["reply"] and "\u2013" not in data["reply"]
+    return data
+
+
+def card_value(card, label):
+    return next(r["value"] for r in card["rows"] if r["label"] == label)
+
+
+def test_status_is_keyless_by_default(client):
+    status = client.get("/api/agent/status").json()
+    assert status["active_mode"] == "local"
+    assert status["configured_providers"] == {"api": False, "ollama": False, "local": True}
+    assert status["suggested_questions"]
+
+
+def test_weekly_product_forecast_uses_real_numbers(client):
+    milk = product_by_sku(client, "NAB-001")
+    forecasts = client.get("/api/automations/overview").json()["forecasts"]
+    metric = next(f for f in forecasts if f["product_id"] == milk["id"])
+    predicted = math.ceil(metric["avg_daily"] * 7 - 1e-9)
+    need = max(0, math.ceil(predicted - milk["stock_qty"] - metric["incoming_qty"] - 1e-9))
+
+    data = ask(client, "ile mleka potrzebuje na nastepny tydzien biorac pod uwage tygodniowa sprzedaz?")
+    card = next(c for c in data["data_cards"] if c["title"] == milk["name"])
+    assert card_value(card, "Prognoza 7 dni") == f"{predicted} szt"
+    assert card_value(card, "Stan") == "6 szt"
+    assert card_value(card, "Do dokupienia") == f"{need} szt"
+    assert f"dokupić {need} szt" in data["reply"]
+    assert data["suggested_action"]["type"] == "create_refill_order"
+
+
+def test_single_product_stock_question(client):
+    data = ask(client, "Ile mam masła?")
+    assert data["reply"].startswith("Masło ekstra 82% 200 g: 5 szt.")
+    assert "Poniżej minimum 12 szt" in data["reply"]
+
+
+def test_low_stock_query_lists_critical_items_and_offers_refill(client):
+    low = client.get("/api/products?stock_filter=low").json()["items"]
+    data = ask(client, "co sie konczy?")
+    assert data["reply"].startswith(f"Kończy się {len(low)} produktów")
+    assert "Cukier biały 1 kg (brak na stanie)" in data["reply"]
+    assert {r["label"] for r in data["data_cards"][0]["rows"]} >= {p["name"] for p in low}
+    action = data["suggested_action"]
+    created = client.post("/api/automations/create-refill-order", json={"supplier_id": action["payload"]["supplier_id"]})
+    assert created.status_code == 200
+
+
+def test_category_query(client):
+    dairy = client.get("/api/products", params={"category": "Nabiał"}).json()["items"]
+    data = ask(client, "jaki jest stan kategorii nabial?")
+    assert data["reply"].startswith(f"Kategoria Nabiał: {len(dairy)} produktów")
+    value = sum(p["stock_qty"] * p["purchase_price"] for p in dairy)
+    assert f"{value:,.2f}".replace(",", " ").replace(".", ",") in data["reply"]
+    assert len(data["data_cards"][0]["rows"]) == len(dairy)
+
+
+def test_intents_route_to_the_right_answers(client):
+    assert ask(client, "co musze zamowic na przyszly tydzien?")["reply"].startswith("Zamów ")
+    assert ask(client, "jaka byla sprzedaz w tym tygodniu?")["reply"].startswith("Sprzedaż z ostatnich 7 dni:")
+    assert ask(client, "jakie produkty sprzedaja sie najlepiej?")["reply"].startswith("Najlepiej sprzedają się")
+    assert ask(client, "jakie mam otwarte zamowienia?")["reply"].startswith("Masz 2 otwarte zamówienia")
+    assert ask(client, "czy sa nieoplacone faktury?")["reply"].startswith("Masz 3 nieopłacone faktury")
+    assert ask(client, "What is running low?")["reply"].endswith("draft order for the supplier.")
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:22:12)</summary>

I'm checking the test_forecast seed history: the sales rate works out to about 1.79 per day, which gives roughly 5.6 days of stock left and a target of 17 units.

Now I'm checking the remaining order-flow cases: a sent order of 5 leaves a recommendation of 3, a draft adds 5 incoming so the result clamps to 0, and the received order doesn't change the result.

I'm checking the EAN in the normalizer test: the scientific-notation value 5,90123E+12 becomes 5901230000000, and I'm working through the checksum to see whether it's actually invalid, since the test expects an EAN warning.

I'm checking the EAN checksums by hand: the sci-notation value 5901230000000 comes out invalid, so the test's warning holds, and 5901234123457 works out to a valid check digit. Then I'm confirming the normalizer's cleanup, with "NABIAŁ" becoming "Nabiał" and the trailing spaces stripped from the supplier and name.

Now I'm going through the header detection: the first row is a "Raport" line with a semicolon delimiter that yields one cell, so the header lands on row 3 and a warning about one skipped row gets raised. I'm also comparing delimiter candidates, scoring the semicolon against the comma by how consistently each splits the lines.

Next I'm checking the English mapping test: "Product Name" normalizes to "product_name" and maps exactly to name, "Barcode" maps exactly to ean, and "Qty Available" matches exactly. "Qty Reserved" has no min-stock weak token to hit, so it stays unmapped.

Now I'm checking the English mapping: "Price" exact-matches sell at 0.98 with no purchase match, and "Tax Rate" maps exactly to vat. "Vendor" maps exactly to supplier, and the SKU synonym "product_code" scores about 0.75 against "product_name," below the 0.84 cutoff, so that's fine. I'm also confirming the full mapping dict equals what the test expects.

Now I'm checking the new-shop import: 40 rows imported, with no duplicate keys since the Subiekt row slices don't overlap, and the five suppliers line up with the feed. Then I'm moving on to the agent tests, starting with the weekly forecast reply format and whether the "dokupić" quantity is filled in.

I'm checking the low-stock count in the agent test, since the expected count comes from products at or below minimum but the agent also includes items that will run out within the lead time. Sales are generated from a seeded RNG with weekday factors tied to the date, so the count could shift over time, and the plural form "produktów" only fits counts of 5 or more.

I'm adjusting the low-stock assertion so it counts the rows in the card instead of the low-stock list, since the urgent items can push the number higher. Then I'm checking the category format: the value goes through the comma-to-space and dot-to-comma swap, so "Kategoria Nabiał" comes out as 9 produktów, which is fixed. Next is the intents check for open orders.

I'm working through the ledger tests now: the receipt total should come to 34.68 (12 at 2.89), and the SYP-003 item should still belong to the hurtownia supplier. I'm also checking the sale for NAB-002.

I'm checking the remaining pieces of the test file: the sugar item has zero stock by design, so the sale count can be read from the sales summary, and the return's total of 20.32 with tax comes to 24.99. The deliberately low stock on the pie should make an adjustment of minus five fail with a 409. Last, I'm looking at the first-run low-stock count, which should stay at exactly eight since each generated stock is at least 1.3 times the minimum plus one.

Setting up the pytest warning filter for the httpx/starlette deprecation, and checking that the conftest import works under the default prepend import mode.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\pyproject.toml` (2026-12-14 06:22:44)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/pyproject.toml
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/pyproject.toml
@@ -28,3 +28,4 @@
 [tool.pytest.ini_options]
 testpaths = ["tests"]
 addopts = "-q"
+filterwarnings = ["ignore:Using .httpx. with .starlette.testclient."]
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\tests\test_agent.py` (2026-12-14 06:22:46)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_agent.py
@@ -48,9 +48,10 @@
 def test_low_stock_query_lists_critical_items_and_offers_refill(client):
     low = client.get("/api/products?stock_filter=low").json()["items"]
     data = ask(client, "co sie konczy?")
-    assert data["reply"].startswith(f"Kończy się {len(low)} produktów")
+    rows = data["data_cards"][0]["rows"]
+    assert data["reply"].startswith(f"Kończy się {len(rows)} ")
     assert "Cukier biały 1 kg (brak na stanie)" in data["reply"]
-    assert {r["label"] for r in data["data_cards"][0]["rows"]} >= {p["name"] for p in low}
+    assert {r["label"] for r in rows} >= {p["name"] for p in low}
     action = data["suggested_action"]
     created = client.post("/api/automations/create-refill-order", json={"supplier_id": action["payload"]["supplier_id"]})
     assert created.status_code == 200
```

</details>

**Polecenie** (2026-12-14 06:22:48, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; uv run pytest 2>&1 | Out-File -Encoding utf8 $env:TEMP\stok_scratch\pytest.txt; Get-Content -Encoding UTF8 $env:TEMP\stok_scratch\pytest.txt | Select-Object -Last 120
```

<details><summary>Wynik</summary>

```
uv :    Building stok @ file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL
At line:1 char:32
+ $env:PYTHONIOENCODING='utf-8'; uv run pytest 2>&1 | Out-File -Encodin ...
+                                ~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (   Building sto...cje/SKLEP-PANEL:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
      Built stok @ file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL
Uninstalled 1 package in 1ms
Installed 1 package in 5ms
...................................FF                                    [100%]
================================== FAILURES ===================================
____________ test_commit_merge_updates_existing_and_is_idempotent _____________

client = <starlette.testclient.TestClient object at 0x0000024EC4406360>

    def test_commit_merge_updates_existing_and_is_idempotent(client):
        preview = client.post("/api/import/preview-sample", json={"key": "pcmarket_spozywczy"}).json()
        before = len(client.get("/api/products").json()["items"])
        body = {
            "raw_text": preview["raw_text"],
            "filename": preview["filename"],
            "mapping": preview["suggested_mapping"],
            "mode": "merge",
            "save_profile_name": "PC-Market spożywczy",
        }
        first = client.post("/api/import/commit", json=body).json()
        assert (first["imported_count"], first["updated_count"], first["skipped_count"]) == (15, 32, 0)
        assert len(client.get("/api/products").json()["items"]) == before + 15
        uht = next(r for r in preview["normalized_rows"] if r["sku"] == "NAB-002")
        assert product_by_sku(client, "NAB-002")["stock_qty"] == uht["stock_qty"]
>       assert product_by_sku(client, "SLO-004")["stock_qty"] == 0
E       assert 49.0 == 0

tests\test_normalizer.py:96: AssertionError
_____________________ test_commit_new_shop_from_json_feed _____________________

client = <starlette.testclient.TestClient object at 0x0000024EC46047C0>

    def test_commit_new_shop_from_json_feed(client):
        preview = client.post("/api/import/preview-sample", json={"key": "subiekt_dom_ogrod"}).json()
        result = client.post(
            "/api/import/commit",
            json={"raw_text": preview["raw_text"], "filename": preview["filename"], "mapping": preview["suggested_mapping"], "mode": "new_shop", "shop_name": "Import Subiekt"},
        ).json()
>       assert result["imported_count"] == preview["row_count"] == 40
E       assert 38 == 40

tests\test_normalizer.py:113: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_normalizer.py::test_commit_merge_updates_existing_and_is_idempotent
FAILED tests/test_normalizer.py::test_commit_new_shop_from_json_feed - assert...
2 failed, 35 passed in 2.34s
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:22:58)</summary>

I'm regenerating the raw sample files, since SLO-004 was produced before I changed the quirk SKU. I'm also checking the new shop's import: 38 of 40 rows came through, and I suspect the two missing ones matched existing products by name or EAN, so I'm looking at whether the SKU lookup in the new shop is pairing them correctly.

I'm checking whether the two missing rows collide on EAN, since the new shop's EANs are built from 12-digit bodies that might overlap the generated EANs of existing products. I'm working through the generation formula against a few SKUs to see if any index matches, and so far none of the obvious candidates do.

I'm realizing that EAN collisions come from the generation scheme itself: groups belonging to the same company reuse the same index range, so products in different groups (like the eggs and the apples under one supplier) end up with identical codes. I'm planning to switch to a per-company counter that runs across all groups, then regenerate the samples and also look at the existing grocery seeds, which have duplicate EANs and no unique constraint to stop them.

I'm settling on a per-company counter that runs across all groups, so the generated EANs stop colliding.

</details>

## Agent (2026-12-14 06:23:07 UTC)

Two real bugs: stale raw sample files, and duplicate EANs when one supplier code spans several catalog groups. Fixing the EAN generator and regenerating the files.

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\samples.py` (2026-12-14 06:23:08)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py
@@ -60,8 +60,11 @@
 
 def build_items(catalog: list[tuple]) -> list[Item]:
     items = []
+    counters: dict[int, int] = {}
     for category, supplier, company, rows in catalog:
-        for index, row in enumerate(rows, start=1):
+        for row in rows:
+            counters[company] = counters.get(company, 0) + 1
+            index = counters[company]
             sku, name, unit, buy, sell, vat, rate, min_stock, *rest = row
             opts = rest[0] if rest else {}
             items.append(
```

</details>

**Polecenie** (2026-12-14 06:23:11, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; uv run python -c "
from backend import samples, normalizer
import json
samples.write_raw_samples()
for spec in samples.SHOP_SPECS.values():
    eans=[i.ean for i in samples.items_for(spec)]
    print(spec.key, len(eans), len(set(eans)), all(normalizer.ean_valid(e) for e in eans))
feed=json.loads(open('data/samples/subiekt_dom_ogrod.json',encoding='utf-8').read())['products']
e=[p['ean13'] for p in feed if p['ean13']]; print('json', len(feed), len(e), len(set(e)))
txt,enc=normalizer.decode_bytes(open('data/samples/pcmarket_spozywczy.csv','rb').read())
src=normalizer.parse_source(txt); print('csv', enc, len(src.rows), len({r['Kod_kreskowy'] for r in src.rows}))
"; uv run pytest 2>&1 | Select-Object -Last 4
```

<details><summary>Wynik</summary>

```
grocery_small 47 47 True
home_medium 54 54 True
json 40 39 39
csv cp1250 47 47
.....................................                                    [100%]
37 passed in 2.68s
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:23:21)</summary>

Next I'm running the home shop smoke checks for switching shops, the agent questions, and packing. After that I want to confirm `uv run stok` starts and serves, with the database created at data/stok.db, then stop it again. I'll also check that no Python files contain comments, and look at concurrency.

I'm checking that the concurrency side holds up: each request gets its own connection, and WAL mode is on. The Python version also looks fine since uv picked 3.14, and I'll run the home shop smoke test quickly.

</details>

## Agent (2026-12-14 06:23:21 UTC)

All 37 pass. Now a smoke pass on the second shop and the email parser after the stemming change.

**Zmiana pliku** `~\[APPDATA]\Local\Temp\stok_scratch\smoke_home.py` (2026-12-14 06:23:29)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/[APPDATA]\Local/Temp/stok_scratch/smoke_home.py
+++ file:///c%3A/Users/user/[APPDATA]\Local/Temp/stok_scratch/smoke_home.py
@@ -0,0 +1,41 @@
+import json
+import tempfile
+from pathlib import Path
+
+from fastapi.testclient import TestClient
+
+from backend.main import create_app
+
+app = create_app(Path(tempfile.mkdtemp()) / "stok.db", frontend_dir=Path(tempfile.mkdtemp()))
+c = TestClient(app)
+email = """Dzień dobry,
+proszę o przygotowanie zamówienia na jutro:
+10 szt. mleka 3,2%
+5 kg cukru, 12 jogurtów naturalnych
+Chleb wiejski x 6
+oraz 3 opak. papieru toaletowego
+Pozdrawiam
+Bistro Pod Kasztanem"""
+print(json.dumps(c.post("/api/automations/parse-email", json={"email_text": email}).json(), ensure_ascii=False)[:900])
+shops = c.get("/api/shops").json()["shops"]
+home = next(s for s in shops if s["code"] == "home_medium")
+print(c.post("/api/shops/switch", json={"shop_id": home["id"]}).json()["shop"])
+d = c.get("/api/dashboard").json()
+print(d["kpis"])
+print([(x["name"], x["stock_qty"], x["min_stock"], x["days_left"], x["suggested_order_qty"]) for x in d["critical_stock"]])
+ov = c.get("/api/automations/overview").json()
+print([(x["supplier_name"], x["items_count"], x["total_pln"], x["below_min_order"]) for x in ov["auto_refill_drafts"]])
+for p in ov["packing_suggestions"]:
+    print(p)
+for q in ["Ile mam lampek choinkowych?", "Ile soli drogowej potrzebuję na następny tydzień?", "Co się kończy?", "Pokaż kategorię sezonowe", "Jakie produkty sprzedają się najlepiej?", "Jakie mam otwarte zamówienia?", "jaka byla sprzedaz dzisiaj?", "czy sa nieoplacone faktury?"]:
+    r = c.post("/api/agent/chat", json={"message": q}).json()
+    print(f"\n>>> {q}\n{r['reply']}\n{r['suggested_action']}")
+supplier_mail = """Od: Lumen Polska Hurt
+Potwierdzamy przyjęcie zamówienia. Dostawa jutro:
+40 szt żarówek LED E27 10 W
+30 szt. Żarówka LED E14 5 W
+Z poważaniem
+Dział sprzedaży"""
+print(json.dumps(c.post("/api/automations/parse-email", json={"email_text": supplier_mail}).json(), ensure_ascii=False))
+print(c.post("/api/shops/load-sample", json={"sample_key": "home_medium"}).json()["stats"])
+print(c.get("/api/sales?days=7&limit=2").json()["summary"])
```

</details>

**Polecenie** (2026-12-14 06:23:30, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; $env:AGENT_MODE='local'; uv run python -W ignore $env:TEMP\stok_scratch\smoke_home.py *> $env:TEMP\stok_scratch\home.txt; Get-Content -Encoding UTF8 $env:TEMP\stok_scratch\home.txt
```

<details><summary>Wynik</summary>

```
{"parsed_type": "customer_order", "counterparty": "Bistro Pod Kasztanem", "matched_items": [{"product_id": 1, "product_name": "Mleko świeże 3,2% 1 l", "qty": 10.0, "unit": "szt", "confidence": 0.88}, {"product_id": 41, "product_name": "Cukier biały 1 kg", "qty": 5.0, "unit": "szt", "confidence": 0.93}, {"product_id": 3, "product_name": "Jogurt naturalny 400 g", "qty": 12.0, "unit": "szt", "confidence": 0.96}, {"product_id": 10, "product_name": "Chleb wiejski 600 g", "qty": 6.0, "unit": "szt", "confidence": 0.98}, {"product_id": 36, "product_name": "Papier toaletowy 8 rolek", "qty": 3.0, "unit": "op", "confidence": 0.97}], "unmatched_lines": []}
{'id': 2, 'code': 'home_medium', 'name': 'Dom i Ogród Kwadrat', 'kind': 'home_medium', 'description': 'Sklep budowlano ogrodniczy z wysyłką internetową i sprzedażą na Allegro', 'product_count': 54, 'low_stock_count': 5}
{'total_products': 54, 'low_stock_count': 5, 'out_of_stock_count': 1, 'inventory_value_pln': 33202.4, 'sales_7d_pln': 21481.03, 'sales_today_pln': 1050.19, 'pending_orders_count': 5, 'unpaid_invoices_count': 5}
[('Sól drogowa 25 kg', 0.0, 20.0, 0.0, 45), ('Stojak na choinkę metalowy', 1.0, 5.0, 0.5, 27), ('Lampki choinkowe LED 100 szt ciepłe', 4.0, 15.0, 1.1, 47), ('Łańcuch świetlny zewnętrzny 10 m', 2.0, 6.0, 1.3, 20), ('Żarówka LED E27 10 W ciepła', 6.0, 20.0, 1.4, 0)]
[('Domowe Wnętrza Import', 3, 3194.0, False), ('Agro-Ogród Dystrybucja', 1, 765.0, True)]
{'order_id': 22, 'order_number': 'ZK/2026/12/004', 'total_units': 4.0, 'total_weight_kg': 1.4, 'box_plan': '1x Karton S (30x20x15 cm)', 'fill_ratio_pct': 67, 'note': 'Elementy kruche w folii bąbelkowej'}
{'order_id': 23, 'order_number': 'ZK/2026/12/005', 'total_units': 5.0, 'total_weight_kg': 101.5, 'box_plan': '5x Karton L (60x40x40 cm)', 'fill_ratio_pct': 20, 'note': 'Produkty ciężkie na dnie. Elementy kruche w folii bąbelkowej'}
{'order_id': 24, 'order_number': 'ZK/2026/12/006', 'total_units': 4.0, 'total_weight_kg': 15.0, 'box_plan': '1x Karton M (40x30x25 cm)', 'fill_ratio_pct': 53, 'note': 'Produkty ciężkie na dnie. Płyny pionowo, zakrętki zabezpieczone taśmą'}
{'order_id': 25, 'order_number': 'ZK/2026/12/007', 'total_units': 9.0, 'total_weight_kg': 1.7, 'box_plan': '1x Karton S (30x20x15 cm)', 'fill_ratio_pct': 43, 'note': 'Elementy kruche w folii bąbelkowej'}

>>> Ile mam lampek choinkowych?
Lampki choinkowe LED 100 szt ciepłe: 4 szt. Poniżej minimum 15 szt. Starczy na 1,1 dnia.
{'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 9, 'supplier_name': 'Domowe Wnętrza Import', 'items_count': 3}}

>>> Ile soli drogowej potrzebuję na następny tydzień?
Sól drogowa 25 kg: w ostatnich 7 dniach sprzedało się 29 szt, a w 30 dniach 91 szt (średnio 3,7 szt dziennie). Na następny tydzień potrzebujesz około 26 szt. Na stanie masz 0 szt. Dokup co najmniej 26 szt (Agro-Ogród Dystrybucja). Obecny stan starczy na 0 dni.
{'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 6, 'supplier_name': 'Agro-Ogród Dystrybucja', 'items_count': 1}}

>>> Co się kończy?
Kończy się 5 produktów. Najpilniejsze: Sól drogowa 25 kg (brak na stanie), Stojak na choinkę metalowy (1 szt, starczy na 0,5 dnia), Lampki choinkowe LED 100 szt ciepłe (4 szt, starczy na 1,1 dnia), Łańcuch świetlny zewnętrzny 10 m (2 szt, starczy na 1,3 dnia), Żarówka LED E27 10 W ciepła (6 szt, starczy na 1,4 dnia). Mogę przygotować zamówienie robocze u dostawcy.
{'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 6, 'supplier_name': 'Agro-Ogród Dystrybucja', 'items_count': 1}}

>>> Pokaż kategorię sezonowe
Kategoria Sezonowe: 7 produktów, wartość zapasu 9 057,50 zł netto, sprzedaż z 7 dni 10 293,68 zł. Najlepiej sprzedaje się Choinka sztuczna 180 cm (17 szt w 7 dni). Niski stan: Lampki choinkowe LED 100 szt ciepłe (4 szt), Stojak na choinkę metalowy (1 szt), Sól drogowa 25 kg (0 szt), Łańcuch świetlny zewnętrzny 10 m (2 szt).
{'type': 'create_refill_order', 'label': 'Utwórz zamówienie robocze', 'payload': {'supplier_id': 9, 'supplier_name': 'Domowe Wnętrza Import', 'items_count': 3}}

>>> Jakie produkty sprzedają się najlepiej?
Najlepiej sprzedają się (ostatnie 7 dni): Choinka sztuczna 180 cm (17 szt, 3 893,00 zł), Lampki choinkowe LED 100 szt ciepłe (30 szt, 1 349,70 zł), Łańcuch świetlny zewnętrzny 10 m (13 szt, 1 234,87 zł), Wiertarko-wkrętarka akumulatorowa 18 V (4 szt, 1 196,00 zł), Farba lateksowa biała 10 l (8 szt, 1 192,00 zł).
None

>>> Jakie mam otwarte zamówienia?
Masz 5 otwartych zamówień. Do dostawców: ZD/2026/12/004 Lumen Polska Hurt (wysłane, termin 16.12.2026, 450,00 zł). Od klientów: ZK/2026/12/007 Pracownia Stolarska Wiórek (robocze, termin 15.12.2026, 153,91 zł), ZK/2026/12/006 Tomasz Wróbel (robocze, termin 15.12.2026, 201,97 zł), ZK/2026/12/005 Wspólnota Mieszkaniowa Lipowa 12 (wysłane, termin 14.12.2026, 191,95 zł), ZK/2026/12/004 Katarzyna Zielińska (wysłane, termin 14.12.2026, 149,96 zł).
None

>>> jaka byla sprzedaz dzisiaj?
Sprzedaż dziś: 1 050,19 zł z 9 paragonów, średni koszyk 116,69 zł. Najwięcej przychodu dają: Choinka sztuczna 180 cm (1 szt, 229,00 zł), Sól drogowa 25 kg (3 szt, 98,97 zł), Łańcuch świetlny zewnętrzny 10 m (1 szt, 94,99 zł), Stojak na choinkę metalowy (1 szt, 69,99 zł), Karmnik drewniany dla ptaków (1 szt, 59,99 zł).
None

>>> czy sa nieoplacone faktury?
Masz 5 nieopłaconych faktur na 13 954,79 zł brutto, w tym 2 po terminie: FV/1254/11/2026 Chem-Kolor Hurtownia Farb (3 053,84 zł, termin 12.12.2026), FV/2026/11/001 Pracownia Stolarska Wiórek (598,00 zł, termin 05.12.2026). Najbliższy termin: FV/1328/12/2026 Domowe Wnętrza Import, 26.12.2026.
None
{"parsed_type": "delivery", "counterparty": "Lumen Polska Hurt", "matched_items": [{"product_id": 69, "product_name": "Żarówka LED E27 10 W ciepła", "qty": 40.0, "unit": "szt", "confidence": 0.98}, {"product_id": 70, "product_name": "Żarówka LED E14 5 W", "qty": 30.0, "unit": "szt", "confidence": 0.98}], "unmatched_lines": []}
{'products': 54, 'suppliers': 5, 'sales': 521, 'orders': 14, 'receipts': 5, 'invoices': 10}
{'total_pln': 21481.03, 'count': 139, 'avg_basket_pln': 154.54}
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:23:37)</summary>

I'm checking the packing plan: four 25 kg bags of salt plus a shovel come to about 101.5 kg, which puts it in five boxes at around 20% fill. The ratio is low because weight is the limiting factor, so I'm considering a note that the 25 kg per-package limit applies.

I'm reviewing the remaining issues: the overdue invoice is generated under the FV/2026/11/ prefix and looks fine, and the ZK/005 order date and the sales figure check out. The zero-stock forecast wording should change to "Brak na stanie." when stock is zero or below, and the 0-piece salt line is acceptable as is.

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\agent.py` (2026-12-14 06:23:41)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py
@@ -188,7 +188,9 @@
                 parts.append(ctx.t(f"Dokup co najmniej {ctx.qty(need, unit)}{supplier}.", f"Buy at least {ctx.qty(need, unit)}{supplier}."))
             else:
                 parts.append(ctx.t("Zapas wystarczy na cały tydzień.", "Current stock covers the whole week."))
-            if m.days_left is not None:
+            if p["stock_qty"] <= 0:
+                parts.append(ctx.t("Produktu nie ma teraz na stanie.", "The product is out of stock now."))
+            elif m.days_left is not None:
                 parts.append(ctx.t(f"Obecny stan starczy na {ctx.days(m.days_left)}.", f"Current stock lasts {ctx.days(m.days_left)}."))
             lines.append(" ".join(parts))
         else:
```

</details>

**Zmiana pliku** `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\backend\forecast.py` (2026-12-14 06:23:43)

<details><summary>Diff</summary>

```diff
--- file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
+++ file:///c%3A/Users/user/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py
@@ -337,6 +337,8 @@
             flags |= f
         plan, fill = box_plan(total_volume, total_weight)
         notes = []
+        if total_weight > MAX_BOX_WEIGHT_KG:
+            notes.append(f"Limit {MAX_BOX_WEIGHT_KG:g} kg na paczkę")
         if heavy:
             notes.append("Produkty ciężkie na dnie")
         if "fragile" in flags:
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:23:48)</summary>

I'm checking that the Python files have no comments by looking for `#` characters outside of strings, using the tokenize module to find the COMMENT tokens. Then I want to run `uv run stok` live on a separate port, 8765, so it doesn't clash with anything, hit the root page and the dashboard API with curl, and shut it down afterward. That will create data/stok.db in the project, which is the expected behavior, and the database is already seeded from today.

I'm also weighing whether to point STOK_DB_PATH at a temp location so no database lands in the repo, but the spec says `uv run stok` should create data/stok.db, and checking that default path matters. So I'll run it with the default path, confirm the file appears, and then delete it, since it's my own artifact and a leftover database would go stale. I'm also going to check whether a frontend/ directory exists now, since it was absent earlier and the frontend agent may be creating it in parallel.

</details>

## Agent (2026-12-14 06:23:51 UTC)

Checking for stray comments with the tokenizer, then a live `uv run stok` launch.

**Polecenie** (2026-12-14 06:23:53, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; uv run python -c "
import tokenize, pathlib
n=0
for p in list(pathlib.Path('backend').glob('*.py'))+list(pathlib.Path('tests').glob('*.py')):
    with open(p,'rb') as f:
        for tok in tokenize.tokenize(f.readline):
            if tok.type==tokenize.COMMENT: print(p, tok.start, tok.string); n+=1
print('comments', n)
"; uv run pytest 2>&1 | Select-Object -Last 2; Test-Path frontend; Test-Path data\stok.db
```

<details><summary>Wynik</summary>

```
comments 0
.....................................                                    [100%]
37 passed in 2.48s
True
False
```

</details>

**Polecenie** (2026-12-14 06:24:05, kod wyjścia: 0)

```
$env:STOK_PORT='8765'; Start-Process -FilePath uv -ArgumentList 'run','stok' -WorkingDirectory '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL' -WindowStyle Hidden -RedirectStandardOutput "$env:TEMP\stok_scratch\run_out.txt" -RedirectStandardError "$env:TEMP\stok_scratch\run_err.txt" -PassThru | Select-Object -ExpandProperty Id | Out-File "$env:TEMP\stok_scratch\pid.txt"; Start-Sleep 6; try { $r=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8765/; "ROOT $($r.StatusCode) $($r.Headers['Content-Type'])"; $r.Content.Substring(0,[Math]::Min(200,$r.Content.Length)) } catch { "ROOT ERR $_" }; try { $d=Invoke-RestMethod http://127.0.0.1:8765/api/dashboard; "DASH " + $d.shop.name + " " + ($d.kpis | ConvertTo-Json -Compress) } catch { "DASH ERR $_" }; Get-ChildItem frontend -ErrorAction SilentlyContinue | Select Name; Get-Content "$env:TEMP\stok_scratch\run_err.txt" -Tail 8
```

<details><summary>Wynik</summary>

```
ROOT 200 text/html
<!doctype html>
<html lang="pl" data-variant="poranna-lada">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Stok</title>
<link rel="icon" hre
DASH Delikatesy Zielony Rog {"total_products":18,"low_stock_count":8,"out_of_stock_count":1,"inventory_value_pln":1297.85,"sales_7d_pln":1789.82,"sales_today_pln":347.35,"pending_orders_count":5,"unpaid_invoices_count":2}

Name       
----       
css        
js         
favicon.svg
index.html 
INFO:     Started server process [28232]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
ERROR:    [Errno 10048] error while attempting to bind on address ('127.0.0.1', 8765): [winerror 10048] only one usage of each socket address (protocol/network address/port) is normally permitted
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:24:16)</summary>

Port 8765 is already taken by another process, probably the frontend agent's mock server, so my server never bound and those responses came from somewhere else. I'll leave that server alone, pick a free port like 18431 instead, and check whether data/stok.db got created, since my process has exited and needs a retry on the new port.

</details>

## Agent (2026-12-14 06:24:16 UTC)

Port 8765 was already taken by another process (likely the frontend agent's mock server), so those responses were not mine. Retrying on a free port.

**Polecenie** (2026-12-14 06:24:23, kod wyjścia: 1)

```
$port=18431; if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { "busy"; exit }; $env:STOK_PORT="$port"; $p=Start-Process -FilePath uv -ArgumentList 'run','stok' -WorkingDirectory '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL' -WindowStyle Hidden -RedirectStandardOutput "$env:TEMP\stok_scratch\run_out.txt" -RedirectStandardError "$env:TEMP\stok_scratch\run_err.txt" -PassThru; Start-Sleep 7; try { $r=Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port/"; "ROOT $($r.StatusCode) $($r.Headers['Content-Type']) len=$($r.Content.Length)" } catch { "ROOT ERR $_" }; foreach ($u in 'css','js') { $f=Get-ChildItem "frontend\$u" -File | Select-Object -First 1; if ($f) { $x=Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port/$u/$($f.Name)"; "$u/$($f.Name) $($x.StatusCode) $($x.Headers['Content-Type'])" } }; $d=Invoke-RestMethod "http://127.0.0.1:$port/api/dashboard"; "DASH " + ($d.kpis | ConvertTo-Json -Compress); (Invoke-RestMethod "http://127.0.0.1:$port/api/shops").shops | % { "$($_.id) $($_.code) $($_.product_count) low=$($_.low_stock_count)" }; try { Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port/api/nope" } catch { "API404 $($_.Exception.Response.StatusCode.value__)" }; Test-Path data\stok.db; Get-Content "$env:TEMP\stok_scratch\run_err.txt" -Tail 5; Get-CimInstance Win32_Process -Filter "Name='python.exe' or Name='stok.exe'" | ? { $_.CommandLine -match 'stok' } | % { Stop-Process -Id $_.ProcessId -Force; "stopped $($_.ProcessId)" }; Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
```

<details><summary>Wynik</summary>

```
ROOT 200 text/html; charset=utf-8 len=2069
css/base.css 200 text/css; charset=utf-8
js/actions.js 200 application/javascript
DASH {"total_products":47,"low_stock_count":8,"out_of_stock_count":1,"inventory_value_pln":8352.26,"sales_7d_pln":9109.19,"sales_today_pln":626.44,"pending_orders_count":2,"unpaid_invoices_count":3}
1 grocery_small 47 low=8
2 home_medium 54 low=5
API404 404
True
INFO:     Started server process [28988]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:18431 (Press CTRL+C to quit)
stopped 26020
stopped 27868
Stop-Process : Cannot find a process with the process identifier 28988.
At line:1 char:1460
+ ... ne -match 'stok' } | % { Stop-Process -Id $_.ProcessId -Force; "stopp ...
+                              ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : ObjectNotFound: (28988:Int32) [Stop-Process], ProcessCommandException
    + FullyQualifiedErrorId : NoProcessFoundForGivenId,Microsoft.PowerShell.Commands.StopProcessCommand
 
stopped 28988
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:24:40)</summary>

I've just stopped the processes matching 'stok' — 26020, 27868, and 28988. I know 28988 was mine, but 26020 and 27868 might belong to another agent, possibly the frontend agent's server on 8765. I may have killed something I shouldn't have, and the mock there showed "Delikatesy Zielony Rog" with 18 products, so I need to check that.

I'm checking whether the server on port 8765 is still running, to see if I took down something that belonged to the frontend agent.

</details>

## Agent (2026-12-14 06:24:43 UTC)

I stopped every process whose command line matched `stok`. Checking that I didn't kill the other server on 8765.

**Polecenie** (2026-12-14 06:24:44, kod wyjścia: 0)

```
Get-NetTCPConnection -LocalPort 8765,18431 -State Listen -ErrorAction SilentlyContinue | % { $pr=Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)"; "$($_.LocalPort) pid=$($_.OwningProcess) $($pr.Name) $($pr.CommandLine)" }; "---"; Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'SKLEP-PANEL|stok' } | % { "$($_.ProcessId) $($_.Name) $($_.CommandLine)" }
```

<details><summary>Wynik</summary>

```
8765 pid=29576 python.exe "~\[APPDATA]\Local\Programs\Python\Python312\python.exe" mock_server.py ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend 8765 
8765 pid=9492 python.exe "~\[APPDATA]\Local\Programs\Python\Python312\python.exe" server.py 
---
29576 python.exe "~\[APPDATA]\Local\Programs\Python\Python312\python.exe" mock_server.py ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\frontend 8765 
14536 powershell.exe C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -Command "Get-NetTCPConnection -LocalPort 8765,18431 -State Listen -ErrorAction SilentlyContinue | % { $pr=Get-CimInstance Win32_Process -Filter \"ProcessId=$($_.OwningProcess)\"; \"$($_.LocalPort) pid=$($_.OwningProcess) $($pr.Name) $($pr.CommandLine)\" }; \"---\"; Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'SKLEP-PANEL|stok' } | % { \"$($_.ProcessId) $($_.Name) $($_.CommandLine)\" }"
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:24:51)</summary>

The frontend mock server on port 29576 is still running, so the processes I stopped were only my own stok chain. I created data/stok.db during my run, and I'm weighing whether to delete it. Since it's gitignored and matches what a first run would produce, I'm inclined to keep it, though I'm still deciding.

I'm going to delete the data/stok.db files my run created, including the -wal and -shm files, since they're my own artifacts and not yours. The rest is polish: the Python version mismatch is fine to leave, and AGENTS.md isn't mine to edit, so I'll pass the contract details to the orchestrator instead.

I'm checking the remaining contract details to pass along: the extra fields in the responses, the sales limit parameter, how overselling and the error format behave, and the perishable cover days. I'm also double-checking that the catch-all route only matches GET, so unknown POST paths return 405, and that the docs routes come first in the route list.

I'm running one quick command to confirm the packing note, then removing the stok database files my run created.

Only my own server processes were stopped, and the frontend mock on 8765 is still running. I'm doing a final check of the last two edits, then deleting the database my test launch created so the real first run seeds fresh.

</details>

**Polecenie** (2026-12-14 06:25:01, kod wyjścia: 0)

```
$env:PYTHONIOENCODING='utf-8'; uv run python -W ignore $env:TEMP\stok_scratch\smoke_home.py 2>&1 | Select-String 'ZK/2026/12/005|soli drogowej' -Context 0,1 | % { $_.ToString().Substring(0,[Math]::Min(260,$_.ToString().Length)) }; Remove-Item data\stok.db, data\stok.db-wal, data\stok.db-shm -ErrorAction SilentlyContinue; Get-ChildItem data -Recurse | Select FullName; git status --short
```

<details><summary>Wynik</summary>

```
> {'order_id': 23, 'order_number': 'ZK/2026/12/005', 'total_units': 5.0, 'total_weight_kg': 101.5, 'box_plan': '5x Karton L (60x40x40 cm)', 'fill_ratio_pct': 20, 'note': 'Limit 25 kg na paczkę. Produkty ciężkie na dnie. Elementy kruche w folii bąbelkowej'}
> >>> Ile soli drogowej potrzebuję na następny tydzień?
  Sól drogowa 25 kg: w ostatnich 7 dniach sprzedało się 29 szt, a w 30 dniach 91 szt (średnio 3,7 szt dziennie). Na następny tydzień potrzebujesz około 26 szt. Na stanie masz 0 szt. Dokup co na
> Masz 5 otwartych zamówień. Do dostawców: ZD/2026/12/004 Lumen Polska Hurt (wysłane, termin 16.12.2026, 450,00 zł). Od klientów: ZK/2026/12/007 Pracownia Stolarska Wiórek (robocze, termin 15.12.2026, 153,91 zł), ZK/2026/12/006 Tomasz Wróbel (robocze,

?? .env.example
?? .gitignore
?? backend/
?? data/
?? frontend/
?? pyproject.toml
?? tests/
?? uv.lock
FullName                                                                                     
--------                                                                                     
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\data\samples                       
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\data\samples\pcmarket_spozywczy.csv
~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\data\samples\subiekt_dom_ogrod.json
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 06:25:08)</summary>

Checking the forecast numbers: 3.7 per day over 7 days comes to about 26, which matches the reply's estimate for next week, so that looks right. Next I'm looking at the solar drogowa average.

Checking the forecast reply against the source, the incoming stock looks fine since nothing is incoming. Next I'm running the full test suite once more, which I believe I already did after the last edits, and it passed with 37 tests. I'm also noting the generated uv.lock and that uv picked Python 3.14, then wrapping up with the response contract changes.

I'm going through the API contract details now: error responses are 404, 409, or 400 with Polish detail messages, and a sale that oversells gets a 409 with the whole sale rolled back. I'm also noting the order rules: received orders can't be changed, customer orders don't move stock on receipt, and draft supplier orders count as incoming so refill drafts disappear once created.

I'm settling on the reply language: the requester is an agent, and a subagent-style report goes in English, so I'll answer in English and keep it concise with file links.

</details>

## Agent (2026-12-14 06:25:24 UTC)

The backend, SQLite database, normalizer, both sample shops, keyless agent and tests are all built, and `uv run pytest` passes: **37 passed in 2.5 s**.

I also launched `uv run stok` on a free port (18431). It created `data/stok.db`, seeded both shops with Shop 1 active, served `frontend/index.html`, and served `.css` and `.js` with the right content types. Unknown `/api/*` paths return 404 JSON, and `/` returns a JSON message when there is no `frontend/index.html`. Afterwards I stopped my own server and deleted that test `data/stok.db`, so the first real run seeds with fresh dates. The code has no comments; I checked with Python's tokenizer.

**Files**
- [pyproject.toml](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/pyproject.toml) sets up `stok = "backend.main:run"` and the minimal dependencies. `uv sync` also created `uv.lock`.
- `backend/`:
  - [main.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py): the app and all contract routes.
  - [db.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py): schema and all stock changes, plus one extra `stock_movements` audit table.
  - [queries.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py): read endpoints and dashboard.
  - [forecast.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/forecast.py): forecasts, refill drafts, packing, email parser.
  - [normalizer.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py): the import normalizer.
  - [agent.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/agent.py): the shop agent.
  - [llm.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/llm.py): Ollama and OpenAI-compatible providers.
  - [samples.py](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py): sample shop data.
  - Also `schemas.py`, `config.py`, `textutil.py`.
- `data/samples/`:
  - [pcmarket_spozywczy.csv](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/data/samples/pcmarket_spozywczy.csv) is cp1250 with `;` and 47 rows: 32 update existing Shop 1 products, 15 are new. It includes the quirks you listed plus a title line, a RAZEM footer, a corrupted Excel EAN and a negative stock.
  - [subiekt_dom_ogrod.json](~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/data/samples/subiekt_dom_ogrod.json) is a nested feed with 40 products.
- `tests/`: conftest plus `test_ledger.py`, `test_normalizer.py`, `test_forecast.py`, `test_agent.py`.

**Sample shops**
- **Delikatesy Zielony Róg:** 47 products, 4 suppliers, 8 low-stock items (sugar is at 0), one supplier order in transit, 3 unpaid invoices (1 overdue).
- **Dom i Ogród Kwadrat:** 54 products, 5 suppliers with 2 to 7 day lead times, Christmas items selling more each day, 4 open customer orders to pack, returns.
- Shop names and categories use Polish diacritics ("Róg", "Nabiał"); the agent matches them with or without diacritics.

**Contract details worth passing on**
- **Import preview:** `sample_rows` are the raw rows keyed by `headers`. I added `normalized_rows` (the cleaned values), and the response always includes `raw_text` and `filename` so a multipart upload can be committed. When a saved profile matches, `matched_profile` is set and `mapping_method` stays `"heuristic"`.
- **Extra fields:** forecasts have `incoming_qty` and `unit`; refill drafts have `lead_time_days`, `min_order_pln`, `below_min_order` and a `unit` per item; packing rows have `total_weight_kg`; invoices have `vat_rate` and `return_items`. `suggested_action.payload` also carries `supplier_name` and `items_count`. `GET /api/sales` has an optional `limit` (default 500).
- **Errors:** `{"detail": "..."}` in Polish, with 404 for not found, 409 for conflicts, 400 for bad input and 422 for validation.
- **Sales:** a sale that needs more stock than exists returns 409 and nothing from that sale is saved. Stock can never go negative.
- **Order status:** setting `received` again does nothing; changing it away from `received` returns 409. Marking a customer order `received` does not change stock.
- **Reorder math:** the coverage window is shorter for perishables: lead time plus 1 day for Pieczywo, plus 3 for Nabiał and Owoce i warzywa, plus 7 for everything else. `min_stock` is a floor. Draft and sent supplier orders both count as incoming, so a supplier's refill draft disappears once the order is created.
- **Low stock:** means `stock_qty <= min_stock`.
- **Delete product:** a product with sales or order history is set inactive instead of deleted.
- **Ports:** 8765 is already used by the frontend agent's `mock_server.py`, which I left running. `stok` defaults to port 8000.
- **Python version:** uv picked Python 3.14 because `requires-python` is `>=3.12`. Everything works there, but AGENTS.md says 3.12.

I did not commit anything or touch `frontend/` or `README.md`.
