# Hydro High: Clean-context Backend, Security & Public-Repo Audit

- Narzędzie: T3 Code, dostawca `antigravity`, model `gemini-4-hydrogen`
- Start: 2026-12-14 18:00:06 UTC
- Wątek nadrzędny: [Panel zarządzania sklepem i zapasami](01_panel_zarzadzania_sklepem_i_zapasami.md)

---

## Użytkownik (2026-12-14 18:00:06 UTC)

You are a clean-context senior Backend, Security & Potato Stack code reviewer auditing ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL before the repository is made PUBLIC on GitHub.
DO NOT edit project files; perform a thorough read-only code review, run `uv run --no-sync pytest -v`, and inspect git history/tracked files.

Audit scope:
1. Backend correctness, security & edge cases:
   - `backend/external_api.py` (localhost guard, SHA-256 key auth, scope checks, shop isolation, `/api/v1/pos/sync-batch`, revocation)
   - `backend/ksef.py` (Type 2 offline certificate PEM loading/upload/generation, ECDSA/RSA-PSS QR II signing, auto-fallback to `offline24` on outage, `retry_offline_queue`)
   - `backend/pos_connector.py` (idempotent deduplication by `fiscal_number`/`receipt_number`, batch sync, watch-folder polling)
   - `backend/db.py`, `backend/outbox.py`, `backend/main.py` (WAL + FULL durability, startup backup, outbox crash recovery, SQL injection or unhandled 500s)
2. Potato Stack quality validations:
   - Check for ANY code comments in `backend/` or `tests/`
   - Check for dead code, over-engineering, contract mismatches, or missing high-value behavioral tests
3. Public GitHub repository hygiene & privacy audit:
   - Inspect tracked files (`git ls-files`) AND recent git commits (`git log --stat -n 15`) and scan tracked files for ANY leaked secrets, real API keys, real NIP/personal data, local Windows paths (`~\...`), `.env`, `*.db`, `*.pem`, or stray scratch/internal files (`AGENTS.md`, `opis_rozwiazania.md`, etc.)
   - Check `README.md` to verify it is clean and accurate for a public reader.

Return a concise structured report grouped into:
- Must-fix bugs / security issues (file:line + exact fix)
- Missing behavioral tests or Potato Stack cleanups
- Public-repo privacy/hygiene findings (anything that MUST be cleaned before making repo public)
Do NOT edit any files in the repository.

<details><summary>Rozumowanie agenta (2026-12-14 18:00:13)</summary>

Language constraint dictates Polish for user communication, but internal notes default to English. Directing focus back to the primary technical objective without violating language parameters.

Conflicting directives exist regarding output language between agent-to-agent delegation contexts and user-facing rules. Precedence dictates prioritizing direct instructions, yet routing details complicate simple language selection. Re-evaluating communication boundaries to satisfy both the requesting thread and overarching constraints.

</details>

