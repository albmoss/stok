import { h, mount, fmt, toNum } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { store, emit, navigateTo, consumeIntent, isMultiShop, selectedShops } from '../store.js';
import { IMPORT_KIND, IMPORT_FIELDS, EVENT_STATUS, statusBadge as labelStatus } from '../labels.js';
import { badge, statusBadge, pageHeader, emptyState, field, toast, toastError } from '../ui.js';

const ISSUE_META = {
  missing_sku: { label: 'Brak SKU', tone: 'warn', ic: 'alertTriangle' },
  missing_name: { label: 'Brak nazwy', tone: 'crit', ic: 'alertCircle' },
  ambiguous_name: { label: 'Niejasna nazwa', tone: 'warn', ic: 'alertTriangle' },
  missing_category: { label: 'Brak kategorii', tone: 'warn', ic: 'tag' },
  unknown_category: { label: 'Brak kategorii', tone: 'warn', ic: 'tag' },
  missing_price: { label: 'Brak ceny', tone: 'warn', ic: 'alertTriangle' },
  negative_stock: { label: 'Ujemny stan', tone: 'crit', ic: 'alertCircle' },
  invalid_ean: { label: 'Błędny EAN', tone: 'warn', ic: 'alertTriangle' },
  duplicate_sku: { label: 'Duplikat SKU', tone: 'warn', ic: 'alertTriangle' }
};

function normalizeIssue(raw) {
  if (!raw) return { code: 'issue', label: 'Sprawdź', tone: 'warn', ic: 'alertTriangle' };
  const code = typeof raw === 'string' ? raw : (raw.code || raw.type || raw.kind || '');
  const label = typeof raw === 'string' ? (ISSUE_META[raw]?.label || raw) : (raw.label || raw.message || ISSUE_META[code]?.label || code);
  const meta = ISSUE_META[code] || {};
  const tone = (typeof raw === 'object' && raw.tone) || meta.tone || (String(label).toLowerCase().includes('brak nazwy') || String(label).toLowerCase().includes('ujemny') ? 'crit' : 'warn');
  const ic = meta.ic || (tone === 'crit' ? 'alertCircle' : 'alertTriangle');
  return { code, label, tone, ic };
}

const state = {
  preview: null,
  mapping: {},
  mode: 'merge',
  targetShopId: null,
  shopName: '',
  registerId: '',
  saveProfileName: '',
  autoGenerateSku: true,
  rowOverrides: {},
  lastResult: null
};

