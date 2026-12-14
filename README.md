# Stok

Local-first operations panel for small and medium retail shops. Unifies multi-location stock, suppliers and sales reps, batch purchase orders, confirmable goods receipts (PZ), POS registers and sales, invoices (FZ, FS, returns), and imports from Polish retail systems into one database.

The interface is in Polish. Sample shops and export files use made-up data.

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12+.

```bash
uv run stok
```

Open `http://127.0.0.1:8000`. The first run creates `data/stok.db` and loads two sample shops:

- **Delikatesy Zielony Róg**: 520 grocery SKUs, 14 categories, 10 suppliers, 12 sales reps, 2 POS registers, 30 days of sales, 14 invoices.
- **Dom i Ogród Kwadrat**: 1,050 home and garden SKUs, 12 categories, 12 suppliers, 14 sales reps, 2 POS registers, 30 days of sales, 16 invoices.

You can switch between individual locations or combine multiple shops in one view from the top-left selector.

## Data storage

Stok stores everything in a single local SQLite file (`data/stok.db`) in WAL mode with an FTS5 full-text search index and an internal transactional outbox table, giving ACID stock integrity, sub-10 ms search across thousands of products, and async background jobs without installing PostgreSQL, Redis, or RabbitMQ.

## Key features

- **Single `+ Dodaj` launcher and `Import` entry**: all creation actions (orders, PZ receipts, POS sales, invoices, products, suppliers, POS registers, file import, optional photo scan) sit in one top-right menu.
- **Catalog and stock (`Magazyn`)**: brands, manufacturers, variant sizes, pack sizes, multiple suppliers per product with price comparison, category icons, FTS5 search, server-side pagination, and bulk actions for batch orders and category assignment.
- **Batch ordering (`Zamówienia`) and suppliers (`Dostawcy`)**: refill proposals grouped by supplier with sales rep contacts, delivery days, cutoff hours, and minimum order thresholds, plus order origin tags and a dedicated supplier/rep directory.
- **Confirmable deliveries (`Dostawy`)**: every PZ receipt (from a supplier order or a purchase invoice) opens a confirmation dialog with editable delivered quantities before changing stock, with paginated PZ history.
- **POS registers and sales (`Sprzedaż`)**: multi-register tracking with universal model/protocol support, 7/14/30/90 day sales windows, receipt search, and daily POS CSV/JSON import with Polish variable-weight EAN-13 (`21-29`) parsing.
- **Invoices and returns (`Faktury`)**: compact expandable rows for FZ, FS, and FK documents with search by number, counterparty, NIP, or KSeF, per-rate VAT breakdown (5%, 8%, 23%), and confirmable FZ-to-PZ stock receiving.
- **Universal importer (`Import`)**: auto-detects PC-Market/Small Business CSV (`cp1250`, `;`), Subiekt/BaseLinker JSON, InsERT Subiekt `.epp` (EDI++), POS receipts, and `JPK_MAG` XML (`PZ`, `WZ`, `RW`), paired with a deterministic categorizer and optional code-verified LLM fallback. Five synthetic sample files live in `data/samples/`.
- **Optional API settings and document photo scan (`Ustawienia`)**: runs completely without API keys by default. Optionally add keys for Google Gemini, Anthropic Claude, OpenAI, or any OpenAI-compatible endpoint (OpenRouter, xAI, Groq, DeepSeek, local Ollama) in `Ustawienia` (saved to local gitignored `.env`) to enable vision extraction from invoice/receipt/order photos and verified LLM categorization.

## Tests

Focused tests cover stock ledger invariants, multi-shop scope, multi-supplier links, confirmable partial PZ receiving, all five import formats, deterministic and code-verified LLM categorization, universal provider request builders, FTS5 search at 1,050-SKU scale, and outbox processing:

```bash
uv run pytest
```