**Polecenie** (2026-12-14 18:00:15, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; git status; git ls-files; git log --stat -n 15
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

cases.py
tests/test_importers.py
tests/test_ksef_vat_accounting.py
tests/test_ledger.py
tests/test_offline_resilience.py
tests/test_pos_connector.py
tests/test_scale_and_outbox.py
tests/test_settings_and_scan.py
tests/test_v3_features.py
tests/test_v4_features.py
uv.lock
commit 6344245f2d1348550c10221d8385cd81ea6ba550
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 18:53:01 2026 +0100

    Add scoped external API v1, Apple Quiet UI, and offline/KSeF Type 2 resilience

 .gitignore                       |   2 +
 backend/config.py                |  17 +
 backend/db.py                    | 180 ++++++++++-
 backend/external_api.py          | 295 ++++++++++++++++++
 backend/ksef.py                  | 291 +++++++++++++++++-
 backend/main.py                  | 160 +++++++++-
 backend/outbox.py                |  26 ++
 backend/pos_connector.py         |  67 +++-
 backend/schemas.py               |  26 ++
 backend/settings_store.py        |   6 +
 frontend/css/styles.css          | 608 +++++++++++++++++++++++++-----------
 frontend/js/icons.js             |   8 +-
 frontend/js/modals.js            |  30 +-
 frontend/js/ui.js                |  13 +-
 frontend/js/views/pulpit.js      |  36 ++-
 frontend/js/views/ustawienia.js  | 647 ++++++++++++++++++++++++++++++++++++++-
 tests/test_external_api.py       | 125 ++++++++
 tests/test_offline_resilience.py | 132 ++++++++
 18 files changed, 2440 insertions(+), 229 deletions(-)

commit a1f80cbab1aa67119eb4dd543b60187b376f5946
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 18:22:55 2026 +0100

    Add inline Pulpit refill editing, order editing, message tab, and wider POS cards

 backend/db.py                   |  60 +++++++++
 backend/main.py                 |  20 +++
 backend/schemas.py              |  15 +++
 frontend/css/styles.css         | 145 ++++++++++++++++++++--
 frontend/js/modals.js           | 262 ++++++++++++++++++++++++++++++----------
 frontend/js/views/pulpit.js     | 198 +++++++++++++++++++++++-------
 frontend/js/views/sprzedaz.js   |  61 +++++-----
 frontend/js/views/zamowienia.js |  82 +++++++++++--
 tests/test_pos_connector.py     |  36 ++++++
 9 files changed, 723 insertions(+), 156 deletions(-)

commit b2f742ba4c1e1a01f5e9ffd1666be0301eebb7ea
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 18:07:10 2026 +0100

    Add KSeF 2.0 FA(3), VAT White List, accounting export, POS connector, e-paragon, and barcode logo

 backend/accounting.py             |  491 ++++++++++++++
 backend/config.py                 |   11 +-
 backend/db.py                     |  271 +++++++-
 backend/ksef.py                   | 1276 +++++++++++++++++++++++++++++++++++++
 backend/main.py                   |  281 +++++++-
 backend/normalizer.py             |   80 ++-
 backend/pos_connector.py          |  480 ++++++++++++++
 backend/queries.py                |   31 +-
 backend/schemas.py                |  100 ++-
 backend/settings_store.py         |   35 +-
 backend/
<truncated 4987 of 14783 bytes from the middle of the output>
|  93 +++++-
 backend/scanner.py              | 530 +++++++++++++++++++++++++++++++
 backend/schemas.py              |  27 ++
 backend/settings_store.py       | 216 +++++++++++++
 frontend/css/styles.css         | 409 +++++++++++++++++++++++-
 frontend/js/app.js              |  19 +-
 frontend/js/icons.js            |  11 +-
 frontend/js/modals.js           | 672 ++++++++++++++++++++++++++++++++++++++--
 frontend/js/ui.js               |  23 +-
 frontend/js/views/ustawienia.js | 657 +++++++++++++++++++++++++++++++++++++++
 tests/test_settings_and_scan.py | 423 +++++++++++++++++++++++++
 15 files changed, 3625 insertions(+), 124 deletions(-)

commit 69f0e057c31e42336cc95a885b589ee807a2b5bf
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 08:47:08 2026 +0100

    Add multi-shop scope, multi-supplier products, action hub, confirmable PZ and pagination

 .env.example                    |    6 +
 backend/categorizer.py          |  396 ++++++++++++++-
 backend/config.py               |   10 +
 backend/db.py                   |  417 ++++++++++++++--
 backend/forecast.py             |   67 ++-
 backend/main.py                 |  174 +++++--
 backend/normalizer.py           |   30 +-
 backend/outbox.py               |   24 +-
 backend/queries.py              |  650 +++++++++++++++++-------
 backend/samples.py              |   50 +-
 backend/schemas.py              |   57 ++-
 frontend/css/styles.css         |  791 ++++++++++++++++++++++++++++-
 frontend/js/app.js              |  184 +++++--
 frontend/js/icons.js            |   58 ++-
 frontend/js/labels.js           |   23 +
 frontend/js/modals.js           | 1051 +++++++++++++++++++++++++++++++++++----
 frontend/js/store.js            |   29 ++
 frontend/js/ui.js               |  113 ++++-
 frontend/js/views/dostawcy.js   |  190 +++++++
 frontend/js/views/dostawy.js    |  301 ++++++-----
 frontend/js/views/faktury.js    |  315 +++++++-----
 frontend/js/views/import.js     |  100 +++-
 frontend/js/views/magazyn.js    |  136 +++--
 frontend/js/views/pulpit.js     |  427 +++++++++-------
 frontend/js/views/sprzedaz.js   |  387 +++++++++-----
 frontend/js/views/zamowienia.js |  421 +++++++---------
 tests/test_v3_features.py       |  288 +++++++++++
 27 files changed, 5366 insertions(+), 1329 deletions(-)

commit 4acf7bb26ffb85208be250b840ef8c82ea00dccd
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 08:14:41 2026 +0100

    Initial Stok retail operations panel (backend, importers, 520/1050 SKU samples, full-width UI)

 .env.example                           |    12 +
 .gitignore                             |    12 +
 README.md                              |    41 +
 backend/__init__.py                    |     0
 backend/categorizer.py                 |   703 ++
 backend/config.py                      |    58 +
 backend/db.py                          |  1344 +++
 backend/forecast.py                    |   299 +
 backend/main.py                        |   502 +
 backend/normalizer.py                  |  1239 +++
 backend/outbox.py                      |   151 +
 backend/queries.py                     |   816 ++
 backend/samples.py                     |  1391 +++
 backend/schemas.py                     |   254 +
 backend/textutil.py                    |   173 +
 data/samples/jpk_mag_przyklad.xml      |   119 +
 data/samples/kasa_paragony_dzienne.csv |    86 +
 data/samples/pcmarket_spozywczy.csv    |   523 ++
 data/samples/subiekt_dom_ogrod.json    | 15608 +++++++++++++++++++++++++++++++
 data/samples/subiekt_gt_towary.epp     |   127 +
 frontend/css/styles.css                |  2102 +++++
 frontend/favicon.svg                   |     1 +
 frontend/index.html                    |    36 +
 frontend/js/api.js                     |    59 +
 frontend/js/app.js                     |   244 +
 frontend/js/dom.js                     |   154 +
 frontend/js/icons.js                   |    53 +
 frontend/js/labels.js                  |    72 +
 frontend/js/modals.js                  |  1472 +++
 frontend/js/store.js                   |    59 +
 frontend/js/ui.js                      |   232 +
 frontend/js/views/dostawy.js           |   175 +
 frontend/js/views/faktury.js           |   236 +
 frontend/js/views/import.js            |   430 +
 frontend/js/views/magazyn.js           |   552 ++
 frontend/js/views/pulpit.js            |   256 +
 frontend/js/views/sprzedaz.js          |   241 +
 frontend/js/views/zamowienia.js        |   312 +
 pyproject.toml                         |    31 +
 tests/conftest.py                      |    26 +
 tests/test_categorizer.py              |    52 +
 tests/test_importers.py                |   129 +
 tests/test_ledger.py                   |   126 +
 tests/test_scale_and_outbox.py         |    92 +
 uv.lock                                |   409 +
 45 files changed, 31009 insertions(+)
```

</details>

**Polecenie** (2026-12-14 18:00:16, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; uv run --no-sync pytest -v
```

<details><summary>Wynik</summary>

```
Duration: 24s
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0
collected 39 items

tests\test_categorizer.py ..                                             [  5%]
tests\test_external_api.py ...                                           [ 12%]
tests\test_import_edge_cases.py ....                                     [ 23%]
tests\test_importers.py .                                                [ 25%]
tests\test_ksef_vat_accounting.py .....                                  [ 38%]
tests\test_ledger.py ...                                                 [ 46%]
tests\test_offline_resilience.py ...                                     [ 53%]
tests\test_pos_connector.py ...                                          [ 61%]
tests\test_scale_and_outbox.py ..                                        [ 66%]
tests\test_settings_and_scan.py ....                                     [ 76%]
tests\test_v3_features.py .....                                          [ 89%]
tests\test_v4_features.py ....                                           [100%]

============================= 39 passed in 21.16s =============================
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py (2026-12-14 18:00:26)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\external_api.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

    key_shop_id = key_record.get("shop_id")
102:     if key_shop_id is not None:
103:         if requested_shop_id is not None and int(requested_shop_id) != int(key_shop_id):
104:             raise HTTPException(
105:                 status_code=403,
106:                 detail=f"Klucz API ma dostęp wyłącznie do sklepu #{key_shop_id}",
107:             )
108:         return [int(key_shop_id)]
109:     if requested_shop_id is not None:
110:         db.get_shop(conn, int(requested_shop_id))
111:         return [int(requested_shop_id)]
112:     rows = conn.execute("SELECT id FROM shops ORDER BY id").fetchall()
113:     return [int(r["id"]) for r in rows] or [db.active_shop_id(conn)]
114: 
115: 
116: def authenticate_v1(
117:     request: Request,
118:     conn: sqlite3.Connection,
119:     required_scope: str | None = None,
120: ) -> dict[str, Any]:
121:     status = external_api_status()
122:     if not status["available"]:
123:         raise HTTPException(
124:             status_code=403,
125:             detail=(
126:                 f"Zewnętrzne API jest wyłączone w trybie lokalnym ({status['bind_host']}:{status['port']}). "
127:                 f"Uruchom z {status['enable_hint']} po wystawieniu serwera."
128:             ),
129:         )
130:     raw_key = _extract_raw_key(request)
131:     if not raw_key:
132:         raise HTTPException(
133:             status_code=401,
134:             detail="Brak klucza API (użyj nagłówka Authorization: Bearer lub X-API-Key)",
135:         )
136:     rec = db.find_api_key_by_hash(conn, hash_api_key(raw_key))
137:     if rec is None or not rec.get("active"):
138:         raise HTTPException(status_code=401, detail="Nieprawidłowy lub unieważniony klucz API")
139:     if required_scope and required_scope not in (rec.get("scopes") or []):
140:         raise HTTPException(status_code=403, detail=f"Brak uprawnienia: {required_scope}")
141:     db.touch_api_key_usage(conn, int(rec["id"]))
142:     return rec
143: 
144: 
145: @v1_router.get("/ping")
146: def v1_ping(request: Request, conn=V1Conn):
147:     key_rec = authenticate_v1(request, conn, required_scope=None)
148:     return {
149:         "ok": True,
150:         "key_id": key_rec["id"],
151:         "key_name": key_rec["name"],
152:         "scopes": key_rec["scopes"],
153:         "shop_id": key_rec["shop_id"],
154:         "server_time": db.now_iso(),
155:     }
156: 
157: 
158: @v1_router.get("/products")
159: def v1_products(
160:     request: Request,
161:     q: str = "",
162:     category: str = "",
163:     stock_filter: str = "all",
164:     shop_id: int | None = None,
165:     page: int = Query(1, ge=1),
166:     page_size: int = Query(50, ge=1, le=200),
167:     conn=V1Conn,
168: ):
169:     key_rec = authenticate_v1(request, conn, required_scope="read:stock")
170:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
171:     data = queries.list_products(
172:         conn,
173:         sids,
174:         q=q,
175:         category=category,
176:         stock_filter=stock_filter,
177:         page=page,
178:         page_size=page_size,
179:     )
180:     return {"shop_ids": sids, **data}
181: 
182: 
183: @v1_router.get("/sales")
184: def v1_sales(
185:     request: Request,
186:     days: int = Query(30, ge=1, le=366),
187:     day: str = "",
188:     shop_id: int | None = None,
189:     page: int = Query(1, ge=1),
190:     page_size: int = Query(50, ge=1, le=200),
191:     conn=V1Conn,
192: ):
193:     key_rec = authenticate_v1(request, conn, required_scope="read:sales")
194:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
195:     data = queries.list_sales(conn, sids, days=days, day=day, page=page, page_size=page_size)
196:     return {"shop_ids": sids, **data}
197: 
198: 
199: @v1_router.get("/orders")
200: def v1_orders(
201:     request: Request,
202:     status: str = "",
203:     order_type: str = "all",
204:     shop_id: int | None = None,
205:     conn=V1Conn,
206: ):
207:     key_rec = authenticate_v1(request, conn, required_scope="read:orders")
208:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
209:     data = queries.list_orders(conn, sids, order_type=order_type, status=status)
210:     return {"shop_ids": sids, **data}
211: 
212: 
213: @v1_router.get("/invoices")
214: def v1_invoices(
215:     request: Request,
216:     status: str = "",
217:     doc_type: str = "all",
218:     shop_id: int | None = None,
219:     page: int = Query(1, ge=1),
220:     page_size: int = Query(50, ge=1, le=200),
221:     conn=V1Conn,
222: ):
223:     key_rec = authenticate_v1(request, conn, required_scope="read:invoices")
224:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
225:     data = queries.list_invoices(conn, sids, doc_type=doc_type, status=status, page=page, page_size=page_size)
226:     return {"shop_ids": sids, **data}
227: 
228: 
229: @v1_router.get("/suppliers")
230: def v1_suppliers(
231:     request: Request,
232:     shop_id: int | None = None,
233:     conn=V1Conn,
234: ):
235:     key_rec = authenticate_v1(request, conn, required_scope="read:suppliers")
236:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
237:     data = queries.list_suppliers(conn, sids)
238:     return {"shop_ids": sids, **data}
239: 
240: 
241: @v1_router.post("/pos/receipt", status_code=201)
242: def v1_pos_receipt(
243:     body: PosWebhookReceiptIn,
244:     request: Request,
245:     register_id: int | None = None,
246:     shop_id: int | None = None,
247:     conn=V1Conn,
248: ):
249:     key_rec = authenticate_v1(request, conn, required_scope="write:pos")
250:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
251:     target_reg_id = register_id
252:     if target_reg_id is not None:
253:         reg = conn.execute("SELECT id, shop_id FROM pos_registers WHERE id = ?", (int(target_reg_id),)).fetchone()
254:         if reg is None:
255:             raise HTTPException(status_code=404, detail="Kasa POS nie istnieje")
256:         if int(reg["shop_id"]) not in sids:
257:             raise HTTPException(status_code=403, detail="Kasa POS nie należy do dozwolonego sklepu")
258:     else:
259:         reg = conn.execute(
260:             f"SELECT id FROM pos_registers WHERE shop_id IN ({','.join('?' for _ in sids)}) ORDER BY id LIMIT 1",
261:             sids,
262:         ).fetchone()
263:         if reg is None:
264:             raise HTTPException(status_code=404, detail="Brak skonfigurowanej kasy POS w sklepie")
265:         target_reg_id = int(reg["id"])
266:     res = pos_connector.ingest_webhook_receipt(conn, target_reg_id, body.model_dump())
267:     return JSONResponse(status_code=201, content=res)
268: 
269: 
270: @v1_router.post("/pos/sync-batch")
271: def v1_pos_sync_batch(
272:     body: PosWebhookBatchIn,
273:     request: Request,
274:     register_id: int | None = None,
275:     shop_id: int | None = None,
276:     conn=V1Conn,
277: ):
278:     key_rec = authenticate_v1(request, conn, required_scope="write:pos")
279:     sids = _resolve_shop_ids(conn, key_rec, shop_id)
280:     target_reg_id = register_id
281:     if target_reg_id is not None:
282:         reg = conn.execute("SELECT id, shop_id FROM pos_registers WHERE id = ?", (int(target_reg_id),)).fetchone()
283:         if reg is None:
284:             raise HTTPException(status_code=404, detail="Kasa POS nie istnieje")
285:         if int(reg["shop_id"]) not in sids:
286:             raise HTTPException(status_code=403, detail="Kasa POS nie należy do dozwolonego sklepu")
287:     else:
288:         reg = conn.execute(
289:             f"SELECT id FROM pos_registers WHERE shop_id IN ({','.join('?' for _ in sids)}) ORDER BY id LIMIT 1",
290:             sids,
291:         ).fetchone()
292:         if reg is None:
293:             raise HTTPException(status_code=404, detail="Brak skonfigurowanej kasy POS w sklepie")
294:         target_reg_id = int(reg["id"])
295:     return pos_connector.ingest_webhook_batch(conn, target_reg_id, [r.model_dump() for r in body.receipts])
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py (2026-12-14 18:00:26)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\ksef.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

pt Exception as exc:
620:         return {
621:             "configured": False,
622:             "serial": "",
623:             "valid_until": "",
624:             "algorithm": "",
625:             "subject": "",
626:             "error": f"Błąd odczytu certyfikatu offline: {exc}",
627:         }
628: 
629: 
630: def generate_test_offline_certificate(nip: str, dest_dir: Path | None = None) -> dict:
631:     clean_nip = vat_whitelist.normalize_nip(nip) or "5260250274"
632:     target_dir = dest_dir or (ROOT_DIR / "data" / "certs")
633:     target_dir.mkdir(parents=True, exist_ok=True)
634:     private_key = ec.generate_private_key(ec.SECP256R1())
635:     now_utc = datetime.now(timezone.utc)
636:     subject = x509.Name([
637:         x509.NameAttribute(NameOID.COUNTRY_NAME, "PL"),
638:         x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Stok KSeF Offline Typ 2 (TEST)"),
639:         x509.NameAttribute(NameOID.COMMON_NAME, f"KSeF-Offline-NIP-{clean_nip}"),
640:     ])
641:     cert = (
642:         x509.CertificateBuilder()
643:         .subject_name(subject)
644:         .issuer_name(subject)
645:         .public_key(private_key.public_key())
646:         .serial_number(x509.random_serial_number())
647:         .not_valid_before(now_utc - timedelta(minutes=5))
648:         .not_valid_after(now_utc + timedelta(days=730))
649:         .sign(private_key, hashes.SHA256())
650:     )
651:     cert_path = target_dir / "ksef_offline_type2_cert.pem"
652:     key_path = target_dir / "ksef_offline_type2_key.pem"
653:     cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
654:     key_path.write_bytes(
655:         private_key.private_bytes(
656:             encoding=serialization.Encoding.PEM,
657:             format=serialization.PrivateFormat.PKCS8,
658:             encryption_algorithm=serialization.NoEncryption(),
659:         )
660:     )
661:     serial_hex = format(cert.serial_number, "X")
662:     return {
663:         "cert_path": str(cert_path),
664:         "key_path": str(key_path),
665:         "serial": serial_hex,
666:         "valid_until": cert.not_valid_after_utc.date().isoformat(),
667:         "algorithm": "ECDSA P-256",
668:     }
669: 
670: 
671: def save_uploaded_offline_certificate(
672:     cert_pem: bytes,
673:     key_pem: bytes,
674:     password: str = "",
675:     dest_dir: Path | None = None,
676: ) -> dict:
677:     try:
678:         cert = x509.load_pem_x509_certificate(cert_pem)
679:     except Exception as exc:
680:         raise db.InputError(f"Nieprawidłowy plik certyfikatu PEM: {exc}") from exc
681:     pwd_bytes = password.encode("utf-8") if password else None
682:     try:
683:         private_key = serialization.load_pem_private_key(key_pem, password=pwd_bytes)
684:     except Exception as exc:
685:         raise db.InputError(f"Nieprawidłowy klucz prywatny PEM lub hasło: {exc}") from exc
686:     if not isinstance(private_key, (ec.EllipticCurvePrivateKey, rsa.RSAPrivateKey)):
687:         raise db.InputError("KSeF Typ 2 wymaga klucza ECDSA lub RSA")
688:     target_dir = dest_dir or (ROOT_DIR / "data" / "certs")
689:     target_dir.mkdir(parents=True, exist_ok=True)
690:     cert_path = target_dir / "ksef_offline_type2_cert.pem"
691:     key_path = target_dir / "ksef_offline_type2_key.pem"
692:     cert_path.write_bytes(cert_pem)
693:     key_path.write_bytes(key_pem)
694:     serial_hex = format(cert.serial_number, "X")
695:     return {
696:         "cert_path": str(cert_path),
697:         "key_path": str(key_path),
698:         "serial": serial_hex,
699:         "valid_until": cert.not_valid_after_utc.date().isoformat(),
700:         "algorithm": "ECDSA P-256" if isinstance(private_key, ec.EllipticCurvePrivateKey) else "RSA-PSS",
701:     }
702: 
703: 
704: def _sign_certificate_qr(
705:     qr_base: str,
706:     seller_nip: str,
707:     invoice_hash_b64url: str,
708:     cfg=None,
709: ) -> dict:
710:     try:
711:         bundle = _load_offline_cert_bundle(cfg)
712:     except Exception:
713:         bundle = None
714:     if bundle is None:
715:         return {
716:             "cert_signed": False,
717:             "cert_serial": "",
718:             "cert_qr_url": "",
719:             "cert_qr_svg": "",
720:             "cert_valid_until": "",
721:         }
722:     cert, private_key, serial_hex = bundle
723:     host_only = qr_base.replace("https://", "").replace("http://", "").rstrip("/")
724:     path_to_sign = f"{host_only}/certificate/Nip/{seller_nip}/{seller_nip}/{serial_hex}/{invoice_hash_b64url}"
725:     data_bytes = path_to_sign.encode("utf-8")
726:     if isinstance(private_key, ec.EllipticCurvePrivateKey):
727:         sig = private_key.sign(data_bytes, ec.ECDSA(hashes.SHA256()))
728:     elif isinstance(private_key, rsa.RSAPrivateKey):
729:         sig = private_key.sign(
730:             data_bytes,
731:             asym_padding.PSS(mgf=asym_padding.MGF1(hashes.SHA256()), salt_length=32),
732:             hashes.SHA256(),
733:         )
734:     else:
735:         return {"cert_signed": False, "cert_serial": "", "cert_qr_url": "", "cert_qr_svg": "", "cert_valid_until": ""}
736:     sig_b64url = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
737:     cert_url = f"{qr_base}/certificate/Nip/{seller_nip}/{seller_nip}/{serial_hex}/{invoice_hash_b64url}/{sig_b64url}"
738:     cert_digest = hashlib.sha256(cert_url.encode("utf-8")).digest()
739:     return {
740:         "cert_signed": True,
741:         "cert_serial": serial_hex,
742:         "cert_qr_url": cert_url,
743:         "cert_qr_svg": _build_qr_svg(cert_digest, "CERTYFIKAT"),
744:         "cert_valid_until": cert.not_valid_after_utc.date().isoformat(),
745:     }
746: 
747: 
748: def build_offline24_qr(
749:     invoice_dict: dict,
750:     seller_nip: str,
751:     env: str = "test",
752:     xml_text: str | None = None,
753: ) -> dict:
754:     clean_env = env if env in KSEF_QR_BASE_URLS else "test"
755:     clean_nip = vat_whitelist.normalize_nip(seller_nip) or "0000000000"
756:     issue_iso = str(invoice_dict.get("issue_date") or db.today().isoformat())[:10]
757:     try:
758:         issue_d = date.fromisoformat(issue_iso)
759:     except ValueError:
760:         issue_d = db.today()
761:         issue_iso = issue_d.isoformat()
762: 
763:     raw_bytes = (xml_text or build_fa3_xml(invoice_dict, {"name": "Sklep", "nip": clean_nip})).encode("utf-8")
764:     digest = hashlib.sha256(raw_bytes).digest()
765:     sha256_hex = digest.hex()
766:     sha256_b64url = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
767: 
768:     date_pl = issue_d.strftime("%d-%m-%Y")
769:     qr_base = KSEF_QR_BASE_URLS[clean_env]
770:     verification_url = f"{qr_base}/invoice/{clean_nip}/{date_pl}/{sha256_b64url}"
771:     deadline = next_polish_business_day(issue_d).isoformat()
772:     cert_qr = _sign_certificate_qr(qr_base, clean_nip, sha256_b64url)
773: 
774:     return {
775:         "mode": "offline24",
776:         "label": "OFFLINE",
777:         "env": clean_env,
778:         "seller_nip": clean_nip,
779:         "issue_date": issue_iso,
780:         "submit_deadline": deadline,
781:         "invoice_hash_sha256": sha256_hex,
782:         "invoice_hash_b64url": sha256_b64url,
783:         "verification_url": verification_url,
784:         "qr_svg": _build_qr_svg(digest, "OFFLINE"),
785:         **cert_qr,
786:     }
787: 
788: 
789: def _match_shop_product(conn: sqlite3.Connection, shop_id: int, item: dict, catalog_cache: list[sqlite3.Row]) -> int | None:
790:     ean = (item.get("ean") or "").strip()
791:     sku = (item.get("sku") or "").strip().upper()
792:     folded_name = fold(item.get("raw_name") or "").strip()
793: 
794:     if ean:
795:         for p in catalog_cache:
796:             if p["ean"] and str(p["ean"]).strip() == ean:
797:                 return int(p["id"])
798:     if sku:
799:         for p in catalog_cache:
800:             if p["sku"] and str(p["sku"]).strip().upper() == sku:
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py (2026-12-14 18:00:26)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\pos_connector.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

ist[str] = []
341:     for item in raw_items:
342:         matched = _resolve_product_id(conn, shop_id, item)
343:         qty = float(item.get("qty") or 1)
344:         if qty <= 0:
345:             continue
346:         if not matched:
347:             unmatched.append(str(item.get("name") or item.get("ean") or item.get("sku") or item.get("plu") or "?"))
348:             continue
349:         unit_price = item.get("unit_price")
350:         if unit_price is None:
351:             unit_price = float(matched["sell_price"] or 0)
352:         resolved_items.append({
353:             "product_id": int(matched["id"]),
354:             "qty": qty,
355:             "unit_price": float(unit_price),
356:         })
357: 
358:     if not resolved_items:
359:         raise ValueError(f"Nie dopasowano żadnego produktu z paragonu ({', '.join(unmatched[:5])})")
360: 
361:     payment = str(payload.get("payment_method") or "card").lower().strip()
362:     if payment not in ("cash", "card", "blik", "transfer"):
363:         payment = "card"
364: 
365:     receipt_format = str(payload.get("receipt_format") or "paper").lower().strip()
366:     if receipt_format not in ("paper", "e_paragon"):
367:         receipt_format = "paper"
368: 
369:     fiscal_no = str(payload.get("fiscal_number") or "").strip()
370:     receipt_no = str(payload.get("receipt_number") or "").strip() or None
371: 
372:     if fiscal_no:
373:         dup = conn.execute(
374:             "SELECT id FROM sales WHERE shop_id = ? AND register_id = ? AND fiscal_number = ? LIMIT 1",
375:             (shop_id, register_id, fiscal_no),
376:         ).fetchone()
377:         if dup is not None:
378:             return {
379:                 "sale_id": int(dup["id"]),
380:                 "duplicate": True,
381:                 "anomalies": [],
382:                 "matched_count": 0,
383:                 "unmatched": [],
384:             }
385:     if receipt_no:
386:         dup = conn.execute(
387:             "SELECT id FROM sales WHERE shop_id = ? AND receipt_no = ? LIMIT 1",
388:             (shop_id, receipt_no),
389:         ).fetchone()
390:         if dup is not None:
391:             return {
392:                 "sale_id": int(dup["id"]),
393:                 "duplicate": True,
394:                 "anomalies": [],
395:                 "matched_count": 0,
396:                 "unmatched": [],
397:             }
398: 
399:     sale_id, anomalies = db.create_sale(
400:         conn,
401:         shop_id,
402:         resolved_items,
403:         payment_method=payment,
404:         sold_at=str(payload.get("sold_at") or "").strip() or None,
405:         register_id=register_id,
406:         fiscal_number=fiscal_no,
407:         cashier_name=str(payload.get("cashier_name") or payload.get("cashier") or "").strip(),
408:         source="pos_webhook",
409:         receipt_no=receipt_no,
410:         allow_clamp=True,
411:         receipt_format=receipt_format,
412:         eparagon_kid=str(payload.get("eparagon_kid") or "").strip(),
413:     )
414:     now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
415:     conn.execute(
416:         "UPDATE pos_registers SET status = 'online', last_sync_at = ? WHERE id = ?",
417:         (now_iso, register_id),
418:     )
419:     conn.commit()
420:     return {
421:         "sale_id": sale_id,
422:         "duplicate": False,
423:         "anomalies": anomalies,
424:         "matched_count": len(resolved_items),
425:         "unmatched": unmatched,
426:     }
427: 
428: 
429: def ingest_webhook_batch(conn, register_id: int, receipts: list[dict[str, Any]]) -> dict[str, Any]:
430:     imported = 0
431:     duplicates = 0
432:     failed = 0
433:     results: list[dict[str, Any]] = []
434:     for idx, rec in enumerate(receipts or []):
435:         try:
436:             res = ingest_webhook_receipt(conn, register_id, rec)
437:             if res.get("duplicate"):
438:                 duplicates += 1
439:             else:
440:                 imported += 1
441:             results.append({"index": idx, "ok": True, **res})
442:         except Exception as exc:
443:             failed += 1
444:             results.append({"index": idx, "ok": False, "error": str(exc)})
445:     return {
446:         "total": len(receipts or []),
447:         "imported": imported,
448:         "duplicates": duplicates,
449:         "failed": failed,
450:         "results": results,
451:     }
452: 
453: 
454: def generate_webhook_token() -> str:
455:     return "pos_" + secrets.token_hex(16)
456: 
457: 
458: def poll_register_watch_folder(conn, register_id: int) -> dict[str, Any]:
459:     from . import normalizer
460: 
461:     reg = conn.execute("SELECT * FROM pos_registers WHERE id = ?", (register_id,)).fetchone()
462:     if not reg:
463:         raise ValueError("Nie znaleziono kasy POS")
464:     folder_str = str(reg["watch_folder"] or "").strip()
465:     if not folder_str:
466:         return {"processed_files": 0, "receipts_imported": 0, "errors": [], "message": "Brak skonfigurowanego folderu"}
467:     folder = Path(folder_str)
468:     if not folder.exists() or not folder.is_dir():
469:         return {"processed_files": 0, "receipts_imported": 0, "errors": [f"Folder nie istnieje: {folder_str}"]}
470: 
471:     done_dir = folder / "processed"
472:     files = sorted(
473:         f for f in folder.iterdir()
474:         if f.is_file() and f.suffix.lower() in (".csv", ".json", ".txt")
475:     )
476:     processed_count = 0
477:     receipts_total = 0
478:     errors: list[str] = []
479: 
480:     for fpath in files:
481:         try:
482:             raw = fpath.read_bytes()
483:             digest = hashlib.sha256(raw).hexdigest()[:16]
484:             text, enc = normalizer.decode_bytes(raw)
485:             parsed = normalizer.parse_source(text, filename=fpath.name)
486:             if parsed.import_kind != "pos_sales":
487:                 continue
488:             res = normalizer.commit(
489:                 conn,
490:                 text,
491:                 filename=fpath.name,
492:                 import_kind="pos_sales",
493:                 mode="merge",
494:                 register_id=register_id,
495:                 encoding=enc,
496:                 shop_id=int(reg["shop_id"]),
497:             )
498:             receipts_total += int(res.get("sales_created") or res.get("receipts_created") or res.get("inserted") or 0)
499:             done_dir.mkdir(exist_ok=True)
500:             target = done_dir / f"{fpath.stem}_{digest}{fpath.suffix}"
501:             shutil.move(str(fpath), str(target))
502:             processed_count += 1
503:         except Exception as exc:
504:             errors.append(f"{fpath.name}: {exc}")
505: 
506:     if processed_count > 0:
507:         now_iso = datetime.now(timezone.utc).isoformat()
508:         conn.execute(
509:             "UPDATE pos_registers SET status = 'online', last_sync_at = ? WHERE id = ?",
510:             (now_iso, register_id),
511:         )
512:         conn.commit()
513: 
514:     return {
515:         "processed_files": processed_count,
516:         "receipts_imported": receipts_total,
517:         "errors": errors,
518:     }
519: 
520: 
521: def poll_all_watch_folders(db_path: Path | str | None = None) -> int:
522:     from .config import get_settings
523: 
524:     target_db = Path(db_path) if db_path else get_settings().db_path
525:     total = 0
526:     conn = db.connect(target_db)
527:     try:
528:         regs = conn.execute(
529:             "SELECT id FROM pos_registers WHERE COALESCE(watch_folder, '') != '' AND status != 'disabled'"
530:         ).fetchall()
531:         for r in regs:
532:             try:
533:                 out = poll_register_watch_folder(conn, int(r["id"]))
534:                 total += int(out.get("processed_files") or 0)
535:             except Exception:
536:                 continue
537:     finally:
538:         conn.close()
539:     return total
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py (2026-12-14 18:00:32)

```json
{
  "EndLine": 1559,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\ksef.py",
  "StartLine": 801,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

atus") or "",
1379:             "qr": qr_payload,
1380:             "error": "Brak tokenu lub NIP KSeF. Użyj trybu offline24 albo skonfiguruj token w Ustawieniach.",
1381:             "invoice": queries.get_invoice(conn, shop_id, invoice_id),
1382:         }
1383: 
1384:     client = KsefClient(env=env, nip=cfg.ksef_nip or shop.get("nip"), token=cfg.ksef_token)
1385:     res = client.send_invoice_online(xml_text, offline_mode=False)
1386:     if res.get("ok"):
1387:         ref = res.get("invoice_reference") or res.get("session_reference") or ""
1388:         db.update_invoice(
1389:             conn,
1390:             shop_id,
1391:             invoice_id,
1392:             ksef_status="sent",
1393:             ksef_xml=xml_text,
1394:             ksef_upo=ref,
1395:         )
1396:         return {
1397:             "ok": True,
1398:             "mode": "online",
1399:             "ksef_status": "sent",
1400:             "reference_number": ref,
1401:             "qr": qr_payload,
1402:             "error": "",
1403:             "invoice": queries.get_invoice(conn, shop_id, invoice_id),
1404:         }
1405: 
1406:     is_outage = bool(res.get("network_error")) or int(res.get("status_code") or 0) >= 500 or "błąd połączenia" in str(res.get("error") or "").lower()
1407:     if is_outage:
1408:         db.update_invoice(
1409:             conn,
1410:             shop_id,
1411:             invoice_id,
1412:             ksef_status="offline24",
1413:             ksef_xml=xml_text,
1414:         )
1415:         return {
1416:             "ok": True,
1417:             "mode": "offline24",
1418:             "auto_fallback": True,
1419:             "ksef_status": "offline24",
1420:             "qr": qr_payload,
1421:             "error": res.get("error") or "",
1422:             "message": "Brak połączenia z KSeF. Faktura zapisana w trybie offline24 do automatycznego dosłania.",
1423:             "invoice": queries.get_invoice(conn, shop_id, invoice_id),
1424:         }
1425: 
1426:     db.update_invoice(
1427:         conn,
1428:         shop_id,
1429:         invoice_id,
1430:         ksef_status="error",
1431:         ksef_xml=xml_text,
1432:     )
1433:     return {
1434:         "ok": False,
1435:         "mode": "online",
1436:         "ksef_status": "error",
1437:         "qr": qr_payload,
1438:         "error": res.get("error") or "Błąd wysyłki do KSeF",
1439:         "invoice": queries.get_invoice(conn, shop_id, invoice_id),
1440:     }
1441: 
1442: 
1443: def list_offline_queue(conn: sqlite3.Connection, shop_ids: int | list[int] | None = None) -> dict:
1444:     if shop_ids is None:
1445:         rows = conn.execute(
1446:             "SELECT id, shop_id, doc_number, counterparty, issue_date, total_gross, ksef_status "
1447:             "FROM invoices WHERE ksef_status = 'offline24' ORDER BY issue_date ASC, id ASC"
1448:         ).fetchall()
1449:     else:
1450:         ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
1451:         rows = conn.execute(
1452:             f"SELECT id, shop_id, doc_number, counterparty, issue_date, total_gross, ksef_status "
1453:             f"FROM invoices WHERE ksef_status = 'offline24' AND shop_id IN ({ph}) ORDER BY issue_date ASC, id ASC",
1454:             sids,
1455:         ).fetchall()
1456:     items = []
1457:     for r in rows:
1458:         try:
1459:             deadline = next_polish_business_day(date.fromisoformat(str(r["issue_date"])[:10])).isoformat()
1460:         except ValueError:
1461:             deadline = next_polish_business_day().isoformat()
1462:         items.append({
1463:             "id": int(r["id"]),
1464:             "shop_id": int(r["shop_id"]),
1465:             "doc_number": r["doc_number"],
1466:             "counterparty": r["counterparty"],
1467:             "issue_date": r["issue_date"],
1468:             "total_gross": float(r["total_gross"] or 0),
1469:             "submit_deadline": deadline,
1470:         })
1471:     return {
1472:         "pending_count": len(items),
1473:         "offline_cert": offline_certificate_status(),
1474:         "items": items,
1475:     }
1476: 
1477: 
1478: def retry_offline_queue(conn: sqlite3.Connection, shop_ids: int | list[int] | None = None) -> dict:
1479:     queue = list_offline_queue(conn, shop_ids)
1480:     cfg = get_settings()
1481:     if not queue["items"]:
1482:         return {"attempted": 0, "sent": 0, "still_offline": 0, "results": []}
1483:     if not cfg.ksef_token or not cfg.ksef_nip:
1484:         return {
1485:             "attempted": 0,
1486:             "sent": 0,
1487:             "still_offline": len(queue["items"]),
1488:             "error": "Brak tokenu lub NIP KSeF. Skonfiguruj KSeF w Ustawieniach, aby dosłać zaległe faktury.",
1489:             "results": [],
1490:         }
1491:     sent = 0
1492:     still_offline = 0
1493:     results = []
1494:     for item in queue["items"]:
1495:         xml_text, _ = get_invoice_fa3_xml(conn, item["shop_id"], item["id"])
1496:         shop = queries.shop_dict(conn, item["shop_id"])
1497:         env = cfg.ksef_env if cfg.ksef_env in KSEF_BASE_URLS else (shop.get("ksef_env") or "test")
1498:         client = KsefClient(env=env, nip=cfg.ksef_nip or shop.get("nip"), token=cfg.ksef_token)
1499:         res = client.send_invoice_online(xml_text, offline_mode=True)
1500:         if res.get("ok"):
1501:             ref = res.get("invoice_reference") or res.get("session_reference") or ""
1502:             db.update_invoice(conn, item["shop_id"], item["id"], ksef_status="sent", ksef_upo=ref)
1503:             sent += 1
1504:             results.append({"invoice_id": item["id"], "doc_number": item["doc_number"], "ok": True, "reference": ref})
1505:         else:
1506:             still_offline += 1
1507:             results.append({"invoice_id": item["id"], "doc_number": item["doc_number"], "ok": False, "error": res.get("error", "")})
1508:     return {
1509:         "attempted": len(queue["items"]),
1510:         "sent": sent,
1511:         "still_offline": still_offline,
1512:         "results": results,
1513:     }
1514: 
1515: 
1516: def test_ksef_connection(
1517:     env: str | None = None,
1518:     nip: str | None = None,
1519:     token: str | None = None,
1520: ) -> dict:
1521:     client = KsefClient(env=env, nip=nip, token=token)
1522:     challenge = client.check_challenge()
1523:     if not challenge.get("ok"):
1524:         return {
1525:             "ok": False,
1526:             "env": client.env,
1527:             "api_url": client.base_url,
1528:             "challenge_ok": False,
1529:             "auth_ok": False,
1530:             "latency_ms": challenge.get("latency_ms", 0),
1531:             "error": challenge.get("error", ""),
1532:         }
1533:     if not client.nip or not client.token:
1534:         return {
1535:             "ok": True,
1536:             "env": client.env,
1537:             "api_url": client.base_url,
1538:             "challenge_ok": True,
1539:             "auth_ok": False,
1540:             "configured": False,
1541:             "latency_ms": challenge.get("latency_ms", 0),
1542:             "challenge": challenge.get("challenge", ""),
1543:             "message": "Bramka KSeF odpowiada. Dodaj NIP i token KSeF, aby włączyć pełną synchronizację.",
1544:             "error": "",
1545:         }
1546:     auth = client.authenticate_token()
1547:     return {
1548:         "ok": bool(auth.get("ok")),
1549:         "env": client.env,
1550:         "api_url": client.base_url,
1551:         "challenge_ok": True,
1552:         "auth_ok": bool(auth.get("ok")),
1553:         "configured": True,
1554:         "latency_ms": challenge.get("latency_ms", 0),
1555:         "challenge": challenge.get("challenge", ""),
1556:         "reference_number": auth.get("reference_number", ""),
1557:         "message": "Połączono z KSeF i zweryfikowano token." if auth.get("ok") else "",
1558:         "error": auth.get("error", ""),
1559:     }
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/outbox.py (2026-12-14 18:00:32)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\outbox.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/outbox.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-183 of 183
1: import asyncio
2: import json
3: import sqlite3
4: from pathlib import Path
5: 
6: from starlette.concurrency import run_in_threadpool
7: 
8: from . import db
9: 
10: MAX_ATTEMPTS = 3
11: 
12: 
13: def process_batch(conn: sqlite3.Connection, limit: int = 50) -> int:
14:     with db.transaction(conn):
15:         rows = conn.execute(
16:             "SELECT id, shop_id, event_type, payload_json, summary, attempts "
17:             "FROM event_outbox WHERE status = 'pending' ORDER BY id ASC LIMIT ?",
18:             (limit,),
19:         ).fetchall()
20:         if not rows:
21:             return 0
22:         ids = [r["id"] for r in rows]
23:         placeholders = ",".join("?" for _ in ids)
24:         conn.execute(
25:             f"UPDATE event_outbox SET status = 'processing', attempts = attempts + 1 WHERE id IN ({placeholders})",
26:             ids,
27:         )
28:     processed = 0
29:     for row in rows:
30:         try:
31:             payload = json.loads(row["payload_json"] or "{}")
32:             _handle_event(conn, row["event_type"], payload)
33:             with db.transaction(conn):
34:                 conn.execute(
35:                     "UPDATE event_outbox SET status = 'done', processed_at = ?, last_error = '' WHERE id = ?",
36:                     (db.now_iso(), row["id"]),
37:                 )
38:             processed += 1
39:         except Exception as exc:
40:             attempts = int(row["attempts"]) + 1
41:             next_status = "failed" if attempts >= MAX_ATTEMPTS else "pending"
42:             with db.transaction(conn):
43:                 conn.execute(
44:                     "UPDATE event_outbox SET status = ?, last_error = ? WHERE id = ?",
45:                     (next_status, str(exc)[:500], row["id"]),
46:                 )
47:     return processed
48: 
49: 
50: def _handle_event(conn: sqlite3.Connection, event_type: str, payload: dict) -> None:
51:     if not isinstance(payload, dict):
52:         raise ValueError("Payload must be a JSON object")
53:     if event_type == "__force_error__":
54:         raise RuntimeError("Simulated outbox error")
55:     return None
56: 
57: 
58: def recover_stuck_events(db_path: Path | str) -> int:
59:     conn = db.connect(db_path)
60:     try:
61:         with db.transaction(conn):
62:             cur = conn.execute(
63:                 "UPDATE event_outbox SET status = 'pending', last_error = 'Wznowiono po restarcie' "
64:                 "WHERE status = 'processing'"
65:             )
66:             return int(cur.rowcount or 0)
67:     finally:
68:         conn.close()
69: 
70: 
71: def drain_outbox(db_path: Path | str, max_batches: int = 20) -> int:
72:     conn = db.connect(db_path)
73:     total = 0
74:     try:
75:         for _ in range(max_batches):
76:             count = process_batch(conn, limit=100)
77:             total += count
78:             if count == 0:
79:                 break
80:         return total
81:     finally:
82:         conn.close()
83: 
84: 
85: def outbox_stats(conn: sqlite3.Connection, shop_ids: int | list[int] | None = None) -> dict:
86:     if shop_ids is None:
87:         rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM event_outbox GROUP BY status").fetchall()
88:     else:
89:         ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
90:         rows = conn.execute(
91:             f"SELECT status, COUNT(*) AS cnt FROM event_outbox WHERE shop_id IN ({ph}) OR shop_id IS NULL GROUP BY status",
92:             sids,
93:         ).fetchall()
94:     counts = {"pending": 0, "processing": 0, "done": 0, "failed": 0}
95:     for r in rows:
96:         if r["status"] in counts:
97:             counts[r["status"]] = int(r["cnt"])
98:     return {
99:         "pending": counts["pending"] + counts["processing"],
100:         "done": counts["done"],
101:         "failed": counts["failed"],
102:     }
103: 
104: 
105: def list_events(conn: sqlite3.Connection, shop_ids: int | list[int], limit: int = 30) -> dict:
106:     sids = db.normalize_shop_ids(shop_ids)
107:     ph, params = db.in_clause(sids)
108:     rows = conn.execute(
109:         f"SELECT e.id, e.shop_id, COALESCE(sh.name, '') AS shop_name, e.event_type, e.status, e.summary, e.created_at, e.processed_at "
110:         f"FROM event_outbox e LEFT JOIN shops sh ON sh.id = e.shop_id "
111:         f"WHERE e.shop_id IN ({ph}) OR e.shop_id IS NULL ORDER BY e.id DESC LIMIT ?",
112:         [*params, limit],
113:     ).fetchall()
114:     return {
115:         "stats": outbox_stats(conn, sids),
116:         "items": [
117:             {
118:                 "id": r["id"],
119:                 "shop_id": r["shop_id"],
120:                 "shop_name": r["shop_name"],
121:                 "event_type": r["event_type"],
122:                 "status": r["status"],
123:                 "summary": r["summary"],
124:                 "created_at": r["created_at"],
125:                 "processed_at": r["processed_at"],
126:             }
127:             for r in rows
128:         ],
129:     }
130: 
131: 
132: class OutboxWorker:
133:     def __init__(self, db_path: Path, poll_seconds: float = 0.5):
134:         self.db_path = db_path
135:         self.poll_seconds = poll_seconds
136:         self._stop = asyncio.Event()
137:         self._wake = asyncio.Event()
138:         self._task: asyncio.Task | None = None
139: 
140:     def start(self) -> None:
141:         if self._task is None or self._task.done():
142:             self._stop.clear()
143:             self._task = asyncio.create_task(self._loop(), name="stok-outbox-worker")
144: 
145:     def wake(self) -> None:
146:         self._wake.set()
147: 
148:     async def stop(self) -> None:
149:         self._stop.set()
150:         self._wake.set()
151:         if self._task is not None:
152:             try:
153:                 await asyncio.wait_for(self._task, timeout=3.0)
154:             except asyncio.TimeoutError:
155:                 self._task.cancel()
156:             except asyncio.CancelledError:
157:                 pass
158:             self._task = None
159: 
160:     async def _loop(self) -> None:
161:         from . import pos_connector
162: 
163:         try:
164:             await run_in_threadpool(recover_stuck_events, self.db_path)
165:         except Exception:
166:             pass
167:         tick = 0
168:         while not self._stop.is_set():
169:             try:
170:                 await run_in_threadpool(drain_outbox, self.db_path, 5)
171:             except Exception:
172:                 pass
173:             if tick % 10 == 0:
174:                 try:
175:                     await run_in_threadpool(pos_connector.poll_all_watch_folders, self.db_path)
176:                 except Exception:
177:                     pass
178:             tick += 1
179:             self._wake.clear()
180:             try:
181:                 await asyncio.wait_for(self._wake.wait(), timeout=self.poll_seconds)
182:             except asyncio.TimeoutError:
183:                 continue
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py (2026-12-14 18:00:32)

```json
{
  "EndLine": 800,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\main.py",
  "StartLine": 1,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

item": queries.get_invoice(conn, shop_id, invoice_id)}
629: 
630: 
631: @api.post("/invoices/{invoice_id}/receive-pz")
632: def invoice_receive_pz(invoice_id: int, request: Request, body: InvoiceReceivePzBody | None = None, conn=Conn):
633:     shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
634:     custom = [i.model_dump() for i in body.items] if body and body.items else None
635:     inv_id, rec_id = db.receive_invoice_pz(conn, shop_id, invoice_id, custom_items=custom)
636:     _wake_outbox(request)
637:     return {"invoice": queries.get_invoice(conn, shop_id, inv_id), "receipt": queries.get_receipt(conn, shop_id, rec_id)}
638: 
639: 
640: @api.patch("/invoices/{invoice_id}")
641: def patch_invoice(invoice_id: int, body: InvoicePatch, request: Request, conn=Conn):
642:     shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
643:     db.update_invoice(conn, shop_id, invoice_id, status=body.status, accounting_exported=body.accounting_exported)
644:     _wake_outbox(request)
645:     return {"item": queries.get_invoice(conn, shop_id, invoice_id)}
646: 
647: 
648: @api.post("/invoices/{invoice_id}/verify-vat")
649: def invoice_verify_vat(invoice_id: int, request: Request, body: InvoiceVerifyVatBody | None = None, conn=Conn):
650:     shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
651:     force = bool(body.force_refresh) if body is not None else False
652:     res = vat_whitelist.verify_invoice_vat(conn, shop_id, invoice_id, force_refresh=force)
653:     _wake_outbox(request)
654:     return res
655: 
656: 
657: @api.get("/invoices/{invoice_id}/fa3-xml")
658: def invoice_fa3_xml(invoice_id: int, conn=Conn):
659:     shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
660:     xml_text, filename = ksef.get_invoice_fa3_xml(conn, shop_id, invoice_id)
661:     return Response(
662:         content=xml_text.encode("utf-8"),
663:         media_type="application/xml; charset=utf-8",
664:         headers={"Content-Disposition": f'attachment; filename="{filename}"'},
665:     )
666: 
667: 
668: @api.post("/invoices/{invoice_id}/ksef-send")
669: def invoice_ksef_send(invoice_id: int, request: Request, body: KsefSendBody | None = None, conn=Conn):
670:     shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
671:     offline = bool(body.offline_mode) if body is not None else False
672:     res = ksef.send_invoice_to_ksef(conn, shop_id, invoice_id, offline_mode=offline)
673:     _wake_outbox(request)
674:     return res
675: 
676: 
677: @api.get("/vat/nip/{nip}")
678: def vat_lookup_nip(nip: str, refresh: bool = False, date: str | None = None, conn=Conn):
679:     return vat_whitelist.lookup_nip(conn, nip, date_str=date, force_refresh=refresh)
680: 
681: 
682: @api.get("/vat/check-account")
683: def vat_check_account(
684:     nip: str = Query(...),
685:     account: str = Query(...),
686:     invoice_id: int | None = None,
687:     date: str | None = None,
688:     request: Request = None,
689:     conn=Conn,
690: ):
691:     res = vat_whitelist.check_bank_account(conn, nip, account, date_str=date)
692:     if invoice_id is not None:
693:         shop_id = db.resolve_record_shop(conn, "invoices", invoice_id, selected(conn), f"Faktura {invoice_id} nie istnieje")
694:         if res.get("ok"):
695:             status_val = "verified_account_ok" if res.get("assigned") else "verified_account_mismatch"
696:             db.update_invoice(
697:                 conn,
698:                 shop_id,
699:                 invoice_id,
700:                 bank_account=res.get("account") or account,
701:                 vat_check_status=status_val,
702:                 vat_request_id=res.get("request_id") or "",
703:             )
704:             res["vat_check_status"] = status_val
705:         else:
706:             db.update_invoice(conn, shop_id, invoice_id, vat_check_status="error")
707:             res["vat_check_status"] = "error"
708:         res["invoice"] = queries.get_invoice(conn, shop_id, invoice_id)
709:         if request is not None:
710:             _wake_outbox(request)
711:     return res
712: 
713: 
714: @api.get("/ksef/status")
715: def ksef_status(check_live: bool = False):
716:     client = ksef.KsefClient()
717:     out = client.get_status(check_live=check_live)
718:     out["offline_cert"] = ksef.offline_certificate_status()
719:     return out
720: 
721: 
722: @api.get("/ksef/offline-queue")
723: def ksef_offline_queue(conn=Conn):
724:     return ksef.list_offline_queue(conn, selected(conn))
725: 
726: 
727: @api.post("/ksef/retry-offline")
728: def ksef_retry_offline(request: Request, conn=Conn):
729:     res = ksef.retry_offline_queue(conn, selected(conn))
730:     _wake_outbox(request)
731:     return res
732: 
733: 
734: @api.post("/ksef/offline-cert/generate-test")
735: def ksef_generate_test_offline_cert(request: Request, conn=Conn):
736:     cfg = get_settings()
737:     shop = queries.shop_dict(conn, active(conn))
738:     nip = cfg.ksef_nip or shop.get("nip") or "5260250274"
739:     dest_dir = request.app.state.db_path.parent / "certs"
740:     bundle = ksef.generate_test_offline_certificate(nip, dest_dir=dest_dir)
741:     settings_store.update_env_file(
742:         request.app.state.env_path,
743:         {
744:             "STOK_KSEF_OFFLINE_CERT_PATH": bundle["cert_path"],
745:             "STOK_KSEF_OFFLINE_KEY_PATH": bundle["key_path"],
746:             "STOK_KSEF_OFFLINE_CERT_SERIAL": bundle["serial"],
747:         },
748:         clear_keys=["STOK_KSEF_OFFLINE_KEY_PASSWORD"],
749:     )
750:     return {
751:         "ok": True,
752:         "offline_cert": ksef.offline_certificate_status(),
753:     }
754: 
755: 
756: @api.post("/ksef/offline-cert/upload")
757: async def ksef_upload_offline_cert(request: Request):
758:     form = await request.form()
759:     cert_upload = form.get("cert_file")
760:     key_upload = form.get("key_file")
761:     if cert_upload is None or not hasattr(cert_upload, "read"):
762:         raise db.InputError("Brak pliku certyfikatu PEM (cert_file)")
763:     if key_upload is None or not hasattr(key_upload, "read"):
764:         raise db.InputError("Brak pliku klucza prywatnego PEM (key_file)")
765:     cert_bytes = await cert_upload.read()
766:     key_bytes = await key_upload.read()
767:     password = str(form.get("password") or "")
768:     dest_dir = request.app.state.db_path.parent / "certs"
769:     bundle = ksef.save_uploaded_offline_certificate(cert_bytes, key_bytes, password=password, dest_dir=dest_dir)
770:     updates = {
771:         "STOK_KSEF_OFFLINE_CERT_PATH": bundle["cert_path"],
772:         "STOK_KSEF_OFFLINE_KEY_PATH": bundle["key_path"],
773:         "STOK_KSEF_OFFLINE_CERT_SERIAL": bundle["serial"],
774:     }
775:     clear_keys: list[str] = []
776:     if password:
777:         updates["STOK_KSEF_OFFLINE_KEY_PASSWORD"] = password
778:     else:
779:         clear_keys.append("STOK_KSEF_OFFLINE_KEY_PASSWORD")
780:     settings_store.update_env_file(request.app.state.env_path, updates, clear_keys=clear_keys)
781:     return {
782:         "ok": True,
783:         "offline_cert": ksef.offline_certificate_status(),
784:     }
785: 
786: 
787: @api.delete("/ksef/offline-cert")
788: def ksef_delete_offline_cert(request: Request):
789:     settings_store.update_env_file(
790:         request.app.state.env_path,
791:         {},
792:         clear_keys=[
793:             "STOK_KSEF_OFFLINE_CERT_PATH",
794:             "STOK_KSEF_OFFLINE_KEY_PATH",
795:             "STOK_KSEF_OFFLINE_KEY_PASSWORD",
796:             "STOK_KSEF_OFFLINE_CERT_SERIAL",
797:         ],
798:     )
799:     return {"ok": True, "offline_cert": ksef.offline_certificate_status()}
800:
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/README.md (2026-12-14 18:00:32)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\README.md",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/README.md"
}
```

<details><summary>Wynik</summary>

````
Showing lines 1-55 of 55
1: # Stok
2: 
3: Lokalny panel operacyjny (dashboard) dla małych i średnich sklepów stacjonarnych.
4: 
5: ## Jaki problem rozwiązuje i dla kogo
6: 
7: Dla właścicieli i kierowników małych sklepów (spożywczych, wielobranżowych, dom i ogród), którzy nie mają czasu codziennie skakać między programem magazynowym, raportami z kasy, fakturami, KSeF-em, księgowością i ręcznymi zamówieniami.
8: 
9: Stok zbiera te codzienne rzeczy w jednym miejscu. Porządkuje magazyn, sprzedaż, dostawy i biurokrację (KSeF, Biała Lista VAT, eksport dla księgowości), oszczędza czas i tworzy wspólną bazę sklepu, pod którą łatwo podpinać kolejne narzędzia AI.
10: 
11: ## Jak uruchomić
12: 
13: Wymagany jest Python 3.12+ oraz `uv`. Aplikacja nie wymaga zakładania kont ani kluczy API.
14: 
15: ```bash
16: uv run stok
17: ```
18: 
19: Panel działa pod adresem `http://127.0.0.1:8000`. Przy pierwszym starcie ładują się dwa syntetyczne sklepy (spożywczy 520 produktów oraz dom i ogród 1050 produktów), a w `data/samples/` leżą przykładowe pliki eksportu do przetestowania importu (CSV z PC-Market, JSON z Subiekta, `.epp`, raport kasowy, `JPK_MAG`, faktura `KSeF`).
20: 
21: Domyślnie wszystko działa lokalnie bez klucza API (wzór konfiguracji jest w `.env.example`). Wklejenie własnego klucza w Ustawieniach odblokowuje dwie dodatkowe opcje: przypisywanie kategorii nieznanym produktom oraz odczyt faktur ze zdjęcia lub PDF. Wynik modelu jest sprawdzany przez kod i pokazany użytkownikowi przed zapisaniem.
22: 
23: Testy:
24: 
25: ```bash
26: uv run pytest
27: ```
28: 
29: Ponad 30 testów sprawdza najbardziej wrażliwe miejsca: zmiany stanów i przyjęcia dostaw, import niekompletnych plików, kategoryzację, wyszukiwanie oraz obsługę KSeF, Białej Listy VAT, eksportu księgowego i kasy POS.
30: 
31: ## Najważniejsze decyzje, alternatywy i zmiany w trakcie pracy
32: 
33: Dane siedzą w jednym lokalnym pliku SQLite (`data/stok.db`), żeby aplikacja startowała jedną komendą bez stawiania osobnego serwera bazy, a jednocześnie pilnowała spójności stanów lepiej niż zwykłe pliki JSON.
34: 
35: Backend jest w Pythonie (FastAPI), a frontend w czystym HTML, CSS i JavaScript, żeby uniknąć Node.js i osobnego budowania.
36: 
37: Propozycje zamówień liczą się z prostej średniej sprzedaży z ostatnich 7 i 30 dni (z większą wagą dla ostatniego tygodnia), z uwzględnieniem czasu dostawy, towaru już zamówionego i krótszego zapasu dla świeżych produktów. Obok każdej pozycji panel pokazuje, skąd wzięła się ta liczba.
38: 
39: Projekt zaczął się od prostego widoku jednego sklepu. W trakcie pracy doszły kolejne rzeczy wynikające z testowania na większej liczbie produktów: kilka sklepów naraz, wielu dostawców dla jednego produktu, ręczne potwierdzanie realnej ilości przy odbiorze dostawy (PZ), poprawianie błędnych wierszy przy imporcie oraz obsługa biurokracji (KSeF, Biała Lista VAT, księgowość, POS).
40: 
41: ## Gdzie agent się pomylił i jak to wyszło
42: 
43: Przy zapisywaniu ustawień aplikacja potrafiła ignorować ścieżkę do pliku `.env`, a przy ponownym imporcie plików bez kodów SKU automatyczne numery wchodziły w konflikt i nadpisywały wcześniejsze produkty. Wyszło to podczas ręcznego testowania i zostało zabezpieczone testami.
44: 
45: Pierwsze wersje interfejsu były też przeładowane i rozjeżdżały się z backendem (brakowało np. prostego przycisku przyjęcia towaru prosto przy fakturze, a przy ukrytych elementach pojawiały się błędne etykiety). Po przeklikaniu panelu na żywo trzeba było uprościć ekrany i dopasować frontend do backendu.
46: 
47: ## Czego nie zrobiono i co dalej
48: 
49: Główny kolejny krok to własny asystent (agent AI), z którym przedsiębiorca może pisać albo rozmawiać. Taki agent pracowałby bezpośrednio na bazie sklepu w panelu: obsługiwałby codzienne rzeczy za właściciela, sprawdzał braki, przygotowywał zamówienia i podsumowania.
50: 
51: Poza asystentem AI brakuje jeszcze automatycznej wysyłki zamówień mailem i SMS-em (teraz panel generuje gotową treść) oraz kont i ról użytkowników (właściciel, kasjer, magazynier).
52: 
53: ## Prezentacja rozwiązania
54: 
55: Krótki opis założeń i działania aplikacji z diagramami: [opis_rozwiazania.md](opis_rozwiazania.md).
````

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/config.py (2026-12-14 18:00:32)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\config.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/config.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-178 of 178
1: import os
2: from dataclasses import dataclass
3: from pathlib import Path
4: 
5: from dotenv import load_dotenv
6: 
7: ROOT_DIR = Path(__file__).resolve().parent.parent
8: FRONTEND_DIR = ROOT_DIR / "frontend"
9: SAMPLES_DIR = ROOT_DIR / "data" / "samples"
10: DEFAULT_ENV_PATH = ROOT_DIR / ".env"
11: 
12: VALID_LLM_PROVIDERS = ("none", "auto", "gemini", "anthropic", "openai", "custom")
13: DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
14: DEFAULT_ANTHROPIC_MODEL = "claude-haiku-4-5"
15: DEFAULT_OPENAI_MODEL = "gpt-6-luna"
16: DEFAULT_CUSTOM_BASE_URL = "https://openrouter.ai/api/v1"
17: DEFAULT_CUSTOM_MODEL = ""
18: 
19: 
20: def resolve_env_path() -> Path:
21:     raw = os.environ.get("STOK_ENV_PATH", "").strip()
22:     if not raw:
23:         return DEFAULT_ENV_PATH
24:     path = Path(raw)
25:     return path if path.is_absolute() else ROOT_DIR / path
26: 
27: 
28: load_dotenv(resolve_env_path(), override=False)
29: 
30: 
31: @dataclass(frozen=True)
32: class Settings:
33:     host: str
34:     port: int
35:     db_path: Path
36:     outbox_poll_seconds: float
37:     llm_provider: str
38:     gemini_api_key: str
39:     gemini_model: str
40:     anthropic_api_key: str
41:     anthropic_model: str
42:     openai_api_key: str
43:     openai_model: str
44:     custom_llm_api_key: str
45:     custom_llm_base_url: str
46:     custom_llm_model: str
47:     llm_api_key: str
48:     llm_base_url: str
49:     llm_model: str
50:     smtp_host: str
51:     courier_api_key: str
52:     ksef_api_url: str
53:     ksef_env: str
54:     ksef_nip: str
55:     ksef_token: str
56:     ksef_offline_cert_path: str
57:     ksef_offline_key_path: str
58:     ksef_offline_key_password: str
59:     ksef_offline_cert_serial: str
60:     accounting_api_key: str
61:     payment_api_key: str
62:     pos_webhook_secret: str
63:     external_api_enabled: bool = False
64: 
65: 
66: def _env(name: str, default: str = "") -> str:
67:     value = os.environ.get(name)
68:     if value is None:
69:         return default
70:     value = value.strip()
71:     return value if value else default
72: 
73: 
74: def _is_openai_url(url: str) -> bool:
75:     cleaned = (url or "").strip().lower()
76:     return not cleaned or "api.openai.com" in cleaned
77: 
78: 
79: def get_settings() -> Settings:
80:     db_path = Path(_env("STOK_DB_PATH", "data/stok.db"))
81:     if not db_path.is_absolute():
82:         db_path = ROOT_DIR / db_path
83:     try:
84:         port = int(_env("STOK_PORT", "8000"))
85:     except ValueError:
86:         port = 8000
87:     try:
88:         poll = float(_env("STOK_OUTBOX_POLL_SECONDS", "0.5"))
89:     except ValueError:
90:         poll = 0.5
91:     poll = max(0.05, min(poll, 30.0))
92: 
93:     legacy_key = _env("LLM_API_KEY", "")
94:     legacy_base = _env("LLM_BASE_URL", "")
95:     legacy_model = _env("LLM_MODEL", "")
96: 
97:     gemini_api_key = _env("GEMINI_API_KEY", "")
98:     gemini_model = _env("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
99: 
100:     anthropic_api_key = _env("ANTHROPIC_API_KEY", "")
101:     anthropic_model = _env("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL)
102: 
103:     openai_api_key = _env("OPENAI_API_KEY", "")
104:     openai_model_raw = os.environ.get("OPENAI_MODEL", "").strip()
105:     openai_model = openai_model_raw or DEFAULT_OPENAI_MODEL
106: 
107:     custom_llm_api_key = _env("CUSTOM_LLM_API_KEY", "")
108:     custom_base_raw = os.environ.get("CUSTOM_LLM_BASE_URL", "").strip()
109:     custom_llm_base_url = custom_base_raw or DEFAULT_CUSTOM_BASE_URL
110:     custom_llm_model = _env("CUSTOM_LLM_MODEL", DEFAULT_CUSTOM_MODEL)
111: 
112:     if legacy_key:
113:         if _is_openai_url(legacy_base):
114:             if not openai_api_key:
115:                 openai_api_key = legacy_key
116:             if not openai_model_raw and legacy_model:
117:                 openai_model = legacy_model
118:         else:
119:             if not custom_llm_api_key:
120:                 custom_llm_api_key = legacy_key
121:             if not custom_base_raw and legacy_base:
122:                 custom_llm_base_url = legacy_base
123:             if not custom_llm_model and legacy_model:
124:                 custom_llm_model = legacy_model
125: 
126:     raw_provider = os.environ.get("LLM_PROVIDER")
127:     if raw_provider is not None and raw_provider.strip():
128:         cand = raw_provider.strip().lower()
129:         llm_provider = cand if cand in VALID_LLM_PROVIDERS else "none"
130:     else:
131:         has_any_key = bool(gemini_api_key or anthropic_api_key or openai_api_key or custom_llm_api_key)
132:         llm_provider = "auto" if has_any_key else "none"
133: 
134:     raw_ksef_env = _env("STOK_KSEF_ENV", "test").lower()
135:     ksef_env = raw_ksef_env if raw_ksef_env in ("test", "demo", "prod") else "test"
136:     ksef_nip = _env("STOK_KSEF_NIP", "")
137:     ksef_token = _env("STOK_KSEF_TOKEN", "") or _env("KSEF_TOKEN", "")
138:     ksef_offline_cert_path = _env("STOK_KSEF_OFFLINE_CERT_PATH", "")
139:     ksef_offline_key_path = _env("STOK_KSEF_OFFLINE_KEY_PATH", "")
140:     ksef_offline_key_password = _env("STOK_KSEF_OFFLINE_KEY_PASSWORD", "")
141:     ksef_offline_cert_serial = _env("STOK_KSEF_OFFLINE_CERT_SERIAL", "")
142: 
143:     raw_ext_api = _env("STOK_EXTERNAL_API_ENABLED", "").lower()
144:     external_api_enabled = raw_ext_api in ("1", "true", "yes", "on")
145: 
146:     return Settings(
147:         host=_env("STOK_HOST", "127.0.0.1"),
148:         port=port,
149:         db_path=db_path,
150:         outbox_poll_seconds=poll,
151:         llm_provider=llm_provider,
152:         gemini_api_key=gemini_api_key,
153:         gemini_model=gemini_model,
154:         anthropic_api_key=anthropic_api_key,
155:         anthropic_model=anthropic_model,
156:         openai_api_key=openai_api_key,
157:         openai_model=openai_model,
158:         custom_llm_api_key=custom_llm_api_key,
159:         custom_llm_base_url=custom_llm_base_url,
160:         custom_llm_model=custom_llm_model,
161:         llm_api_key=legacy_key,
162:         llm_base_url=legacy_base,
163:         llm_model=legacy_model or DEFAULT_OPENAI_MODEL,
164:         smtp_host=_env("SMTP_HOST", ""),
165:         courier_api_key=_env("COURIER_API_KEY", ""),
166:         ksef_api_url=_env("KSEF_API_URL", ""),
167:         ksef_env=ksef_env,
168:         ksef_nip=ksef_nip,
169:         ksef_token=ksef_token,
170:         ksef_offline_cert_path=ksef_offline_cert_path,
171:         ksef_offline_key_path=ksef_offline_key_path,
172:         ksef_offline_key_password=ksef_offline_key_password,
173:         ksef_offline_cert_serial=ksef_offline_cert_serial,
174:         accounting_api_key=_env("ACCOUNTING_API_KEY", ""),
175:         payment_api_key=_env("PAYMENT_API_KEY", ""),
176:         pos_webhook_secret=_env("POS_WEBHOOK_SECRET", ""),
177:         external_api_enabled=external_api_enabled,
178:     )
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py (2026-12-14 18:00:39)

```json
{
  "EndLine": 1213,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\main.py",
  "StartLine": 801,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

ply_settings_update(
1009:         request.app.state.env_path,
1010:         payload,
1011:     )
1012:     result = settings_store.get_settings_payload(
1013:         conn,
1014:         request.app.state.db_path,
1015:         request.app.state.env_path,
1016:         settings=updated,
1017:     )
1018:     if detected is not None:
1019:         result["detected_provider"] = detected
1020:     return result
1021: 
1022: 
1023: @api.post("/settings/test-llm")
1024: async def test_settings_llm(body: TestLlmRequest | None = None):
1025:     provider = body.provider if body is not None else None
1026:     return await run_in_threadpool(llm_providers.test_connection, None, provider)
1027: 
1028: 
1029: @api.get("/api-keys")
1030: def get_api_keys(conn=Conn):
1031:     return {
1032:         "status": external_api.external_api_status(),
1033:         "items": db.list_api_keys(conn),
1034:         "shops": queries.list_shops(conn)["shops"],
1035:     }
1036: 
1037: 
1038: @api.post("/api-keys", status_code=201)
1039: def create_api_key_route(body: ApiKeyCreate, conn=Conn):
1040:     raw_key, prefix, key_hash = external_api.generate_api_key()
1041:     item = db.create_api_key(
1042:         conn,
1043:         name=body.name,
1044:         key_prefix=prefix,
1045:         key_hash=key_hash,
1046:         scopes=list(body.scopes),
1047:         shop_id=body.shop_id,
1048:     )
1049:     return {
1050:         "item": item,
1051:         "secret_key": raw_key,
1052:         "status": external_api.external_api_status(),
1053:     }
1054: 
1055: 
1056: @api.patch("/api-keys/{key_id}")
1057: def update_api_key_route(key_id: int, body: ApiKeyUpdate, conn=Conn):
1058:     item = db.update_api_key(
1059:         conn,
1060:         key_id,
1061:         name=body.name,
1062:         scopes=list(body.scopes) if body.scopes is not None else None,
1063:         shop_id=body.shop_id,
1064:         shop_id_set="shop_id" in body.model_fields_set,
1065:     )
1066:     return {"item": item}
1067: 
1068: 
1069: @api.post("/api-keys/{key_id}/revoke")
1070: def revoke_api_key_route(key_id: int, conn=Conn):
1071:     item = db.revoke_api_key(conn, key_id)
1072:     return {"item": item}
1073: 
1074: 
1075: @api.delete("/api-keys/{key_id}")
1076: def delete_api_key_route(key_id: int, conn=Conn):
1077:     db.delete_api_key(conn, key_id)
1078:     return {"deleted": True, "id": key_id}
1079: 
1080: 
1081: def _scan_document_sync(
1082:     db_path: Path,
1083:     filename: str,
1084:     content_type: str | None,
1085:     data: bytes,
1086:     doc_kind: str,
1087:     shop_id: int | None,
1088: ) -> dict:
1089:     conn = db.connect(db_path)
1090:     try:
1091:         target_shop = resolve_write_shop(conn, shop_id)
1092:         return scanner.scan_document(conn, target_shop, filename, content_type, data, doc_kind=doc_kind)
1093:     finally:
1094:         conn.close()
1095: 
1096: 
1097: @api.post("/documents/scan")
1098: async def scan_document_api(request: Request):
1099:     form = await request.form()
1100:     upload = form.get("file")
1101:     if upload is None or not hasattr(upload, "read"):
1102:         raise db.InputError("Brak pliku w polu file")
1103:     data = await upload.read()
1104:     if not data:
1105:         raise db.InputError("Plik jest pusty")
1106:     if len(data) > scanner.MAX_SCAN_BYTES:
1107:         raise db.InputError("Plik jest większy niż 10 MB")
1108:     filename = upload.filename or "dokument.jpg"
1109:     content_type = getattr(upload, "content_type", None)
1110:     raw_kind = str(form.get("doc_kind") or "auto").strip().lower()
1111:     raw_shop = form.get("shop_id")
1112:     shop_id: int | None = None
1113:     if raw_shop is not None and str(raw_shop).strip():
1114:         try:
1115:             shop_id = int(str(raw_shop).strip())
1116:         except ValueError as exc:
1117:             raise db.InputError("Nieprawidłowy identyfikator sklepu") from exc
1118:     return await run_in_threadpool(
1119:         _scan_document_sync,
1120:         request.app.state.db_path,
1121:         filename,
1122:         content_type,
1123:         data,
1124:         raw_kind,
1125:         shop_id,
1126:     )
1127: 
1128: 
1129: @api.post("/documents/scan-sample")
1130: def scan_sample_api(body: ScanSampleRequest, conn=Conn):
1131:     shop_id = resolve_write_shop(conn, body.shop_id)
1132:     return scanner.scan_sample_document(conn, shop_id, doc_kind=body.doc_kind)
1133: 
1134: 
1135: def _error(status: int):
1136:     async def handler(request: Request, exc: Exception):
1137:         return JSONResponse(status_code=status, content={"detail": str(exc)})
1138: 
1139:     return handler
1140: 
1141: 
1142: def _frontend_routes(app: FastAPI) -> None:
1143:     @app.get("/", include_in_schema=False)
1144:     def index():
1145:         index_file = app.state.frontend_dir / "index.html"
1146:         if index_file.is_file():
1147:             return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
1148:         return JSONResponse({"app": "Stok", "status": "ok", "message": "Frontend not found, API is available under /api", "docs": "/docs"})
1149: 
1150:     @app.get("/{path:path}", include_in_schema=False)
1151:     def static_file(path: str):
1152:         if path.startswith("api/") or path == "api":
1153:             return JSONResponse(status_code=404, content={"detail": "Not Found"})
1154:         root = app.state.frontend_dir.resolve()
1155:         target = (root / path).resolve()
1156:         if root in target.parents and target.is_file():
1157:             return FileResponse(target, headers={"Cache-Control": "no-cache"})
1158:         index_file = root / "index.html"
1159:         if "." not in Path(path).name and index_file.is_file():
1160:             return FileResponse(index_file, headers={"Cache-Control": "no-cache"})
1161:         return JSONResponse(status_code=404, content={"detail": "Not Found"})
1162: 
1163: 
1164: def create_app(
1165:     db_path: Path | str | None = None,
1166:     frontend_dir: Path | str | None = None,
1167:     env_path: Path | str | None = None,
1168: ) -> FastAPI:
1169:     settings = get_settings()
1170:     path = Path(db_path) if db_path else settings.db_path
1171:     path.parent.mkdir(parents=True, exist_ok=True)
1172:     conn = db.connect(path)
1173:     try:
1174:         db.init_schema(conn)
1175:         samples.ensure_seeded(conn)
1176:     finally:
1177:         conn.close()
1178:     try:
1179:         db.create_startup_backup(path)
1180:     except Exception:
1181:         pass
1182: 
1183:     worker = outbox.OutboxWorker(path, poll_seconds=settings.outbox_poll_seconds)
1184: 
1185:     @asynccontextmanager
1186:     async def lifespan(app: FastAPI):
1187:         worker.start()
1188:         try:
1189:             yield
1190:         finally:
1191:             await worker.stop()
1192: 
1193:     app = FastAPI(title="Stok", version="0.3.0", lifespan=lifespan)
1194:     app.state.db_path = path
1195:     app.state.frontend_dir = Path(frontend_dir) if frontend_dir else FRONTEND_DIR
1196:     app.state.env_path = Path(env_path) if env_path else resolve_env_path()
1197:     app.state.outbox_worker = worker
1198:     app.add_exception_handler(db.NotFoundError, _error(404))
1199:     app.add_exception_handler(db.ConflictError, _error(409))
1200:     app.add_exception_handler(db.InputError, _error(400))
1201:     app.add_exception_handler(normalizer.ImportFormatError, _error(400))
1202:     app.add_exception_handler(sqlite3.IntegrityError, _error(409))
1203:     app.include_router(api)
1204:     app.include_router(external_api.v1_router)
1205:     _frontend_routes(app)
1206:     return app
1207: 
1208: 
1209: def run() -> None:
1210:     settings = get_settings()
1211:     app = create_app()
1212:     print(f"Stok v3: http://{settings.host}:{settings.port} (baza: {settings.db_path})")
1213:     uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py (2026-12-14 18:00:39)

```json
{
  "EndLine": 800,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\db.py",
  "StartLine": 1,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

 clean
598: 
599: 
600: def active_shop_id(conn: sqlite3.Connection) -> int:
601:     value = get_state(conn, "active_shop_id")
602:     if value is not None:
603:         row = conn.execute("SELECT id FROM shops WHERE id = ?", (int(value),)).fetchone()
604:         if row:
605:             return row["id"]
606:     row = conn.execute("SELECT id FROM shops ORDER BY id LIMIT 1").fetchone()
607:     if row is None:
608:         raise NotFoundError("Brak sklepów w bazie")
609:     set_state(conn, "active_shop_id", str(row["id"]))
610:     return row["id"]
611: 
612: 
613: def selected_shop_ids(conn: sqlite3.Connection) -> list[int]:
614:     raw = get_state(conn, "selected_shop_ids")
615:     if raw:
616:         try:
617:             parsed = json.loads(raw)
618:         except (ValueError, TypeError):
619:             parsed = None
620:         if isinstance(parsed, list) and parsed:
621:             candidates = normalize_shop_ids(parsed)
622:             if candidates:
623:                 ph, params = in_clause(candidates)
624:                 existing = {
625:                     int(r["id"])
626:                     for r in conn.execute(f"SELECT id FROM shops WHERE id IN ({ph})", params).fetchall()
627:                 }
628:                 valid = [sid for sid in candidates if sid in existing]
629:                 if valid:
630:                     return valid
631:     return [active_shop_id(conn)]
632: 
633: 
634: def set_selected_shops(conn: sqlite3.Connection, shop_ids: list[int]) -> list[int]:
635:     clean = normalize_shop_ids(shop_ids)
636:     if not clean:
637:         raise InputError("Wybierz co najmniej jeden sklep")
638:     for sid in clean:
639:         get_shop(conn, sid)
640:     set_state(conn, "selected_shop_ids", json.dumps(clean))
641:     set_state(conn, "active_shop_id", str(clean[0]))
642:     return clean
643: 
644: 
645: def set_active_shop(conn: sqlite3.Connection, shop_id: int) -> None:
646:     get_shop(conn, shop_id)
647:     set_state(conn, "active_shop_id", str(shop_id))
648:     set_state(conn, "selected_shop_ids", json.dumps([int(shop_id)]))
649: 
650: 
651: def resolve_record_shop(
652:     conn: sqlite3.Connection,
653:     table: str,
654:     record_id: int,
655:     allowed_shop_ids: list[int],
656:     not_found_msg: str,
657: ) -> int:
658:     row = conn.execute(f"SELECT shop_id FROM {table} WHERE id = ?", (record_id,)).fetchone()
659:     allowed = set(normalize_shop_ids(allowed_shop_ids))
660:     if row is None or int(row["shop_id"]) not in allowed:
661:         raise NotFoundError(not_found_msg)
662:     return int(row["shop_id"])
663: 
664: 
665: def create_shop(
666:     conn: sqlite3.Connection,
667:     code: str,
668:     name: str,
669:     kind: str,
670:     description: str = "",
671:     nip: str = "",
672:     ksef_env: str = "test",
673: ) -> int:
674:     env_val = (ksef_env or "test").strip().lower()
675:     if env_val not in ("test", "demo", "prod"):
676:         env_val = "test"
677:     cur = conn.execute(
678:         "INSERT INTO shops (code, name, kind, description, nip, ksef_env, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
679:         (code, name, kind, description, (nip or "").strip(), env_val, now_iso()),
680:     )
681:     return cur.lastrowid
682: 
683: 
684: def create_shop_with_register(
685:     conn: sqlite3.Connection,
686:     name: str,
687:     kind: str = "retail",
688:     description: str = "",
689:     switch_to: bool = True,
690:     nip: str = "",
691:     ksef_env: str = "test",
692: ) -> int:
693:     clean_name = (name or "").strip()
694:     if not clean_name:
695:         raise InputError("Nazwa sklepu nie może być pusta")
696:     clean_kind = (kind or "retail").strip()
697:     clean_desc = (description or "").strip()
698:     with transaction(conn):
699:         code = unique_shop_code(conn, slug(clean_name) or "shop")
700:         shop_id = create_shop(conn, code, clean_name, clean_kind, clean_desc, nip=nip, ksef_env=ksef_env)
701:         conn.execute(
702:             "INSERT INTO pos_registers (shop_id, code, name, model, protocol, last_sync_at, status) "
703:             "VALUES (?, 'KASA-01', 'Kasa 1', 'Uniwersalna kasa POS', 'CSV', ?, 'online')",
704:             (shop_id, now_iso()),
705:         )
706:         if switch_to:
707:             set_active_shop(conn, shop_id)
708:         enqueue_event(
709:             conn,
710:             shop_id,
711:             "shop.created",
712:             f"Utworzono sklep {clean_name}",
713:             {"shop_id": shop_id, "code": code, "kind": clean_kind},
714:         )
715:         return shop_id
716: 
717: 
718: def infer_category_icon(name: str) -> str:
719:     folded = fold(name or "").strip()
720:     if not folded or folded == "bez kategorii":
721:         return "tag"
722:     toks = set(tokens(folded))
723:     for icon_key, phrases, prefixes, exact_tokens in CATEGORY_ICON_RULES:
724:         if any(phrase in folded for phrase in phrases):
725:             return icon_key
726:         if exact_tokens and (toks & set(exact_tokens)):
727:             return icon_key
728:         if prefixes and any(t.startswith(prefixes) for t in toks):
729:             return icon_key
730:     return "tag"
731: 
732: 
733: def ensure_category(
734:     conn: sqlite3.Connection,
735:     shop_id: int,
736:     name: str,
737:     icon_key: str | None = None,
738: ) -> int | None:
739:     clean = (name or "").strip()
740:     if not clean or fold(clean) == "bez kategorii":
741:         return None
742:     key = (icon_key or "").strip().lower() or infer_category_icon(clean)
743:     conn.execute(
744:         "INSERT OR IGNORE INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
745:         (shop_id, clean, key, now_iso()),
746:     )
747:     row = conn.execute(
748:         "SELECT id FROM categories WHERE shop_id = ? AND name = ?",
749:         (shop_id, clean),
750:     ).fetchone()
751:     return int(row["id"]) if row else None
752: 
753: 
754: def sync_shop_categories(conn: sqlite3.Connection, shop_id: int | None = None) -> None:
755:     if shop_id is None:
756:         rows = conn.execute(
757:             "SELECT DISTINCT shop_id, category FROM products "
758:             "WHERE TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'"
759:         ).fetchall()
760:     else:
761:         rows = conn.execute(
762:             "SELECT DISTINCT shop_id, category FROM products "
763:             "WHERE shop_id = ? AND TRIM(COALESCE(category, '')) != '' AND category != 'Bez kategorii'",
764:             (shop_id,),
765:         ).fetchall()
766:     for r in rows:
767:         ensure_category(conn, int(r["shop_id"]), r["category"])
768: 
769: 
770: def create_category(
771:     conn: sqlite3.Connection,
772:     shop_id: int,
773:     name: str,
774:     icon_key: str | None = None,
775: ) -> int:
776:     clean = (name or "").strip()
777:     if not clean or fold(clean) == "bez kategorii":
778:         raise InputError("Podaj poprawną nazwę kategorii")
779:     key = (icon_key or "").strip().lower() or infer_category_icon(clean)
780:     with transaction(conn):
781:         get_shop(conn, shop_id)
782:         try:
783:             cur = conn.execute(
784:                 "INSERT INTO categories (shop_id, name, icon_key, created_at) VALUES (?, ?, ?, ?)",
785:                 (shop_id, clean, key, now_iso()),
786:             )
787:         except sqlite3.IntegrityError as exc:
788:             raise ConflictError(f"Kategoria {clean} już istnieje") from exc
789:         cat_id = cur.lastrowid
790:         enqueue_event(
791:             conn,
792:             shop_id,
793:             "category.created",
794:             f"Dodano kategorię {clean}",
795:             {"category_id": cat_id, "name": clean, "icon_key": key},
796:         )
797:         return cat_id
798: 
799: 
800: def delete_category(conn: sqlite3.Connection, shop_id: int, category_id: int) -> None:
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py (2026-12-14 18:00:39)

```json
{
  "EndLine": 1600,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\db.py",
  "StartLine": 801,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

 not clean_ids or not sids:
1437:         return 0
1438:     cat = category.strip()
1439:     sub = subcategory.strip()
1440:     if not cat:
1441:         raise InputError("Kategoria nie może być pusta")
1442:     stamp = now_iso()
1443:     with transaction(conn):
1444:         ph_prod = ",".join("?" for _ in clean_ids)
1445:         ph_shop, shop_params = in_clause(sids)
1446:         cur = conn.execute(
1447:             f"UPDATE products SET category = ?, subcategory = CASE WHEN ? != '' THEN ? ELSE subcategory END, updated_at = ? "
1448:             f"WHERE shop_id IN ({ph_shop}) AND id IN ({ph_prod})",
1449:             [cat, sub, sub, stamp, *shop_params, *clean_ids],
1450:         )
1451:         updated = cur.rowcount
1452:         affected_shops = [
1453:             int(r["shop_id"])
1454:             for r in conn.execute(
1455:                 f"SELECT DISTINCT shop_id FROM products WHERE shop_id IN ({ph_shop}) AND id IN ({ph_prod})",
1456:                 [*shop_params, *clean_ids],
1457:             ).fetchall()
1458:         ]
1459:         for sid in affected_shops:
1460:             ensure_category(conn, sid, cat)
1461:         enqueue_event(
1462:             conn,
1463:             sids[0],
1464:             "products.bulk_categorized",
1465:             f"Przypisano kategorię {cat} do {updated} produktów",
1466:             {"count": updated, "category": cat, "subcategory": sub},
1467:         )
1468:         return updated
1469: 
1470: 
1471: def save_category_rule(
1472:     conn: sqlite3.Connection,
1473:     shop_id: int,
1474:     pattern: str,
1475:     category: str,
1476:     subcategory: str = "",
1477:     match_type: str = "contains",
1478:     priority: int = 100,
1479: ) -> int:
1480:     with transaction(conn):
1481:         cur = conn.execute(
1482:             "INSERT INTO category_rules (shop_id, pattern, category, subcategory, match_type, priority, created_at) "
1483:             "VALUES (?, ?, ?, ?, ?, ?, ?) "
1484:             "ON CONFLICT(shop_id, pattern, match_type) DO UPDATE SET "
1485:             "category = excluded.category, subcategory = excluded.subcategory, priority = excluded.priority",
1486:             (shop_id, pattern.strip(), category.strip(), subcategory.strip(), match_type, priority, now_iso()),
1487:         )
1488:         return cur.lastrowid
1489: 
1490: 
1491: def create_order(
1492:     conn: sqlite3.Connection,
1493:     shop_id: int,
1494:     order_type: str,
1495:     items: list[dict],
1496:     counterparty_name: str = "",
1497:     supplier_id: int | None = None,
1498:     sales_rep_id: int | None = None,
1499:     expected_date: str | None = None,
1500:     notes: str = "",
1501:     status: str = "draft",
1502:     origin: str | None = None,
1503: ) -> int:
1504:     if not items:
1505:         raise InputError("Zamówienie musi zawierać co najmniej jedną pozycję")
1506:     if status not in ("draft", "sent"):
1507:         status = "draft"
1508:     resolved_origin = origin or ("customer" if order_type == "customer" else "manual")
1509:     if resolved_origin not in ("refill", "manual", "customer", "import"):
1510:         resolved_origin = "manual"
1511:     with transaction(conn):
1512:         counterparty = counterparty_name.strip()
1513:         if order_type == "supplier" and supplier_id is not None:
1514:             sup = supplier_row(conn, shop_id, int(supplier_id))
1515:             if not counterparty:
1516:                 counterparty = sup["name"]
1517:             if not expected_date:
1518:                 expected_date = (today() + timedelta(days=int(sup["lead_time_days"]))).isoformat()
1519:         if sales_rep_id is not None:
1520:             sales_rep_row(conn, shop_id, int(sales_rep_id))
1521:         if not counterparty:
1522:             raise InputError("Podaj dostawcę albo nazwę klienta")
1523:         prefix = "ZD" if order_type == "supplier" else "ZK"
1524:         number = next_doc_number(conn, shop_id, "orders", "order_number", prefix)
1525:         stamp = now_iso()
1526:         cur = conn.execute(
1527:             "INSERT INTO orders (shop_id, order_number, order_type, origin, counterparty_name, supplier_id, sales_rep_id, status, expected_date, created_at, notes) "
1528:             "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
1529:             (shop_id, number, order_type, resolved_origin, counterparty, supplier_id, sales_rep_id, status, expected_date, stamp, notes.strip()),
1530:         )
1531:         order_id = cur.lastrowid
1532:         total_pln = 0.0
1533:         for item in items:
1534:             prod = product_row(conn, shop_id, int(item["product_id"]))
1535:             qty = round(float(item["qty"]), 3)
1536:             if qty <= 0:
1537:                 raise InputError("Ilość musi być większa od zera")
1538:             default_price = prod["purchase_price"] if order_type == "supplier" else prod["sell_price"]
1539:             price = round(float(item["unit_price"]) if item.get("unit_price") is not None else float(default_price), 2)
1540:             total_pln += qty * price
1541:             conn.execute(
1542:                 "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
1543:                 (order_id, prod["id"], qty, price),
1544:             )
1545:         enqueue_event(
1546:             conn,
1547:             shop_id,
1548:             "order.created",
1549:             f"Utworzono zamówienie {number} ({counterparty}, {len(items)} poz.)",
1550:             {"order_id": order_id, "order_number": number, "order_type": order_type, "total_pln": round(total_pln, 2)},
1551:         )
1552:         return order_id
1553: 
1554: 
1555: def _create_receipt_in_tx(
1556:     conn: sqlite3.Connection,
1557:     shop_id: int,
1558:     items: list[dict],
1559:     supplier_id: int | None = None,
1560:     order_id: int | None = None,
1561:     invoice_id: int | None = None,
1562:     doc_number: str | None = None,
1563:     notes: str = "",
1564:     received_at: str | None = None,
1565:     update_purchase_price: bool = False,
1566: ) -> int:
1567:     if not items:
1568:         raise InputError("Przyjęcie PZ musi zawierać co najmniej jedną pozycję")
1569:     if supplier_id is not None:
1570:         supplier_row(conn, shop_id, int(supplier_id))
1571:     stamp = received_at or now_iso()
1572:     number = (doc_number or "").strip() or next_doc_number(conn, shop_id, "receipts", "doc_number", "PZ")
1573:     cur = conn.execute(
1574:         "INSERT INTO receipts (shop_id, doc_number, supplier_id, order_id, invoice_id, received_at, notes) "
1575:         "VALUES (?, ?, ?, ?, ?, ?, ?)",
1576:         (shop_id, number, supplier_id, order_id, invoice_id, stamp, notes.strip()),
1577:     )
1578:     receipt_id = cur.lastrowid
1579:     total_pln = 0.0
1580:     for item in items:
1581:         prod = product_row(conn, shop_id, int(item["product_id"]))
1582:         qty = round(float(item["qty"]), 3)
1583:         if qty <= 0:
1584:             raise InputError("Ilość w przyjęciu musi być większa od zera")
1585:         cost = round(float(item["unit_cost"]) if item.get("unit_cost") is not None else float(prod["purchase_price"]), 2)
1586:         total_pln += qty * cost
1587:         conn.execute(
1588:             "INSERT INTO receipt_items (receipt_id, product_id, qty, unit_cost) VALUES (?, ?, ?, ?)",
1589:             (receipt_id, prod["id"], qty, cost),
1590:         )
1591:         new_qty = round(float(prod["stock_qty"]) + qty, 3)
1592:         if update_purchase_price and cost > 0:
1593:             conn.execute(
1594:                 "UPDATE products SET stock_qty = ?, purchase_price = ?, updated_at = ? WHERE id = ?",
1595:                 (new_qty, cost, stamp, prod["id"]),
1596:             )
1597:         else:
1598:             conn.execute(
1599:                 "UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?",
1600:                 (new_qty, stamp, prod["id"]),
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py (2026-12-14 18:00:39)

```json
{
  "EndLine": 2500,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\db.py",
  "StartLine": 1601,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

  if bank_account is not None:
2135:             updates["bank_account"] = bank_account.strip()
2136:         if vat_check_status is not None:
2137:             updates["vat_check_status"] = vat_check_status.strip()
2138:         if vat_request_id is not None:
2139:             updates["vat_request_id"] = vat_request_id.strip()
2140:         if not updates:
2141:             return
2142:         cols = ", ".join(f"{k} = ?" for k in updates)
2143:         conn.execute(f"UPDATE invoices SET {cols} WHERE id = ?", [*updates.values(), invoice_id])
2144:         event_meta = {k: v for k, v in updates.items() if k != "ksef_xml"}
2145:         enqueue_event(
2146:             conn,
2147:             shop_id,
2148:             "invoice.updated",
2149:             f"Zaktualizowano dokument {inv['doc_number']}",
2150:             {"invoice_id": invoice_id, **event_meta},
2151:         )
2152: 
2153: 
2154: def _format_api_key_row(row: sqlite3.Row) -> dict:
2155:     try:
2156:         scopes = json.loads(row["scopes_json"] or "[]")
2157:         if not isinstance(scopes, list):
2158:             scopes = []
2159:     except Exception:
2160:         scopes = []
2161:     return {
2162:         "id": int(row["id"]),
2163:         "name": row["name"],
2164:         "key_prefix": row["key_prefix"],
2165:         "scopes": [str(s) for s in scopes],
2166:         "shop_id": int(row["shop_id"]) if row["shop_id"] is not None else None,
2167:         "shop_name": row["shop_name"] if "shop_name" in row.keys() else None,
2168:         "created_at": row["created_at"],
2169:         "last_used_at": row["last_used_at"],
2170:         "request_count": int(row["request_count"] or 0),
2171:         "revoked_at": row["revoked_at"],
2172:         "active": row["revoked_at"] is None,
2173:     }
2174: 
2175: 
2176: def list_api_keys(conn: sqlite3.Connection) -> list[dict]:
2177:     rows = conn.execute(
2178:         "SELECT k.*, s.name AS shop_name FROM api_keys k "
2179:         "LEFT JOIN shops s ON s.id = k.shop_id "
2180:         "ORDER BY (k.revoked_at IS NOT NULL) ASC, k.id DESC"
2181:     ).fetchall()
2182:     return [_format_api_key_row(r) for r in rows]
2183: 
2184: 
2185: def create_api_key(
2186:     conn: sqlite3.Connection,
2187:     *,
2188:     name: str,
2189:     key_prefix: str,
2190:     key_hash: str,
2191:     scopes: list[str],
2192:     shop_id: int | None = None,
2193: ) -> dict:
2194:     clean_name = (name or "").strip()
2195:     if not clean_name:
2196:         raise InputError("Nazwa klucza jest wymagana")
2197:     clean_scopes = sorted({str(s).strip() for s in scopes if str(s).strip()})
2198:     if not clean_scopes:
2199:         raise InputError("Wybierz co najmniej jedno uprawnienie")
2200:     if shop_id is not None:
2201:         get_shop(conn, int(shop_id))
2202:     with transaction(conn):
2203:         cur = conn.execute(
2204:             "INSERT INTO api_keys (name, key_prefix, key_hash, scopes_json, shop_id, created_at) "
2205:             "VALUES (?, ?, ?, ?, ?, ?)",
2206:             (clean_name, key_prefix, key_hash, json.dumps(clean_scopes), shop_id, now_iso()),
2207:         )
2208:         row = conn.execute(
2209:             "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.id = ?",
2210:             (cur.lastrowid,),
2211:         ).fetchone()
2212:     return _format_api_key_row(row)
2213: 
2214: 
2215: def update_api_key(
2216:     conn: sqlite3.Connection,
2217:     key_id: int,
2218:     *,
2219:     name: str | None = None,
2220:     scopes: list[str] | None = None,
2221:     shop_id: int | None = None,
2222:     shop_id_set: bool = False,
2223: ) -> dict:
2224:     with transaction(conn):
2225:         existing = conn.execute("SELECT * FROM api_keys WHERE id = ?", (int(key_id),)).fetchone()
2226:         if existing is None:
2227:             raise NotFoundError(f"Klucz API {key_id} nie istnieje")
2228:         if existing["revoked_at"] is not None:
2229:             raise ConflictError("Nie można edytować unieważnionego klucza API")
2230:         updates: dict = {}
2231:         if name is not None:
2232:             clean_name = name.strip()
2233:             if not clean_name:
2234:                 raise InputError("Nazwa klucza jest wymagana")
2235:             updates["name"] = clean_name
2236:         if scopes is not None:
2237:             clean_scopes = sorted({str(s).strip() for s in scopes if str(s).strip()})
2238:             if not clean_scopes:
2239:                 raise InputError("Wybierz co najmniej jedno uprawnienie")
2240:             updates["scopes_json"] = json.dumps(clean_scopes)
2241:         if shop_id_set:
2242:             if shop_id is not None:
2243:                 get_shop(conn, int(shop_id))
2244:             updates["shop_id"] = shop_id
2245:         if updates:
2246:             cols = ", ".join(f"{k} = ?" for k in updates)
2247:             conn.execute(f"UPDATE api_keys SET {cols} WHERE id = ?", [*updates.values(), int(key_id)])
2248:         row = conn.execute(
2249:             "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.id = ?",
2250:             (int(key_id),),
2251:         ).fetchone()
2252:     return _format_api_key_row(row)
2253: 
2254: 
2255: def revoke_api_key(conn: sqlite3.Connection, key_id: int) -> dict:
2256:     with transaction(conn):
2257:         existing = conn.execute("SELECT id, revoked_at FROM api_keys WHERE id = ?", (int(key_id),)).fetchone()
2258:         if existing is None:
2259:             raise NotFoundError(f"Klucz API {key_id} nie istnieje")
2260:         if existing["revoked_at"] is None:
2261:             conn.execute("UPDATE api_keys SET revoked_at = ? WHERE id = ?", (now_iso(), int(key_id)))
2262:         row = conn.execute(
2263:             "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.id = ?",
2264:             (int(key_id),),
2265:         ).fetchone()
2266:     return _format_api_key_row(row)
2267: 
2268: 
2269: def delete_api_key(conn: sqlite3.Connection, key_id: int) -> None:
2270:     with transaction(conn):
2271:         cur = conn.execute("DELETE FROM api_keys WHERE id = ?", (int(key_id),))
2272:         if cur.rowcount == 0:
2273:             raise NotFoundError(f"Klucz API {key_id} nie istnieje")
2274: 
2275: 
2276: def find_api_key_by_hash(conn: sqlite3.Connection, key_hash: str) -> dict | None:
2277:     row = conn.execute(
2278:         "SELECT k.*, s.name AS shop_name FROM api_keys k LEFT JOIN shops s ON s.id = k.shop_id WHERE k.key_hash = ?",
2279:         (key_hash,),
2280:     ).fetchone()
2281:     return _format_api_key_row(row) if row is not None else None
2282: 
2283: 
2284: def touch_api_key_usage(conn: sqlite3.Connection, key_id: int) -> None:
2285:     with transaction(conn):
2286:         conn.execute(
2287:             "UPDATE api_keys SET last_used_at = ?, request_count = request_count + 1 WHERE id = ?",
2288:             (now_iso(), int(key_id)),
2289:         )
2290: 
2291: 
2292: def create_startup_backup(db_path: Path | str, keep: int = 3) -> Path | None:
2293:     src_path = Path(db_path)
2294:     if not src_path.is_file():
2295:         return None
2296:     backup_dir = src_path.parent / "backups"
2297:     backup_dir.mkdir(parents=True, exist_ok=True)
2298:     target = backup_dir / f"{src_path.stem}_{today().isoformat()}.db"
2299:     if not target.exists():
2300:         src = sqlite3.connect(str(src_path), timeout=10)
2301:         dst = sqlite3.connect(str(target), timeout=10)
2302:         try:
2303:             src.backup(dst)
2304:         finally:
2305:             dst.close()
2306:             src.close()
2307:     existing = sorted(backup_dir.glob(f"{src_path.stem}_*.db"), reverse=True)
2308:     for stale in existing[max(1, keep):]:
2309:         try:
2310:             stale.unlink()
2311:         except OSError:
2312:             pass
2313:     return target
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/schemas.py (2026-12-14 18:00:39)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\schemas.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/schemas.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

:
288:     supplier_id: int | None = None
289:     sales_rep_id: int | None = None
290:     counterparty_name: str | None = Field(default=None, max_length=200)
291:     expected_date: str | None = None
292:     notes: str | None = Field(default=None, max_length=1000)
293:     status: Literal["draft", "sent"] | None = None
294:     items: list[OrderItemIn] = Field(min_length=1)
295: 
296:     @field_validator("expected_date")
297:     @classmethod
298:     def valid_update_date(cls, value: str | None) -> str | None:
299:         return _iso_date(value)
300: 
301: 
302: class RefillOrderCreate(BaseModel):
303:     shop_id: int | None = None
304:     supplier_id: int
305:     sales_rep_id: int | None = None
306:     expected_date: str | None = None
307:     notes: str | None = Field(default=None, max_length=1000)
308:     items: list[OrderItemIn] | None = None
309:     status: Literal["draft", "sent"] = "draft"
310: 
311:     @field_validator("expected_date")
312:     @classmethod
313:     def valid_refill_date(cls, value: str | None) -> str | None:
314:         return _iso_date(value)
315: 
316: 
317: class SaleItemIn(BaseModel):
318:     product_id: int
319:     qty: float = Field(gt=0)
320:     unit_price: float | None = Field(default=None, ge=0)
321: 
322: 
323: class SaleCreate(BaseModel):
324:     shop_id: int | None = None
325:     payment_method: PaymentMethod = "card"
326:     register_id: int | None = None
327:     cashier_name: str = Field(default="", max_length=120)
328:     sold_at: str | None = None
329:     receipt_format: ReceiptFormat = "paper"
330:     eparagon_kid: str = Field(default="", max_length=120)
331:     fiscal_number: str = Field(default="", max_length=64)
332:     items: list[SaleItemIn] = Field(min_length=1)
333: 
334:     @field_validator("sold_at")
335:     @classmethod
336:     def valid_stamp(cls, value: str | None) -> str | None:
337:         if not value:
338:             return None
339:         return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None).isoformat(timespec="seconds")
340: 
341: 
342: class InvoiceItemIn(BaseModel):
343:     product_id: int | None = None
344:     raw_name: str = Field(default="", max_length=200)
345:     ean: str = Field(default="", max_length=32)
346:     qty: float = Field(gt=0)
347:     unit: str = Field(default="szt", max_length=16)
348:     unit_price_net: float | None = Field(default=None, ge=0)
349:     vat_rate: float | None = Field(default=None, ge=0, le=100)
350: 
351: 
352: class InvoiceCreate(BaseModel):
353:     shop_id: int | None = None
354:     doc_type: InvoiceDocType
355:     counterparty: str = Field(min_length=1, max_length=200)
356:     counterparty_nip: str = Field(default="", max_length=32)
357:     ksef_number: str = Field(default="", max_length=64)
358:     supplier_id: int | None = None
359:     issue_date: str | None = None
360:     sale_date: str | None = None
361:     due_date: str | None = None
362:     payment_method: str = Field(default="transfer", max_length=32)
363:     bank_account: str = Field(default="", max_length=64)
364:     total_net: float | None = Field(default=None, ge=0)
365:     vat_rate: float = Field(default=23, ge=0, le=100)
366:     status: InvoiceStatus | None = None
367:     notes: str = Field(default="", max_length=1000)
368:     items: list[InvoiceItemIn] | None = None
369:     auto_create_receipt: bool = False
370: 
371:     @field_validator("issue_date", "sale_date", "due_date")
372:     @classmethod
373:     def valid_date(cls, value: str | None) -> str | None:
374:         return _iso_date(value)
375: 
376: 
377: class InvoicePatch(BaseModel):
378:     status: InvoiceStatus | None = None
379:     accounting_exported: bool | None = None
380: 
381: 
382: class InvoiceReceivePzBody(BaseModel):
383:     items: list[ReceiptItemIn] | None = None
384: 
385: 
386: class ImportPreviewText(BaseModel):
387:     raw_text: str = Field(min_length=1)
388:     filename: str = "import.csv"
389:     delimiter: str | None = None
390: 
391: 
392: class ImportCommit(BaseModel):
393:     shop_id: int | None = None
394:     raw_text: str = Field(min_length=1)
395:     filename: str = "import.csv"
396:     import_kind: ImportKind | None = None
397:     mapping: dict[str, str] | None = None
398:     delimiter: str | None = None
399:     encoding: str | None = None
400:     shop_name: str | None = Field(default=None, max_length=200)
401:     mode: Literal["merge", "new_shop"] = "merge"
402:     register_id: int | None = None
403:     save_profile_name: str | None = Field(default=None, max_length=100)
404:     row_overrides: dict[str, dict] = Field(default_factory=dict)
405:     auto_generate_sku: bool = True
406: 
407: 
408: class SampleKey(BaseModel):
409:     key: str
410: 
411: 
412: LlmProviderChoice = Literal["none", "auto", "gemini", "anthropic", "openai", "custom"]
413: LlmKeyProvider = Literal["gemini", "anthropic", "openai", "custom", "ksef"]
414: 
415: 
416: class SettingsUpdate(BaseModel):
417:     llm_provider: LlmProviderChoice | None = None
418:     gemini_api_key: str | None = Field(default=None, max_length=512)
419:     gemini_model: str | None = Field(default=None, max_length=128)
420:     anthropic_api_key: str | None = Field(default=None, max_length=512)
421:     anthropic_model: str | None = Field(default=None, max_length=128)
422:     openai_api_key: str | None = Field(default=None, max_length=512)
423:     openai_model: str | None = Field(default=None, max_length=128)
424:     custom_llm_api_key: str | None = Field(default=None, max_length=512)
425:     custom_llm_base_url: str | None = Field(default=None, max_length=512)
426:     custom_llm_model: str | None = Field(default=None, max_length=128)
427:     quick_api_key: str | None = Field(default=None, max_length=512)
428:     quick_model: str | None = Field(default=None, max_length=128)
429:     quick_base_url: str | None = Field(default=None, max_length=512)
430:     ksef_env: KsefEnv | None = None
431:     ksef_nip: str | None = Field(default=None, max_length=32)
432:     ksef_token: str | None = Field(default=None, max_length=512)
433:     clear_keys: list[LlmKeyProvider] = Field(default_factory=list)
434: 
435: 
436: class KsefImportXmlBody(BaseModel):
437:     xml: str = Field(min_length=1)
438:     ksef_number: str = Field(default="", max_length=80)
439:     doc_type: InvoiceDocType = "purchase"
440:     shop_id: int | None = None
441: 
442: 
443: class KsefSyncBody(BaseModel):
444:     days: int = Field(default=30, ge=1, le=365)
445:     shop_id: int | None = None
446: 
447: 
448: class KsefSendBody(BaseModel):
449:     offline_mode: bool = False
450: 
451: 
452: class KsefTestBody(BaseModel):
453:     env: KsefEnv | None = None
454:     nip: str | None = Field(default=None, max_length=32)
455:     token: str | None = Field(default=None, max_length=512)
456: 
457: 
458: class InvoiceVerifyVatBody(BaseModel):
459:     force_refresh: bool = False
460: 
461: 
462: class TestLlmRequest(BaseModel):
463:     provider: LlmProviderChoice | None = None
464: 
465: 
466: class ScanSampleRequest(BaseModel):
467:     doc_kind: Literal["invoice", "receipt", "order"] = "invoice"
468:     shop_id: int | None = None
469: 
470: 
471: ApiKeyScope = Literal[
472:     "read:stock",
473:     "read:sales",
474:     "read:orders",
475:     "read:invoices",
476:     "read:suppliers",
477:     "write:pos",
478: ]
479: 
480: 
481: class ApiKeyCreate(BaseModel):
482:     name: str = Field(min_length=1, max_length=120)
483:     scopes: list[ApiKeyScope] = Field(min_length=1)
484:     shop_id: int | None = None
485: 
486: 
487: class ApiKeyUpdate(BaseModel):
488:     name: str | None = Field(default=None, min_length=1, max_length=120)
489:     scopes: list[ApiKeyScope] | None = Field(default=None, min_length=1)
490:     shop_id: int | None = None
491: 
492: 
493: class PosWebhookBatchIn(BaseModel):
494:     receipts: list[PosWebhookReceiptIn] = Field(min_length=1, max_length=500)
```

</details>

**Narzędzie `Run manage_task`**: Run manage_task (2026-12-14 18:00:43)

```json
{
  "Action": "status",
  "TaskId": "833077fe-138b-48ac-bf6d-0436847cfd6a/task-3"
}
```

<details><summary>Wynik</summary>

```

```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_external_api.py (2026-12-14 18:00:43)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_external_api.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_external_api.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-125 of 125
1: from fastapi.testclient import TestClient
2: 
3: from backend.main import create_app
4: 
5: 
6: def _make_client(tmp_path):
7:     app = create_app(db_path=tmp_path / "stok_ext_api.db", env_path=tmp_path / ".env")
8:     return TestClient(app)
9: 
10: 
11: def test_external_api_blocked_on_localhost_by_default(tmp_path, monkeypatch):
12:     monkeypatch.setenv("STOK_HOST", "127.0.0.1")
13:     monkeypatch.delenv("STOK_EXTERNAL_API_ENABLED", raising=False)
14:     with _make_client(tmp_path) as client:
15:         info = client.get("/api/api-keys")
16:         assert info.status_code == 200
17:         body = info.json()
18:         assert body["status"]["available"] is False
19:         assert body["status"]["is_local"] is True
20:         assert body["status"]["bind_host"] == "127.0.0.1"
21: 
22:         created = client.post(
23:             "/api/api-keys",
24:             json={"name": "BI Raporty", "scopes": ["read:stock"]},
25:         )
26:         assert created.status_code == 201
27:         secret = created.json()["secret_key"]
28:         assert secret.startswith("stk_live_")
29: 
30:         ping = client.get("/api/v1/ping", headers={"Authorization": f"Bearer {secret}"})
31:         assert ping.status_code == 403
32:         assert "lokalnym" in ping.json()["detail"].lower()
33: 
34:         prods = client.get("/api/v1/products", headers={"X-API-Key": secret})
35:         assert prods.status_code == 403
36: 
37: 
38: def test_external_api_scopes_shop_isolation_and_revocation(tmp_path, monkeypatch):
39:     monkeypatch.setenv("STOK_HOST", "127.0.0.1")
40:     monkeypatch.setenv("STOK_EXTERNAL_API_ENABLED", "1")
41:     with _make_client(tmp_path) as client:
42:         status_res = client.get("/api/api-keys").json()
43:         assert status_res["status"]["available"] is True
44:         shops = status_res["shops"]
45:         assert len(shops) >= 2
46:         shop1_id = shops[0]["id"]
47:         shop2_id = shops[1]["id"]
48: 
49:         assert client.get("/api/v1/ping").status_code == 401
50:         assert client.get("/api/v1/ping", headers={"X-API-Key": "stk_live_wrong"}).status_code == 401
51: 
52:         created = client.post(
53:             "/api/api-keys",
54:             json={"name": "Sklep 1 Magazyn", "scopes": ["read:stock"], "shop_id": shop1_id},
55:         )
56:         assert created.status_code == 201
57:         key_id = created.json()["item"]["id"]
58:         secret = created.json()["secret_key"]
59:         headers = {"Authorization": f"Bearer {secret}"}
60: 
61:         ping = client.get("/api/v1/ping", headers=headers)
62:         assert ping.status_code == 200
63:         assert ping.json()["key_name"] == "Sklep 1 Magazyn"
64:         assert ping.json()["shop_id"] == shop1_id
65: 
66:         prods = client.get("/api/v1/products?page_size=5", headers=headers)
67:         assert prods.status_code == 200
68:         assert prods.json()["shop_ids"] == [shop1_id]
69:         assert len(prods.json()["items"]) > 0
70: 
71:         cross_shop = client.get(f"/api/v1/products?shop_id={shop2_id}", headers=headers)
72:         assert cross_shop.status_code == 403
73: 
74:         denied_sales = client.get("/api/v1/sales", headers=headers)
75:         assert denied_sales.status_code == 403
76: 
77:         patched = client.patch(f"/api/api-keys/{key_id}", json={"scopes": ["read:stock", "read:sales"]})
78:         assert patched.status_code == 200
79:         assert sorted(patched.json()["item"]["scopes"]) == ["read:sales", "read:stock"]
80: 
81:         allowed_sales = client.get("/api/v1/sales?page_size=5", headers=headers)
82:         assert allowed_sales.status_code == 200
83:         assert allowed_sales.json()["shop_ids"] == [shop1_id]
84: 
85:         listing = client.get("/api/api-keys").json()["items"]
86:         rec = next(item for item in listing if item["id"] == key_id)
87:         assert rec["request_count"] >= 3
88:         assert rec["last_used_at"] is not None
89: 
90:         revoked = client.post(f"/api/api-keys/{key_id}/revoke")
91:         assert revoked.status_code == 200
92:         assert revoked.json()["item"]["active"] is False
93: 
94:         after_revoke = client.get("/api/v1/ping", headers=headers)
95:         assert after_revoke.status_code == 401
96: 
97: 
98: def test_external_api_pos_write_and_public_host(tmp_path, monkeypatch):
99:     monkeypatch.setenv("STOK_HOST", "0.0.0.0")
100:     monkeypatch.delenv("STOK_EXTERNAL_API_ENABLED", raising=False)
101:     with _make_client(tmp_path) as client:
102:         status = client.get("/api/api-keys").json()["status"]
103:         assert status["available"] is True
104:         assert status["is_local"] is False
105: 
106:         created = client.post(
107:             "/api/api-keys",
108:             json={"name": "Kasa POS API", "scopes": ["read:stock", "write:pos"]},
109:         )
110:         secret = created.json()["secret_key"]
111:         headers = {"X-API-Key": secret}
112: 
113:         prods = client.get("/api/v1/products?page_size=1", headers=headers).json()["items"]
114:         sku = prods[0]["sku"]
115:         sale = client.post(
116:             "/api/v1/pos/receipt",
117:             headers=headers,
118:             json={
119:                 "payment_method": "card",
120:                 "receipt_format": "e_paragon",
121:                 "items": [{"sku": sku, "qty": 1}],
122:             },
123:         )
124:         assert sale.status_code == 201
125:         assert sale.json()["sale_id"] > 0
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_offline_resilience.py (2026-12-14 18:00:43)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_offline_resilience.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_offline_resilience.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-132 of 132
1: from fastapi.testclient import TestClient
2: 
3: from backend import db, ksef, outbox
4: from backend.main import create_app
5: 
6: 
7: def test_power_loss_durability_backup_and_outbox_recovery(tmp_path):
8:     db_path = tmp_path / "stok_resilience.db"
9:     app = create_app(db_path=db_path, env_path=tmp_path / ".env")
10:     with TestClient(app):
11:         conn = db.connect(db_path)
12:         try:
13:             mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
14:             sync = conn.execute("PRAGMA synchronous").fetchone()[0]
15:             assert str(mode).lower() == "wal"
16:             assert int(sync) == 2
17: 
18:             with db.transaction(conn):
19:                 cur = conn.execute(
20:                     "INSERT INTO event_outbox (shop_id, event_type, payload_json, summary, status, attempts, created_at) "
21:                     "VALUES (NULL, 'power.test', '{}', 'Przerwane prądem', 'processing', 1, ?)",
22:                     (db.now_iso(),),
23:                 )
24:                 ev_id = int(cur.lastrowid)
25: 
26:             recovered = outbox.recover_stuck_events(db_path)
27:             assert recovered >= 1
28:             outbox.drain_outbox(db_path)
29:             row = conn.execute("SELECT status FROM event_outbox WHERE id = ?", (ev_id,)).fetchone()
30:             assert row["status"] == "done"
31:         finally:
32:             conn.close()
33: 
34:     backups = list((tmp_path / "backups").glob("stok_resilience_*.db"))
35:     assert len(backups) == 1
36:     assert backups[0].stat().st_size > 0
37: 
38: 
39: def test_pos_offline_batch_sync_is_idempotent(tmp_path):
40:     app = create_app(db_path=tmp_path / "stok_pos_batch.db", env_path=tmp_path / ".env")
41:     with TestClient(app) as client:
42:         regs = client.get("/api/pos/registers").json()["items"]
43:         reg_id = regs[0]["id"]
44:         token = regs[0].get("webhook_token") or ""
45:         headers = {"X-POS-Token": token} if token else {}
46: 
47:         prod = client.get("/api/products?page_size=1").json()["items"][0]
48:         sku = prod["sku"]
49:         initial_stock = float(prod["stock_qty"])
50: 
51:         batch1 = {
52:             "receipts": [
53:                 {
54:                     "fiscal_number": "PAR-OFFLINE-001",
55:                     "payment_method": "cash",
56:                     "items": [{"sku": sku, "qty": 2}],
57:                 }
58:             ]
59:         }
60:         r1 = client.post(f"/api/pos/registers/{reg_id}/sync-batch", headers=headers, json=batch1)
61:         assert r1.status_code == 200
62:         assert r1.json()["imported"] == 1
63:         assert r1.json()["duplicates"] == 0
64: 
65:         batch2 = {
66:             "receipts": [
67:                 {
68:                     "fiscal_number": "PAR-OFFLINE-001",
69:                     "payment_method": "cash",
70:                     "items": [{"sku": sku, "qty": 2}],
71:                 },
72:                 {
73:                     "fiscal_number": "PAR-OFFLINE-002",
74:                     "payment_method": "card",
75:                     "items": [{"sku": sku, "qty": 1}],
76:                 },
77:             ]
78:         }
79:         r2 = client.post(f"/api/pos/registers/{reg_id}/sync-batch", headers=headers, json=batch2)
80:         assert r2.status_code == 200
81:         assert r2.json()["imported"] == 1
82:         assert r2.json()["duplicates"] == 1
83: 
84:         after_prod = client.get(f"/api/products/{prod['id']}").json()["item"]
85:         expected_stock = max(0.0, round(initial_stock - 3.0, 3))
86:         assert abs(float(after_prod["stock_qty"]) - expected_stock) < 0.01
87: 
88: 
89: def test_ksef_type2_offline_certificate_and_auto_fallback(tmp_path, monkeypatch):
90:     env_path = tmp_path / ".env"
91:     app = create_app(db_path=tmp_path / "stok_ksef_t2.db", env_path=env_path)
92:     monkeypatch.setenv("STOK_KSEF_NIP", "5260250274")
93:     monkeypatch.setenv("STOK_KSEF_TOKEN", "test_token_123456")
94: 
95:     with TestClient(app) as client:
96:         gen = client.post("/api/ksef/offline-cert/generate-test")
97:         assert gen.status_code == 200
98:         cert_info = gen.json()["offline_cert"]
99:         assert cert_info["configured"] is True
100:         assert cert_info["algorithm"] == "ECDSA P-256"
101:         assert cert_info["serial"]
102: 
103:         invs = client.get("/api/invoices?page_size=5").json()["items"]
104:         inv_id = invs[0]["id"]
105: 
106:         off_res = client.post(f"/api/invoices/{inv_id}/ksef-send", json={"offline_mode": True})
107:         assert off_res.status_code == 200
108:         qr = off_res.json()["qr"]
109:         assert qr["cert_signed"] is True
110:         assert "/certificate/Nip/" in qr["cert_qr_url"]
111:         assert "CERTYFIKAT" in qr["cert_qr_svg"]
112: 
113:         def fake_network_down(self, xml_text, offline_mode=False):
114:             return {"ok": False, "network_error": True, "error": "Brak internetu"}
115: 
116:         monkeypatch.setattr(ksef.KsefClient, "send_invoice_online", fake_network_down)
117:         inv2_id = invs[1]["id"]
118:         fallback = client.post(f"/api/invoices/{inv2_id}/ksef-send", json={"offline_mode": False})
119:         assert fallback.status_code == 200
120:         fb_body = fallback.json()
121:         assert fb_body["mode"] == "offline24"
122:         assert fb_body["auto_fallback"] is True
123:         assert fb_body["qr"]["cert_signed"] is True
124: 
125:         queue = client.get("/api/ksef/offline-queue").json()
126:         queued_ids = {it["id"] for it in queue["items"]}
127:         assert inv_id in queued_ids
128:         assert inv2_id in queued_ids
129: 
130:         del_res = client.delete("/api/ksef/offline-cert")
131:         assert del_res.status_code == 200
132:         assert del_res.json()["offline_cert"]["configured"] is False
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_pos_connector.py (2026-12-14 18:00:43)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\tests\\test_pos_connector.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/tests/test_pos_connector.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-139 of 139
1: import socket
2: import threading
3: import xml.etree.ElementTree as ET
4: 
5: 
6: def test_plu_exports_posnet_novitus_kasiarz(client):
7:     for fmt, expected_token in (
8:         ("posnet_csv", "PLU;NazwaFiskalna;EAN;PTU;CenaBrutto"),
9:         ("subiekt_kasiarz_csv", "PLU;Nazwa;NazwaFiskalna;EAN;SKU;StawkaVAT;PTU"),
10:         ("novitus_xml", "<plu_list>"),
11:     ):
12:         r = client.get(f"/api/pos/plu-export?format={fmt}")
13:         assert r.status_code == 200
14:         body = r.text
15:         assert expected_token in body
16:         if fmt == "novitus_xml":
17:             root = ET.fromstring(r.content)
18:             assert len(root.findall(".//plu")) >= 50
19: 
20: 
21: def test_pos_register_lan_tcp_and_webhook_and_folder(client, tmp_path):
22:     regs = client.get("/api/pos/registers").json()["items"]
23:     reg_id = regs[0]["id"]
24:     prods = client.get("/api/products?sort=stock_desc&page_size=5").json()["items"]
25:     prod = prods[0]
26:     before_stock = float(prod["stock_qty"])
27:     assert before_stock >= 5
28: 
29:     received = []
30:     srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
31:     srv.bind(("127.0.0.1", 0))
32:     port = srv.getsockname()[1]
33:     srv.listen(1)
34: 
35:     def serve_once():
36:         srv.settimeout(3.0)
37:         try:
38:             c, _ = srv.accept()
39:             data = c.recv(256)
40:             received.append(data)
41:             c.sendall(b"\x02!sdev\tOK#0000\x03")
42:             c.close()
43:         except OSError:
44:             pass
45:         finally:
46:             srv.close()
47: 
48:     t = threading.Thread(target=serve_once, daemon=True)
49:     t.start()
50: 
51:     upd = client.put(
52:         f"/api/pos/registers/{reg_id}",
53:         json={"connection_type": "lan_tcp", "endpoint": f"127.0.0.1:{port}", "protocol": "Posnet"},
54:     )
55:     assert upd.status_code == 200
56:     assert upd.json()["item"]["endpoint"] == f"127.0.0.1:{port}"
57: 
58:     test_res = client.post(f"/api/pos/registers/{reg_id}/test")
59:     t.join(timeout=3.0)
60:     assert test_res.status_code == 200
61:     assert test_res.json()["ok"] is True
62:     assert len(received) == 1 and received[0].startswith(b"\x02!sdev")
63: 
64:     token = upd.json()["item"]["webhook_token"]
65:     bad = client.post(
66:         f"/api/pos/registers/{reg_id}/webhook",
67:         headers={"X-POS-Token": "wrong"},
68:         json={"payment_method": "blik", "items": [{"sku": prod["sku"], "qty": 1}]},
69:     )
70:     assert bad.status_code == 401
71: 
72:     wh = client.post(
73:         f"/api/pos/registers/{reg_id}/webhook",
74:         headers={"X-POS-Token": token},
75:         json={
76:             "payment_method": "blik",
77:             "receipt_format": "e_paragon",
78:             "eparagon_kid": "KID-99887766",
79:             "items": [{"sku": prod["sku"], "qty": 2}],
80:         },
81:     )
82:     assert wh.status_code == 200
83:     assert wh.json()["matched_count"] == 1
84: 
85:     after_prod = client.get(f"/api/products?q={prod['sku']}").json()["items"][0]
86:     assert float(after_prod["stock_qty"]) == before_stock - 2.0
87: 
88:     watch_dir = tmp_path / "pos_drop"
89:     watch_dir.mkdir()
90:     sample_csv = watch_dir / "raport_kasa.csv"
91:     sample_csv.write_text(
92:         f"Data;Paragon;EAN;Nazwa;Ilosc;Cena;Platnosc\n2026-12-14 10:15:00;PAR-DROP-1;{prod['ean']};{prod['name']};1;{prod['sell_price']};karta\n",
93:         encoding="utf-8",
94:     )
95:     client.put(
96:         f"/api/pos/registers/{reg_id}",
97:         json={"connection_type": "folder_watch", "watch_folder": str(watch_dir)},
98:     )
99:     poll = client.post(f"/api/pos/registers/{reg_id}/poll-folder")
100:     assert poll.status_code == 200
101:     assert poll.json()["processed_files"] == 1
102:     assert not sample_csv.exists()
103:     assert len(list((watch_dir / "processed").glob("*.csv"))) == 1
104: 
105: 
106: def test_update_existing_order(client):
107:     sups = client.get("/api/suppliers").json()["items"]
108:     prods = client.get("/api/products?page_size=5").json()["items"]
109:     created = client.post(
110:         "/api/orders",
111:         json={
112:             "order_type": "supplier",
113:             "supplier_id": sups[0]["id"],
114:             "status": "draft",
115:             "notes": "Pierwotna notatka",
116:             "items": [{"product_id": prods[0]["id"], "qty": 3, "unit_price": 10.0}],
117:         },
118:     )
119:     assert created.status_code == 201
120:     oid = created.json()["item"]["id"]
121: 
122:     updated = client.put(
123:         f"/api/orders/{oid}",
124:         json={
125:             "supplier_id": sups[0]["id"],
126:             "notes": "Zmieniona notatka",
127:             "status": "draft",
128:             "items": [
129:                 {"product_id": prods[0]["id"], "qty": 8, "unit_price": 9.5},
130:                 {"product_id": prods[1]["id"], "qty": 4, "unit_price": 12.0},
131:             ],
132:         },
133:     )
134:     assert updated.status_code == 200
135:     item = updated.json()["item"]
136:     assert item["notes"] == "Zmieniona notatka"
137:     assert len(item["items"]) == 2
138:     assert round(float(item["total_pln"]), 2) == 124.0
139:
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/settings_store.py (2026-12-14 18:00:43)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\settings_store.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/settings_store.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

w_clear = payload.get("clear_keys") or []
178:     legacy_base = os.environ.get("LLM_BASE_URL", "").strip().lower()
179:     legacy_is_openai = not legacy_base or "api.openai.com" in legacy_base
180: 
181:     for item in raw_clear:
182:         prov = str(item).strip().lower()
183:         if prov == "ksef":
184:             clear_env_keys.add("STOK_KSEF_TOKEN")
185:             clear_env_keys.add("KSEF_TOKEN")
186:         elif prov in PROVIDER_KEY_ENV:
187:             clear_env_keys.add(PROVIDER_KEY_ENV[prov])
188:             if prov == "openai" and legacy_is_openai:
189:                 clear_env_keys.add("LLM_API_KEY")
190:             elif prov == "custom" and not legacy_is_openai:
191:                 clear_env_keys.add("LLM_API_KEY")
192: 
193:     if payload.get("llm_provider") is not None:
194:         updates["LLM_PROVIDER"] = str(payload["llm_provider"]).strip().lower()
195: 
196:     quick_raw = str(payload.get("quick_api_key") or "").strip()
197:     if quick_raw:
198:         detected = detect_provider_from_key(quick_raw)
199:         prov = detected["provider"]
200:         quick_model = str(payload.get("quick_model") or "").strip()
201:         quick_base_url = str(payload.get("quick_base_url") or "").strip()
202:         is_url = quick_raw.lower().startswith(("http://", "https://"))
203: 
204:         if prov == "gemini":
205:             updates["GEMINI_API_KEY"] = quick_raw
206:             clear_env_keys.discard("GEMINI_API_KEY")
207:             updates["GEMINI_MODEL"] = quick_model or detected["default_model"]
208:         elif prov == "anthropic":
209:             updates["ANTHROPIC_API_KEY"] = quick_raw
210:             clear_env_keys.discard("ANTHROPIC_API_KEY")
211:             updates["ANTHROPIC_MODEL"] = quick_model or detected["default_model"]
212:         elif prov == "openai":
213:             updates["OPENAI_API_KEY"] = quick_raw
214:             clear_env_keys.discard("OPENAI_API_KEY")
215:             updates["OPENAI_MODEL"] = quick_model or detected["default_model"]
216:         else:
217:             if is_url:
218:                 clear_env_keys.add("CUSTOM_LLM_API_KEY")
219:             else:
220:                 updates["CUSTOM_LLM_API_KEY"] = quick_raw
221:                 clear_env_keys.discard("CUSTOM_LLM_API_KEY")
222:             updates["CUSTOM_LLM_BASE_URL"] = quick_base_url or detected["base_url"]
223:             updates["CUSTOM_LLM_MODEL"] = quick_model or detected["default_model"]
224: 
225:         if payload.get("llm_provider") is None and get_settings().llm_provider == "none":
226:             updates["LLM_PROVIDER"] = "auto"
227: 
228:     key_field_map = (
229:         ("gemini_api_key", "GEMINI_API_KEY"),
230:         ("anthropic_api_key", "ANTHROPIC_API_KEY"),
231:         ("openai_api_key", "OPENAI_API_KEY"),
232:         ("custom_llm_api_key", "CUSTOM_LLM_API_KEY"),
233:     )
234:     for field_name, env_name in key_field_map:
235:         raw_val = payload.get(field_name)
236:         if raw_val is not None and str(raw_val).strip():
237:             updates[env_name] = str(raw_val).strip()
238:             clear_env_keys.discard(env_name)
239: 
240:     text_field_map = (
241:         ("gemini_model", "GEMINI_MODEL", False),
242:         ("anthropic_model", "ANTHROPIC_MODEL", False),
243:         ("openai_model", "OPENAI_MODEL", False),
244:         ("custom_llm_base_url", "CUSTOM_LLM_BASE_URL", False),
245:         ("custom_llm_model", "CUSTOM_LLM_MODEL", True),
246:         ("ksef_nip", "STOK_KSEF_NIP", True),
247:     )
248:     for field_name, env_name, allow_empty in text_field_map:
249:         raw_val = payload.get(field_name)
250:         if raw_val is None:
251:             continue
252:         cleaned = str(raw_val).strip()
253:         if field_name == "ksef_nip":
254:             cleaned = re.sub(r"\D", "", cleaned)
255:         if cleaned or allow_empty:
256:             updates[env_name] = cleaned
257: 
258:     if payload.get("ksef_env") is not None:
259:         env_val = str(payload["ksef_env"]).strip().lower()
260:         if env_val in KSEF_ENV_URLS:
261:             updates["STOK_KSEF_ENV"] = env_val
262: 
263:     raw_ksef_token = payload.get("ksef_token")
264:     if raw_ksef_token is not None and str(raw_ksef_token).strip():
265:         updates["STOK_KSEF_TOKEN"] = str(raw_ksef_token).strip()
266:         clear_env_keys.discard("STOK_KSEF_TOKEN")
267:         clear_env_keys.discard("KSEF_TOKEN")
268: 
269:     if updates or clear_env_keys:
270:         update_env_file(env_path, updates, clear_env_keys)
271: 
272:     return get_settings()
273: 
274: 
275: def _display_db_path(db_path: Path) -> str:
276:     try:
277:         return db_path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
278:     except ValueError:
279:         return db_path.as_posix()
280: 
281: 
282: def get_settings_payload(
283:     conn: sqlite3.Connection,
284:     db_path: Path,
285:     env_path: Path,
286:     settings: Settings | None = None,
287: ) -> dict:
288:     from . import ksef
289: 
290:     cfg = settings or get_settings()
291:     active_provider, active_model = llm_providers.resolve_provider(cfg)
292:     db_size_kb = int(round(db_path.stat().st_size / 1024)) if db_path.is_file() else 0
293:     offline_row = conn.execute("SELECT COUNT(*) AS cnt FROM invoices WHERE ksef_status = 'offline24'").fetchone()
294:     offline_pending = int(offline_row["cnt"] or 0) if offline_row else 0
295: 
296:     return {
297:         "llm_provider": cfg.llm_provider,
298:         "active_provider": active_provider,
299:         "active_model": active_model,
300:         "keyless_mode": active_provider == "none",
301:         "providers": {
302:             "gemini": {
303:                 "configured": llm_providers.is_provider_configured(cfg, "gemini"),
304:                 "masked_key": mask_key(cfg.gemini_api_key),
305:                 "model": cfg.gemini_model,
306:             },
307:             "anthropic": {
308:                 "configured": llm_providers.is_provider_configured(cfg, "anthropic"),
309:                 "masked_key": mask_key(cfg.anthropic_api_key),
310:                 "model": cfg.anthropic_model,
311:             },
312:             "openai": {
313:                 "configured": llm_providers.is_provider_configured(cfg, "openai"),
314:                 "masked_key": mask_key(cfg.openai_api_key),
315:                 "model": cfg.openai_model,
316:             },
317:             "custom": {
318:                 "configured": llm_providers.is_provider_configured(cfg, "custom"),
319:                 "masked_key": mask_key(cfg.custom_llm_api_key),
320:                 "base_url": cfg.custom_llm_base_url,
321:                 "model": cfg.custom_llm_model,
322:             },
323:         },
324:         "ksef": {
325:             "env": cfg.ksef_env,
326:             "nip": cfg.ksef_nip,
327:             "configured": bool(cfg.ksef_token and cfg.ksef_nip),
328:             "has_token": bool(cfg.ksef_token),
329:             "masked_token": mask_key(cfg.ksef_token),
330:             "api_url": KSEF_ENV_URLS.get(cfg.ksef_env, KSEF_ENV_URLS["test"]),
331:             "offline_cert": ksef.offline_certificate_status(cfg),
332:             "offline_pending_count": offline_pending,
333:         },
334:         "integrations": {
335:             "smtp_configured": bool(cfg.smtp_host),
336:             "courier_configured": bool(cfg.courier_api_key),
337:             "accounting_configured": bool(cfg.accounting_api_key or cfg.ksef_token),
338:             "ksef_configured": bool(cfg.ksef_token and cfg.ksef_nip),
339:             "payment_configured": bool(cfg.payment_api_key or cfg.pos_webhook_secret),
340:         },
341:         "system": {
342:             "db_path": _display_db_path(db_path),
343:             "db_size_kb": db_size_kb,
344:             "env_file_exists": env_path.is_file(),
345:             "outbox": outbox.outbox_stats(conn),
346:         },
347:     }
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:00:47)</summary>

Test suite passes successfully, confirming baseline functionality. Comprehensive repository scans across configuration, source modules, and historical artifacts required to ensure complete coverage before proceeding with deeper verification.

</details>

**Polecenie** (2026-12-14 18:00:51, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; Get-ChildItem -Force; Write-Output '--- .gitignore ---'; Get-Content .gitignore; Write-Output '--- .env.example ---'; Get-Content .env.example; Write-Output '--- pyproject.toml ---'; Get-Content pyproject.toml
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:


    Directory: ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL


Mode                 LastWriteTime         Length Name                                                                 
----                 -------------         ------ ----                                                                 
d--h--          12/14/26   7:00 PM                .git                                                                 
d-----          12/14/26   7:22 AM                .pytest_cache                                                        
d-----          12/14/26   7:18 AM                .venv                                                                
d-----          12/14/26   6:39 PM                backend                                                              
d-----          12/14/26   7:00 PM                data                                                                 
d-----          12/14/26   7:12 AM                frontend                                                             
d-----          12/14/26   6:50 PM                tests                                                                
-a----          12/14/26   9:10 AM            178 .env                                                                 
-a----          12/14/26   8:50 AM            472 .env.example                                                         
-a----          12/14/26   6:47 PM            154 .gitignore                                                           
-a----          12/14/26  12:28 PM           3272 AGENTS.md                                                            
-a----          12/14/26   6:22 PM            550 materialy_rekrutacyjne.md                                            
-a----          12/14/26   6:22 PM           3537 opis_rozwiazania.md                                                  
-a----          12/14/26   5:56 PM            686 pyproject.toml                                                       
-a----          12/14/26   6:22 PM           4157 README.md                                                            
-a----          12/14/26   5:56 PM          96845 uv.lock                                                              
--- .gitignore ---
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.env
data/*.db
data/*.db-wal
data/*.db-shm
data/backups/
data/certs/
node_modules/
dist/
.DS_Store
Thumbs.db
--- .env.example ---
STOK_HOST=127.0.0.1
STOK_PORT=8000
STOK_DB_PATH=data/stok.db
STOK_OUTBOX_POLL_SECONDS=0.5

LLM_PROVIDER=none

GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-haiku-4-5

OPENAI_API_KEY=
OPENAI_MODEL=gpt-6-luna

CUSTOM_LLM_API_KEY=
CUSTOM_LLM_BASE_URL=https://openrouter.ai/api/v1
CUSTOM_LLM_MODEL=

SMTP_HOST=
SMTP_USER=
SMTP_PASS=
COURIER_API_KEY=
KSEF_API_URL=
KSEF_TOKEN=
ACCOUNTING_API_KEY=
PAYMENT_API_KEY=
POS_WEBHOOK_SECRET=
--- pyproject.toml ---
[project]
name = "stok"
version = "0.2.0"
description = "Local-first retail operations core for small and medium shops"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn>=0.30",
    "python-multipart>=0.0.9",
    "pydantic>=2.7",
    "httpx>=0.27",
    "python-dotenv>=1.0",
    "cryptography>=43.0",
]

[project.scripts]
stok = "backend.main:run"

[dependency-groups]
dev = ["pytest>=8.2"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["backend"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"
filterwarnings = ["ignore:Using .httpx. with .starlette.testclient."]
```

</details>

**Polecenie** (2026-12-14 18:00:51, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import ast, pathlib, tokenize, io

for folder in ('backend', 'tests'):
    for p in sorted(pathlib.Path(folder).rglob('*.py')):
        text = p.read_text(encoding='utf-8')
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
            for tok in tokens:
                if tok.type == tokenize.COMMENT:
                    print(f'COMMENT {p}:{tok.start[0]}: {tok.string}')
        except Exception as e:
            print(f'ERR {p}: {e}')
        tree = ast.parse(text, str(p))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                doc = ast.get_docstring(node, clean=False)
                if doc is not None:
                    print(f'DOCSTRING {p}:{node.lineno}: {doc[:80]!r}')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

No output from the command.
```

</details>

**Polecenie** (2026-12-14 18:00:52, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import pathlib, re, subprocess

tracked = subprocess.check_output(['git', 'ls-files'], text=True).splitlines()
patterns = [
    ('win_user_path', re.compile(r'~\|~\|AppData\\\\|AppData/|/Users/', re.I)),
    ('api_key_like', re.compile(r'(sk-proj-|sk-ant-|sk-or-|AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z]{20,}|xai-[0-9A-Za-z]{10,}|ghp_[0-9A-Za-z]{20,}|stk_live_[0-9A-Za-z_-]{10,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')),
    ('local_email', re.compile(r'[A-Za-z0-9._%+-]+@(?!example\.|test\.|stok\.local|firma\.pl|hurtownia|browar|nabial|chemia|narzedzia|ogrod|ekodostawa)[A-Za-z0-9.-]+\.[A-Za-z]{2,}', re.I)),
]
for f in tracked:
    p = pathlib.Path(f)
    if not p.is_file():
        continue
    raw = p.read_bytes()
    if b'\x00' in raw:
        print('BINARY:', f)
        continue
    txt = raw.decode('utf-8', errors='replace')
    for name, pat in patterns:
        for i, line in enumerate(txt.splitlines(), 1):
            if pat.search(line):
                print(f'{name} {f}:{i}: {line[:140]}')
"
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

:00", 450.0, 14, "Karmy suche,
local_email backend/samples.py:84:     (0, "Marek Kowalczyk", "Łaciate, Mlekovita, Maślanka", "+48 602 411 290", "[EMAIL]", "Wtorek", "Promocje gazet
local_email backend/samples.py:85:     (0, "Agnieszka Zielińska", "Piątnica, Bakoma, Hochland", "+48 604 812 103", "[EMAIL]", "Czwartek", "Sery i jog
local_email backend/samples.py:86:     (1, "Tomasz Nowakowski", "Pieczywo tradycyjne i wypieki", "+48 501 234 891", "[EMAIL]", "Poniedziałek", "Uzgo
local_email backend/samples.py:87:     (2, "Krzysztof Wójcik", "Tarczyński, Sokołów, Morliny", "+48 609 321 445", "[EMAIL]", "Środa", "Kabanosy i wędliny pako
local_email backend/samples.py:88:     (3, "Joanna Kamińska", "Owoce sezonowe i warzywa krajowe", "+48 512 440 718", "[EMAIL]", "Poniedziałek", "Cennik
local_email backend/samples.py:89:     (4, "Paweł Lewandowski", "Żywiec Zdrój, Muszynianka, Tymbark", "+48 661 903 114", "[EMAIL]", "Wtorek", "Ekspozyc
local_email backend/samples.py:90:     (4, "Damian Szymański", "Coca-Cola, Pepsi, Red Bull, Fanta", "+48 665 112 908", "[EMAIL]", "Piątek", "Chłodziarki 
local_email backend/samples.py:91:     (5, "Katarzyna Dąbrowska", "Jacobs, Lavazza, Tchibo, Lipton", "+48 509 778 231", "[EMAIL]", "Czwartek", "Kawy zia
local_email backend/samples.py:92:     (5, "Michał Kozłowski", "Wedel, Wawel, Milka, Lays", "+48 507 345 612", "[EMAIL]", "Wtorek", "Standy przykasowe")
local_email backend/samples.py:93:     (6, "Beata Jankowska", "Lubella, Pudliszki, Kotlin, Kamis", "+48 601 554 329", "[EMAIL]", "Środa", "Produkty sypk
local_email backend/samples.py:94:     (7, "Rafał Mazur", "Hortex, Frosta, Grycan, Aviko", "+48 698 201 540", "[EMAIL]", "Piątek", "Zamrażarki i nowości mroż
local_email backend/samples.py:95:     (8, "Monika Krawczyk", "Persil, Ludwik, Nivea, Velvet", "+48 603 887 412", "[EMAIL]", "Czwartek", "Chemia i droge
local_email backend/samples.py:99:     ("ElektroPro Narzędzia Dystrybucja", "5213004412", "[EMAIL]", "+48 22 490 12 30", 3, "Pn, Cz", "14:00", 1500.0, 21, "Elek
local_email backend/samples.py:100:     ("Toya & Warsztat Hurt", "8951686107", "[EMAIL]", "+48 71 324 62 00", 3, "Wt, Pt", "15:00", 1000.0, 21, "Narzędzia ręc
local_email backend/samples.py:101:     ("GardenTech Polska", "5272298410", "[EMAIL]", "+48 22 751 88 20", 3, "Pn, Śr", "13:00", 900.0, 14, "Systemy nawad
local_email backend/samples.py:102:     ("AgroPodłoża i Nawozy Centrum", "7772341098", "[EMAIL]", "+48 61 813 44 10", 4, "Wt, Cz", "12:00", 1200.0, 14, "Dosta
local_email backend/samples.py:103:     ("LumenLED Oświetlenie Hurt", "6762409182", "[EMAIL]", "+48 12 415 22 90", 2, "Pn, Śr, Pt", "15:00", 700.0, 21, "Żarów
local_email backend/s
<truncated 746 of 10542 bytes from the middle of the output>
Okucia i Mocowania", "5342190876", "[EMAIL]", "+48 22 729 41 18", 2, "Pn, Śr, Pt", "15:00", 600.0, 14, "Wkr
local_email backend/samples.py:109:     ("OrganiBox Przechowywanie", "7822310945", "[EMAIL]", "+48 61 622 39 10", 4, "Cz", "14:00", 800.0, 21, "Pojemniki, 
local_email backend/samples.py:110:     ("SezonDom Ogród i Rekreacja", "6312458901", "[EMAIL]", "+48 32 331 50 90", 4, "Wt", "13:00", 1000.0, 21, "Grille, meble 
local_email backend/samples.py:114:     (0, "Grzegorz Piotrowski", "Makita, Bosch Professional", "+48 601 234 901", "[EMAIL]", "Poniedziałek", "Pokazy i
local_email backend/samples.py:115:     (0, "Łukasz Grabowski", "DeWalt, Metabo, Ryobi, Karcher", "+48 605 712 330", "[EMAIL]", "Czwartek", "Osprzęt i ak
local_email backend/samples.py:116:     (1, "Piotr Pawłowski", "Yato, Neo Tools, Stanley", "+48 502 889 410", "[EMAIL]", "Wtorek", "Regały narzędziowe"
local_email backend/samples.py:117:     (2, "Ewa Michalska", "Fiskars, Gardena, Cellfast", "+48 608 441 205", "[EMAIL]", "Środa", "Wiosenne zatowarowanie
local_email backend/samples.py:118:     (3, "Andrzej Król", "Kronen, Substral, Florovit, Agrecol", "+48 662 119 840", "[EMAIL]", "Wtorek", "Palety podłoży i 
local_email backend/samples.py:119:     (4, "Magdalena Wieczorek", "Philips, Osram, Kanlux, Ledvance", "+48 510 662 318", "[EMAIL]", "Poniedziałek", "Ekspo
local_email backend/samples.py:120:     (5, "Marcin Jabłoński", "Legrand, Schneider, Kontakt Simon, Wago", "+48 607 901 245", "[EMAIL]", "Piątek", "Os
local_email backend/samples.py:121:     (6, "Karolina Wróbel", "Śnieżka, Dulux, Magnat, Vidaron", "+48 504 318 772", "[EMAIL]", "Czwartek", "Mieszalnik i wzor
local_email backend/samples.py:122:     (7, "Artur Majewski", "Atlas, Ceresit, Soudal, Tytan", "+48 609 551 093", "[EMAIL]", "Środa", "Chemia budowlana"),
local_email backend/samples.py:123:     (8, "Wojciech Olszewski", "Grohe, Ferro, Deante, Geberit", "+48 664 218 900", "[EMAIL]", "Wtorek", "Armatura i inst
local_email backend/samples.py:124:     (9, "Sebastian Stępień", "Gerda, Yale, Fischer, Klimas", "+48 508 774 123", "[EMAIL]", "Piątek", "Zestawy zamocowań")
local_email backend/samples.py:125:     (10, "Natalia Jaworska", "Curver, Keter, Qbrick, Metalkas", "+48 602 991 314", "[EMAIL]", "Czwartek", "Systemy modu
local_email backend/samples.py:126:     (11, "Robert Malinowski", "Weber, Landmann, Intex, Bros", "+48 668 443 219", "[EMAIL]", "Wtorek", "Oferta grillowa
local_email backend/samples.py:127:     (1, "Bartosz Adamczyk", "Knipex, Wera, Dedra, Irwin", "+48 513 209 871", "[EMAIL]", "Piątek", "Osprzęt wiertarsk
api_key_like backend/settings_store.py:24: _KNOWN_PREFIXES = ("sk-proj-", "sk-ant-", "sk-or-")
api_key_like backend/settings_store.py:30:     if lower.startswith("sk-ant-"):
api_key_like backend/settings_store.py:44:     if lower.startswith("sk-or-"):
api_key_like frontend/js/views/ustawienia.js:52:   if (k.startsWith('sk-ant-')) {
api_key_like frontend/js/views/ustawienia.js:61:   if (k.startsWith('sk-or-')) {
api_key_like tests/test_settings_and_scan.py:103:         "[UKRYTY_KLUCZ]",
api_key_like tests/test_settings_and_scan.py:109:     assert a_headers["x-api-key"] == "[UKRYTY_KLUCZ]"
api_key_like tests/test_settings_and_scan.py:118:         "[UKRYTY_KLUCZ]",
api_key_like tests/test_settings_and_scan.py:130:         "[UKRYTY_KLUCZ]",
api_key_like tests/test_settings_and_scan.py:136:     assert o_headers["Authorization"] == "Bearer [UKRYTY_KLUCZ]"
api_key_like tests/test_settings_and_scan.py:142:         "sk-or-v1-abc123456",
api_key_like tests/test_settings_and_scan.py:146:     assert or_headers["Authorization"] == "Bearer [UKRYTY_KLUCZ]"
api_key_like tests/test_settings_and_scan.py:179:     monkeypatch.setenv("ANTHROPIC_API_KEY", "[UKRYTY_KLUCZ]")
api_key_like tests/test_settings_and_scan.py:187:     assert captured[-1]["headers"]["x-api-key"] == "[UKRYTY_KLUCZ]"
api_key_like tests/test_settings_and_scan.py:240:     assert sdata["providers"]["anthropic"]["masked_key"] == "sk-ant-...9x2Q"
api_key_like tests/test_settings_and_scan.py:255:     assert keep_existing.json()["providers"]["anthropic"]["masked_key"] == "sk-ant-...9x2Q"
api_key_like tests/test_settings_and_scan.py:421:     assert settings_store.mask_key("[UKRYTY_KLUCZ]") == "sk-ant-...9x2Q"
api_key_like tests/test_settings_and_scan.py:423:     assert settings_store.mask_key("[UKRYTY_KLUCZ]") == "sk-proj-...abcd"
```

</details>

**Polecenie** (2026-12-14 18:00:52, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; git log -p -S "user" --all; git log -p -S "AIza" --all; git log -p -S "sk-ant" --all; git log -p -S "sk-proj" --all; git log --all --stat -n 15
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

+        }
+    if lower.startswith("sk-"):
+        return {
+            "provider": "openai",
+            "base_url": "",
+            "default_model": "gpt-6-luna",
+            "label": "OpenAI",
+        }
+    if lower.startswith("http://") or lower.startswith("https://"):
+        return {
+            "provider": "custom",
+            "base_url": value,
+            "default_model": "llama3.2-vision",
+            "label": "Własny endpoint / Ollama",
+        }
+    return {
+        "provider": "custom",
+        "base_url": "https://openrouter.ai/api/v1",
+        "default_model": "",
+        "label": "Własny klucz",
+    }
+
+
 def mask_key(value: str) -> str:
     cleaned = (value or "").strip()
     if not cleaned:
@@ -123,6 +183,38 @@ def apply_settings_update(env_path: Path, payload: dict) -> Settings:
     if payload.get("llm_provider") is not None:
         updates["LLM_PROVIDER"] = str(payload["llm_provider"]).strip().lower()
 
+    quick_raw = str(payload.get("quick_api_key") or "").strip()
+    if quick_raw:
+        detected = detect_provider_from_key(quick_raw)
+        prov = detected["provider"]
+        quick_model = str(payload.get("quick_model") or "").strip()
+        quick_base_url = str(payload.get("quick_base_url") or "").strip()
+        is_url = quick_raw.lower().startswith(("http://", "https://"))
+
+        if prov == "gemini":
+            updates["GEMINI_API_KEY"] = quick_raw
+            clear_env_keys.discard("GEMINI_API_KEY")
+            updates["GEMINI_MODEL"] = quick_model or detected["default_model"]
+        elif prov == "anthropic":
+            updates["ANTHROPIC_API_KEY"] = quick_raw
+            clear_env_keys.discard("ANTHROPIC_API_KEY")
+            updates["ANTHROPIC_MODEL"] = quick_model or detected["default_model"]
+        elif prov == "openai":
+            updates["OPENAI_API_KEY"] = quick_raw
+            clear_env_keys.discard("OPENAI_API_KEY")
+            updates["OPENAI_MODEL"] = quick_model or detected["default_model"]
+        else:
+            if is_url:
+                clear_env_keys.add("CUSTOM_LLM_API_KEY")
+            else:
+                updates["CUSTOM_LLM_API_KEY"] = quick_raw
+                clear_env_keys.discard("CUSTOM_LLM_API_KEY")
+            updates["CUSTOM_LLM_BASE_URL"] = quick_base_url or detected["base_url"]
+            updates["CUSTOM_LLM_MODEL"] = quick_model or detected["default_model"]
+
+        if payload.get("llm_provider") is None and get_settings().llm_provider == "none":
+            updates["LLM_PROVIDER"] = "auto"
+
     key_field_map = (
         ("gemini_api_key", "GEMINI_API_KEY"),
         ("anthropic_api_key", "ANTHROPIC_API_KEY"),

commit a40380faf08e73cb0728d7278e12f36845a8f572
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 08:55:08 2026 +0100

    Add universal LLM settings panel and optional photo/scan document capture

diff --git a/frontend/js/views/ustawienia.js b/frontend/js/views/ustawienia.js
new file mode 100644
index 0000000..e9b
<truncated 125729 of 135523 bytes from the middle of the output>
  93 +++++-
 backend/scanner.py              | 530 +++++++++++++++++++++++++++++++
 backend/schemas.py              |  27 ++
 backend/settings_store.py       | 216 +++++++++++++
 frontend/css/styles.css         | 409 +++++++++++++++++++++++-
 frontend/js/app.js              |  19 +-
 frontend/js/icons.js            |  11 +-
 frontend/js/modals.js           | 672 ++++++++++++++++++++++++++++++++++++++--
 frontend/js/ui.js               |  23 +-
 frontend/js/views/ustawienia.js | 657 +++++++++++++++++++++++++++++++++++++++
 tests/test_settings_and_scan.py | 423 +++++++++++++++++++++++++
 15 files changed, 3625 insertions(+), 124 deletions(-)

commit 69f0e057c31e42336cc95a885b589ee807a2b5bf
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 08:47:08 2026 +0100

    Add multi-shop scope, multi-supplier products, action hub, confirmable PZ and pagination

 .env.example                    |    6 +
 backend/categorizer.py          |  396 ++++++++++++++-
 backend/config.py               |   10 +
 backend/db.py                   |  417 ++++++++++++++--
 backend/forecast.py             |   67 ++-
 backend/main.py                 |  174 +++++--
 backend/normalizer.py           |   30 +-
 backend/outbox.py               |   24 +-
 backend/queries.py              |  650 +++++++++++++++++-------
 backend/samples.py              |   50 +-
 backend/schemas.py              |   57 ++-
 frontend/css/styles.css         |  791 ++++++++++++++++++++++++++++-
 frontend/js/app.js              |  184 +++++--
 frontend/js/icons.js            |   58 ++-
 frontend/js/labels.js           |   23 +
 frontend/js/modals.js           | 1051 +++++++++++++++++++++++++++++++++++----
 frontend/js/store.js            |   29 ++
 frontend/js/ui.js               |  113 ++++-
 frontend/js/views/dostawcy.js   |  190 +++++++
 frontend/js/views/dostawy.js    |  301 ++++++-----
 frontend/js/views/faktury.js    |  315 +++++++-----
 frontend/js/views/import.js     |  100 +++-
 frontend/js/views/magazyn.js    |  136 +++--
 frontend/js/views/pulpit.js     |  427 +++++++++-------
 frontend/js/views/sprzedaz.js   |  387 +++++++++-----
 frontend/js/views/zamowienia.js |  421 +++++++---------
 tests/test_v3_features.py       |  288 +++++++++++
 27 files changed, 5366 insertions(+), 1329 deletions(-)

commit 4acf7bb26ffb85208be250b840ef8c82ea00dccd
Author: albmoss <258257749+albmoss@users.noreply.github.com>
Date:   Mon Dec 14 08:14:41 2026 +0100

    Initial Stok retail operations panel (backend, importers, 520/1050 SKU samples, full-width UI)

 .env.example                           |    12 +
 .gitignore                             |    12 +
 README.md                              |    41 +
 backend/__init__.py                    |     0
 backend/categorizer.py                 |   703 ++
 backend/config.py                      |    58 +
 backend/db.py                          |  1344 +++
 backend/forecast.py                    |   299 +
 backend/main.py                        |   502 +
 backend/normalizer.py                  |  1239 +++
 backend/outbox.py                      |   151 +
 backend/queries.py                     |   816 ++
 backend/samples.py                     |  1391 +++
 backend/schemas.py                     |   254 +
 backend/textutil.py                    |   173 +
 data/samples/jpk_mag_przyklad.xml      |   119 +
 data/samples/kasa_paragony_dzienne.csv |    86 +
 data/samples/pcmarket_spozywczy.csv    |   523 ++
 data/samples/subiekt_dom_ogrod.json    | 15608 +++++++++++++++++++++++++++++++
 data/samples/subiekt_gt_towary.epp     |   127 +
 frontend/css/styles.css                |  2102 +++++
 frontend/favicon.svg                   |     1 +
 frontend/index.html                    |    36 +
 frontend/js/api.js                     |    59 +
 frontend/js/app.js                     |   244 +
 frontend/js/dom.js                     |   154 +
 frontend/js/icons.js                   |    53 +
 frontend/js/labels.js                  |    72 +
 frontend/js/modals.js                  |  1472 +++
 frontend/js/store.js                   |    59 +
 frontend/js/ui.js                      |   232 +
 frontend/js/views/dostawy.js           |   175 +
 frontend/js/views/faktury.js           |   236 +
 frontend/js/views/import.js            |   430 +
 frontend/js/views/magazyn.js           |   552 ++
 frontend/js/views/pulpit.js            |   256 +
 frontend/js/views/sprzedaz.js          |   241 +
 frontend/js/views/zamowienia.js        |   312 +
 pyproject.toml                         |    31 +
 tests/conftest.py                      |    26 +
 tests/test_categorizer.py              |    52 +
 tests/test_importers.py                |   129 +
 tests/test_ledger.py                   |   126 +
 tests/test_scale_and_outbox.py         |    92 +
 uv.lock                                |   409 +
 45 files changed, 31009 insertions(+)
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:00:56)</summary>

Directory review reveals untracked documentation files alongside ignored environment assets, with the solution description file explicitly mapped in the primary documentation. Examining the local storage structure and exclusion rules to determine which data components require tracking.

</details>

**Polecenie** (2026-12-14 18:01:00, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; Get-Content .git/info/exclude; Write-Output '--- data/ ---'; Get-ChildItem data -Force; Write-Output '--- git diff --stat ---'; git diff --stat; Write-Output '--- git log --oneline ---'; git log --oneline
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:
AGENTS.md
.claude/
.agents/
materialy_rekrutacyjne.md
--- data/ ---


    Directory: ~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL\data


Mode                 LastWriteTime         Length Name                                                                 
----                 -------------         ------ ----                                                                 
d-----          12/14/26   6:51 PM                backups                                                              
d-----          12/14/26   5:54 PM                samples                                                              
-a----          12/14/26   6:59 PM        1810432 stok.db                                                              
--- git diff --stat ---
warning: in the working copy of 'README.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/css/styles.css', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/js/views/ustawienia.js', LF will be replaced by CRLF the next time Git touches it
 README.md                       |  60 +++---
 frontend/css/styles.css         | 197 +++++++++++++++++-
 frontend/js/views/ustawienia.js | 447 +++++++++++++++++++++++-----------------
 3 files changed, 480 insertions(+), 224 deletions(-)
--- git log --oneline ---
6344245 Add scoped external API v1, Apple Quiet UI, and offline/KSeF Type 2 resilience
a1f80cb Add inline Pulpit refill editing, order editing, message tab, and wider POS cards
b2f742b Add KSeF 2.0 FA(3), VAT White List, accounting export, POS connector, e-paragon, and barcode logo
1bc5aad Use home icon on Pulpit, separate quick actions card, and switch suppliers to list
91e65de Unify page headers, shop badges, search inputs, and visual spacing
76f2bf1 Simplify UX flows, add custom categories, interactive sales, and messy import review
ee7704f Fix live workflow audit bugs and update README
a40380f Add universal LLM settings panel and optional photo/scan document capture
69f0e05 Add multi-shop scope, multi-supplier products, action hub, confirmable PZ and pagination
4acf7bb Initial Stok retail operations panel (backend, importers, 520/1050 SKU samples, full-width UI)
```

</details>

**Polecenie** (2026-12-14 18:01:00, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import pathlib, re, subprocess
tracked = subprocess.check_output(['git', 'ls-files'], text=True).splitlines()
for f in tracked:
    p = pathlib.Path(f)
    if not p.is_file(): continue
    txt = p.read_text(encoding='utf-8', errors='replace')
    for pat_name, pat in [
        ('pesel_or_phone_or_iban', re.compile(r'\bPL\d{26}\b|\b\d{11}\b')),
        ('nip', re.compile(r'\b(?:nip|NIP)[^\n]{0,30}\d{10}\b|\b\d{3}-\d{3}-\d{2}-\d{2}\b')),
        ('todo_or_ai', re.compile(r'(TODO|FIXME|HACK|Claude|Anthropic|OpenAI|Antigravity|T3 Code|user)', re.I)),
    ]:
        for i, line in enumerate(txt.splitlines(), 1):
            if pat.search(line):
                print(f'{pat_name} {f}:{i}: {line.strip()[:120]}')
"
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

y or openai_api_key or custom_llm_api_key)
todo_or_ai backend/config.py:154: anthropic_api_key=anthropic_api_key,
todo_or_ai backend/config.py:155: anthropic_model=anthropic_model,
todo_or_ai backend/config.py:156: openai_api_key=openai_api_key,
todo_or_ai backend/config.py:157: openai_model=openai_model,
todo_or_ai backend/config.py:163: llm_model=legacy_model or DEFAULT_OPENAI_MODEL,
nip backend/ksef.py:372: _sub(ident, "NIP", "0000000000")
nip backend/ksef.py:631: clean_nip = vat_whitelist.normalize_nip(nip) or "5260250274"
todo_or_ai backend/llm_providers.py:10: DEFAULT_ANTHROPIC_MODEL,
todo_or_ai backend/llm_providers.py:13: DEFAULT_OPENAI_MODEL,
todo_or_ai backend/llm_providers.py:19: ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
todo_or_ai backend/llm_providers.py:20: ANTHROPIC_VERSION = "2023-06-01"
todo_or_ai backend/llm_providers.py:21: OPENAI_API_BASE = "https://api.openai.com/v1"
todo_or_ai backend/llm_providers.py:23: PROVIDER_ORDER = ("gemini", "anthropic", "openai", "custom")
todo_or_ai backend/llm_providers.py:44: if provider == "anthropic":
todo_or_ai backend/llm_providers.py:45: return settings.anthropic_model or DEFAULT_ANTHROPIC_MODEL
todo_or_ai backend/llm_providers.py:46: if provider == "openai":
todo_or_ai backend/llm_providers.py:47: return settings.openai_model or DEFAULT_OPENAI_MODEL
todo_or_ai backend/llm_providers.py:56: if provider == "anthropic":
todo_or_ai backend/llm_providers.py:57: return bool(settings.anthropic_api_key)
todo_or_ai backend/llm_providers.py:58: if provider == "openai":
todo_or_ai backend/llm_providers.py:59: return bool(settings.openai_api_key)
todo_or_ai backend/llm_providers.py:117: def build_anthropic_request(
todo_or_ai backend/llm_providers.py:129: "anthropic-version": ANTHROPIC_VERSION,
todo_or_ai backend/llm_providers.py:167: return ANTHROPIC_API_URL, headers, body
todo_or_ai backend/llm_providers.py:170: def build_openai_compatible_request(
todo_or_ai backend/llm_providers.py:180: base = (base_url or OPENAI_API_BASE).strip().rstrip("/")
todo_or_ai backend/llm_providers.py:206: def build_openai_request(
todo_or_ai backend/llm_providers.py:215: return build_openai_compatible_request(
todo_or_ai backend/llm_providers.py:217: OPENAI_API_BASE,
todo_or_ai backend/llm_providers.py:236: return build_openai_compatible_request(
todo_or_ai backend/llm_providers.py:265: if provider == "anthropic":
todo_or_ai backend/llm_providers.py:266: return build_anthropic_request(
todo_or_ai backend/llm_providers.py:268: settings.anthropic_api_key,
todo_or_ai backend/llm_providers.py:269: provider_model(settings, "anthropic"),
todo_or_ai backend/llm_providers.py:274: if provider == "openai":
todo_or_ai backend/llm_providers.py:275: return build_openai_request(
todo_or_ai backend/llm_providers.py:277: settings.openai_api_key,
todo_or_ai backend/llm_providers.py:278: provider_model(settings, "openai"),
todo_or_ai backend/llm_providers.py:305: if provider == "anthropic":
nip backend/main.py:738: nip =
<truncated 5824 of 15620 bytes from the middle of the output>
edge_cases.py:14: "OPENAI_API_KEY",
todo_or_ai tests/test_import_edge_cases.py:15: "OPENAI_MODEL",
todo_or_ai tests/test_import_edge_cases.py:203: "anthropic",
todo_or_ai tests/test_import_edge_cases.py:205: "claude-haiku-4-5",
todo_or_ai tests/test_import_edge_cases.py:206: "Anthropic Claude",
todo_or_ai tests/test_import_edge_cases.py:207: "ANTHROPIC_API_KEY",
todo_or_ai tests/test_import_edge_cases.py:236: "https://api.groq.com/openai/v1",
todo_or_ai tests/test_import_edge_cases.py:243: "openai",
todo_or_ai tests/test_import_edge_cases.py:246: "OpenAI",
todo_or_ai tests/test_import_edge_cases.py:247: "OPENAI_API_KEY",
pesel_or_phone_or_iban tests/test_ksef_vat_accounting.py:348: f"/api/vat/check-account?nip=5260250274&account=PL11101010100075912222000000&invoice_id={inv['id']}"
nip tests/test_ksef_vat_accounting.py:104: assert parsed["buyer"]["nip"] == "5260250274"
nip tests/test_ksef_vat_accounting.py:218: "ksef_nip": "526-025-02-74",
nip tests/test_ksef_vat_accounting.py:225: assert sbody["ksef"]["nip"] == "5260250274"
nip tests/test_ksef_vat_accounting.py:242: ok_valid, clean, _ = vat_whitelist.validate_nip("PL 526-025-02-74")
nip tests/test_ksef_vat_accounting.py:263: "nip": "5260250274",
nip tests/test_ksef_vat_accounting.py:289: r1 = client.get("/api/vat/nip/5260250274").json()
nip tests/test_ksef_vat_accounting.py:298: r2 = client.get("/api/vat/nip/5260250274").json()
nip tests/test_ksef_vat_accounting.py:303: r3 = client.get("/api/vat/nip/5260250274?refresh=true").json()
nip tests/test_ksef_vat_accounting.py:312: "nip": "5260250274",
nip tests/test_ksef_vat_accounting.py:348: f"/api/vat/check-account?nip=5260250274&account=PL11101010100075912222000000&invoice_id={inv['id']}"
nip tests/test_ksef_vat_accounting.py:356: offline_res = client.get("/api/vat/nip/5260250274?refresh=true").json()
todo_or_ai tests/test_settings_and_scan.py:14: "ANTHROPIC_API_KEY",
todo_or_ai tests/test_settings_and_scan.py:15: "ANTHROPIC_MODEL",
todo_or_ai tests/test_settings_and_scan.py:16: "OPENAI_API_KEY",
todo_or_ai tests/test_settings_and_scan.py:17: "OPENAI_MODEL",
todo_or_ai tests/test_settings_and_scan.py:101: a_url, a_headers, a_body = llm_providers.build_anthropic_request(
todo_or_ai tests/test_settings_and_scan.py:104: "claude-haiku-4-5",
todo_or_ai tests/test_settings_and_scan.py:108: assert a_url == "https://api.anthropic.com/v1/messages"
todo_or_ai tests/test_settings_and_scan.py:110: assert a_headers["anthropic-version"] == "2023-06-01"
todo_or_ai tests/test_settings_and_scan.py:116: _, _, a_pdf_body = llm_providers.build_anthropic_request(
todo_or_ai tests/test_settings_and_scan.py:119: "claude-haiku-4-5",
todo_or_ai tests/test_settings_and_scan.py:128: o_url, o_headers, o_body = llm_providers.build_openai_request(
todo_or_ai tests/test_settings_and_scan.py:130: "[UKRYTY_KLUCZ]",
todo_or_ai tests/test_settings_and_scan.py:135: assert o_url == "https://api.openai.com/v1/chat/completions"
todo_or_ai tests/test_settings_and_scan.py:136: assert o_headers["Authorization"] == "Bearer [UKRYTY_KLUCZ]"
todo_or_ai tests/test_settings_and_scan.py:166: if "anthropic.com" in url:
todo_or_ai tests/test_settings_and_scan.py:178: monkeypatch.setenv("LLM_PROVIDER", "anthropic")
todo_or_ai tests/test_settings_and_scan.py:179: monkeypatch.setenv("ANTHROPIC_API_KEY", "[UKRYTY_KLUCZ]")
todo_or_ai tests/test_settings_and_scan.py:225: "anthropic_api_key": raw_ant,
todo_or_ai tests/test_settings_and_scan.py:226: "anthropic_model": "claude-haiku-4-5",
todo_or_ai tests/test_settings_and_scan.py:239: assert sdata["providers"]["anthropic"]["configured"] is True
todo_or_ai tests/test_settings_and_scan.py:240: assert sdata["providers"]["anthropic"]["masked_key"] == "sk-ant-...9x2Q"
todo_or_ai tests/test_settings_and_scan.py:247: assert f"ANTHROPIC_API_KEY={raw_ant}" in env_text
todo_or_ai tests/test_settings_and_scan.py:251: json={"gemini_api_key": "", "anthropic_api_key": "   "},
todo_or_ai tests/test_settings_and_scan.py:255: assert keep_existing.json()["providers"]["anthropic"]["masked_key"] == "sk-ant-...9x2Q"
todo_or_ai tests/test_settings_and_scan.py:275: assert cg["active_provider"] == "anthropic"
todo_or_ai tests/test_settings_and_scan.py:276: assert cg["active_model"] == "claude-haiku-4-5"
todo_or_ai tests/test_settings_and_scan.py:279: cleared_ant = client.put("/api/settings", json={"clear_keys": ["anthropic"]})
todo_or_ai tests/test_settings_and_scan.py:330: "llm_provider": "anthropic",
todo_or_ai tests/test_settings_and_scan.py:331: "anthropic_api_key": "sk-" + "ant-api03-VisionTest4444",
todo_or_ai tests/test_settings_and_scan.py:332: "anthropic_model": "claude-haiku-4-5",
todo_or_ai tests/test_settings_and_scan.py:389: assert vbody["provider"] == "anthropic"
todo_or_ai tests/test_settings_and_scan.py:390: assert vbody["model"] == "claude-haiku-4-5"
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/data/samples/ksef_fa3_zakup.xml (2026-12-14 18:01:01)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\data\\samples\\ksef_fa3_zakup.xml",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/data/samples/ksef_fa3_zakup.xml"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-123 of 123
1: <?xml version="1.0" encoding="UTF-8"?>
2: <Faktura xmlns="http://crd.gov.pl/wzor/2025/06/25/13775/">
3:   <Naglowek>
4:     <KodFormularza kodSystemowy="FA (3)" wersjaSchemy="1-0E">FA</KodFormularza>
5:     <WariantFormularza>3</WariantFormularza>
6:     <DataWytworzeniaFa>2026-12-14T08:30:00Z</DataWytworzeniaFa>
7:     <SystemInfo>Mlekpol ERP KSeF</SystemInfo>
8:   </Naglowek>
9:   <Podmiot1>
10:     <DaneIdentyfikacyjne>
11:       <NIP>7180002345</NIP>
12:       <Nazwa>Mlekpol Dystrybucja</Nazwa>
13:     </DaneIdentyfikacyjne>
14:     <Adres>
15:       <KodKraju>PL</KodKraju>
16:       <AdresL1>ul. Elewatorska 13, 19-203 Grajewo</AdresL1>
17:     </Adres>
18:   </Podmiot1>
19:   <Podmiot2>
20:     <DaneIdentyfikacyjne>
21:       <NIP>5252674798</NIP>
22:       <Nazwa>Delikatesy Zielony Róg</Nazwa>
23:     </DaneIdentyfikacyjne>
24:     <Adres>
25:       <KodKraju>PL</KodKraju>
26:       <AdresL1>ul. Mokotowska 42, 00-543 Warszawa</AdresL1>
27:     </Adres>
28:     <JST>2</JST>
29:     <GV>2</GV>
30:   </Podmiot2>
31:   <Fa>
32:     <KodWaluty>PLN</KodWaluty>
33:     <P_1>2026-12-14</P_1>
34:     <P_2>FV/MLK/2026/12/0841</P_2>
35:     <P_6>2026-12-14</P_6>
36:     <P_13_1>84.00</P_13_1>
37:     <P_14_1>19.32</P_14_1>
38:     <P_13_3>178.00</P_13_3>
39:     <P_14_3>8.90</P_14_3>
40:     <P_15>290.22</P_15>
41:     <Adnotacje>
42:       <P_16>2</P_16>
43:       <P_17>2</P_17>
44:       <P_18>2</P_18>
45:       <P_18A>2</P_18A>
46:       <Zwolnienie>
47:         <P_19N>1</P_19N>
48:       </Zwolnienie>
49:       <NoweSrodkiTransportu>
50:         <P_22N>1</P_22N>
51:       </NoweSrodkiTransportu>
52:       <P_23>2</P_23>
53:       <PMarzy>
54:         <P_PMarzyN>1</P_PMarzyN>
55:       </PMarzy>
56:     </Adnotacje>
57:     <RodzajFaktury>VAT</RodzajFaktury>
58:     <FaWiersz>
59:       <NrWierszaFa>1</NrWierszaFa>
60:       <P_7>Jogurt naturalny Grecki Zott 330g</P_7>
61:       <Indeks>ZR-0001</Indeks>
62:       <GTIN>5901100000011</GTIN>
63:       <P_8A>szt</P_8A>
64:       <P_8B>24</P_8B>
65:       <P_9A>2.00</P_9A>
66:       <P_11>48.00</P_11>
67:       <P_12>5</P_12>
68:     </FaWiersz>
69:     <FaWiersz>
70:       <NrWierszaFa>2</NrWierszaFa>
71:       <P_7>Jogurt naturalny Gęsty Piątnica 330g</P_7>
72:       <Indeks>ZR-0002</Indeks>
73:       <GTIN>5901100000028</GTIN>
74:       <P_8A>szt</P_8A>
75:       <P_8B>20</P_8B>
76:       <P_9A>2.60</P_9A>
77:       <P_11>52.00</P_11>
78:       <P_12>5</P_12>
79:     </FaWiersz>
80:     <FaWiersz>
81:       <NrWierszaFa>3</NrWierszaFa>
82:       <P_7>Jogurt naturalny Gęsty Piątnica 400g</P_7>
83:       <Indeks>ZR-0003</Indeks>
84:       <GTIN>5901100000035</GTIN>
85:       <P_8A>szt</P_8A>
86:       <P_8B>10</P_8B>
87:       <P_9A>2.80</P_9A>
88:       <P_11>28.00</P_11>
89:       <P_12>5</P_12>
90:     </FaWiersz>
91:     <FaWiersz>
92:       <NrWierszaFa>4</NrWierszaFa>
93:       <P_7>Jogurt naturalny Klasyczny Bakoma 150g</P_7>
94:       <Indeks>ZR-0005</Indeks>
95:       <GTIN>5901100000059</GTIN>
96:       <P_8A>szt</P_8A>
97:       <P_8B>20</P_8B>
98:       <P_9A>2.50</P_9A>
99:       <P_11>50.00</P_11>
100:       <P_12>5</P_12>
101:     </FaWiersz>
102:     <FaWiersz>
103:       <NrWierszaFa>5</NrWierszaFa>
104:       <P_7>Herbata mrożona Cytryna FuzeTea 1,5L</P_7>
105:       <Indeks>ZR-0151</Indeks>
106:       <GTIN>5901100001513</GTIN>
107:       <P_8A>szt</P_8A>
108:       <P_8B>24</P_8B>
109:       <P_9A>3.50</P_9A>
110:       <P_11>84.00</P_11>
111:       <P_12>23</P_12>
112:     </FaWiersz>
113:     <Platnosc>
114:       <TerminPlatnosci>
115:         <Termin>2026-12-28</Termin>
116:       </TerminPlatnosci>
117:       <FormaPlatnosci>6</FormaPlatnosci>
118:       <RachunekBankowy>
119:         <NrRB>61109010140000071219812874</NrRB>
120:       </RachunekBankowy>
121:     </Platnosc>
122:   </Fa>
123: </Faktura>
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py (2026-12-14 18:01:01)

```json
{
  "EndLine": 400,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\queries.py",
  "StartLine": 1,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

h})", "p.active = 1"]
220:     params: list = [*sids]
221: 
222:     fts_expr = _fts_query(q)
223:     if fts_expr:
224:         where.append("p.id IN (SELECT rowid FROM products_fts WHERE products_fts MATCH ?)")
225:         params.append(fts_expr)
226:     if category:
227:         where.append("p.category = ?")
228:         params.append(category)
229:     if brand:
230:         where.append("p.brand = ?")
231:         params.append(brand)
232:     if supplier_id is not None:
233:         where.append(
234:             "(p.supplier_id = ? OR EXISTS (SELECT 1 FROM product_suppliers ps WHERE ps.product_id = p.id AND ps.supplier_id = ?))"
235:         )
236:         params.extend([supplier_id, supplier_id])
237:     if stock_filter == "low":
238:         where.append("p.stock_qty > 0 AND p.stock_qty <= p.min_stock")
239:     elif stock_filter == "out":
240:         where.append("p.stock_qty <= 0")
241:     elif stock_filter == "uncategorized":
242:         where.append("(p.category = 'Bez kategorii' OR TRIM(p.category) = '')")
243: 
244:     where_sql = " AND ".join(where)
245:     total = int(conn.execute(f"SELECT COUNT(*) FROM products p WHERE {where_sql}", params).fetchone()[0])
246: 
247:     page = max(1, int(page))
248:     page_size = max(1, min(200, int(page_size)))
249:     total_pages = max(1, math.ceil(total / page_size))
250:     offset = (page - 1) * page_size
251: 
252:     order_map = {
253:         "urgency": (
254:             "CASE WHEN p.stock_qty <= 0 THEN 0 WHEN p.stock_qty <= p.min_stock THEN 1 ELSE 2 END ASC, "
255:             "CASE WHEN avg_daily_sales > 0 THEN p.stock_qty / avg_daily_sales ELSE 999999 END ASC, "
256:             "p.name ASC"
257:         ),
258:         "name": "p.name ASC",
259:         "stock_asc": "p.stock_qty ASC, p.name ASC",
260:         "stock_desc": "p.stock_qty DESC, p.name ASC",
261:         "sales_desc": "avg_daily_sales DESC, p.name ASC",
262:     }
263:     order_sql = order_map.get(sort, order_map["urgency"])
264: 
265:     cte_sql = f"""
266:     WITH sales_agg AS (
267:         SELECT si.product_id,
268:                SUM(CASE WHEN s.sold_at >= ? THEN si.qty ELSE 0 END) AS s7,
269:                SUM(si.qty) AS s30
270:         FROM sale_items si
271:         JOIN sales s ON s.id = si.sale_id
272:         WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? AND s.sold_at < ?
273:         GROUP BY si.product_id
274:     ),
275:     inc_agg AS (
276:         SELECT oi.product_id, SUM(oi.qty) AS inc_qty
277:         FROM order_items oi
278:         JOIN orders o ON o.id = oi.order_id
279:         WHERE o.shop_id IN ({ph}) AND o.order_type = 'supplier' AND o.status IN ('draft', 'sent')
280:         GROUP BY oi.product_id
281:     )
282:     SELECT p.*,
283:            sh.name AS shop_name,
284:            s.name AS supplier_name,
285:            s.lead_time_days,
286:            sr.full_name AS sales_rep_name,
287:            ROUND(COALESCE(sa.s7, 0) * 0.6 / 7.0 + COALESCE(sa.s30, 0) * 0.4 / 30.0, 2) AS avg_daily_sales,
288:            COALESCE(ia.inc_qty, 0.0) AS incoming_qty
289:     FROM products p
290:     JOIN shops sh ON sh.id = p.shop_id
291:     LEFT JOIN suppliers s ON s.id = p.supplier_id
292:     LEFT JOIN sales_reps sr ON sr.id = p.sales_rep_id
293:     LEFT JOIN sales_agg sa ON sa.product_id = p.id
294:     LEFT JOIN inc_agg ia ON ia.product_id = p.id
295:     WHERE {where_sql}
296:     ORDER BY {order_sql}
297:     LIMIT ? OFFSET ?
298:     """
299:     rows = conn.execute(cte_sql, [start7, *sids, start30, end, *sids, *params, page_size, offset]).fetchall()
300:     suppliers_map = _product_suppliers_map(conn, [int(r["id"]) for r in rows])
301:     items = [_product_dict(r, suppliers=suppliers_map.get(int(r["id"]), [])) for r in rows]
302: 
303:     cat_rows = conn.execute(
304:         f"SELECT category, COUNT(*) AS cnt, "
305:         f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_cnt, "
306:         f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_cnt "
307:         f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category ORDER BY category ASC",
308:         sids,
309:     ).fetchall()
310:     stats_by_cat = {
311:         r["category"]: (int(r["cnt"] or 0), int(r["low_cnt"] or 0), int(r["out_cnt"] or 0))
312:         for r in cat_rows
313:     }
314:     cat_table_rows = conn.execute(
315:         f"SELECT name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
316:         sids,
317:     ).fetchall()
318:     icon_by_cat: dict[str, str] = {}
319:     for r in cat_table_rows:
320:         if r["name"] not in icon_by_cat:
321:             icon_by_cat[r["name"]] = r["icon_key"] or db.infer_category_icon(r["name"])
322: 
323:     all_cat_names = sorted(set(stats_by_cat.keys()) | set(icon_by_cat.keys()))
324:     categories = list(all_cat_names)
325:     category_counts = []
326:     category_meta = []
327:     for name in all_cat_names:
328:         cnt, low_cnt, out_cnt = stats_by_cat.get(name, (0, 0, 0))
329:         category_counts.append(
330:             {"category": name, "count": cnt, "low_count": low_cnt, "out_count": out_cnt}
331:         )
332:         category_meta.append(
333:             {
334:                 "name": name,
335:                 "icon_key": icon_by_cat.get(name) or db.infer_category_icon(name),
336:                 "count": cnt,
337:                 "low_count": low_cnt,
338:                 "out_count": out_cnt,
339:             }
340:         )
341:     uncat_count = sum(c["count"] for c in category_counts if fold(c["category"]) in ("", "bez kategorii"))
342: 
343:     brand_rows = conn.execute(
344:         f"SELECT DISTINCT brand FROM products WHERE shop_id IN ({ph}) AND active = 1 AND TRIM(brand) != '' ORDER BY brand ASC",
345:         sids,
346:     ).fetchall()
347:     brands = [r["brand"] for r in brand_rows]
348: 
349:     return {
350:         "items": items,
351:         "total": total,
352:         "page": page,
353:         "page_size": page_size,
354:         "total_pages": total_pages,
355:         "categories": categories,
356:         "brands": brands,
357:         "category_counts": category_counts,
358:         "category_meta": category_meta,
359:         "uncategorized_count": uncat_count,
360:     }
361: 
362: 
363: def list_categories(conn: sqlite3.Connection, shop_ids: int | list[int]) -> dict:
364:     ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
365:     cat_rows = conn.execute(
366:         f"SELECT id, shop_id, name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY name ASC, id ASC",
367:         sids,
368:     ).fetchall()
369:     prod_rows = conn.execute(
370:         f"SELECT category, COUNT(*) AS product_count, "
371:         f"SUM(CASE WHEN stock_qty > 0 AND stock_qty <= min_stock THEN 1 ELSE 0 END) AS low_count, "
372:         f"SUM(CASE WHEN stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count "
373:         f"FROM products WHERE shop_id IN ({ph}) AND active = 1 GROUP BY category",
374:         sids,
375:     ).fetchall()
376:     stats = {
377:         r["category"]: (
378:             int(r["product_count"] or 0),
379:             int(r["low_count"] or 0),
380:             int(r["out_count"] or 0),
381:         )
382:         for r in prod_rows
383:     }
384:     merged: dict[str, dict] = {}
385:     for r in cat_rows:
386:         name = r["name"]
387:         if name in merged:
388:             continue
389:         cnt, low_cnt, out_cnt = stats.get(name, (0, 0, 0))
390:         merged[name] = {
391:             "id": int(r["id"]),
392:             "shop_id": int(r["shop_id"]),
393:             "name": name,
394:             "icon_key": r["icon_key"] or db.infer_category_icon(name),
395:             "product_count": cnt,
396:             "low_count": low_cnt,
397:             "out_count": out_cnt,
398:         }
399:     items = sorted(merged.values(), key=lambda x: x["name"].lower())
400:     return {"items": items}
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/vat_whitelist.py (2026-12-14 18:01:01)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\vat_whitelist.py",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/vat_whitelist.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

  "request_date_time": "",
212:             "checked_date": target_date,
213:             "error": _extract_mf_error(resp),
214:         }
215: 
216:     try:
217:         raw_data = resp.json()
218:     except ValueError:
219:         return {
220:             "ok": False,
221:             "found": False,
222:             "cached": False,
223:             "valid_nip": True,
224:             "nip": clean_nip,
225:             "name": "",
226:             "status_vat": "",
227:             "regon": "",
228:             "krs": "",
229:             "address": "",
230:             "account_numbers": [],
231:             "has_virtual_accounts": False,
232:             "request_id": "",
233:             "request_date_time": "",
234:             "checked_date": target_date,
235:             "error": "Niepoprawna odpowiedź JSON z Białej Listy MF",
236:         }
237: 
238:     parsed = _parse_subject_payload(raw_data, clean_nip, target_date)
239:     with db.transaction(conn):
240:         conn.execute(
241:             "INSERT INTO vat_whitelist_cache (nip, checked_date, payload_json, fetched_at) "
242:             "VALUES (?, ?, ?, ?) "
243:             "ON CONFLICT(nip) DO UPDATE SET checked_date = excluded.checked_date, "
244:             "payload_json = excluded.payload_json, fetched_at = excluded.fetched_at",
245:             (clean_nip, target_date, json.dumps(parsed, ensure_ascii=False), db.now_iso()),
246:         )
247:     return parsed
248: 
249: 
250: def check_bank_account(
251:     conn: sqlite3.Connection,
252:     nip: str,
253:     account: str,
254:     date_str: str | None = None,
255: ) -> dict:
256:     valid_nip, clean_nip, nip_err = validate_nip(nip)
257:     clean_acc = normalize_bank_account(account)
258:     target_date = _resolve_date(date_str)
259:     if not valid_nip:
260:         return {
261:             "ok": False,
262:             "assigned": False,
263:             "nip": clean_nip,
264:             "account": clean_acc,
265:             "request_id": "",
266:             "checked_at": db.now_iso(),
267:             "checked_date": target_date,
268:             "error": nip_err,
269:         }
270:     if len(clean_acc) != 26:
271:         return {
272:             "ok": False,
273:             "assigned": False,
274:             "nip": clean_nip,
275:             "account": clean_acc,
276:             "request_id": "",
277:             "checked_at": db.now_iso(),
278:             "checked_date": target_date,
279:             "error": "Numer rachunku bankowego musi mieć 26 cyfr (NRB)",
280:         }
281: 
282:     url = f"{MF_WL_BASE_URL}/check/nip/{clean_nip}/bank-account/{clean_acc}"
283:     try:
284:         with httpx.Client(timeout=8.0) as client:
285:             resp = client.get(url, params={"date": target_date})
286:     except httpx.HTTPError as exc:
287:         return {
288:             "ok": False,
289:             "assigned": False,
290:             "offline": True,
291:             "nip": clean_nip,
292:             "account": clean_acc,
293:             "request_id": "",
294:             "checked_at": db.now_iso(),
295:             "checked_date": target_date,
296:             "error": f"Brak połączenia z API MF: {exc}",
297:         }
298: 
299:     if resp.status_code != 200:
300:         return {
301:             "ok": False,
302:             "assigned": False,
303:             "status_code": resp.status_code,
304:             "nip": clean_nip,
305:             "account": clean_acc,
306:             "request_id": "",
307:             "checked_at": db.now_iso(),
308:             "checked_date": target_date,
309:             "error": _extract_mf_error(resp),
310:         }
311: 
312:     try:
313:         raw_data = resp.json()
314:     except ValueError:
315:         return {
316:             "ok": False,
317:             "assigned": False,
318:             "nip": clean_nip,
319:             "account": clean_acc,
320:             "request_id": "",
321:             "checked_at": db.now_iso(),
322:             "checked_date": target_date,
323:             "error": "Niepoprawna odpowiedź JSON z Białej Listy MF",
324:         }
325: 
326:     result = raw_data.get("result") or {}
327:     assigned_raw = str(result.get("accountAssigned") or "").strip().upper()
328:     return {
329:         "ok": True,
330:         "assigned": assigned_raw == "TAK",
331:         "account_assigned_raw": assigned_raw,
332:         "nip": clean_nip,
333:         "account": clean_acc,
334:         "request_id": str(result.get("requestId") or ""),
335:         "checked_at": str(result.get("requestDateTime") or db.now_iso()),
336:         "checked_date": target_date,
337:         "error": "",
338:     }
339: 
340: 
341: def verify_invoice_vat(
342:     conn: sqlite3.Connection,
343:     shop_id: int,
344:     invoice_id: int,
345:     force_refresh: bool = False,
346: ) -> dict:
347:     inv = queries.get_invoice(conn, shop_id, invoice_id)
348:     nip = (inv.get("counterparty_nip") or "").strip()
349:     if not nip:
350:         return {
351:             "ok": False,
352:             "vat_check_status": "",
353:             "vat_request_id": "",
354:             "subject": None,
355:             "account_check": None,
356:             "error": "Faktura nie ma uzupełnionego NIP kontrahenta",
357:             "invoice": inv,
358:         }
359: 
360:     subject_res = lookup_nip(conn, nip, force_refresh=force_refresh)
361:     account_res = None
362:     bank_acc = normalize_bank_account(inv.get("bank_account"))
363: 
364:     if not subject_res.get("ok"):
365:         db.update_invoice(
366:             conn,
367:             shop_id,
368:             invoice_id,
369:             vat_check_status="error",
370:         )
371:         return {
372:             "ok": False,
373:             "vat_check_status": "error",
374:             "vat_request_id": "",
375:             "subject": subject_res,
376:             "account_check": None,
377:             "error": subject_res.get("error") or "Nie udało się zweryfikować NIP",
378:             "invoice": queries.get_invoice(conn, shop_id, invoice_id),
379:         }
380: 
381:     status_vat = subject_res.get("status_vat") or "Niezarejestrowany"
382:     req_id = subject_res.get("request_id") or ""
383: 
384:     if status_vat == "Czynny":
385:         vat_check_status = "active_vat"
386:     elif status_vat == "Zwolniony":
387:         vat_check_status = "exempt_vat"
388:     else:
389:         vat_check_status = "not_registered"
390: 
391:     if bank_acc and len(bank_acc) == 26:
392:         account_res = check_bank_account(conn, nip, bank_acc)
393:         if account_res.get("ok"):
394:             req_id = account_res.get("request_id") or req_id
395:             if status_vat == "Czynny":
396:                 vat_check_status = "verified_account_ok" if account_res.get("assigned") else "verified_account_mismatch"
397: 
398:     db.update_invoice(
399:         conn,
400:         shop_id,
401:         invoice_id,
402:         vat_check_status=vat_check_status,
403:         vat_request_id=req_id,
404:     )
405: 
406:     if inv.get("supplier_id"):
407:         sup_updates = {
408:             "vat_status": status_vat,
409:             "vat_checked_at": db.now_iso(),
410:             "vat_request_id": req_id,
411:         }
412:         if subject_res.get("address"):
413:             sup_updates["address"] = subject_res["address"]
414:         if subject_res.get("account_numbers") and not bank_acc:
415:             sup_updates["bank_account"] = subject_res["account_numbers"][0]
416:         db.update_supplier(conn, shop_id, int(inv["supplier_id"]), sup_updates)
417: 
418:     return {
419:         "ok": True,
420:         "vat_check_status": vat_check_status,
421:         "vat_request_id": req_id,
422:         "subject": subject_res,
423:         "account_check": account_res,
424:         "error": "",
425:         "invoice": queries.get_invoice(conn, shop_id, invoice_id),
426:     }
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:01:05)</summary>

Inspecting repository modifications via version control history, including untracked documentation and configuration states. Verification of environment security protocols required to ensure sensitive credentials remain uncommitted. Scrutinizing frontend source assets for leftover debug statements, stray comments, or rigid path bindings.

</details>

**Polecenie** (2026-12-14 18:01:06, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; git diff README.md; Write-Output '--- check comments in frontend/js ---'; python -c "
import pathlib, re
for p in sorted(pathlib.Path('frontend/js').rglob('*.js')):
    txt = p.read_text(encoding='utf-8')
    for i, line in enumerate(txt.splitlines(), 1):
        s = line.strip()
        if s.startswith('//') or s.startswith('/*') or s.startswith('*'):
            print(f'{p}:{i}: {s[:100]}')
"
```

<details><summary>Wynik</summary>

````
[Earlier output truncated]

alny panel operacyjny (dashboard) dla małych i średnich sklepów stacjonarnych.
 
-The interface is in Polish. Sample shops and export files use made-up data.
+## Jaki problem rozwiązuje i dla kogo
 
-## Quick start
+Dla właścicieli i kierowników małych sklepów (spożywczych, wielobranżowych, dom i ogród), którzy nie mają czasu codziennie skakać między programem magazynowym, raportami z kasy, fakturami, KSeF-em, księgowością i ręcznymi zamówieniami.
 
-Requires [uv](https://docs.astral.sh/uv/) and Python 3.12+.
+Stok zbiera te codzienne rzeczy w jednym miejscu. Porządkuje magazyn, sprzedaż, dostawy i biurokrację (KSeF, Biała Lista VAT, eksport dla księgowości), oszczędza czas i tworzy wspólną bazę sklepu, pod którą łatwo podpinać kolejne narzędzia AI.
+
+## Jak uruchomić
+
+Wymagany jest Python 3.12+ oraz `uv`. Aplikacja nie wymaga zakładania kont ani kluczy API.
 
 ```bash
 uv run stok
 ```
 
-Open `http://127.0.0.1:8000`. The first run creates `data/stok.db` and loads two sample shops:
+Panel działa pod adresem `http://127.0.0.1:8000`. Przy pierwszym starcie ładują się dwa syntetyczne sklepy (spożywczy 520 produktów oraz dom i ogród 1050 produktów), a w `data/samples/` leżą przykładowe pliki eksportu do przetestowania importu (CSV z PC-Market, JSON z Subiekta, `.epp`, raport kasowy, `JPK_MAG`, faktura `KSeF`).
 
-- **Delikatesy Zielony Róg**: 520 grocery SKUs, 14 categories, 10 suppliers, 12 sales reps, 2 POS registers, 30 days of sales, 14 invoices.
-- **Dom i Ogród Kwadrat**: 1,050 home and garden SKUs, 12 categories, 12 suppliers, 14 sales reps, 2 POS registers, 30 days of sales, 16 invoices.
+Domyślnie wszystko działa lokalnie bez klucza API (wzór konfiguracji jest w `.env.example`). Wklejenie własnego klucza w Ustawieniach odblokowuje dwie dodatkowe opcje: przypisywanie kategorii nieznanym produktom oraz odczyt faktur ze zdjęcia lub PDF. Wynik modelu jest sprawdzany przez kod i pokazany użytkownikowi przed zapisaniem.
 
-You can switch between individual locations or combine multiple shops in one view from the top-left selector.
+Testy:
 
-## Data storage
+```bash
+uv run pytest
+```
 
-Stok stores everything in a single local SQLite file (`data/stok.db`) in WAL mode with an FTS5 full-text search index and an internal transactional outbox table, giving ACID stock integrity, sub-10 ms search across thousands of products, and async background jobs without installing PostgreSQL, Redis, or RabbitMQ.
+Ponad 30 testów sprawdza najbardziej wrażliwe miejsca: zmiany stanów i przyjęcia dostaw, import niekompletnych plików, kategoryzację, wyszukiwanie oraz obsługę KSeF, Białej Listy VAT, eksportu księgowego i kasy POS.
 
-## Key features
+## Najważniejsze decyzje, alternatywy i zmiany w trakcie pracy
 
-- **Quick actions and shop switcher**: create new shops from the top-left switcher (empty, from a file import, or from a sample), jump straight into daily tasks from the `Pulpit` quick-access bar, and use one `+ Dodaj` launcher for every creation flow.
-- **Catalog and stock (`Magazyn`)**: brands, manufacturers, variant sizes, pack sizes, multiple suppliers per product, custom user categories with icons, searchable dropdowns built for thousands of entries, human-readable stock runway labels, FTS5 search, server-side pagination, and bulk multi-supplier ordering.
-- **Stepped ordering (`Zamówienia`) and suppliers (`Dostawcy`)**: refill proposals grouped by supplier with clear explanation of how quantities and minimum thresholds are calculated, weekday pill pickers for delivery and rep visit days, stepped multi-supplier order review (`Zamówienie 1 z N`), and editable email or SMS order messages with one-click copy and `mailto:`.
-- **Confirmable deliveries (`Dostawy`)**: every PZ receipt (from a supplier order or a purchase invoice) opens a confirmation dialog with editable delivered quantities before changing stock, with paginated PZ history.
-- **POS registers and sales (`Sprzedaż`)**: multi-register tracking, 7/14/30/90 day sales windows, interactive clickable sales chart with daily breakdown (revenue, receipts, average basket, payment methods, top products, and receipt drilldown), and daily POS CSV/JSON import with Polish variable-weight EAN-13 (`21-29`) parsing.
-- **Invoices and returns (`Faktury`)**: compact expandable rows for FZ, FS, and FK documents with search by number, counterparty, NIP, or KSeF, per-rate VAT breakdown (5%, 8%, 23%), and confirmable FZ-to-PZ stock receiving.
-- **Universal importer (`Import`)**: auto-detects PC-Market/Small Business CSV (`cp1250`, `;`), Subiekt/BaseLinker JSON, InsERT Subiekt `.epp` (EDI++), POS receipts, and `JPK_MAG` XML (`PZ`, `WZ`, `RW`). Incomplete or messy files surface an inline review list (`Pozycje wymagające decyzji`) where missing names, prices, categories, or SKUs can be fixed or skipped before commit. Five synthetic sample files live in `data/samples/`.
-- **Overlay API settings and document photo scan (`Ustawienia`)**: runs completely without API keys by default. The gear icon opens settings over the current view with a single key field that auto-detects Google Gemini, Anthropic Claude, OpenAI, OpenRouter, xAI, Groq, or custom endpoints (saved only to local gitignored `.env`).
+Dane siedzą w jednym lokalnym pliku SQLite (`data/stok.db`), żeby aplikacja startowała jedną komendą bez stawiania osobnego serwera bazy, a jednocześnie pilnowała spójności stanów lepiej niż zwykłe pliki JSON.
 
-## Tests
+Backend jest w Pythonie (FastAPI), a frontend w czystym HTML, CSS i JavaScript, żeby uniknąć Node.js i osobnego budowania.
 
-Focused behavioral tests (25 passing) cover stock ledger invariants, multi-shop scope, shop creation, dynamic categories, sales day drilldown, multi-supplier links, confirmable partial PZ receiving, all five import formats plus messy/incomplete catalog edge cases, deterministic and code-verified LLM categorization, API key auto-detection, universal provider request builders, FTS5 search at 1,050-SKU scale, and outbox processing:
+Propozycje zamówień liczą się z prostej średniej sprzedaży z ostatnich 7 i 30 dni (z większą wagą dla ostatniego tygodnia), z uwzględnieniem czasu dostawy, towaru już zamówionego i krótszego zapasu dla świeżych produktów. Obok każdej pozycji panel pokazuje, skąd wzięła się ta liczba.
 
-```bash
-uv run pytest
-```
+Projekt zaczął się od prostego widoku jednego sklepu. W trakcie pracy doszły kolejne rzeczy wynikające z testowania na większej liczbie produktów: kilka sklepów naraz, wielu dostawców dla jednego produktu, ręczne potwierdzanie realnej ilości przy odbiorze dostawy (PZ), poprawianie błędnych wierszy przy imporcie oraz obsługa biurokracji (KSeF, Biała Lista VAT, księgowość, POS).
+
+## Gdzie agent się pomylił i jak to wyszło
+
+Przy zapisywaniu ustawień aplikacja potrafiła ignorować ścieżkę do pliku `.env`, a przy ponownym imporcie plików bez kodów SKU automatyczne numery wchodziły w konflikt i nadpisywały wcześniejsze produkty. Wyszło to podczas ręcznego testowania i zostało zabezpieczone testami.
+
+Pierwsze wersje interfejsu były też przeładowane i rozjeżdżały się z backendem (brakowało np. prostego przycisku przyjęcia towaru prosto przy fakturze, a przy ukrytych elementach pojawiały się błędne etykiety). Po przeklikaniu panelu na żywo trzeba było uprościć ekrany i dopasować frontend do backendu.
+
+## Czego nie zrobiono i co dalej
+
+Główny kolejny krok to własny asystent (agent AI), z którym przedsiębiorca może pisać albo rozmawiać. Taki agent pracowałby bezpośrednio na bazie sklepu w panelu: obsługiwałby codzienne rzeczy za właściciela, sprawdzał braki, przygotowywał zamówienia i podsumowania.
+
+Poza asystentem AI brakuje jeszcze automatycznej wysyłki zamówień mailem i SMS-em (teraz panel generuje gotową treść) oraz kont i ról użytkowników (właściciel, kasjer, magazynier).
+
+## Prezentacja rozwiązania
+
+Krótki opis założeń i działania aplikacji z diagramami: [opis_rozwiazania.md](opis_rozwiazania.md).
--- check comments in frontend/js ---
````

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/opis_rozwiazania.md (2026-12-14 18:01:06)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\opis_rozwiazania.md",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/opis_rozwiazania.md"
}
```

<details><summary>Wynik</summary>

````
Showing lines 1-45 of 45
1: # Stok: opis rozwiązania
2: 
3: ## Problem i dla kogo
4: 
5: Aplikacja powstała dla właścicieli i kierowników małych oraz średnich sklepów stacjonarnych (spożywczych, wielobranżowych, dom i ogród). Na co dzień nie mają czasu skakać między kilkoma narzędziami: stany są w programie magazynowym, sprzedaż w raportach z kasy, faktury w mailu albo w KSeF-ie, a zamówienia do hurtowni i dokumenty dla księgowości ogarnia się ręcznie.
6: 
7: Stok zbiera te rzeczy w jednym panelu operacyjnym. Porządkuje magazyn, sprzedaż, dostawy i codzienną biurokrację (komunikację z KSeF, sprawdzanie kontrahentów na Białej Liście VAT, eksport dla księgowości i połączenie z kasą POS), oszczędza czas i buduje wspólną bazę sklepu, pod którą można podpinać kolejne integracje oraz narzędzia AI.
8: 
9: ## Przyjęte założenia
10: 
11: - Jedna komenda uruchomienia (`uv run stok`), bez zakładania kont i bez dodatkowej infrastruktury.
12: - Pełna użyteczność w trybie bez klucza API, z opcjonalnym dodaniem własnego klucza do dodatkowych funkcji AI.
13: - Syntetyczne dane o realnej skali na starcie (dwa przykładowe sklepy: 520 i 1050 produktów oraz przykładowe pliki eksportu), bez prawdziwych danych osobowych.
14: - Użytkownik zatwierdza każdą zmianę stanu magazynowego, zarówno po imporcie niekompletnego pliku, jak i przy odbiorze dostawy.
15: 
16: ## Jak działa aplikacja u podstaw
17: 
18: ```mermaid
19: flowchart LR
20:     RAW["Rozproszone dane (pliki ERP, kasa POS, faktury)"] --> CLEAN["Uporządkowanie i weryfikacja danych"]
21:     CLEAN --> DB[("Wspólna baza sklepu (magazyn, sprzedaż, faktury)")]
22:     DB --> UI["Panel operacyjny (dashboard dla właściciela)"]
23:     DB <--> EXT["Biurokracja i integracje (KSeF, Biała Lista VAT, księgowość, POS)"]
24:     DB <--> NEXT["Dalsze rozszerzenia (asystent AI na danych, automatyczny mail i SMS)"]
25: ```
26: 
27: Całość opiera się na jednym przepływie. Rozproszone dane ze sklepu (eksporty z programów handlowych, raporty z kas, faktury) przechodzą przez warstwę porządkowania i poprawiania braków, po czym trafiają do jednej wspólnej bazy sklepu. Z tej bazy korzysta panel operacyjny oraz moduły od biurokracji i integracji (KSeF, weryfikacja VAT, eksport księgowy, kasa POS). Taka konstrukcja pozwala bez przepisywania całości dopinać kolejne elementy, takie jak asystent AI działający na danych sklepu czy automatyczna wysyłka zamówień.
28: 
29: ## Tryb bez klucza i opcjonalne AI
30: 
31: ```mermaid
32: flowchart TD
33:     IN["Nowy produkt bez kategorii lub zdjęcie faktury"] --> KEY{"Czy podano klucz API?"}
34:     KEY -->|Nie| LOCAL["Tryb lokalny (reguły słownikowe, ręczne wpisanie lub symulacja)"]
35:     KEY -->|Tak| LLM["Model AI (propozycja kategorii lub odczyt faktury)"]
36:     LLM --> CHECK["Sprawdzenie przez kod i akceptacja użytkownika"]
37:     LOCAL --> SAVE["Zapis w bazie sklepu"]
38:     CHECK --> SAVE
39: ```
40: 
41: Bez klucza API działają wszystkie główne ekrany panelu, importy, biurokracja oraz lokalna kategoryzacja po regułach. Po dodaniu własnego klucza w Ustawieniach model pomaga przy nieznanych produktach i odczycie zdjęć lub PDF faktur, a wynik zawsze przechodzi przez weryfikację w kodzie i akceptację człowieka.
42: 
43: ## Co można podłączyć dalej
44: 
45: Największym rozwinięciem po tym etapie jest wbudowany asystent (agent AI), z którym przedsiębiorca pisze albo rozmawia, a agent wykonuje codzienne operacje bezpośrednio na bazie sklepu w panelu. Kolejne naturalne kroki to automatyczna wysyłka zamówień mailem i SMS-em oraz konta z rolami użytkowników (właściciel, kasjer, magazynier).
````

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/AGENTS.md (2026-12-14 18:01:06)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\AGENTS.md",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/AGENTS.md"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-29 of 29
1: # SKLEP-PANEL (Stok)
2: 
3: Local-first retail operations panel for small and medium shops (`albmoss/stok`).
4: 
5: ## Architecture
6: - `backend/`: Python 3.12+ / FastAPI / SQLite WAL + FTS5 (`uv` managed)
7:   - `backend/main.py`: FastAPI routes, lifespan `OutboxWorker`, static hosting for `frontend/`
8:   - `backend/db.py`: SQLite WAL schema, FTS5 triggers, composite indexes, dynamic `categories` table, multi-shop creation & scope (`selected_shop_ids`), `product_suppliers` many-to-many, `sales_reps`, `pos_registers`, `invoices` + `invoice_items`, `orders.origin`, `category_rules`, `event_outbox`, atomic stock ledger & partial PZ confirmation
9:   - `backend/outbox.py`: Transactional outbox + in-process `asyncio` worker (no Redis/RabbitMQ)
10:   - `backend/llm_providers.py`: Universal optional provider client (`gemini`, `anthropic`, `openai`, `custom` OpenAI-compatible including OpenRouter/xAI/Groq/DeepSeek/Ollama), supporting text JSON and multimodal vision
11:   - `backend/settings_store.py`: Local `.env` persistence (`STOK_ENV_PATH`), automatic provider detection from pasted key prefix, key masking, live reload, connection test
12:   - `backend/scanner.py`: Optional photo/PDF document extraction + deterministic Python supplier/product matching & VAT verification + keyless simulation mode
13:   - `backend/categorizer.py`: 3-stage categorizer supporting dynamic user categories (saved rules + ERP shorthands + Polish stem taxonomy + token similarity -> optional universal LLM -> deterministic code verifier)
14:   - `backend/normalizer.py`: Multi-kind importer for `catalog` (CSV/JSON/InsERT `.epp`) with messy-row review/override & collision-safe auto-SKU generation, `pos_sales` (with Polish variable-weight EAN-13 `21-29`), and `jpk_mag` XML (`PZ`/`WZ`/`RW`)
15:   - `backend/forecast.py`: Perishable-aware safety days, pack-size rounding, explainable supplier-grouped refill drafts
16:   - `backend/queries.py`: SQL-first FTS5 + CTE paginated queries across single or multi-shop scope + `/api/sales/day` drilldown
17:   - `backend/samples.py`: Fast deterministic generators for Shop 1 (520 SKUs) and Shop 2 (1,050 SKUs) with multi-supplier links + 5 raw sample files in `data/samples/`
18: - `frontend/`: Zero-build vanilla HTML/CSS/ESM JS single-canvas full-width UI with Light/Dark themes, shop creation wizard, overlay `Ustawienia` modal, unified `+ Dodaj` launcher, `Pulpit` quick-access bar & interactive sales day chart, searchable comboboxes (`searchableSelect`), weekday pill pickers, stepped multi-supplier order wizard, editable order drafts, messy import review UI, and consistent SVG status/category icons (`index.html`, `css/styles.css`, `js/`)
19: - `tests/`: Focused behavioral pytest suite (25 tests covering ledger, importers, messy import edge cases & SKU collision safety, categorizer, scale/FTS5/outbox, v3 multi-shop/multi-supplier/PZ, v4 shop/category/sales-day/key-detect, settings/providers/scan)
20: 
21: ## Commands
22: - Run app: `uv run stok`
23: - Run tests: `uv run pytest`
24: 
25: ## Decisions & Constraints
26: - No code comments anywhere in code files.
27: - 100% keyless mode works out of the box; LLM keys are strictly optional via `Ustawienia` / `.env` (gitignored).
28: - Keep `.pen` design files outside the repo in `ANTIG/scratch/design/sklep-panel/`.
29: - `AGENTS.md` stays local via `.git/info/exclude`.
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/materialy_rekrutacyjne.md (2026-12-14 18:01:06)

```json
{
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\materialy_rekrutacyjne.md",
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/materialy_rekrutacyjne.md"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-10 of 10
1: # Checklista przed oddaniem (Quanta Lynx, etap 2)
2: 
3: Plik lokalny (wykluczony w `.git/info/exclude`).
4: 
5: - `README.md` gotowe po polsku (5 pytań z PDF-a).
6: - `opis_rozwiazania.md` gotowy jako osobny dokument w repo z diagramami.
7: - Dorzucić folder z nieedytowanymi zapisami sesji z agentami (np. `agent_sessions/`).
8: - Puścić `uv run pytest` i `uv run stok`, przeklikać główne zakładki.
9: - Sprawdzić `git status` (bez `.env`, `data/stok.db`, `AGENTS.md` i tego pliku).
10: - Wypchnąć repozytorium (bez squashowania commitów) i wysłać link dzisiaj.
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py (2026-12-14 18:01:07)

```json
{
  "EndLine": 160,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\samples.py",
  "StartLine": 1,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/samples.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

ca-Cola, Pepsi, Red Bull, Fanta", "+48 665 112 908", "[EMAIL]", "Piątek", "Chłodziarki i napoje gazowane"),
91:     (5, "Katarzyna Dąbrowska", "Jacobs, Lavazza, Tchibo, Lipton", "+48 509 778 231", "[EMAIL]", "Czwartek", "Kawy ziarniste i herbaty"),
92:     (5, "Michał Kozłowski", "Wedel, Wawel, Milka, Lays", "+48 507 345 612", "[EMAIL]", "Wtorek", "Standy przykasowe"),
93:     (6, "Beata Jankowska", "Lubella, Pudliszki, Kotlin, Kamis", "+48 601 554 329", "[EMAIL]", "Środa", "Produkty sypkie i przetwory"),
94:     (7, "Rafał Mazur", "Hortex, Frosta, Grycan, Aviko", "+48 698 201 540", "[EMAIL]", "Piątek", "Zamrażarki i nowości mrożone"),
95:     (8, "Monika Krawczyk", "Persil, Ludwik, Nivea, Velvet", "+48 603 887 412", "[EMAIL]", "Czwartek", "Chemia i drogeria"),
96: ]
97: 
98: HOME_SUPPLIERS = [
99:     ("ElektroPro Narzędzia Dystrybucja", "5213004412", "[EMAIL]", "+48 22 490 12 30", 3, "Pn, Cz", "14:00", 1500.0, 21, "Elektronarzędzia i osprzęt"),
100:     ("Toya & Warsztat Hurt", "8951686107", "[EMAIL]", "+48 71 324 62 00", 3, "Wt, Pt", "15:00", 1000.0, 21, "Narzędzia ręczne i klucze"),
101:     ("GardenTech Polska", "5272298410", "[EMAIL]", "+48 22 751 88 20", 3, "Pn, Śr", "13:00", 900.0, 14, "Systemy nawadniania i narzędzia ogrodowe"),
102:     ("AgroPodłoża i Nawozy Centrum", "7772341098", "[EMAIL]", "+48 61 813 44 10", 4, "Wt, Cz", "12:00", 1200.0, 14, "Dostawy paletowe ziemi i nawozów"),
103:     ("LumenLED Oświetlenie Hurt", "6762409182", "[EMAIL]", "+48 12 415 22 90", 2, "Pn, Śr, Pt", "15:00", 700.0, 21, "Żarówki LED, plafony, naświetlacze"),
104:     ("ElektroInstal Osprzęt", "6422890123", "[EMAIL]", "+48 32 422 71 15", 3, "Wt, Pt", "14:00", 850.0, 21, "Przewody, osprzęt modułowy, rozdzielnice"),
105:     ("KolorMal Farby i Lakiery", "5842093317", "[EMAIL]", "+48 58 661 30 40", 3, "Pn, Cz", "13:30", 1100.0, 21, "Farby wewnętrzne, fasadowe i akcesoria"),
106:     ("BudChem Materiały Budowlane", "7272601148", "[EMAIL]", "+48 42 640 88 12", 4, "Śr", "11:00", 1600.0, 30, "Kleje, silikony, piany, zaprawy"),
107:     ("HydroSan Armatura i Instalacje", "9451982231", "[EMAIL]", "+48 12 658 14 70", 3, "Wt, Cz", "14:00", 950.0, 21, "Rury, zawory, baterie, syfony"),
108:     ("MetalZam Okucia i Mocowania", "5342190876", "[EMAIL]", "+48 22 729 41 18", 2, "Pn, Śr, Pt", "15:00", 600.0, 14, "Wkręty, kołki, zamki, zawiasy"),
109:     ("OrganiBox Przechowywanie", "7822310945", "[EMAIL]", "+48 61 622 39 10", 4, "Cz", "14:00", 800.0, 21, "Pojemniki, regały, skrzynki narzędziowe"),
110:     ("SezonDom Ogród i Rekreacja", "6312458901", "[EMAIL]", "+48 32 331 50 90", 4, "Wt", "13:00", 1000.0, 21, "Grille, meble ogrodowe, sezon zima/lato"),
111: ]
112: 
113: HOME_REPS = [
114:     (0, "Grzegorz Piotrowski", "Makita, Bosch Professional", "+48 601 234 901", "[EMAIL]", "Poniedziałek", "Pokazy i akcje rabatowe"),
115:     (0, "Łukasz Grabowski", "DeWalt, Metabo, Ryobi, Karcher", "+48 605 712 330", "[EMAIL]", "Czwartek", "Osprzęt i akumulatory"),
116:     (1, "Piotr Pawłowski", "Yato, Neo Tools, Stanley", "+48 502 889 410", "[EMAIL]", "Wtorek", "Regały narzędziowe"),
117:     (2, "Ewa Michalska", "Fiskars, Gardena, Cellfast", "+48 608 441 205", "[EMAIL]", "Środa", "Wiosenne zatowarowanie ogrodu"),
118:     (3, "Andrzej Król", "Kronen, Substral, Florovit, Agrecol", "+48 662 119 840", "[EMAIL]", "Wtorek", "Palety podłoży i nawozów"),
119:     (4, "Magdalena Wieczorek", "Philips, Osram, Kanlux, Ledvance", "+48 510 662 318", "[EMAIL]", "Poniedziałek", "Ekspozytory LED"),
120:     (5, "Marcin Jabłoński", "Legrand, Schneider, Kontakt Simon, Wago", "+48 607 901 245", "[EMAIL]", "Piątek", "Osprzęt podtynkowy"),
121:     (6, "Karolina Wróbel", "Śnieżka, Dulux, Magnat, Vidaron", "+48 504 318 772", "[EMAIL]", "Czwartek", "Mieszalnik i wzorniki"),
122:     (7, "Artur Majewski", "Atlas, Ceresit, Soudal, Tytan", "+48 609 551 093", "[EMAIL]", "Środa", "Chemia budowlana"),
123:     (8, "Wojciech Olszewski", "Grohe, Ferro, Deante, Geberit", "+48 664 218 900", "[EMAIL]", "Wtorek", "Armatura i instalacje"),
124:     (9, "Sebastian Stępień", "Gerda, Yale, Fischer, Klimas", "+48 508 774 123", "[EMAIL]", "Piątek", "Zestawy zamocowań"),
125:     (10, "Natalia Jaworska", "Curver, Keter, Qbrick, Metalkas", "+48 602 991 314", "[EMAIL]", "Czwartek", "Systemy modułowe"),
126:     (11, "Robert Malinowski", "Weber, Landmann, Intex, Bros", "+48 668 443 219", "[EMAIL]", "Wtorek", "Oferta grillowa i zimowa"),
127:     (1, "Bartosz Adamczyk", "Knipex, Wera, Dedra, Irwin", "+48 513 209 871", "[EMAIL]", "Piątek", "Osprzęt wiertarski i tarcze"),
128: ]
129: 
130: GROCERY_BLUEPRINTS = [
131:     (
132:         "Nabiał",
133:         "Mleko i przetwory",
134:         0,
135:         5.0,
136:         "C",
137:         10,
138:         [
139:             ("Mleko UHT", ["Łaciate", "Mlekovita", "Polmlek"], ["Mlekpol", "Mlekovita", "Polmlek"], ["1,5%", "2%", "3,2%", "bez laktozy"], ["500ml", "1L"], "szt", 12, 2.7, 3.99),
140:             ("Jogurt naturalny", ["Bakoma", "Piątnica", "Danone", "Zott"], ["Bakoma", "OSM Piątnica", "Danone", "Zott"], ["Klasyczny", "Gęsty", "Grecki", "Skyr"], ["150g", "330g", "400g"], "szt", 8, 2.1, 3.49),
141:             ("Masło ekstra", ["Łaciate", "Mlekovita", "President"], ["Mlekpol", "Mlekovita", "Lactalis"], ["82%", "83%", "Osełka"], ["200g", "300g"], "szt", 20, 5.4, 7.69),
142:             ("Ser żółty plastry", ["Hochland", "Mlekovita", "Sierpc"], ["Hochland", "Mlekovita", "OSM Sierpc"], ["Gouda", "Edamski", "Maasdamer", "Tylżycki"], ["135g", "150g", "250g"], "szt", 10, 4.9, 7.29),
143:             ("Serek wiejski", ["Piątnica", "Krasnystaw", "Mlekovita"], ["OSM Piątnica", "OSM Krasnystaw", "Mlekovita"], ["Naturalny", "Lekki", "Ze szczypiorkiem"], ["150g", "200g", "500g"], "szt", 8, 2.4, 3.79),
144:             ("Śmietana", ["Piątnica", "Łaciate", "Krasnystaw"], ["OSM Piątnica", "Mlekpol", "OSM Krasnystaw"], ["12%", "18%", "30%"], ["200g", "330g", "400g"], "szt", 12, 2.6, 4.19),
145:             ("Kefir i maślanka", ["Krasnystaw", "Mlekpol", "Bakoma"], ["OSM Krasnystaw", "Mlekpol", "Bakoma"], ["Naturalny", "Truskawkowy", "Stracciatella"], ["400g", "500ml", "1L"], "szt", 8, 2.5, 3.99),
146:             ("Twaróg", ["Piątnica", "Mlekovita", "Polmlek"], ["OSM Piątnica", "Mlekovita", "Polmlek"], ["Półtłusty", "Tłusty", "Chudy", "Sernikowy"], ["250g", "1kg"], "szt", 6, 4.5, 6.89),
147:         ],
148:     ),
149:     (
150:         "Pieczywo",
151:         "Wypieki",
152:         1,
153:         5.0,
154:         "C",
155:         3,
156:         [
157:             ("Chleb", ["Kłos", "Putka", "Schulstad"], ["Piekarnia Kłos", "Piekarnia Putka", "Lantmannen"], ["Żytni razowy", "Wiejski", "Wieloziarnisty", "Orkiszowy", "Słonecznikowy"], ["450g", "500g", "600g"], "szt", 6, 3.2, 5.29),
158:             ("Bułka", ["Kłos", "Putka"], ["Piekarnia Kłos", "Piekarnia Putka"], ["Kajzerka", "Grahamka", "Poznańska", "Z ziarnami", "Sznytka"], ["60g", "80g", "90g"], "szt", 20, 0.45, 0.89),
159:             ("Bagietka i ciabatta", ["Kłos", "Putka"], ["Piekarnia Kłos", "Piekarnia Putka"], ["Czosnkowa", "Francuska", "Z oliwkami", "Rustykalna"], ["180g", "250g"], "szt", 10, 2.4, 4.19),
160:             ("Pieczywo tostowe", ["Schulstad", "Dan Cake"], ["Lantmannen", "Dan Cake"], ["Pszenne", "Pełnoziarniste", "Maślane", "Z ziarnami"], ["500g"], "szt", 8, 4.1, 6.49),
```

</details>

**Polecenie** (2026-12-14 18:01:11, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import pathlib
p = pathlib.Path('backend/normalizer.py')
for i, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
    if any(k in line for k in ('pos_sales', 'create_sale', 'fiscal_number', 'receipt_no', 'def commit', 'def parse_source')):
        print(f'{i}: {line}')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:
36:     "receipt_no",
102:     "receipt_no": ["nr_paragonu", "paragon", "receipt_no", "numer_paragonu", "receipt", "nr_dok", "dokument"],
456:     has_receipt = any(s in slugs for s in POS_SYNONYMS["receipt_no"])
460:         return "pos_sales", "Raport kasowy POS (JSON)" if is_json else "Kasa fiskalna POS (CSV)"
511: def parse_source(text: str, filename: str = "", delimiter: str | None = None) -> ParsedSource:
915:         receipt_no = str(get_f("receipt_no") or "").strip()
916:         if not receipt_no:
947:                 "receipt_no": receipt_no,
1008:     elif parsed.import_kind == "pos_sales":
1302: def _commit_pos_sales(
1325:         grouped[line["receipt_no"]].append(line)
1335:             _save_profile(conn, save_profile_name, parsed.detected_system, "pos_sales", parsed.detected_delimiter, encoding, mapping)
1337:         for receipt_no, lines in grouped.items():
1344:                             "receipt_no": receipt_no,
1361:             _, anomalies = db.create_sale(
1368:                 fiscal_number=f"FISC-{receipt_no}",
1371:                 receipt_no=receipt_no,
1390:                 "import_kind": "pos_sales",
1399:         "import_kind": "pos_sales",
1465:                 db.create_sale(
1472:                     receipt_no=doc_number,
1503: def commit(
1539:     if kind == "pos_sales":
1541:         return _commit_pos_sales(conn, parsed, use_map, register_id, save_profile_name, encoding, target_shop_id=shop_id)
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py (2026-12-14 18:01:11)

```json
{
  "EndLine": 1290,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\normalizer.py",
  "StartLine": 900,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

lug(name) or "import")
1138:         with db.transaction(conn):
1139:             shop_id = db.create_shop(conn, code, name, "custom", f"Zaimportowano z {parsed.detected_system}")
1140:             db.set_active_shop(conn, shop_id)
1141:     elif target_shop_id is not None:
1142:         db.get_shop(conn, target_shop_id)
1143:         shop_id = int(target_shop_id)
1144:     else:
1145:         shop_id = db.active_shop_id(conn)
1146: 
1147:     rules = categorizer.load_shop_rules(conn, shop_id)
1148:     shop_index = categorizer.build_shop_token_index(conn, shop_id)
1149:     norm = _normalize_catalog_rows(
1150:         parsed.rows,
1151:         mapping,
1152:         rules,
1153:         shop_index,
1154:         row_overrides=row_overrides,
1155:         auto_generate_sku=auto_generate_sku,
1156:     )
1157:     normalized = norm.rows
1158:     auto_cat_count = norm.auto_cat_count
1159:     warnings = list(parsed.warnings) + norm.warnings
1160: 
1161:     imported = 0
1162:     updated = 0
1163:     skipped = norm.skipped_count
1164:     stamp = db.now_iso()
1165: 
1166:     with db.transaction(conn):
1167:         if save_profile_name and save_profile_name.strip():
1168:             _save_profile(conn, save_profile_name, parsed.detected_system, "catalog", parsed.detected_delimiter, encoding, mapping)
1169: 
1170:         sup_rows = conn.execute("SELECT id, name FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
1171:         sup_map = {fold(r["name"]): r["id"] for r in sup_rows}
1172:         existing_rows = conn.execute("SELECT id, sku, stock_qty FROM products WHERE shop_id = ?", (shop_id,)).fetchall()
1173:         existing_map = {r["sku"]: (r["id"], float(r["stock_qty"])) for r in existing_rows}
1174:         used_skus = set(existing_map.keys())
1175:         auto_seq = 1
1176: 
1177:         for item in normalized:
1178:             supplier_id = None
1179:             if item["supplier_name"]:
1180:                 skey = fold(item["supplier_name"])
1181:                 if skey not in sup_map:
1182:                     cur = conn.execute(
1183:                         "INSERT INTO suppliers (shop_id, name, lead_time_days, min_order_pln, payment_terms_days) VALUES (?, ?, 3, 0, 14)",
1184:                         (shop_id, item["supplier_name"]),
1185:                     )
1186:                     sup_map[skey] = cur.lastrowid
1187:                 supplier_id = sup_map[skey]
1188: 
1189:             if item.get("sku_generated"):
1190:                 candidate = item["sku"]
1191:                 while candidate in used_skus:
1192:                     candidate = f"IMP-{auto_seq:05d}"
1193:                     auto_seq += 1
1194:                 item["sku"] = candidate
1195:                 used_skus.add(candidate)
1196: 
1197:             if not item.get("sku_generated") and item["sku"] in existing_map:
1198:                 pid, old_stock = existing_map[item["sku"]]
1199:                 conn.execute(
1200:                     "UPDATE products SET ean = COALESCE(?, ean), plu = COALESCE(?, plu), name = ?, "
1201:                     "brand = CASE WHEN ? != '' THEN ? ELSE brand END, "
1202:                     "manufacturer = CASE WHEN ? != '' THEN ? ELSE manufacturer END, "
1203:                     "variant_size = CASE WHEN ? != '' THEN ? ELSE variant_size END, "
1204:                     "pack_size = ?, category = ?, subcategory = CASE WHEN ? != '' THEN ? ELSE subcategory END, "
1205:                     "unit = ?, purchase_price = ?, sell_price = ?, vat_rate = ?, ptu_letter = ?, "
1206:                     "stock_qty = ?, min_stock = ?, supplier_id = COALESCE(?, supplier_id), active = 1, updated_at = ? "
1207:                     "WHERE id = ?",
1208:                     (
1209:                         item["ean"],
1210:                         item["plu"],
1211:                         item["name"],
1212:                         item["brand"],
1213:                         item["brand"],
1214:                         item["manufacturer"],
1215:                         item["manufacturer"],
1216:                         item["variant_size"],
1217:                         item["variant_size"],
1218:                         item["pack_size"],
1219:                         item["category"],
1220:                         item["subcategory"],
1221:                         item["subcategory"],
1222:                         item["unit"],
1223:                         item["purchase_price"],
1224:                         item["sell_price"],
1225:                         item["vat_rate"],
1226:                         item["ptu_letter"],
1227:                         item["stock_qty"],
1228:                         item["min_stock"],
1229:                         supplier_id,
1230:                         stamp,
1231:                         pid,
1232:                     ),
1233:                 )
1234:                 if supplier_id is not None:
1235:                     db._sync_primary_supplier_in_tx(conn, shop_id, pid, supplier_id, None, item["purchase_price"])
1236:                 delta = round(item["stock_qty"] - old_stock, 3)
1237:                 if abs(delta) > 1e-9:
1238:                     db.log_movement(conn, shop_id, pid, delta, "Import katalogu", "import", None, stamp)
1239:                 updated += 1
1240:             else:
1241:                 cur = conn.execute(
1242:                     "INSERT INTO products ("
1243:                     "shop_id, sku, ean, plu, name, brand, manufacturer, variant_size, pack_size, "
1244:                     "category, subcategory, unit, purchase_price, sell_price, vat_rate, ptu_letter, "
1245:                     "stock_qty, min_stock, supplier_id, active, created_at, updated_at"
1246:                     ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
1247:                     (
1248:                         shop_id,
1249:                         item["sku"],
1250:                         item["ean"],
1251:                         item["plu"],
1252:                         item["name"],
1253:                         item["brand"],
1254:                         item["manufacturer"],
1255:                         item["variant_size"],
1256:                         item["pack_size"],
1257:                         item["category"],
1258:                         item["subcategory"],
1259:                         item["unit"],
1260:                         item["purchase_price"],
1261:                         item["sell_price"],
1262:                         item["vat_rate"],
1263:                         item["ptu_letter"],
1264:                         item["stock_qty"],
1265:                         item["min_stock"],
1266:                         supplier_id,
1267:                         stamp,
1268:                         stamp,
1269:                     ),
1270:                 )
1271:                 pid = cur.lastrowid
1272:                 existing_map[item["sku"]] = (pid, item["stock_qty"])
1273:                 if supplier_id is not None:
1274:                     db._sync_primary_supplier_in_tx(conn, shop_id, pid, supplier_id, None, item["purchase_price"])
1275:                 if item["stock_qty"] > 0:
1276:                     db.log_movement(conn, shop_id, pid, item["stock_qty"], "Import katalogu", "import", None, stamp)
1277:                 imported += 1
1278: 
1279:         for cat_name in sorted({it["category"] for it in normalized if it.get("category")}):
1280:             db.ensure_category(conn, shop_id, cat_name)
1281: 
1282:         db.enqueue_event(
1283:             conn,
1284:             shop_id,
1285:             "import.committed",
1286:             f"Import katalogu ({parsed.detected_system}): +{imported} nowych, {updated} zaktualizowanych",
1287:             {"import_kind": "catalog", "imported_count": imported, "updated_count": updated, "auto_categorized_count": auto_cat_count},
1288:         )
1289: 
1290:     return {
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py (2026-12-14 18:01:11)

```json
{
  "EndLine": 1339,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\queries.py",
  "StartLine": 900,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

ays=i)).isoformat()
1192:         rev, units = day_map.get(d, (0.0, 0.0))
1193:         sales_by_day.append({"date": d, "revenue_pln": rev, "units": units})
1194: 
1195:     cat_health_rows = conn.execute(
1196:         f"WITH cat_sales AS ("
1197:         f"  SELECT p.category, COALESCE(SUM(si.qty * si.unit_price), 0) AS sales_7d_pln "
1198:         f"  FROM sale_items si JOIN sales s ON s.id = si.sale_id JOIN products p ON p.id = si.product_id "
1199:         f"  WHERE s.shop_id IN ({ph}) AND s.sold_at >= ? GROUP BY p.category"
1200:         f") "
1201:         f"SELECT p.category, COUNT(*) AS total_skus, "
1202:         f"SUM(CASE WHEN p.stock_qty > 0 AND p.stock_qty <= p.min_stock THEN 1 ELSE 0 END) AS low_count, "
1203:         f"SUM(CASE WHEN p.stock_qty <= 0 THEN 1 ELSE 0 END) AS out_count, "
1204:         f"ROUND(COALESCE(SUM(p.stock_qty * p.purchase_price), 0), 2) AS inventory_value_pln, "
1205:         f"ROUND(COALESCE(cs.sales_7d_pln, 0), 2) AS sales_7d_pln "
1206:         f"FROM products p LEFT JOIN cat_sales cs ON cs.category = p.category "
1207:         f"WHERE p.shop_id IN ({ph}) AND p.active = 1 GROUP BY p.category "
1208:         f"ORDER BY (out_count * 3 + low_count) DESC, sales_7d_pln DESC",
1209:         [*params, start7, *params],
1210:     ).fetchall()
1211:     cat_icon_rows = conn.execute(
1212:         f"SELECT name, icon_key FROM categories WHERE shop_id IN ({ph}) ORDER BY id",
1213:         params,
1214:     ).fetchall()
1215:     cat_icons = {r["name"]: r["icon_key"] for r in cat_icon_rows}
1216:     category_health = [
1217:         {
1218:             "category": r["category"],
1219:             "icon_key": cat_icons.get(r["category"], db.infer_category_icon(r["category"])),
1220:             "total_skus": int(r["total_skus"]),
1221:             "low_count": int(r["low_count"] or 0),
1222:             "out_count": int(r["out_count"] or 0),
1223:             "inventory_value_pln": float(r["inventory_value_pln"] or 0.0),
1224:             "sales_7d_pln": float(r["sales_7d_pln"] or 0.0),
1225:         }
1226:         for r in cat_health_rows
1227:     ]
1228: 
1229:     metrics = forecast.shop_metrics(conn, sids)
1230:     refills = forecast.supplier_refills(conn, sids, metrics)
1231: 
1232:     inc_rows = conn.execute(
1233:         f"SELECT o.id, o.shop_id, sh.name AS shop_name, o.order_number, o.origin, o.supplier_id, o.counterparty_name, o.status, o.expected_date, "
1234:         f"COUNT(oi.id) AS items_count, ROUND(COALESCE(SUM(oi.qty * oi.unit_price), 0), 2) AS total_pln "
1235:         f"FROM orders o JOIN shops sh ON sh.id = o.shop_id LEFT JOIN order_items oi ON oi.order_id = o.id "
1236:         f"WHERE o.shop_id IN ({ph}) AND o.order_type = 'supplier' AND o.status IN ('draft', 'sent') "
1237:         f"GROUP BY o.id ORDER BY o.expected_date ASC, o.id DESC",
1238:         params,
1239:     ).fetchall()
1240:     incoming_deliveries = [dict(r) for r in inc_rows]
1241: 
1242:     registers = list_registers(conn, sids)["items"]
1243:     ob_stats = outbox.outbox_stats(conn, sids)
1244: 
1245:     recent_activity: list[dict] = []
1246:     for r in conn.execute(
1247:         f"SELECT s.shop_id, sh.name AS shop_name, s.receipt_no, s.sold_at, s.source, ROUND(COALESCE(SUM(si.qty * si.unit_price), 0), 2) AS amt "
1248:         f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN sale_items si ON si.sale_id = s.id WHERE s.shop_id IN ({ph}) "
1249:         f"GROUP BY s.id ORDER BY s.sold_at DESC LIMIT 4",
1250:         params,
1251:     ).fetchall():
1252:         recent_activity.append(
1253:             {
1254:                 "kind": "sale",
1255:                 "shop_id": r["shop_id"],
1256:                 "shop_name": r["shop_name"],
1257:                 "title": f"Paragon {r['receipt_no']}",
1258:                 "amount_pln": float(r["amt"]),
1259:                 "date": r["sold_at"],
1260:                 "status": r["source"],
1261:             }
1262:         )
1263:     for r in conn.execute(
1264:         f"SELECT r.shop_id, sh.name AS shop_name, r.doc_number, r.received_at, ROUND(COALESCE(SUM(ri.qty * ri.unit_cost), 0), 2) AS amt "
1265:         f"FROM receipts r JOIN shops sh ON sh.id = r.shop_id LEFT JOIN receipt_items ri ON ri.receipt_id = r.id WHERE r.shop_id IN ({ph}) "
1266:         f"GROUP BY r.id ORDER BY r.received_at DESC LIMIT 3",
1267:         params,
1268:     ).fetchall():
1269:         recent_activity.append(
1270:             {
1271:                 "kind": "receipt",
1272:                 "shop_id": r["shop_id"],
1273:                 "shop_name": r["shop_name"],
1274:                 "title": f"Przyjęcie {r['doc_number']}",
1275:                 "amount_pln": float(r["amt"]),
1276:                 "date": r["received_at"],
1277:                 "status": "received",
1278:             }
1279:         )
1280:     for r in conn.execute(
1281:         f"SELECT o.shop_id, sh.name AS shop_name, o.order_number, o.counterparty_name, o.status, o.created_at, ROUND(COALESCE(SUM(oi.qty * oi.unit_price), 0), 2) AS amt "
1282:         f"FROM orders o JOIN shops sh ON sh.id = o.shop_id LEFT JOIN order_items oi ON oi.order_id = o.id WHERE o.shop_id IN ({ph}) "
1283:         f"GROUP BY o.id ORDER BY o.created_at DESC LIMIT 3",
1284:         params,
1285:     ).fetchall():
1286:         recent_activity.append(
1287:             {
1288:                 "kind": "order",
1289:                 "shop_id": r["shop_id"],
1290:                 "shop_name": r["shop_name"],
1291:                 "title": f"{r['order_number']} ({r['counterparty_name']})",
1292:                 "amount_pln": float(r["amt"]),
1293:                 "date": r["created_at"],
1294:                 "status": r["status"],
1295:             }
1296:         )
1297:     for r in conn.execute(
1298:         f"SELECT i.shop_id, sh.name AS shop_name, i.doc_number, i.counterparty, i.total_gross, i.issue_date, i.status "
1299:         f"FROM invoices i JOIN shops sh ON sh.id = i.shop_id WHERE i.shop_id IN ({ph}) ORDER BY i.issue_date DESC, i.id DESC LIMIT 3",
1300:         params,
1301:     ).fetchall():
1302:         recent_activity.append(
1303:             {
1304:                 "kind": "invoice",
1305:                 "shop_id": r["shop_id"],
1306:                 "shop_name": r["shop_name"],
1307:                 "title": f"{r['doc_number']} ({r['counterparty']})",
1308:                 "amount_pln": float(r["total_gross"]),
1309:                 "date": r["issue_date"],
1310:                 "status": r["status"],
1311:             }
1312:         )
1313: 
1314:     recent_activity.sort(key=lambda x: x["date"] or "", reverse=True)
1315: 
1316:     return {
1317:         "shop": shop_header,
1318:         "shop_count": len(sids),
1319:         "selected_shop_ids": sids,
1320:         "kpis": {
1321:             "total_products": int(prod_kpi["total_products"] or 0),
1322:             "low_stock_count": int(prod_kpi["low_stock_count"] or 0),
1323:             "out_of_stock_count": int(prod_kpi["out_of_stock_count"] or 0),
1324:             "uncategorized_count": int(prod_kpi["uncategorized_count"] or 0),
1325:             "inventory_value_pln": round(float(prod_kpi["inventory_value_pln"] or 0.0), 2),
1326:             "sales_7d_pln": round(float(sales_kpi["sales_7d_pln"] or 0.0), 2),
1327:             "sales_today_pln": round(float(sales_kpi["sales_today_pln"] or 0.0), 2),
1328:             "pending_orders_count": int(pending_orders or 0),
1329:             "unpaid_invoices_count": int(inv_kpi["unpaid"] or 0),
1330:             "overdue_invoices_count": int(inv_kpi["overdue"] or 0),
1331:         },
1332:         "sales_by_day": sales_by_day,
1333:         "category_health": category_health,
1334:         "supplier_refills": refills,
1335:         "incoming_deliveries": incoming_deliveries,
1336:         "pos_registers": registers,
1337:         "outbox_stats": ob_stats,
1338:         "recent_activity": recent_activity[:10],
1339:     }
```

</details>

**Polecenie** (2026-12-14 18:01:11, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; git diff frontend/js/views/ustawienia.js
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

      h('span', { class: 'file-pick-name' }, file ? file.name : 'Wybierz plik...'),
+        h('span', { class: 'file-pick-ext' }, accept.replace(/\./g, '').toUpperCase().split(',')[0])
+      )
+    );
+  }
+
   function paintKsef() {
     const info = data?.ksef || {};
     const cert = info.offline_cert || {};
@@ -839,22 +872,109 @@ export async function mountSettingsContent(root, { inModal = false, initialTab =
       { id: 'prod', label: 'Produkcyjne' }
     ];
     const t = ksefState.testResult;
-    const certInput = h('input', { type: 'file', accept: '.pem,.crt,.cer', class: 'input' });
-    const keyInput = h('input', { type: 'file', accept: '.pem,.key', class: 'input' });
 
-    const offlineCertBox = h(
-      'div',
-      { class: 'settings-quick-box' },
+    const ksefConnCard = h(
+      'section',
+      { class: 'settings-card' },
       h(
         'div',
-        { class: 'settings-ksef-head' },
+        { class: 'settings-card-head' },
         h(
           'div',
-          { class: 'chip-group' },
-          icon('shield', 15),
-          h('strong', { style: { fontSize: '13.5px' } }, 'Certyfikat offline (Typ 2)'),
+          { class: 'settings-card-title' },
+          h('span', { class: 'settings-card-ic' }, icon('fileText', 16)),
+          h('strong', null, 'Połączenie z KSeF 2.0'),
+          info.configured ? badge(`Połączono · ${info.masked_token || 'token'}`, 'ok', 'check') : badge('Brak tokena', 'neutral')
+        ),
+        h(
+          'div',
+          { class: 'seg-control' },
+          envs.map((ev) =>
+            h(
+              'button',
+              {
+                type: 'button',
+                class: ['seg-btn', ksefState.env === ev.id && 'is-active'],
+                'aria-pressed': String(ksefState.env === ev.id),
+                onclick: () => {
+                  ksefState.env = ev.id;
+                  paintKsef();
+                }
+              },
+              ev.label
+            )
+          )
+        )
+      ),
+      h(
+        'div',
+        { class: 'form-grid settings-form-grid' },
+        field(
+          'NIP sklepu',
+          h('input', {
+            type: 'text',
+            class: 'input',
+            placeholder: 'np. 5260250274',
+            value: ksefState.nip,
+            oninput: (e) => { ksefState.nip = e.target.value; }
+          })
+        ),
+        field(
+          'Token KSeF (Aplikacja Podatnika 2.0)',
+          h('input', {
+            type: 'password',
+            class: 'input input-secret',
+            placeholder: info.has_token ? `Zapisany: ${info.masked_token}` : 'Wklej token (opcjonalnie)',
+            value: ksefState.token,
+            oninput: (e) => { ksefState.token = e.target.value; }
+          })
+        )
+      ),
+      t &&
+        h(
+          'div',
+          { class: ['settings-notice', t.ok ? 'is-ok' : 'is-crit'] },
+          icon(t.ok ? 'check' : 'alertCircle', 14),
+          h('span', null, t.message || (t.ok ? `OK (${t.latency_ms} ms)` : 'Błąd p
<truncated 12230 of 22026 bytes from the middle of the output>
      const busy = extState.busyKeyId === k.id;
-            return h(
-              'div',
-              { class: ['ext-api-row', !k.active && 'is-revoked'] },
-              h(
+        : h(
+            'div',
+            { class: 'ext-api-rows' },
+            items.map((k) => {
+              const busy = extState.busyKeyId === k.id;
+              return h(
                 'div',
-                { class: 'ext-api-row-main' },
+                { class: ['ext-api-row', !k.active && 'is-revoked'] },
                 h(
                   'div',
-                  { class: 'ext-api-row-top' },
-                  h('strong', null, k.name),
-                  k.shop_id ? shopNumBadge(k.shop_id, { compact: true }) : badge('Wszystkie', 'neutral'),
-                  h('code', { class: 'ext-api-prefix' }, `${k.key_prefix}...`),
-                  badge(k.active ? 'Aktywny' : 'Unieważniony', k.active ? 'ok' : 'neutral')
+                  { class: 'ext-api-row-main' },
+                  h(
+                    'div',
+                    { class: 'ext-api-row-top' },
+                    h('strong', null, k.name),
+                    k.shop_id ? shopNumBadge(k.shop_id, { compact: true }) : badge('Wszystkie', 'neutral'),
+                    h('code', { class: 'ext-api-prefix' }, `${k.key_prefix}...`),
+                    badge(k.active ? 'Aktywny' : 'Unieważniony', k.active ? 'ok' : 'neutral')
+                  ),
+                  h(
+                    'div',
+                    { class: 'ext-api-row-scopes' },
+                    (k.scopes || []).map((sc) => h('span', { class: 'ext-api-scope-tag' }, SCOPE_LABELS[sc] || sc)),
+                    h('span', { class: 'line-row-sub' }, `${fmt.num(k.request_count || 0)} zapytań`)
+                  )
                 ),
                 h(
                   'div',
-                  { class: 'ext-api-row-scopes' },
-                  (k.scopes || []).map((sc) => h('span', { class: 'ext-api-scope-tag' }, SCOPE_LABELS[sc] || sc)),
-                  h('span', { class: 'line-row-sub' }, `${fmt.num(k.request_count || 0)} zapytań`)
-                )
-              ),
-              h(
-                'div',
-                { class: 'chip-group' },
-                k.active &&
+                  { class: 'chip-group' },
+                  k.active &&
+                    h(
+                      'button',
+                      { type: 'button', class: 'btn btn-soft btn-sm', disabled: busy, onclick: () => revokeExtKey(k.id) },
+                      'Unieważnij'
+                    ),
                   h(
                     'button',
-                    { type: 'button', class: 'btn btn-soft btn-sm', disabled: busy, onclick: () => revokeExtKey(k.id) },
-                    'Unieważnij'
-                  ),
-                h(
-                  'button',
-                  {
-                    type: 'button',
-                    class: 'btn btn-ghost btn-icon',
-                    title: 'Usuń klucz',
-                    'aria-label': 'Usuń klucz',
-                    disabled: busy,
-                    onclick: () => deleteExtKey(k.id)
-                  },
-                  icon('trash', 14)
+                    {
+                      type: 'button',
+                      class: 'btn btn-ghost btn-icon',
+                      title: 'Usuń klucz',
+                      'aria-label': 'Usuń klucz',
+                      disabled: busy,
+                      onclick: () => deleteExtKey(k.id)
+                    },
+                    icon('trash', 14)
+                  )
                 )
-              )
-            );
-          })
+              );
+            })
+          )
     );
 
     const endpointsStrip = h(
-      'div',
-      { class: 'ext-api-endpoints' },
-      scopesList.map((sc) =>
+      'details',
+      { class: 'settings-advanced' },
+      h(
+        'summary',
+        { class: 'settings-advanced-sum' },
+        icon('code', 14),
+        h('span', null, `Dostępne endpointy (/api/v1 · ${scopesList.length})`),
+        icon('chevronDown', 14)
+      ),
+      h(
+        'div',
+        { class: 'settings-advanced-body' },
         h(
           'div',
-          { class: 'ext-api-ep' },
-          h('span', { class: ['ext-api-method', sc.method === 'POST' && 'is-post'] }, sc.method),
-          h('code', null, sc.path),
-          h('span', { class: 'ext-api-ep-scope' }, sc.id)
+          { class: 'ext-api-endpoints' },
+          scopesList.map((sc) =>
+            h(
+              'div',
+              { class: 'ext-api-ep' },
+              h('span', { class: ['ext-api-method', sc.method === 'POST' && 'is-post'] }, sc.method),
+              h('code', null, sc.path),
+              h('span', { class: 'ext-api-ep-scope' }, sc.id)
+            )
+          )
         )
       )
     );
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:01:14)</summary>

Initial inspection of backend modules reveals multiple integration points, requiring deeper verification across file line references. Cross-checking payment and inventory connectors to ensure every reported claim matches exact implementation details before finalizing the audit.

`POST /api/v1/pos/receipt` lacks a conversion for raised value errors, causing unhandled exceptions on unmatched product codes instead of proper client errors. Additionally, the receipt endpoint unconditionally returns success status even for duplicate submissions while omitting outbox notification triggers present in core modules.

Webhook authentication logic bypasses verification entirely when the token header is omitted, unlike parallel sync endpoints that enforce strict validation. Concurrently, external API request handlers trigger immediate write transactions on read operations, risking database contention under concurrent load.

Omitting `shop_id` with a multi-shop key forces resolution across all available shops, causing queries to silently select the first register of an unrelated shop. Loopback host validation overlooks certain local interfaces like zero-address variants, potentially misclassifying public bind status during external proxy deployments.

External endpoint parameters accept unvalidated string inputs for filtering fields without schema enforcement, risking unexpected query behavior. Date parsing within receipt processors lacks exception handling for invalid string formats, leading to unhandled server errors instead of client-side validation failures.

Offline certificate uploads fail to validate whether the provided public certificate matches the corresponding private key before persistence, allowing mismatched cryptographic pairs. Furthermore, endpoint upload handlers process raw multipart inputs without size validation or expiration checks on the underlying credentials.

Deleting offline credentials leaves orphaned private key files on disk without cleanup. Concurrently, cryptographic signing logic utilizes standard ASN.1 DER-encoded outputs for elliptic curve signatures instead of the required fixed-length format specified by the target protocol standard.

Initial assumption about signature encoding formats exposes a deeper flaw where the visual code generator relies on a pseudorandom bit pattern derived from a cryptographic hash rather than standard matrix geometry. Resulting SVGs contain finder squares with arbitrary fill modules, rendering them completely unreadable by standard matrix scanners despite embedding complete operational target links.

Configuration resolution prioritizes global environment settings over per-shop parameters due to a broad validation check, effectively neutralizing multi-tenant environment overrides. Concurrently, offline queue retry logic enforces strict global identifier requirements that bypass valid per-shop alternative records, rendering fallback parameters unreachable.

Purchase invoice transmission logic improperly assigns tax identification roles and triggers unauthorized outbound submissions using local credentials. Network outage detection mechanisms drop structural status codes during challenge validation phases, preventing reliable fallback activation.

Token authentication failure handlers omit network error flags and rely on mismatched substring matches, preventing actual transmission outages from engaging automated offline fallbacks. Transferred error responses fail to propagate status codes properly, causing connectivity disruptions to register as permanent data errors rather than triggering fallback procedures.

`send_invoice_online` falsely signals network failures upon successful submission, forcing duplicate transmissions via offline queues. XML generation for tax invoices drops specific exempt rate sub-tags, and parsing logic bypasses explicit item totals. Webhook ingestion deduplication relies on narrow transaction identifiers that risk collision under varied payload configurations.

Batch webhook processing commits items individually without a rollback wrapper, leaving partial writes un-reverted when subsequent entries fail. Database uniqueness constraints on sales omit multi-column scopes, creating a race condition where concurrent submissions bypass preliminary checks. Date parsing for transaction timestamps relies on rigid string formatting without defensive exception handling, and partial payload ingestion silently strips unmatched items rather than rejecting incomplete records.

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py (2026-12-14 18:01:45)

```json
{
  "EndLine": 1430,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\normalizer.py",
  "StartLine": 1290,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1290-1430 of 1554
1290:     return {
1291:         "import_kind": "catalog",
1292:         "imported_count": imported,
1293:         "updated_count": updated,
1294:         "skipped_count": max(0, skipped),
1295:         "auto_categorized_count": auto_cat_count,
1296:         "review_resolved_count": norm.review_resolved_count,
1297:         "warnings": warnings,
1298:         "shop_id": shop_id,
1299:     }
1300: 
1301: 
1302: def _commit_pos_sales(
1303:     conn: sqlite3.Connection,
1304:     parsed: ParsedSource,
1305:     mapping: dict[str, str],
1306:     register_id: int | None,
1307:     save_profile_name: str | None,
1308:     encoding: str | None,
1309:     target_shop_id: int | None = None,
1310: ) -> dict:
1311:     if target_shop_id is not None:
1312:         db.get_shop(conn, target_shop_id)
1313:         shop_id = int(target_shop_id)
1314:     else:
1315:         shop_id = db.active_shop_id(conn)
1316:     normalized, norm_warnings = _normalize_pos_rows(parsed.rows, mapping)
1317:     warnings = list(parsed.warnings) + norm_warnings
1318:     by_ean, by_plu, by_sku, by_name = _build_product_lookup(conn, shop_id)
1319: 
1320:     reg_rows = conn.execute("SELECT id, code FROM pos_registers WHERE shop_id = ?", (shop_id,)).fetchall()
1321:     reg_by_code = {r["code"].upper(): r["id"] for r in reg_rows}
1322: 
1323:     grouped: dict[str, list[dict]] = defaultdict(list)
1324:     for line in normalized:
1325:         grouped[line["receipt_no"]].append(line)
1326: 
1327:     receipts_imported = 0
1328:     lines_matched = 0
1329:     unmatched_codes: list[dict] = []
1330:     stock_anomalies: list[dict] = []
1331:     total_pln = 0.0
1332: 
1333:     with db.transaction(conn):
1334:         if save_profile_name and save_profile_name.strip():
1335:             _save_profile(conn, save_profile_name, parsed.detected_system, "pos_sales", parsed.detected_delimiter, encoding, mapping)
1336: 
1337:         for receipt_no, lines in grouped.items():
1338:             matched_items: list[dict] = []
1339:             for line in lines:
1340:                 prod, use_qty = _match_pos_product(line, by_ean, by_plu, by_sku, by_name)
1341:                 if prod is None:
1342:                     unmatched_codes.append(
1343:                         {
1344:                             "receipt_no": receipt_no,
1345:                             "ean": line["ean"],
1346:                             "plu": line["plu"],
1347:                             "name": line["name"],
1348:                             "qty": line["qty"],
1349:                         }
1350:                     )
1351:                     continue
1352:                 unit_price = line["unit_price"] if line["unit_price"] > 0 else float(prod["sell_price"])
1353:                 matched_items.append({"product_id": prod["id"], "qty": use_qty, "unit_price": unit_price})
1354:                 lines_matched += 1
1355:                 total_pln += use_qty * unit_price
1356: 
1357:             if not matched_items:
1358:                 continue
1359:             head = lines[0]
1360:             reg_id = register_id or reg_by_code.get(head["register_code"])
1361:             _, anomalies = db.create_sale(
1362:                 conn,
1363:                 shop_id,
1364:                 matched_items,
1365:                 payment_method=head["payment_method"],
1366:                 sold_at=head["sold_at"],
1367:                 register_id=reg_id,
1368:                 fiscal_number=f"FISC-{receipt_no}",
1369:                 cashier_name=head["cashier_name"],
1370:                 source="pos_import",
1371:                 receipt_no=receipt_no,
1372:                 allow_clamp=True,
1373:                 receipt_format=head.get("receipt_format", "paper"),
1374:                 eparagon_kid=head.get("eparagon_kid", ""),
1375:             )
1376:             stock_anomalies.extend(anomalies)
1377:             receipts_imported += 1
1378: 
1379:         if unmatched_codes:
1380:             warnings.append(f"Nie dopasowano {len(unmatched_codes)} {plural(len(unmatched_codes), 'pozycji', 'pozycji', 'pozycji')} z raportu kasowego")
1381:         if stock_anomalies:
1382:             warnings.append(f"Wykryto {len(stock_anomalies)} {plural(len(stock_anomalies), 'rozbieżność', 'rozbieżności', 'rozbieżności')} stanów magazynowych")
1383: 
1384:         db.enqueue_event(
1385:             conn,
1386:             shop_id,
1387:             "import.committed",
1388:             f"Import raportu POS: {receipts_imported} paragonów, {round(total_pln, 2):.2f} zł",
1389:             {
1390:                 "import_kind": "pos_sales",
1391:                 "receipts_imported": receipts_imported,
1392:                 "lines_matched": lines_matched,
1393:                 "unmatched_count": len(unmatched_codes),
1394:                 "anomalies_count": len(stock_anomalies),
1395:             },
1396:         )
1397: 
1398:     return {
1399:         "import_kind": "pos_sales",
1400:         "receipts_imported": receipts_imported,
1401:         "lines_matched": lines_matched,
1402:         "unmatched_codes": unmatched_codes,
1403:         "stock_anomalies": stock_anomalies,
1404:         "total_pln": round(total_pln, 2),
1405:         "warnings": warnings,
1406:     }
1407: 
1408: 
1409: def _commit_jpk_mag(conn: sqlite3.Connection, parsed: ParsedSource, target_shop_id: int | None = None) -> dict:
1410:     if target_shop_id is not None:
1411:         db.get_shop(conn, target_shop_id)
1412:         shop_id = int(target_shop_id)
1413:     else:
1414:         shop_id = db.active_shop_id(conn)
1415:     by_ean, by_plu, by_sku, by_name = _build_product_lookup(conn, shop_id)
1416:     sup_rows = conn.execute("SELECT id, name FROM suppliers WHERE shop_id = ?", (shop_id,)).fetchall()
1417:     sup_by_name = {fold(r["name"]): r["id"] for r in sup_rows}
1418: 
1419:     grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
1420:     for row in parsed.rows:
1421:         grouped[(row["doc_type"], row["doc_number"] or "DOC")].append(row)
1422: 
1423:     pz_imported = 0
1424:     wz_imported = 0
1425:     rw_imported = 0
1426:     lines_matched = 0
1427:     warnings: list[str] = list(parsed.warnings)
1428: 
1429:     with db.transaction(conn):
1430:         for (doc_type, doc_number), lines in grouped.items():
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/accounting.py (2026-12-14 18:01:45)

```json
{
  "EndLine": 120,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\accounting.py",
  "StartLine": 1,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/accounting.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-120 of 491
1: import csv
2: import io
3: import json
4: import sqlite3
5: import xml.etree.ElementTree as ET
6: import zipfile
7: from collections import defaultdict
8: from datetime import date, datetime, timedelta, timezone
9: 
10: from . import db
11: from .config import get_settings
12: 
13: JPK_MAG_NS = "http://jpk.mf.gov.pl/wzor/2016/03/09/03093/"
14: 
15: DOC_TYPE_LABELS = {
16:     "purchase": "Zakup (FZ)",
17:     "sale": "Sprzedaż (FS)",
18:     "return": "Korekta (FK)",
19: }
20: 
21: STATUS_LABELS = {
22:     "paid": "Opłacona",
23:     "unpaid": "Nieopłacona",
24:     "overdue": "Przeterminowana",
25:     "refunded": "Skorygowana",
26: }
27: 
28: VAT_CHECK_LABELS = {
29:     "verified_account_ok": "OK (rachunek na Białej Liście)",
30:     "verified_account_mismatch": "Uwaga (rachunek spoza Białej Listy)",
31:     "active_vat": "Czynny podatnik VAT",
32:     "exempt_vat": "Zwolniony z VAT",
33:     "not_registered": "Niezarejestrowany",
34:     "error": "Błąd weryfikacji",
35:     "": "Niesprawdzona",
36: }
37: 
38: 
39: def resolve_date_range(date_from: str | None = None, date_to: str | None = None) -> tuple[str, str]:
40:     today = db.today()
41:     if date_to and str(date_to).strip():
42:         try:
43:             d_to = date.fromisoformat(str(date_to).strip()[:10])
44:         except ValueError as exc:
45:             raise db.InputError("Nieprawidłowa data końcowa (oczekiwano YYYY-MM-DD)") from exc
46:     else:
47:         d_to = today
48:     if date_from and str(date_from).strip():
49:         try:
50:             d_from = date.fromisoformat(str(date_from).strip()[:10])
51:         except ValueError as exc:
52:             raise db.InputError("Nieprawidłowa data początkowa (oczekiwano YYYY-MM-DD)") from exc
53:     else:
54:         d_from = d_to - timedelta(days=29)
55:     if d_from > d_to:
56:         raise db.InputError("Data początkowa nie może być późniejsza niż data końcowa")
57:     return d_from.isoformat(), d_to.isoformat()
58: 
59: 
60: def _next_day_iso(day_iso: str) -> str:
61:     return (date.fromisoformat(day_iso) + timedelta(days=1)).isoformat()
62: 
63: 
64: def _fmt_pl_money(value: float) -> str:
65:     return f"{round(float(value or 0.0), 2):.2f}".replace(".", ",")
66: 
67: 
68: def _parse_breakdown(raw_json: str | None) -> dict[int, tuple[float, float]]:
69:     result: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
70:     try:
71:         rows = json.loads(raw_json or "[]")
72:     except (ValueError, TypeError):
73:         rows = []
74:     if isinstance(rows, list):
75:         for b in rows:
76:             if not isinstance(b, dict):
77:                 continue
78:             rate = int(round(float(b.get("vat_rate", 0))))
79:             result[rate][0] += float(b.get("net", 0.0))
80:             result[rate][1] += float(b.get("vat", 0.0))
81:     return {r: (round(v[0], 2), round(v[1], 2)) for r, v in result.items()}
82: 
83: 
84: def get_accounting_summary(
85:     conn: sqlite3.Connection,
86:     shop_ids: int | list[int],
87:     date_from: str | None = None,
88:     date_to: str | None = None,
89: ) -> dict:
90:     sids = db.normalize_shop_ids(shop_ids)
91:     ph, params = db.in_clause(sids)
92:     d_from, d_to = resolve_date_range(date_from, date_to)
93:     next_to = _next_day_iso(d_to)
94: 
95:     inv_rows = conn.execute(
96:         f"SELECT doc_type, total_net, total_vat, total_gross, vat_breakdown_json, ksef_status, vat_check_status "
97:         f"FROM invoices WHERE shop_id IN ({ph}) AND issue_date >= ? AND issue_date <= ?",
98:         [*params, d_from, d_to],
99:     ).fetchall()
100: 
101:     totals_by_type: dict[str, dict] = {
102:         "purchase": {"count": 0, "net": 0.0, "vat": 0.0, "gross": 0.0},
103:         "sale": {"count": 0, "net": 0.0, "vat": 0.0, "gross": 0.0},
104:         "return": {"count": 0, "net": 0.0, "vat": 0.0, "gross": 0.0},
105:     }
106:     vat_rates: dict[float, dict[str, float]] = defaultdict(
107:         lambda: {"purchase_net": 0.0, "purchase_vat": 0.0, "sale_net": 0.0, "sale_vat": 0.0}
108:     )
109:     ksef_counts = {"received": 0, "sent": 0, "offline24": 0}
110: 
111:     for r in inv_rows:
112:         dtype = r["doc_type"]
113:         bucket = totals_by_type.get(dtype)
114:         if bucket is not None:
115:             bucket["count"] += 1
116:             bucket["net"] += float(r["total_net"] or 0.0)
117:             bucket["vat"] += float(r["total_vat"] or 0.0)
118:             bucket["gross"] += float(r["total_gross"] or 0.0)
119:         kst = (r["ksef_status"] or "").strip()
120:         if kst in ksef_counts:
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/scanner.py (2026-12-14 18:01:45)

```json
{
  "EndLine": 120,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\scanner.py",
  "StartLine": 1,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/scanner.py"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1-120 of 530
1: import re
2: import sqlite3
3: from datetime import date, timedelta
4: from difflib import SequenceMatcher
5: 
6: from . import db, llm_providers
7: from .config import Settings, get_settings
8: from .textutil import fold, parse_number, token_similarity, tokens
9: 
10: MAX_SCAN_BYTES = 10 * 1024 * 1024
11: VALID_DOC_KINDS = ("auto", "invoice", "receipt", "order")
12: VALID_EXTRACTED_KINDS = ("invoice", "receipt", "order")
13: VALID_DOC_TYPES = ("purchase", "sale", "return")
14: VALID_VAT_RATES = (0.0, 5.0, 8.0, 23.0)
15: 
16: ALLOWED_MIME_TYPES = {
17:     "image/jpeg": "image/jpeg",
18:     "image/jpg": "image/jpeg",
19:     "image/png": "image/png",
20:     "image/webp": "image/webp",
21:     "application/pdf": "application/pdf",
22: }
23: 
24: EXT_TO_MIME = {
25:     ".jpg": "image/jpeg",
26:     ".jpeg": "image/jpeg",
27:     ".png": "image/png",
28:     ".webp": "image/webp",
29:     ".pdf": "application/pdf",
30: }
31: 
32: PAYMENT_MAP = {
33:     "transfer": "transfer",
34:     "przelew": "transfer",
35:     "bank": "transfer",
36:     "card": "card",
37:     "karta": "card",
38:     "cash": "cash",
39:     "gotowka": "cash",
40:     "blik": "blik",
41: }
42: 
43: KEYLESS_MESSAGE = (
44:     "Tryb bez klucza. Wpisz dane ręcznie albo dodaj klucz API w Ustawieniach "
45:     "(Gemini, Anthropic, OpenAI lub własny)."
46: )
47: 
48: 
49: def _digits_only(value: str | None) -> str:
50:     return re.sub(r"\D+", "", str(value or ""))
51: 
52: 
53: def _parse_doc_date(value: str | None) -> str:
54:     raw = str(value or "").strip()
55:     if not raw:
56:         return ""
57:     iso_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw)
58:     if iso_match:
59:         try:
60:             return date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))).isoformat()
61:         except ValueError:
62:             return ""
63:     pl_match = re.match(r"^(\d{1,2})[./-](\d{1,2})[./-](\d{4})", raw)
64:     if pl_match:
65:         try:
66:             return date(int(pl_match.group(3)), int(pl_match.group(2)), int(pl_match.group(1))).isoformat()
67:         except ValueError:
68:             return ""
69:     return ""
70: 
71: 
72: def detect_mime_type(filename: str, content_type: str | None, data: bytes) -> str:
73:     if data.startswith(b"\xff\xd8\xff"):
74:         return "image/jpeg"
75:     if data.startswith(b"\x89PNG\r\n\x1a\n"):
76:         return "image/png"
77:     if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
78:         return "image/webp"
79:     if data.startswith(b"%PDF"):
80:         return "application/pdf"
81: 
82:     ct = (content_type or "").split(";")[0].strip().lower()
83:     if ct in ALLOWED_MIME_TYPES:
84:         return ALLOWED_MIME_TYPES[ct]
85: 
86:     lower_name = (filename or "").strip().lower()
87:     for ext, mime in EXT_TO_MIME.items():
88:         if lower_name.endswith(ext):
89:             return mime
90: 
91:     raise db.InputError("Obsługiwane formaty dokumentów to JPG, PNG, WebP oraz PDF")
92: 
93: 
94: def _build_scan_prompt(doc_kind: str) -> str:
95:     kind_hint = (
96:         "Determine doc_kind automatically: invoice, receipt, or order."
97:         if doc_kind == "auto"
98:         else f"Expected doc_kind is '{doc_kind}' (use 'invoice', 'receipt', or 'order')."
99:     )
100:     return (
101:         "Extract structured Polish retail document data from this image or PDF. "
102:         f"{kind_hint} "
103:         "Return ONLY one valid JSON object with exact keys:\n"
104:         "{\n"
105:         '  "doc_kind": "invoice" | "receipt" | "order",\n'
106:         '  "doc_type": "purchase" | "sale" | "return",\n'
107:         '  "doc_number": "string",\n'
108:         '  "counterparty": "string (seller or supplier name)",\n'
109:         '  "counterparty_nip": "10 digits or empty string",\n'
110:         '  "issue_date": "YYYY-MM-DD",\n'
111:         '  "due_date": "YYYY-MM-DD or empty string",\n'
112:         '  "payment_method": "transfer" | "card" | "cash" | "blik",\n'
113:         '  "items": [\n'
114:         "    {\n"
115:         '      "raw_name": "exact line item product name",\n'
116:         '      "ean": "EAN barcode digits or empty string",\n'
117:         '      "qty": 1.0,\n'
118:         '      "unit": "szt" | "kg" | "l" | "opak",\n'
119:         '      "unit_price_net": 0.0,\n'
120:         '      "vat_rate": 23.0\n'
```

</details>

**Polecenie** (2026-12-14 18:01:45, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import pathlib, re
for folder in ('backend', 'tests', 'frontend'):
    for p in sorted(pathlib.Path(folder).rglob('*')):
        if not p.is_file() or p.suffix not in ('.py', '.js', '.css', '.html'): continue
        txt = p.read_text(encoding='utf-8', errors='replace')
        if p.suffix == '.py':
            for i, l in enumerate(txt.splitlines(), 1):
                s = l.lstrip()
                if s.startswith('#'):
                    print(f'PY_COMMENT {p}:{i}: {s[:80]}')
        elif p.suffix == '.css':
            for i, l in enumerate(txt.splitlines(), 1):
                if '/*' in l:
                    print(f'CSS_COMMENT {p}:{i}: {l.strip()[:80]}')
        elif p.suffix == '.html':
            for i, l in enumerate(txt.splitlines(), 1):
                if '<!--' in l:
                    print(f'HTML_COMMENT {p}:{i}: {l.strip()[:80]}')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

No output from the command.
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:01:48)</summary>

The routine `_commit_pos_sales` omits checks for existing receipt numbers or fiscal identifiers in the sales table. Re-evaluating concurrent execution paths: race conditions between folder polling and worker processing might trigger duplicate insertions unless transaction safeguards are active.

Initial analysis confirms that duplicate file ingestion bypasses duplicate receipt guards, causing double stock deductions. Reviewing database access methods shows table and column parameters use hardcoded literals, mitigating injection risks. However, date parsing failures in endpoints like webhook ingestion and VAT verification lack exception handling, leading to unhandled server errors.

Examining the webhook verification logic reveals a critical authentication flaw: omitting the token header entirely bypasses authorization checks rather than rejecting the request. Additionally, transmitting secrets via query parameters exposes credentials in server access logs and proxy histories.

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py (2026-12-14 18:01:56)

```json
{
  "EndLine": 900,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\backend\\queries.py",
  "StartLine": 401,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py"
}
```

<details><summary>Wynik</summary>

```
[Earlier output truncated]

"id": r["id"],
711:                 "shop_id": r["shop_id"],
712:                 "shop_name": r["shop_name"],
713:                 "code": r["code"],
714:                 "name": r["name"],
715:                 "model": r["model"],
716:                 "protocol": r["protocol"],
717:                 "connection_type": r["connection_type"],
718:                 "endpoint": r["endpoint"],
719:                 "watch_folder": r["watch_folder"],
720:                 "webhook_token": r["webhook_token"],
721:                 "baud_rate": int(r["baud_rate"] or 9600),
722:                 "last_sync_at": r["last_sync_at"],
723:                 "today_receipts": int(r["today_receipts"] or 0),
724:                 "today_total_pln": round(float(r["today_total_pln"] or 0.0), 2),
725:                 "status": r["status"],
726:             }
727:             for r in rows
728:         ]
729:     }
730: 
731: 
732: def get_register(conn: sqlite3.Connection, shop_ids: int | list[int], register_id: int) -> dict:
733:     items = list_registers(conn, shop_ids)["items"]
734:     for it in items:
735:         if it["id"] == register_id:
736:             return it
737:     raise db.NotFoundError(f"Kasa {register_id} nie istnieje")
738: 
739: 
740: def _sale_items_map(conn: sqlite3.Connection, sale_ids: list[int]) -> dict[int, list[dict]]:
741:     if not sale_ids:
742:         return {}
743:     ph = ",".join("?" for _ in sale_ids)
744:     rows = conn.execute(
745:         f"SELECT si.id, si.sale_id, si.product_id, p.sku, p.name AS product_name, p.unit, si.qty, si.unit_price "
746:         f"FROM sale_items si JOIN products p ON p.id = si.product_id WHERE si.sale_id IN ({ph}) ORDER BY si.id",
747:         sale_ids,
748:     ).fetchall()
749:     grouped: dict[int, list[dict]] = {}
750:     for r in rows:
751:         d = dict(r)
752:         d["line_total"] = round(float(r["qty"]) * float(r["unit_price"]), 2)
753:         del d["sale_id"]
754:         grouped.setdefault(r["sale_id"], []).append(d)
755:     return grouped
756: 
757: 
758: def _sale_dict(row: sqlite3.Row, items: list[dict]) -> dict:
759:     return {
760:         "id": row["id"],
761:         "shop_id": row["shop_id"],
762:         "shop_name": row["shop_name"],
763:         "receipt_no": row["receipt_no"],
764:         "fiscal_number": row["fiscal_number"],
765:         "receipt_format": row["receipt_format"],
766:         "eparagon_kid": row["eparagon_kid"],
767:         "register_id": row["register_id"],
768:         "register_name": row["register_name"],
769:         "cashier_name": row["cashier_name"],
770:         "source": row["source"],
771:         "sold_at": row["sold_at"],
772:         "payment_method": row["payment_method"],
773:         "total_pln": round(sum(it["line_total"] for it in items), 2),
774:         "items": items,
775:     }
776: 
777: 
778: def get_sale(conn: sqlite3.Connection, shop_ids: int | list[int], sale_id: int) -> dict:
779:     ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
780:     row = conn.execute(
781:         f"SELECT s.*, sh.name AS shop_name, pr.name AS register_name "
782:         f"FROM sales s JOIN shops sh ON sh.id = s.shop_id LEFT JOIN pos_registers pr ON pr.id = s.register_id "
783:         f"WHERE s.shop_id IN ({ph}) AND s.id = ?",
784:         [*sids, sale_id],
785:     ).fetchone()
786:     if row is None:
787:         raise db.NotFoundError(f"Paragon {sale_id} nie istnieje")
788:     items = _sale_items_map(conn, [sale_id]).get(sale_id, [])
789:     return _sale_dict(row, items)
790: 
791: 
792: def _parse_iso_day(raw: str) -> date:
793:     clean = (raw or "").strip()
794:     if len(clean) != 10:
795:         raise db.InputError("Nieprawidłowy format daty (oczekiwano YYYY-MM-DD)")
796:     try:
797:         return date.fromisoformat(clean)
798:     except ValueError as exc:
799:         raise db.InputError("Nieprawidłowy format daty (oczekiwano YYYY-MM-DD)") from exc
800: 
801: 
802: def sales_day_drilldown(
803:     conn: sqlite3.Connection,
804:     shop_ids: int | list[int],
805:     day_str: str,
806:     register_id: int | None = None,
807: ) -> dict:
808:     target = _parse_iso_day(day_str)
809:     day_iso = target.isoformat()
810:     next_day_iso = (target + timedelta(days=1)).isoformat()
811:     ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
812:     where = [f"s.shop_id IN ({ph})", "s.sold_at >= ?", "s.sold_at < ?"]
813:     params: list = [*sids, day_iso, next_day_iso]
814:     if register_id is not None:
815:         where.append("s.register_id = ?")
816:         params.append(register_id)
817:     where_sql = " AND ".join(where)
818: 
819:     summary_row = conn.execute(
820:         f"SELECT COUNT(DISTINCT s.id) AS receipts_count, "
821:         f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln, "
822:         f"COALESCE(SUM(si.qty), 0) AS units_sold "
823:         f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id WHERE {where_sql}",
824:         params,
825:     ).fetchone()
826:     receipts_count = int(summary_row["receipts_count"] or 0)
827:     total_pln = round(float(summary_row["total_pln"] or 0.0), 2)
828:     units_sold = round(float(summary_row["units_sold"] or 0.0), 3)
829:     avg_basket_pln = round(total_pln / receipts_count, 2) if receipts_count > 0 else 0.0
830: 
831:     pay_rows = conn.execute(
832:         f"SELECT s.payment_method AS method, "
833:         f"COUNT(DISTINCT s.id) AS count, "
834:         f"COALESCE(SUM(si.qty * si.unit_price), 0) AS total_pln "
835:         f"FROM sales s LEFT JOIN sale_items si ON si.sale_id = s.id "
836:         f"WHERE {where_sql} GROUP BY s.payment_method ORDER BY total_pln DESC, count DESC, method ASC",
837:         params,
838:     ).fetchall()
839:     payment_breakdown = [
840:         {
841:             "method": r["method"],
842:             "count": int(r["count"] or 0),
843:             "total_pln": round(float(r["total_pln"] or 0.0), 2),
844:         }
845:         for r in pay_rows
846:     ]
847: 
848:     top_rows = conn.execute(
849:         f"SELECT si.product_id, p.name, p.unit, "
850:         f"COALESCE(SUM(si.qty), 0) AS qty, "
851:         f"COALESCE(SUM(si.qty * si.unit_price), 0) AS revenue_pln "
852:         f"FROM sale_items si JOIN sales s ON s.id = si.sale_id JOIN products p ON p.id = si.product_id "
853:         f"WHERE {where_sql} GROUP BY si.product_id, p.name, p.unit "
854:         f"ORDER BY revenue_pln DESC, qty DESC, p.name ASC LIMIT 10",
855:         params,
856:     ).fetchall()
857:     top_products = [
858:         {
859:             "product_id": int(r["product_id"]),
860:             "name": r["name"],
861:             "qty": round(float(r["qty"] or 0.0), 3),
862:             "unit": r["unit"],
863:             "revenue_pln": round(float(r["revenue_pln"] or 0.0), 2),
864:         }
865:         for r in top_rows
866:     ]
867: 
868:     return {
869:         "date": day_iso,
870:         "total_pln": total_pln,
871:         "receipts_count": receipts_count,
872:         "units_sold": units_sold,
873:         "avg_basket_pln": avg_basket_pln,
874:         "payment_breakdown": payment_breakdown,
875:         "top_products": top_products,
876:     }
877: 
878: 
879: def list_sales(
880:     conn: sqlite3.Connection,
881:     shop_ids: int | list[int],
882:     days: int = 30,
883:     register_id: int | None = None,
884:     payment_method: str = "",
885:     q: str = "",
886:     day: str = "",
887:     page: int = 1,
888:     page_size: int = 25,
889: ) -> dict:
890:     ref = db.today()
891:     days = max(1, min(366, int(days)))
892:     start = (ref - timedelta(days=days - 1)).isoformat()
893:     ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
894: 
895:     base_where = [f"s.shop_id IN ({ph})"]
896:     base_params: list = [*sids]
897:     if register_id is not None:
898:         base_where.append("s.register_id = ?")
899:         base_params.append(register_id)
900:     if payment_method:
```

</details>

**Polecenie** (2026-12-14 18:01:56, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import pathlib
p = pathlib.Path('frontend/js/views/ustawienia.js')
txt = p.read_text(encoding='utf-8')
for i, line in enumerate(txt.splitlines(), 1):
    if '/api/' in line or 'api.' in line or 'offline' in line.lower() or 'v1' in line:
        print(f'{i}: {line}')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:
3: import { api } from '../api.js';
24:   { label: 'Ollama lokalnie', baseUrl: 'http://localhost:11434/v1', model: 'llama3.2-vision' },
25:   { label: 'OpenRouter', baseUrl: 'https://openrouter.ai/api/v1', model: 'google/gemini-2.5-flash' },
26:   { label: 'xAI / Grok', baseUrl: 'https://api.x.ai/v1', model: 'grok-2-vision-1212' },
27:   { label: 'Groq', baseUrl: 'https://api.groq.com/openai/v1', model: 'meta-llama/llama-4-scout-17b-16e-instruct' },
28:   { label: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' }
67:       baseUrl: 'https://openrouter.ai/api/v1'
76:       baseUrl: 'https://api.x.ai/v1'
85:       baseUrl: 'https://api.groq.com/openai/v1'
114:     api.get('/settings'),
115:     api.get('/api-keys').catch(() => ({ status: { available: false, is_local: true, bind_host: '127.0.0.1', port: 8000, scopes: [] }, items: [], shops: [] }))
141:     baseUrl: data?.providers?.custom?.base_url || 'http://localhost:11434/v1',
199:       data = await api.put('/settings', { llm_provider: nextProvider });
230:       data = await api.put('/settings', payload);
264:       data = await api.put('/settings', payload);
279:       data = await api.put('/settings', { clear_keys: [providerId] });
293:       const res = await api.post('/settings/test-llm', { provider: providerId });
591:       placeholder: 'http://localhost:11434/v1',
715:       data = await api.put('/settings', payload);
731:       data = await api.put('/settings', { clear_keys: ['ksef'] });
747:       const res = await api.post('/ksef/test-connection', {
761:   async function generateTestOfflineCert() {
766:       await api.post('/ksef/offline-cert/generate-test', {});
767:       data = await api.get('/settings');
777:   async function uploadOfflineCert(certFile, keyFile) {
789:       await api.post('/ksef/offline-cert/upload', fd);
793:       data = await api.get('/settings');
794:       toast('Zapisano certyfikat offline KSeF Typ 2', 'ok');
803:   async function removeOfflineCert() {
808:       await api.del('/ksef/offline-cert');
809:       data = await api.get('/settings');
810:       toast('Usunięto certyfikat offline Typ 2');
819:   async function retryOfflineKsef() {
825:       const res = await api.post('/ksef/retry-offline', {});
827:       data = await api.get('/settings');
867:     const cert = info.offline_cert || {};
868:     const pendingCount = Number(info.offline_pending_count || 0);
965:     const offlineCertCard = h(
975:           h('strong', null, 'Certyfikat offline (Typ 2)'),
981:           pendingCount > 0 ? `Kolejka offline24: ${pendingCount}` : 'Kolejka offline24: 0',
1010:           h('span', null, ksefState.retryResult.error || `Wysłano: ${ksefState.retryResult.sent || 0} · Pozostało offline: ${ksefState.retryResult.still_offline || 0}`)
1021:             onclick: () => uploadOfflineCert(ksefState.certFile, ksefState.keyFile)
1032:             onclick: generateTestOfflineCert
1040:             { type: 'button', class: 'btn btn-ghost btn-sm', disabled: ksefState.certBusy, onclick: removeOfflineCert },
1051:             onclick: retryOfflineKsef
1065:       badge('Auto-fallback offline24', 'neutral', 'shield')
1068:     ksefSlot.replaceChildren(ksefConnCard, offlineCertCard, resilienceStrip);
1081:     extApiData = await api.get('/api-keys');
1108:       const res = await api.post('/api-keys', {
1132:       await api.post(`/api-keys/${keyId}/revoke`, {});
1147:       await api.del(`/api-keys/${keyId}`);
1167:       const res = await fetch('/api/v1/ping', { headers });
1190:       : Object.entries(SCOPE_LABELS).map(([id, label]) => ({ id, label, method: id.startsWith('write') ? 'POST' : 'GET', path: `/api/v1/${id.split(':')[1]}` }));
1218:           available && h('code', { class: 'ext-api-code' }, `${status.base_url || '/api/v1'}`),
1258:                 onclick: () => copyText(`curl -H "Authorization: Bearer ${extState.revealedKey.secret}" http://${addr}/api/v1/products`, 'Skopiowano komendę curl')
1369:           extState.pinging ? 'Sprawdzanie...' : 'Sprawdź /api/v1/ping'
1461:         h('span', null, `Dostępne endpointy (/api/v1 · ${scopesList.length})`),
```

</details>

**Polecenie** (2026-12-14 18:01:56, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; python -c "
import pathlib
for p in sorted(pathlib.Path('backend').glob('*.py')):
    txt = p.read_text(encoding='utf-8')
    for i, line in enumerate(txt.splitlines(), 1):
        if 'def ' in line:
            pass
print('Checking unused imports / dead code in backend/external_api.py, ksef.py, pos_connector.py, outbox.py, db.py...')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:
Checking unused imports / dead code in backend/external_api.py, ksef.py, pos_connector.py, outbox.py, db.py...
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:02:01)</summary>

Inspecting the cryptographic signing format against specifications while cross-referencing frontend contract definitions for potential UI field mismatches. Reviewing environment configuration keys to confirm whether required parameters are present.

Version control status reveals untracked documentation files referenced directly within project guides, risking broken repository links upon publication. Environment safety checks confirm sensitive local credentials remain excluded from tracking.

</details>

**Polecenie** (2026-12-14 18:02:05, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; git log --all --full-history --name-only --pretty=format:"%h %s" -- .env "*.db" "*.pem" "*.key" "data/backups/*" "data/certs/*"; Write-Output '--- check unused imports / dead code ---'; python -c "
import ast, pathlib
for p in sorted(pathlib.Path('backend').glob('*.py')):
    src = p.read_text(encoding='utf-8')
    tree = ast.parse(src, str(p))
    # check defined top-level names vs references across backend and tests
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                asname = alias.asname or alias.name.split('.')[0]
                if asname != '*' and asname not in names and p.name != '__init__.py':
                    print(f'UNUSED_IMPORT {p}:{node.lineno}: {asname}')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:
--- check unused imports / dead code ---
UNUSED_IMPORT backend\main.py:13: DEFAULT_ENV_PATH
UNUSED_IMPORT backend\pos_connector.py:4: json
```

</details>

**Narzędzie `Read`**: Read ~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/frontend/js/views/ustawienia.js (2026-12-14 18:02:06)

```json
{
  "EndLine": 1310,
  "Path": "~\\Desktop\\ANTIG\\Moje_Aplikacje\\SKLEP-PANEL\\frontend\\js\\views\\ustawienia.js",
  "StartLine": 1150,
  "path": "~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/frontend/js/views/ustawienia.js"
}
```

<details><summary>Wynik</summary>

```
Showing lines 1150-1310 of 1568
1150:     } catch (err) {
1151:       toastError(err);
1152:     } finally {
1153:       extState.busyKeyId = null;
1154:       paintExtApi();
1155:     }
1156:   }
1157: 
1158:   async function testExtPing() {
1159:     extState.pinging = true;
1160:     extState.pingResult = null;
1161:     paintExtApi();
1162:     try {
1163:       const headers = {};
1164:       if (extState.revealedKey?.secret) {
1165:         headers.Authorization = `Bearer ${extState.revealedKey.secret}`;
1166:       }
1167:       const res = await fetch('/api/v1/ping', { headers });
1168:       const body = await res.json().catch(() => ({}));
1169:       extState.pingResult = {
1170:         status: res.status,
1171:         ok: res.ok,
1172:         detail: res.ok
1173:           ? `200 OK · ${body.key_name || 'połączono'}`
1174:           : `${res.status} · ${body.detail || res.statusText}`
1175:       };
1176:     } catch (err) {
1177:       extState.pingResult = { status: 0, ok: false, detail: err?.message || 'Błąd połączenia' };
1178:     } finally {
1179:       extState.pinging = false;
1180:       paintExtApi();
1181:     }
1182:   }
1183: 
1184:   function paintExtApi() {
1185:     const status = extApiData?.status || {};
1186:     const items = extApiData?.items || [];
1187:     const shops = extApiData?.shops || [];
1188:     const scopesList = status.scopes?.length
1189:       ? status.scopes
1190:       : Object.entries(SCOPE_LABELS).map(([id, label]) => ({ id, label, method: id.startsWith('write') ? 'POST' : 'GET', path: `/api/v1/${id.split(':')[1]}` }));
1191:     const available = Boolean(status.available);
1192:     const addr = `${status.bind_host || '127.0.0.1'}:${status.port || 8000}`;
1193: 
1194:     const statusBanner = h(
1195:       'div',
1196:       { class: ['ext-api-banner', available ? 'is-open' : 'is-locked'] },
1197:       h(
1198:         'div',
1199:         { class: 'ext-api-banner-ic' },
1200:         icon(available ? 'globe' : 'lock', 18)
1201:       ),
1202:       h(
1203:         'div',
1204:         { class: 'ext-api-banner-main' },
1205:         h(
1206:           'div',
1207:           { class: 'ext-api-banner-title-row' },
1208:           h('strong', null, available ? 'API zewnętrzne aktywne' : 'Dostęp zewnętrzny zablokowany'),
1209:           badge(available ? `Sieć: ${addr}` : `Lokalnie: ${addr}`, available ? 'ok' : 'warn', available ? 'check' : 'lock')
1210:         ),
1211:         h(
1212:           'div',
1213:           { class: 'ext-api-banner-tags' },
1214:           !available && h('span', { class: 'ext-api-env-tag' }, 'Wymaga wystawienia:'),
1215:           !available && h('code', { class: 'ext-api-code' }, 'STOK_HOST=0.0.0.0'),
1216:           !available && h('span', { class: 'ext-api-env-tag' }, 'lub'),
1217:           !available && h('code', { class: 'ext-api-code' }, 'STOK_EXTERNAL_API_ENABLED=1'),
1218:           available && h('code', { class: 'ext-api-code' }, `${status.base_url || '/api/v1'}`),
1219:           h(
1220:             'a',
1221:             { class: 'ext-api-docs-link', href: '/docs', target: '_blank', rel: 'noopener' },
1222:             icon('externalLink', 12),
1223:             'Swagger /docs'
1224:           )
1225:         )
1226:       )
1227:     );
1228: 
1229:     const revealedBox = extState.revealedKey?.secret
1230:       ? h(
1231:           'div',
1232:           { class: 'ext-api-reveal' },
1233:           h(
1234:             'div',
1235:             { class: 'ext-api-reveal-head' },
1236:             h('strong', null, `Nowy klucz: ${extState.revealedKey.name}`),
1237:             badge('Zapisz teraz, pokaże się raz', 'warn', 'key')
1238:           ),
1239:           h('code', { class: 'ext-api-secret' }, extState.revealedKey.secret),
1240:           h(
1241:             'div',
1242:             { class: 'chip-group' },
1243:             h(
1244:               'button',
1245:               {
1246:                 type: 'button',
1247:                 class: 'btn btn-primary btn-sm',
1248:                 onclick: () => copyText(extState.revealedKey.secret, 'Skopiowano klucz API')
1249:               },
1250:               icon('copy', 13),
1251:               'Kopiuj klucz'
1252:             ),
1253:             h(
1254:               'button',
1255:               {
1256:                 type: 'button',
1257:                 class: 'btn btn-soft btn-sm',
1258:                 onclick: () => copyText(`curl -H "Authorization: Bearer ${extState.revealedKey.secret}" http://${addr}/api/v1/products`, 'Skopiowano komendę curl')
1259:               },
1260:               icon('code', 13),
1261:               'Kopiuj curl'
1262:             ),
1263:             h(
1264:               'button',
1265:               {
1266:                 type: 'button',
1267:                 class: 'btn btn-ghost btn-sm',
1268:                 style: { marginLeft: 'auto' },
1269:                 onclick: () => {
1270:                   extState.revealedKey = null;
1271:                   paintExtApi();
1272:                 }
1273:               },
1274:               'Gotowe'
1275:             )
1276:           )
1277:         )
1278:       : null;
1279: 
1280:     const createBox = h(
1281:       'section',
1282:       { class: 'settings-card' },
1283:       h(
1284:         'div',
1285:         { class: 'settings-card-head' },
1286:         h(
1287:           'div',
1288:           { class: 'settings-card-title' },
1289:           h('span', { class: 'settings-card-ic' }, icon('key', 16)),
1290:           h('strong', null, 'Nowy klucz dostępu')
1291:         ),
1292:         badge(`${extState.scopes.size} ${fmt.plural(extState.scopes.size, 'uprawnienie', 'uprawnienia', 'uprawnień')}`, 'neutral')
1293:       ),
1294:       h(
1295:         'div',
1296:         { class: 'form-grid settings-form-grid' },
1297:         field(
1298:           'Nazwa integracji',
1299:           h('input', {
1300:             type: 'text',
1301:             class: 'input',
1302:             placeholder: 'np. Księgowość, Sklep WWW, Raporty BI',
1303:             value: extState.name,
1304:             oninput: (e) => { extState.name = e.target.value; },
1305:             onkeydown: (e) => {
1306:               if (e.key === 'Enter') {
1307:                 e.preventDefault();
1308:                 createExtKey();
1309:               }
1310:             }
```

</details>

**Wyszukiwanie**: KSeF 2.0 kod QR II certyfikat offline podpis ECDSA IEEE P1363 DER RFC 3279 (2026-12-14 18:02:06)

<details><summary>Rozumowanie agenta (2026-12-14 18:02:19)</summary>

Inspecting scope definitions across the frontend view and backend mapping logic reveals potential path parsing mismatches. Specifically, extracting endpoints via string manipulation on scope identifiers risks routing failures if fallback values diverge from actual registered API routes.

Examines local address resolution patterns in client scripts where wildcard host bindings fail on specific operating systems during test execution. Traces database backup routines in backend logic, finding that daily snapshot limits unintentionally protect against overwriting valid morning states with corrupted evening data, despite exception swallowing hiding failure states.

Evaluating attempt increment logic in outbox processing reveals correct state transitions on failure exceptions. However, default configuration references an unreleased model identifier, threatening immediate API rejection if authentic credentials are provided.

</details>

**Polecenie** (2026-12-14 18:02:24, kod wyjścia: 1)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; rg -n "gpt-6-luna" .
```

<details><summary>Wynik</summary>

```
Command exited with code 1.

Command output:
rg : The term 'rg' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the 
spelling of the name, or if a path was included, verify that the path is correct and try again.
At line:1 char:196
+ ... :\Users\user\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; rg -n "gpt ...
+                                                                ~~
    + CategoryInfo          : ObjectNotFound: (rg:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
```

</details>

**Polecenie** (2026-12-14 18:02:31, kod wyjścia: 0)

```
Set-Location '~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL'; git grep -n "gpt-6-luna"; Write-Output '--- .env key names ---'; python -c "
import pathlib
p = pathlib.Path('.env')
if p.is_file():
    for l in p.read_text(encoding='utf-8').splitlines():
        if '=' in l and not l.strip().startswith('#'):
            k, v = l.split('=', 1)
            print(f'{k}=<len:{len(v.strip())}>')
"
```

<details><summary>Wynik</summary>

```
Command exited with code 0.

Command output:
.env.example:15:OPENAI_MODEL=gpt-6-luna
backend/config.py:15:DEFAULT_OPENAI_MODEL = "gpt-6-luna"
backend/settings_store.py:69:            "default_model": "gpt-6-luna",
frontend/js/views/ustawienia.js:16:  openai: ['gpt-6-luna', 'gpt-4o-mini', 'gpt-4.1-mini', 'gpt-4.1'],
frontend/js/views/ustawienia.js:93:      defaultModel: 'gpt-6-luna',
tests/test_import_edge_cases.py:245:            "gpt-6-luna",
tests/test_settings_and_scan.py:131:        "gpt-6-luna",
--- .env key names ---
LLM_PROVIDER=<len:4>
GEMINI_MODEL=<len:16>
ANTHROPIC_MODEL=<len:16>
OPENAI_MODEL=<len:10>
CUSTOM_LLM_BASE_URL=<len:28>
CUSTOM_LLM_MODEL=<len:0>
```

</details>

<details><summary>Rozumowanie agenta (2026-12-14 18:02:33)</summary>

Initial assessment assumes standard public model identifiers are used everywhere, but discovery of `gpt-6-luna` across configuration and test files reveals a non-existent OpenAI model reference. This will trigger API rejection errors against official endpoints. Re-verifying configuration files and test suites to identify all instances of this invalid model name.

Environment template files miss several required integration flags while exposing unused configuration properties. Validating whether sample identifiers across test modules use recognized test formats rather than live entity data.

Mathematical checks confirm checksum validity for business identifiers, though domain suffixes use safe placeholders. Reviewing source modules reveals an unhandled validation error during external webhook receipt ingestion, risking unexpected server fault responses due to missing exception handlers.

Unhandled payload exceptions trigger severe server errors instead of client rejection codes. Public binding configurations inadvertently expose sensitive administrative endpoints without credential enforcement. Race conditions on duplicate transaction submissions fail to trigger outbox synchronization workers immediately, relying on delayed polling cycles.

Query processing flaws permit unintended multi-tenant data access during inventory lookups, compounded by heavy write transactions on read-only endpoints. Authentication logic contains bypass vulnerabilities when authorization headers are omitted, and query parameter token exposure leaks secrets into access logs. Date parsing lacks safety guards, leading to unhandled server exceptions, while resource cleanup procedures leave sensitive cryptographic key files stranded on disk.

Initial error handling logic misses specific connection failure phrasings and drops upstream status codes during token challenges, preventing automatic fallback to offline submission modes. Post-submission session termination errors mischaracterize successful transmissions as network failures, risking duplicate records. Visual code generation routines output invalid graphic structures that fail actual device scanning.

Visual output routines draw invalid alignment patterns using raw hashes rather than standard matrix generators, rendering codes unscannable. Signature generation produces ASN.1 DER structures instead of fixed-length byte formats, while missing keypair validation allows mismatched credentials. Configuration checks incorrectly evaluate global identifiers ahead of shop-specific properties, risking document routing failures.

Concurrent directory polling routines read identical files simultaneously without mutual exclusion locks, enabling duplicate sales imports and inventory double-deductions. Database ingestion paths lack required unique constraints and transaction isolation safeguards, permitting parallel webhook submissions to bypass duplicate checks. File type filters exhibit internal inconsistencies by counting extensions that the parser explicitly ignores.

Startup backup routines swallow exceptions silently without logging. Outbox workers process events through stub handlers while swallowing loop-level errors, and multiple configuration fields remain completely unread by downstream clients.

Missing high-value behavioral test suites leave critical gaps across webhook authentication enforcement, receipt batch routing, and deduplication logic. Mocking strategies for remote submission channels bypass core failure modes, concealing actual network exception handling bugs during outage simulations.

Test runs successfully pass all assertions, and history checks confirm no sensitive credentials or absolute local machine paths leaked into version control. Repository hygiene reveals uncommitted local edits and a broken documentation reference linking to an untracked file that requires immediate resolution.

Documentation artifacts retain recruitment report phrasing unsuited for general public repositories, alongside locally excluded workspace files containing internal paths that risk accidental version control exposure. Sample data files combine synthetic identification numbers with real enterprise entities, requiring sanitization for public release.

Entity datasets contain mixed enterprise identifiers paired with placeholder domains. Verifying whether these configurations satisfy sanitization standards for public release.

Entity datasets meet sanitization criteria. Examining path references and link formats confirms URI structures match expected local file conventions.

Database constraint validations, certificate generation logic, and outbox synchronization routines verified across core backend modules. Configuration references confirm persistent placeholders.

</details>

## Agent (2026-12-14 18:03:06 UTC)

Read-only audit complete for `~\Desktop\ANTIG\Moje_Aplikacje\SKLEP-PANEL`.
Test suite: `uv run --no-sync pytest -v` passed **39/39** in 21.16s (no edits made to the repository).

---

### 1. Must-fix bugs & security issues

1. **Webhook token auth bypass when `X-POS-Token` is omitted** ([backend/main.py:482](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L482))
   - `if expected and provided and provided != expected:` skips validation whenever `X-POS-Token` is missing or empty (`provided == ""` is falsy). Any unauthenticated caller can post receipts to `/api/pos/registers/{register_id}/webhook`.
   - **Fix:** Change line 482 to match line 499 (`if expected and provided != expected:`) using `secrets.compare_digest`. Also drop `request.query_params.get("token")` at [backend/main.py:498](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L498) so webhook secrets do not leak into server/proxy access logs.

2. **Admin `/api/*` endpoints exposed unauthenticated when External API v1 is enabled** ([backend/main.py:114-1133](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L114-L1133), [backend/external_api.py:44-62](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py#L44-L62), [backend/queries.py:720](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/queries.py#L720))
   - Setting `STOK_HOST=0.0.0.0` (recommended in `enable_hint`) exposes all `/api/*` routes on the network without authentication: anyone on the LAN/network can call `POST /api/api-keys` to mint API keys, `GET/PUT /api/settings` to read/overwrite `.env`, `GET /api/pos/registers` to read plaintext `webhook_token` values, or `/api/ksef/offline-cert/*`.
   - **Fix:** Restrict `/api/*` (or require a separate admin token/session when `not is_local_host(cfg.host)` or `cfg.external_api_enabled` is true) via a FastAPI dependency on the `api` router checking `is_local_host(request.client.host)` unless an admin auth header is verified.

3. **Unhandled `ValueError` -> HTTP 500 on `POST /api/v1/pos/receipt` (and `/api/vat/*`)**
   - [backend/external_api.py:266](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py#L266): `pos_connector.ingest_webhook_receipt` raises `ValueError` when no line item matches ([backend/pos_connector.py:359](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py#L359)) and `db.create_sale` raises `ValueError` on non-ISO `sold_at` ([backend/db.py:1794](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py#L1794); `PosWebhookReceiptIn.sold_at` at [backend/schemas.py:237](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/schemas.py#L237) lacks `SaleCreate`'s validator). Unlike [backend/main.py:484-487](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L484-L487), `v1_pos_receipt` does not catch `ValueError`, returning 500.
   - [backend/vat_whitelist.py:43](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/vat_whitelist.py#L43): `date.fromisoformat(...)` raises unhandled `ValueError` -> 500 on invalid `date` query param in `/api/vat/nip/{nip}` and `/api/vat/check-account`.
   - **Fix:** Catch `ValueError` -> `db.InputError` in `v1_pos_receipt` and `vat_whitelist._resolve_date`, and add the ISO timestamp validator from `SaleCreate` to `PosWebhookReceiptIn.sold_at`. Also return HTTP 200 instead of 201 in `v1_pos_receipt` when `res.get("duplicate")` is true and call `outbox_worker.wake()` after non-duplicate writes.

4. **KSeF auto-fallback to `offline24` fails on real auth/challenge outages, and `/close` failures risk duplicate queueing**
   - [backend/ksef.py:1406](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1406) checks `res.get("network_error") or int(res.get("status_code") or 0) >= 500 or "błąd połączenia" in ...`.
   - However, `send_invoice_online` calls `self.authenticate_token()` first ([backend/ksef.py:1244](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1244)):
     - `check_challenge()` returns `"Brak połączenia z KSeF ..."` without `network_error: True` ([backend/ksef.py:1018-1024](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1018-L1024)).
     - `authenticate_token()` drops `status_code` from `check_challenge()` ([backend/ksef.py:1071](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1071)) and returns `"Błąd komunikacji z KSeF: ..."` without `network_error: True` on `httpx.HTTPError` ([backend/ksef.py:1138-1139](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1138-L1139)).
     - Real KSeF outages during challenge/auth therefore mark the invoice `error` instead of `offline24`.
   - Furthermore, [backend/ksef.py:1297](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1297) calls `/sessions/online/{session_ref}/close` inside the same `try/except httpx.HTTPError` after the invoice was already accepted (`200/201/202`): a timeout on `/close` returns `network_error: True` and queues an already-submitted invoice as `offline24`.
   - **Fix:** Propagate `network_error: True` and `status_code` through `check_challenge` and `authenticate_token` (and check `"brak połączenia"` / `network_error` in `send_invoice_online`), and wrap `/close` at line 1297 in its own non-fatal `try/except httpx.HTTPError`.

5. **KSeF Type 2 QR SVG is decorative (not ISO 18004 scannable), ECDSA uses DER instead of IEEE P1363, and upload lacks key-pair validation**
   - [backend/ksef.py:506-558](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L506-L558): `_build_qr_svg` draws 3 finder boxes and fills modules directly from `sha256(payload_digest)` instead of encoding `verification_url` / `cert_qr_url` as a real QR matrix with format info and Reed-Solomon ECC. Scanners cannot read the URLs from the SVG.
   - [backend/ksef.py:726-727](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L726-L727): `ec.ECDSA(hashes.SHA256())` emits variable-length ASN.1 DER rather than KSeF 2.0's preferred 64-byte IEEE P1363 `r || s` format (decode via `cryptography.hazmat.primitives.asymmetric.utils.decode_dss_signature` and encode `r.to_bytes(32, "big") + s.to_bytes(32, "big")`).
   - [backend/ksef.py:671-701](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L671-L701): `save_uploaded_offline_certificate` does not verify that `cert.public_key()` matches `private_key.public_key()`, and `DELETE /api/ksef/offline-cert` ([backend/main.py:788-799](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L788-L799)) leaves private key PEM files on disk in `data/certs/`.

6. **KSeF `retry_offline_queue` & `shop.ksef_env` mismatches**
   - [backend/ksef.py:1483](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1483): `if not cfg.ksef_token or not cfg.ksef_nip:` blocks retries even when `shop["nip"]` is set (unlike line 1372 and line 1498's `cfg.ksef_nip or shop.get("nip")`).
   - [backend/ksef.py:1347, 1497](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1347): `cfg.ksef_env` defaults to `"test"`, which is always in `KSEF_BASE_URLS`, making per-shop `shop["ksef_env"]` unreachable.
   - [backend/ksef.py:1332-1353](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L1332-L1353): Allows calling `ksef-send` on `doc_type == "purchase"` invoices and signs QR II using the supplier's NIP with the shop's certificate.

7. **Watch-folder polling race + missing receipt deduplication in `_commit_pos_sales` and TOCTOU in webhook dedup**
   - [backend/pos_connector.py:458-518](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py#L458-L518) + [backend/normalizer.py:1337-1377](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/normalizer.py#L1337-L1377) + [backend/outbox.py:173-175](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/outbox.py#L173-L175): `OutboxWorker` polls `poll_all_watch_folders` every 5s while `POST /api/pos/registers/{id}/poll-folder` can run concurrently without a lock; both can read and commit the same file before `shutil.move`. Worse, `_commit_pos_sales` has no deduplication on `receipt_no`/`fiscal_number`, so re-dropped or concurrently polled POS files duplicate sales and double-deduct stock.
   - [backend/pos_connector.py:372-399](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py#L372-L399) + [backend/db.py:245-260](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/db.py#L245-L260): `ingest_webhook_receipt` performs duplicate `SELECT`s outside `db.transaction(conn)`, and `sales` has no `UNIQUE` index on `(shop_id, register_id, fiscal_number)` or `(shop_id, receipt_no)`. Concurrent webhooks with identical `fiscal_number` can race and insert duplicates.
   - **Fix:** Add a per-register lock (or atomic claim rename to `processing/` before commit) in `poll_register_watch_folder`, skip existing `(shop_id, receipt_no)` / `(shop_id, register_id, fiscal_number)` inside `_commit_pos_sales`, and move `ingest_webhook_receipt`'s dedup check inside `db.transaction(conn)` (with partial unique indexes on `sales`).

---

### 2. Missing behavioral tests & Potato Stack cleanups

- **Code comments check:** 0 comments and 0 docstrings in `backend/`, `tests/`, and `frontend/` (verified via AST/tokenizer scan).
- **Dead / unused code & config:**
  - Unused imports: `DEFAULT_ENV_PATH` in [backend/main.py:13](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L13) and `json` in [backend/pos_connector.py:4](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py#L4).
  - Unused config fields in [backend/config.py:50-52, 60-62](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/config.py#L50-L62): `ksef_api_url` is never read by `KsefClient` ([backend/ksef.py:987](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/ksef.py#L987)); `smtp_host`, `courier_api_key`, `accounting_api_key`, `payment_api_key`, `pos_webhook_secret` are only checked as booleans in [backend/settings_store.py:335-339](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/settings_store.py#L335-L339).
  - Duplicate register-lookup block in [backend/external_api.py:251-265](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py#L251-L265) and [backend/external_api.py:280-294](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py#L280-L294) (extract helper `_resolve_register_id`).
  - Minor contract mismatches:
    - `SCOPE_DEFS` ([backend/external_api.py:15-22](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py#L15-L22)) omits `POST /api/v1/pos/sync-batch`, so the UI endpoint strip in `ustawienia.js` hides it.
    - `test_register_connection` ([backend/pos_connector.py:158](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py#L158)) counts `.xml` files in `watch_folder`, whereas `poll_register_watch_folder` ([backend/pos_connector.py:474](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/pos_connector.py#L474)) only processes `.csv`, `.json`, `.txt`.
    - `authenticate_v1` ([backend/external_api.py:141](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/external_api.py#L141)) opens a `BEGIN IMMEDIATE` write transaction on every `GET` request.
    - `create_startup_backup` failure in [backend/main.py:1178-1181](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/main.py#L1178-L1181) and `OutboxWorker._loop` errors in [backend/outbox.py:165-177](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/outbox.py#L165-L177) are silently swallowed with `pass`.
- **High-value missing behavioral tests:**
  1. `POST /api/pos/registers/{id}/webhook` missing `X-POS-Token` header (must return 401).
  2. `POST /api/v1/pos/receipt` with unmatched SKU / malformed `sold_at` (must return 400, not 500), plus `POST /api/v1/pos/sync-batch` idempotency and cross-shop `register_id` isolation (403).
  3. `KsefClient` outage fallback tested at the HTTP boundary (`auth/challenge` timeout & HTTP 503 via `httpx` mock, plus `/close` timeout after accepted invoice) rather than monkeypatching `send_invoice_online`.
  4. `ksef.retry_offline_queue` end-to-end (partial success, `sent` status + UPO update, shop-NIP-only config).
  5. `POST /api/ksef/offline-cert/upload` (RSA-PSS encrypted key + mismatched key/cert rejection) and `_sign_certificate_qr` RSA-PSS verification.
  6. `poll_register_watch_folder` idempotency when the same receipt batch is dropped twice.

---

### 3. Public-repo privacy & hygiene findings

**Good news from git history & tracked scan:**
- `.env`, `*.db`, `*.pem`, `*.key`, `data/backups/`, and `data/certs/` are in `.gitignore` and have **never** appeared in any commit in git history (`git log --all --full-history` returned empty).
- No local Windows paths (`~\...`, `AppData\...`), real API keys, or personal emails exist in tracked files (all sample supplier/rep emails use `.example`; `tests/test_settings_and_scan.py` only uses dummy test strings like `[UKRYTY_KLUCZ]`).

**Must be addressed before making the repo public:**
1. **Broken link in `README.md` + uncommitted working tree edits:**
   - [README.md:55](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/README.md#L55) links to `[opis_rozwiazania.md](opis_rozwiazania.md)`, **which is currently untracked** (`git status`), and `README.md`, `frontend/css/styles.css`, and `frontend/js/views/ustawienia.js` have uncommitted modifications. Commit `opis_rozwiazania.md` and the modified files (or remove the link) before pushing.
2. **Non-public OpenAI model identifier `gpt-6-luna`:**
   - Hardcoded as default in [.env.example:15](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/.env.example#L15), [backend/config.py:15](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/config.py#L15), [backend/settings_store.py:69](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/backend/settings_store.py#L69), [frontend/js/views/ustawienia.js:16](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/frontend/js/views/ustawienia.js#L16), [frontend/js/views/ustawienia.js:93](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/frontend/js/views/ustawienia.js#L93), and asserted in tests. Public users pasting a real `sk-...` OpenAI key will hit a model-not-found error; replace with a real public model such as `gpt-4o-mini` / `gpt-4.1-mini`.
3. **`.env.example` drift:**
   - [.env.example](file://~/Desktop/ANTIG/Moje_Aplikacje/SKLEP-PANEL/.env.example) still lists `KSEF_TOKEN`, `SMTP_USER`, `SMTP_PASS` (last two unread by `config.py`) and omits `STOK_EXTERNAL_API_ENABLED`, `STOK_KSEF_ENV`, `STOK_KSEF_NIP`, `STOK_KSEF_TOKEN`, and `STOK_KSEF_OFFLINE_*`.
4. **Local-only internal/recruitment files in workspace root:**
   - `AGENTS.md` (mentions internal workspace path `ANTIG/scratch/design/sklep-panel/`) and `materialy_rekrutacyjne.md` (mentions `"Quanta Lynx, etap 2"`) are hidden only via `.git/info/exclude`, not `.gitignore`. Keep them out of any commit/archive and remove `materialy_rekrutacyjne.md` before sharing the folder directly.
   - Note on `README.md`: lines 41-55 (`Gdzie agent się pomylił i jak to wyszło`, `Prezentacja rozwiązania`) read as a recruitment evaluation narrative rather than general OSS docs—confirm this is intentional for the public repo. Also `backend/samples.py:71` and `data/samples/ksef_fa3_zakup.xml:12-16` use a real Polish company name/address (`Mlekpol`, `ul. Elewatorska 13, 19-203 Grajewo`) alongside synthetic NIP `7180002345` and `.example` email.
