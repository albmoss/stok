# Stok

Local-first operations panel for small and medium retail shops. Unifies products, stock levels, supplier batch orders, goods receipts (PZ), POS sales, invoices (FZ, FS, returns), and imports from Polish retail software into one database.

The interface is in Polish. Sample shops and export files use made-up data.

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12+.

```bash
uv run stok
```

Open `http://127.0.0.1:8000`. The first run creates `data/stok.db` and loads two sample shops:

- **Delikatesy Zielony Róg**: 520 grocery SKUs, 14 categories, 10 suppliers, 12 sales reps, 2 POS registers, 30 days of sales, 14 invoices.
- **Dom i Ogród Kwadrat**: 1,050 home and garden SKUs, 12 categories, 12 suppliers, 14 sales reps, 2 POS registers, 30 days of sales, 16 invoices.

Optional configuration lives in [.env.example](.env.example). The app runs completely without API keys or external services.

## Data storage

Stok uses a single local SQLite file (`data/stok.db`) in WAL mode with an FTS5 search index and an internal transactional outbox table, giving ACID stock integrity, sub-10 ms search across thousands of products, and async background jobs without installing PostgreSQL, Redis, or RabbitMQ.

## What is included

- **Catalog and stock (`Magazyn`)**: brands, manufacturers, variant sizes, pack sizes, EAN-13 and PLU codes, PTU VAT letters, FTS5 search, server-side pagination, bulk selection for batch orders and category assignment, and a deterministic 2-tier auto-categorizer.
- **Batch ordering (`Zamówienia`)**: refill proposals grouped by supplier with sales rep contact details, delivery days, order cutoff hours, and minimum order thresholds, plus a batch order builder and supplier/rep directory.
- **Deliveries (`Dostawy`)**: one-click PZ goods receipt from sent supplier orders or purchase invoices, plus manual PZ entry.
- **POS registers and sales (`Sprzedaż`)**: register tracking, manual POS sales entry, and daily receipt CSV/JSON import with Polish variable-weight EAN-13 (`21-29`) parsing.
- **Invoices and returns (`Faktury`)**: purchase invoices (FZ), sales invoices (FS), and returns (FK) with NIP, optional KSeF reference, VAT breakdown by rate (5%, 8%, 23%), accounting export toggle, and one-click FZ-to-PZ stock receiving.
- **Universal importer (`Import`)**: auto-detects and normalizes PC-Market/Small Business CSV (`;` delimiter, Windows-1250, decimal commas), Subiekt/BaseLinker JSON, InsERT Subiekt `.epp` (EDI++), POS receipt exports, and `JPK_MAG` XML (`PZ`, `WZ`, `RW`). Five synthetic sample files live in `data/samples/`.

## Tests

Focused tests cover stock ledger invariants, FZ-to-PZ receiving, all five import formats, deterministic categorization, FTS5 search at 1,050-SKU scale, and outbox processing:

```bash
uv run pytest
```