export default {
  id: 'import',
  label: 'Import',
  icon: 'upload',

  resetState() {
    state.preview = null;
    state.mapping = {};
    state.autoGenerateSku = true;
    state.rowOverrides = {};
    state.lastResult = null;
  },

  async render(root) {
    const intent = consumeIntent('import');
    if (intent) {
      if (intent.shop_id != null) state.targetShopId = Number(intent.shop_id);
      if (intent.mode) state.mode = intent.mode;
    }

    const [samplesRes, regRes, eventsRes, catRes] = await Promise.all([
      api.get('/import/sample-files').catch(() => ({ files: [] })),
      api.get('/pos/registers').catch(() => ({ items: [] })),
      api.get('/events?limit=12').catch(() => ({ stats: { pending: 0, done: 0, failed: 0 }, items: [] })),
      api.get('/categories').catch(() => ({ items: [] }))
    ]);

    const samples = samplesRes?.files || [];
    const registers = regRes?.items || [];
    const shopCategories = (catRes?.items || []).map((c) => c.name).filter(Boolean).sort((a, b) => a.localeCompare(b, 'pl'));
    if (!state.registerId && registers[0]?.id) state.registerId = String(registers[0].id);
    if (!state.targetShopId) state.targetShopId = store.activeShopId;

    const stepperSlot = h('div');
    const previewSlot = h('div');
    const resultSlot = h('div');
    const eventsSlot = h('div');

    function paintStepper() {
      const step = state.lastResult ? 3 : state.preview ? 2 : 1;
      const defs = [
        { n: 1, title: 'Wybierz plik lub testowy eksport' },
        { n: 2, title: 'Sprawdź dane i uzupełnij braki' },
        { n: 3, title: 'Zapisz do bazy' }
      ];
      stepperSlot.replaceChildren(
        h(
          'div',
          { class: 'import-steps' },
          defs.map((d) =>
            h(
              'div',
              { class: ['import-step', step === d.n && 'is-active', step > d.n && 'is-done'] },
              h('span', { class: 'import-step-num' }, step > d.n ? icon('check', 13) : String(d.n)),
              h('span', { class: 'import-step-title' }, d.title)
            )
          )
        )
      );
    }

    async function loadEvents() {
      try {
        const ev = await api.get('/events?limit=12');
        paintEvents(ev);
      } catch {}
    }

    function paintEvents(ev) {
      const stats = ev?.stats || { pending: 0, done: 0, failed: 0 };
      const items = ev?.items || [];
      eventsSlot.replaceChildren(
        h(
          'section',
          { class: 'surface' },
          h(
            'div',
            { class: 'section-head', style: { marginBottom: '12px' } },
            h('h2', { class: 'section-title' }, icon('activity', 17), 'Kolejka zdarzeń (SQLite Outbox)'),
            h(
              'div',
              { class: 'chip-group' },
              badge(`W kolejce: ${stats.pending ?? 0}`, Number(stats.pending) > 0 ? 'warn' : 'neutral'),
              badge(`Gotowe: ${stats.done ?? 0}`, 'ok'),
              Number(stats.failed) > 0 && badge(`Błędy: ${stats.failed}`, 'crit'),
              h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: loadEvents }, icon('refresh', 13), 'Odśwież')
            )
          ),
          items.length
            ? h(
                'div',
                { class: 'events-list' },
                items.map((e) => {
                  const st = labelStatus(EVENT_STATUS, e.status);
                  return h(
                    'div',
                    { class: 'event-row' },
                    h(
                      'div',
                      { class: 'event-main' },
                      badge(st.label, st.tone),
                      badge(e.event_type, 'neutral'),
                      h('span', { class: 'event-summary' }, e.summary || '')
                    ),
                    h('span', { class: 'event-time' }, fmt.dateTime(e.processed_at || e.created_at))
                  );
                })
              )
            : emptyState('Brak zdarzeń w kolejce')
        )
      );
    }

    async function previewSample(key) {
      previewSlot.replaceChildren(h('div', { class: 'surface' }, h('div', { class: 'loading-state' }, h('div', { class: 'spinner' }), h('span', null, 'Analiza pliku...'))));
      try {
        const res = await api.post('/import/preview-sample', { key });
        setPreview(res);
      } catch (err) {
        previewSlot.replaceChildren();
        toastError(err);
      }
    }

    async function previewFile(file) {
      if (!file) return;
      previewSlot.replaceChildren(h('div', { class: 'surface' }, h('div', { class: 'loading-state' }, h('div', { class: 'spinner' }), h('span', null, `Analiza ${file.name}...`))));
      try {
        const fd = new FormData();
        fd.append('file', file);
        const res = await api.post('/import/preview', fd);
        setPreview(res);
      } catch (err) {
        previewSlot.replaceChildren();
        toastError(err);
      }
    }

    function initOverridesFromPreview(data) {
      const overrides = {};
      const items = Array.isArray(data?.review_items) ? data.review_items : [];
      for (const item of items) {
        const idx = item.row_index ?? item.index;
        if (idx == null) continue;
        const rawName = item.raw_name ?? item.name ?? '';
        const catInit = item.category && item.category !== 'Bez kategorii' ? String(item.category) : '';
        const priceInit = item.sell_price != null && item.sell_price !== '' && Number(item.sell_price) > 0 ? String(item.sell_price) : '';
        const stockInit = item.stock_qty != null && item.stock_qty !== '' ? String(item.stock_qty) : '';
        overrides[String(idx)] = {
          row_index: Number(idx),
          skip: Boolean(item.skip),
          sku: item.sku != null ? String(item.sku) : '',
          name: String(rawName),
          category: catInit,
          sell_price: priceInit,
          stock_qty: stockInit,
          dirty: {}
        };
      }
      state.rowOverrides = overrides;
      state.autoGenerateSku = true;
    }

    function setPreview(data) {
      state.preview = data;
      state.mapping = { ...(data?.suggested_mapping || {}) };
      initOverridesFromPreview(data);
      state.lastResult = null;
      resultSlot.replaceChildren();
      paintStepper();
      paintPreview();
    }

    function buildRowOverridesPayload() {
      const out = {};
      for (const [key, ov] of Object.entries(state.rowOverrides)) {
        const clean = {};
        if (ov.skip) {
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
        const wasNewShop = p.import_kind === 'catalog' && state.mode === 'new_shop';
        const res = await api.post('/import/commit', body);
        state.lastResult = res;
        state.preview = null;
        state.rowOverrides = {};
        state.mapping = {};
        if (wasNewShop) {
          state.mode = 'merge';
          state.shopName = '';
        }
        previewSlot.replaceChildren();
        paintStepper();
        paintResult();
        emit(wasNewShop ? 'shop-switched' : 'shops-refresh');
        loadEvents();
        toast('Import zakończony', 'ok');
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
          Number(r.skipped_count) > 0 && badge(`Pominięto: ${fmt.num(r.skipped_count)}`, 'warn'),
          Number(r.auto_categorized_count) > 0 && badge(`Auto-kategoryzacja: ${fmt.num(r.auto_categorized_count)}`, 'ok')
        ];
        nextBtn = h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => navigateTo('magazyn') }, 'Otwórz magazyn');
      } else if (r.import_kind === 'pos_sales') {
        metrics = [
          badge(`Paragony: ${fmt.num(r.receipts_imported ?? 0)}`, 'ok'),
          badge(`Dopasowane pozycje: ${fmt.num(r.lines_matched ?? 0)}`, 'accent'),
          badge(`Utarg: ${fmt.money(r.total_pln ?? 0)}`, 'neutral'),
          (r.unmatched_codes || []).length > 0 && badge(`Niedopasowane: ${r.unmatched_codes.length}`, 'warn')
        ];
        nextBtn = h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => navigateTo('sprzedaz') }, 'Otwórz sprzedaż');
      } else {
        metrics = [
          badge(`PZ: ${fmt.num(r.pz_imported ?? 0)}`, 'ok'),
          badge(`WZ: ${fmt.num(r.wz_imported ?? 0)}`, 'accent'),
          badge(`RW: ${fmt.num(r.rw_imported ?? 0)}`, 'neutral'),
          badge(`Pozycje: ${fmt.num(r.lines_matched ?? 0)}`, 'neutral')
        ];
        nextBtn = h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => navigateTo('dostawy') }, 'Otwórz dostawy');
      }

      resultSlot.replaceChildren(
        h(
          'div',
          { class: 'surface', style: { display: 'flex', flexDirection: 'column', gap: '12px' } },
          h(
            'div',
            { class: 'section-head' },
            h('h2', { class: 'section-title' }, icon('check', 17), 'Zapisano do bazy', badge(kind.label, kind.tone)),
            nextBtn
          ),
          h('div', { class: 'chip-group' }, metrics),
          (r.warnings || []).length > 0 && h('div', { class: 'warn-box' }, r.warnings.slice(0, 6).map((w) => h('span', null, w)))
        )
      );
    }

    function buildReviewSection(p) {
      const reviewItems = Array.isArray(p.review_items) ? p.review_items : [];
      if (!reviewItems.length) return null;

      const catListId = 'import-review-categories';
      const hasMissingSku = reviewItems.some((it) =>
        (it.issues || []).some((iss) => {
          const norm = normalizeIssue(iss);
          return norm.code === 'missing_sku' || norm.label.toLowerCase().includes('sku');
        })
      );

      const totalReview = Number(p.review_count ?? reviewItems.length);
      const hasNegStock = reviewItems.some((it) => (it.issues || []).includes('negative_stock'));

      return h(
        'section',
        { class: 'review-panel' },
        h('datalist', { id: catListId }, shopCategories.map((c) => h('option', { value: c }))),
        h(
          'div',
          { class: 'review-head' },
          h(
            'div',
            { class: 'review-head-left' },
            h('h3', { class: 'section-title', style: { fontSize: '15px' } }, icon('alertTriangle', 16), `Pozycje wymagające decyzji (${fmt.num(totalReview)})`),
            h('span', { class: 'section-meta' }, 'Uzupełnij brakujące dane albo zaznacz Pomiń przed zapisem')
          ),
          h(
            'label',
            { class: 'check-row' },
            h('input', {
              type: 'checkbox',
              class: 'checkbox',
              checked: state.autoGenerateSku,
              onchange: (e) => {
                state.autoGenerateSku = e.target.checked;
                paintPreview();
              }
            }),
            'Generuj brakujące SKU automatycznie'
          )
        ),
        h(
          'div',
          { class: 'table-wrap' },
          h(
            'table',
            { class: 'mini-table review-items-table' },
            h(
              'thead',
              null,
              h(
                'tr',
                null,
                h('th', null, 'Wiersz'),
                h('th', null, 'Problemy'),
                hasMissingSku && !state.autoGenerateSku ? h('th', null, 'SKU') : null,
                h('th', null, 'Nazwa produktu'),
                h('th', null, 'Kategoria'),
                h('th', null, 'Cena sprzedaży (zł)'),
                hasNegStock ? h('th', null, 'Stan') : null,
                h('th', { class: 'col-right' }, 'Pomiń')
              )
            ),
            h(
              'tbody',
              null,
              reviewItems.map((item, i) => {
                const idx = item.row_index ?? item.index ?? (i + 1);
                const key = String(idx);
                const ov = state.rowOverrides[key] || {
                  row_index: Number(idx),
                  skip: false,
                  sku: item.sku || '',
                  name: item.raw_name ?? item.name ?? '',
                  category: item.category && item.category !== 'Bez kategorii' ? item.category : '',
                  sell_price: item.sell_price != null && Number(item.sell_price) > 0 ? String(item.sell_price) : '',
                  stock_qty: item.stock_qty != null ? String(item.stock_qty) : '',
                  dirty: {}
                };
                state.rowOverrides[key] = ov;

                const issues = (item.issues || []).map(normalizeIssue);
                const rowEl = h(
                  'tr',
                  { class: ov.skip ? 'review-row-skipped' : null },
                  h('td', { class: 'num', style: { whiteSpace: 'nowrap', color: 'var(--muted)' } }, `#${idx}`),
                  h(
                    'td',
                    null,
                    h(
                      'div',
                      { class: 'review-issues' },
                      issues.map((iss) => badge(iss.label, iss.tone, iss.ic))
                    )
                  ),
                  hasMissingSku && !state.autoGenerateSku
                    ? h(
                        'td',
                        null,
                        h('input', {
                          type: 'text',
                          class: 'line-input review-input',
                          disabled: ov.skip,
                          placeholder: item.suggested_sku || 'Wpisz SKU',
                          value: ov.sku,
                          oninput: (e) => { ov.sku = e.target.value; ov.dirty.sku = true; }
                        })
                      )
                    : null,
                  h(
                    'td',
                    null,
                    h('input', {
                      type: 'text',
                      class: 'line-input review-input',
                      disabled: ov.skip,
                      placeholder: 'Uzupełnij nazwę',
                      value: ov.name,
                      oninput: (e) => { ov.name = e.target.value; ov.dirty.name = true; }
                    })
                  ),
                  h(
                    'td',
                    null,
                    h('input', {
                      type: 'text',
                      class: 'line-input review-input',
                      list: catListId,
                      disabled: ov.skip,
                      placeholder: item.suggested_category || 'Wybierz lub wpisz kategorię',
                      value: ov.category,
                      oninput: (e) => { ov.category = e.target.value; ov.dirty.category = true; }
                    })
                  ),
                  h(
                    'td',
                    null,
                    h('input', {
                      type: 'number',
                      class: 'line-input review-input',
                      min: '0',
                      step: '0.01',
                      disabled: ov.skip,
                      placeholder: '0.00',
                      value: ov.sell_price,
                      oninput: (e) => { ov.sell_price = e.target.value; ov.dirty.sell_price = true; }
                    })
                  ),
                  hasNegStock
                    ? h(
                        'td',
                        null,
                        h('input', {
                          type: 'number',
                          class: 'line-input review-input',
                          style: { minWidth: '76px' },
                          min: '0',
                          step: '1',
                          disabled: ov.skip,
                          placeholder: '0',
                          value: ov.stock_qty,
                          oninput: (e) => { ov.stock_qty = e.target.value; ov.dirty.stock_qty = true; }
                        })
                      )
                    : null,
                  h(
                    'td',
                    { class: 'col-right' },
                    h('input', {
                      type: 'checkbox',
                      class: 'checkbox',
                      checked: ov.skip,
                      'aria-label': `Pomiń wiersz ${idx}`,
                      onchange: (e) => {
                        ov.skip = e.target.checked;
                        rowEl.classList.toggle('review-row-skipped', ov.skip);
                        for (const inp of rowEl.querySelectorAll('.review-input')) inp.disabled = ov.skip;
                      }
                    })
                  )
                );
                return rowEl;
              })
            )
          )
        )
      );
    }

    function paintPreview() {
      const p = state.preview;
      if (!p) {
        previewSlot.replaceChildren();
        return;
      }
      const kind = labelStatus(IMPORT_KIND, p.import_kind);
      const headers = p.headers || [];
      const rows = p.normalized_rows || p.sample_rows || [];
      const warnings = p.warnings || [];
      const PREVIEW_COL_LABELS = {
        sku: 'SKU',
        ean: 'EAN',
        plu: 'PLU',
        name: 'Nazwa',
        brand: 'Marka',
        manufacturer: 'Producent',
        variant_size: 'Wariant',
        pack_size: 'Opak.',
        category: 'Kategoria',
        subcategory: 'Podkategoria',
        unit: 'Jm',
        stock_qty: 'Stan',
        min_stock: 'Min.',
        purchase_price: 'Zakup',
        sell_price: 'Sprzedaż',
        vat_rate: 'VAT %',
        supplier_name: 'Dostawca',
        receipt_no: 'Nr paragonu',
        sold_at: 'Data',
        register_code: 'Kasa',
        payment_method: 'Płatność',
        qty: 'Ilość',
        unit_price: 'Cena',
        doc_type: 'Typ',
        doc_number: 'Nr dokumentu',
        counterparty: 'Kontrahent',
        issue_date: 'Data wyst.',
        total_gross: 'Brutto'
      };
      const HIDDEN_PREVIEW_COLS = new Set(['sku_generated', 'row_index', 'line_index', 'raw_row']);
      const cols = rows.length
        ? Object.keys(rows[0]).filter((k) => !HIDDEN_PREVIEW_COLS.has(k)).slice(0, 8)
        : [];
      const autoCatCount = Number(p.auto_categorized_count) || 0;
      const verifiedLlmCount = Number(p.verified_llm_count) || 0;
      const autoCats = rows.map((r) => r.category).filter((c) => c && c !== 'Inne' && c !== 'Bez kategorii');
      const uniqueCats = [...new Set(autoCats)].slice(0, 8);
      const reviewSection = p.import_kind === 'catalog' ? buildReviewSection(p) : null;

      const autoCatBanner = p.import_kind === 'catalog'
        ? h(
            'div',
            { class: 'autocat-banner' },
            h(
              'div',
              { class: 'autocat-banner-main' },
              icon('wand', 16),
              h(
                'div',
                null,
                h('strong', null, autoCatCount > 0 ? `Auto-kategoryzacja rozpoznała ${fmt.num(autoCatCount)} produktów bez kategorii` : 'Kategorie zostały sprawdzone'),
                h(
                  'div',
                  { class: 'line-row-sub' },
                  verifiedLlmCount > 0
                    ? `Reguły i słownik + ${fmt.num(verifiedLlmCount)} zweryfikowanych przez model`
                    : 'Dopasowanie regułami i słownikiem przed zapisem do kartoteki'
                )
              )
            ),
            uniqueCats.length > 0 && h('div', { class: 'chip-group' }, uniqueCats.map((c) => badge(c, 'neutral')))
          )
        : null;

      const mappingSection = p.import_kind === 'catalog' && headers.length > 0
        ? h(
            'div',
            { class: 'section' },
            h('h3', { class: 'section-title', style: { fontSize: '14.5px' } }, 'Mapowanie kolumn'),
            h(
              'div',
              { class: 'mapping-grid' },
              IMPORT_FIELDS.map((f) =>
                h(
                  'div',
                  { class: 'mapping-row' },
                  h('span', { class: 'mapping-label' }, `${f.label}${f.required ? ' *' : ''}`),
                  h(
                    'select',
                    {
                      class: 'select',
                      style: { minHeight: '32px', padding: '4px 10px', fontSize: '12.5px' },
                      onchange: (e) => {
                        if (e.target.value) state.mapping[f.key] = e.target.value;
                        else delete state.mapping[f.key];
                      }
                    },
                    h('option', { value: '' }, 'Pomiń'),
                    headers.map((col) => h('option', { value: col, selected: state.mapping[f.key] === col }, col))
                  )
                )
              )
            )
          )
        : null;

      const multiShopSelect = isMultiShop() && state.mode !== 'new_shop'
        ? field(
            'Sklep docelowy',
            h(
              'select',
              { class: 'select', onchange: (e) => { state.targetShopId = Number(e.target.value); } },
              selectedShops().map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(state.targetShopId) }, s.name))
            )
          )
        : null;

      const optionsRow = p.import_kind === 'catalog'
        ? h(
            'div',
            { class: 'form-grid-3' },
            field(
              'Tryb zapisu',
              h(
                'select',
                {
                  class: 'select',
                  onchange: (e) => {
                    state.mode = e.target.value;
                    paintPreview();
                  }
                },
                h('option', { value: 'merge', selected: state.mode === 'merge' }, 'Scal ze sklepem'),
                h('option', { value: 'new_shop', selected: state.mode === 'new_shop' }, 'Utwórz nowy sklep')
              )
            ),
            state.mode === 'new_shop'
              ? field('Nazwa nowego sklepu', h('input', { type: 'text', class: 'input', placeholder: 'np. Sklep Osiedlowy', value: state.shopName, oninput: (e) => { state.shopName = e.target.value; } }))
              : (multiShopSelect || field('Zapisz profil mapowania', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalna nazwa profilu', value: state.saveProfileName, oninput: (e) => { state.saveProfileName = e.target.value; } }))),
            h('div', { style: { display: 'flex', alignItems: 'flex-end', justifyContent: 'flex-end', gap: '8px' } },
              h('button', { type: 'button', class: 'btn', onclick: () => { state.preview = null; state.rowOverrides = {}; state.mapping = {}; paintStepper(); paintPreview(); } }, 'Anuluj'),
              h('button', { type: 'button', class: 'btn btn-primary', onclick: commitImport }, icon('check', 15), 'Zapisz do bazy')
            )
          )
        : h(
            'div',
            { class: 'form-grid' },
            p.import_kind === 'pos_sales'
              ? field(
                  'Kasa POS',
                  h(
                    'select',
                    { class: 'select', onchange: (e) => { state.registerId = e.target.value; } },
                    h('option', { value: '' }, 'Domyślna kasa'),
                    registers.map((r) => h('option', { value: String(r.id), selected: String(r.id) === String(state.registerId) }, `${r.name} (${r.code})`))
                  )
                )
              : (multiShopSelect || h('div')),
            h('div', { style: { display: 'flex', alignItems: 'flex-end', justifyContent: 'flex-end', gap: '8px' } },
              h('button', { type: 'button', class: 'btn', onclick: () => { state.preview = null; state.rowOverrides = {}; state.mapping = {}; paintStepper(); paintPreview(); } }, 'Anuluj'),
              h('button', { type: 'button', class: 'btn btn-primary', onclick: commitImport }, icon('check', 15), 'Zapisz do bazy')
            )
          );

      previewSlot.replaceChildren(
        h(
          'section',
          { class: 'surface', style: { display: 'flex', flexDirection: 'column', gap: '16px' } },
          h(
            'div',
            { class: 'section-head' },
            h('h2', { class: 'section-title' }, icon('file', 17), p.filename || 'Podgląd pliku'),
            h(
              'div',
              { class: 'chip-group' },
              badge(kind.label, kind.tone),
              p.detected_system && badge(p.detected_system, 'neutral'),
              p.detected_format && badge(String(p.detected_format).toUpperCase(), 'neutral'),
              p.detected_encoding && badge(p.detected_encoding, 'neutral'),
              p.detected_delimiter && badge(`Sep: ${p.detected_delimiter}`, 'neutral'),
              badge(`${fmt.num(p.row_count ?? rows.length)} wierszy`, 'accent'),
              Array.isArray(p.review_items) && p.review_items.length > 0 && statusBadge('low', `${p.review_items.length} do decyzji`)
            )
          ),
          autoCatBanner,
          reviewSection,
          warnings.length > 0 && h('div', { class: 'warn-box' }, warnings.slice(0, 6).map((w) => h('span', null, w))),
          mappingSection,
          rows.length > 0 &&
            h(
              'div',
              { class: 'table-wrap' },
              h(
                'table',
                { class: 'mini-table' },
                h('thead', null, h('tr', null, cols.map((c) => h('th', null, PREVIEW_COL_LABELS[c] || c)))),
                h(
                  'tbody',
                  null,
                  rows.slice(0, 8).map((r) =>
                    h(
                      'tr',
                      null,
                      cols.map((c) => {
                        const val = r[c];
                        const text = val == null || val === ''
                          ? '-'
                          : typeof val === 'boolean'
                            ? (val ? 'Tak' : 'Nie')
                            : String(val);
                        return h('td', null, text);
                      })
                    )
                  )
                )
              )
            ),
          optionsRow
        )
      );
    }

    const fileInput = h('input', {
      type: 'file',
      accept: '.csv,.json,.epp,.xml,.txt',
      hidden: true,
      onchange: (e) => {
        const f = e.target.files?.[0];
        if (f) previewFile(f);
        e.target.value = '';
      }
    });

    const dropzone = h(
      'div',
      {
        class: 'dropzone',
        tabindex: '0',
        role: 'button',
        onclick: () => fileInput.click(),
        onkeydown: (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            fileInput.click();
          }
        },
        ondragover: (e) => {
          e.preventDefault();
          dropzone.classList.add('is-drag');
        },
        ondragleave: () => dropzone.classList.remove('is-drag'),
        ondrop: (e) => {
          e.preventDefault();
          dropzone.classList.remove('is-drag');
          const f = e.dataTransfer?.files?.[0];
          if (f) previewFile(f);
        }
      },
      icon('upload', 24),
      h('div', { class: 'dropzone-title' }, 'Upuść plik CSV, JSON, EPP lub XML'),
      h('div', { class: 'dropzone-sub' }, 'PC-Market, Subiekt GT/Nexo, BaseLinker, paragony POS, JPK_MAG'),
      fileInput
    );

    const samplePills = samples.length
      ? h(
          'div',
          { class: 'section' },
          h('div', { class: 'section-head' }, h('h2', { class: 'section-title' }, 'Przykładowe pliki testowe')),
          h(
            'div',
            { class: 'sample-pills' },
            samples.map((s) =>
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn',
                  title: s.description || s.filename,
                  onclick: () => previewSample(s.key)
                },
                icon('file', 14),
                s.label || s.filename
              )
            )
          )
        )
      : null;

    const head = pageHeader({
      iconName: 'upload',
      tone: 'neutral',
      title: 'Import danych',
      extra: h('div', { class: 'page-subtitle' }, 'Kartoteki, paragony z kas POS i dokumenty magazynowe JPK_MAG')
    });

    paintStepper();
    paintPreview();
    paintResult();
    paintEvents(eventsRes);

    mount(root, head, stepperSlot, samplePills, dropzone, previewSlot, resultSlot, eventsSlot);
  }
};
