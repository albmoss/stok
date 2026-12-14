import { h, mount, fmt, isoDate, addDays, round2, toNum } from './dom.js';
import { icon } from './icons.js';
import { api, qs } from './api.js';
import { store, emit, navigateTo, isMultiShop, selectedShops } from './store.js';
import { PAYMENT, INVOICE_TYPE, POS_MODEL_PRESETS, POS_PROTOCOL_PRESETS } from './labels.js';
import { badge, field, openModal, confirmDialog, toast, toastError, productSearchPicker } from './ui.js';

function matchSupplierId(suppliers, prefill) {
  if (!prefill || !Array.isArray(suppliers) || !suppliers.length) return '';
  if (prefill.supplier_id != null) {
    const byId = suppliers.find((s) => String(s.id) === String(prefill.supplier_id));
    if (byId) return String(byId.id);
  }
  const cleanNip = String(prefill.counterparty_nip || '').replace(/\D+/g, '');
  if (cleanNip) {
    const byNip = suppliers.find((s) => String(s.nip || '').replace(/\D+/g, '') === cleanNip);
    if (byNip) return String(byNip.id);
  }
  const party = String(prefill.counterparty || '').trim().toLowerCase();
  if (party) {
    const byName = suppliers.find((s) => {
      const n = String(s.name || '').trim().toLowerCase();
      return n && (n === party || n.includes(party) || party.includes(n));
    });
    if (byName) return String(byName.id);
  }
  return '';
}

function scanPrefillBanner(prefill, unmatchedNames = []) {
  if (!prefill) return null;
  const label = prefill.doc_number
    ? `Wczytano ze skanu: ${prefill.doc_number}`
    : 'Wczytano ze skanu dokumentu';
  return h(
    'div',
    { class: 'scan-prefill-wrap' },
    h(
      'div',
      { class: 'summary-strip' },
      h('span', { style: { display: 'inline-flex', alignItems: 'center', gap: '8px', fontWeight: '600' } }, icon('camera', 15), label),
      badge('Zweryfikuj przed zapisem', 'accent')
    ),
    unmatchedNames.length > 0 &&
      h(
        'div',
        { class: 'warn-box' },
        h('span', null, `Niedopasowane pozycje z kartoteki (${unmatchedNames.length}): ${unmatchedNames.slice(0, 5).join(', ')}${unmatchedNames.length > 5 ? '...' : ''}`)
      )
  );
}

function scanTriggerButton(defaultKind, targetForm, getClose) {
  return h(
    'button',
    {
      type: 'button',
      class: 'btn btn-soft btn-sm',
      onclick: () => {
        getClose()?.();
        openScanDocumentModal({ defaultKind, targetForm });
      }
    },
    icon('camera', 14),
    'Wczytaj ze zdjęcia'
  );
}

function formatBytes(bytes) {
  const n = Number(bytes) || 0;
  if (n >= 1024 * 1024) return `${(n / (1024 * 1024)).toFixed(1)} MB`;
  if (n >= 1024) return `${Math.round(n / 1024)} KB`;
  return `${n} B`;
}

function scanDocLabel(ext) {
  if (!ext) return 'Dokument';
  if (ext.doc_kind === 'invoice') {
    const info = INVOICE_TYPE[ext.doc_type];
    return info ? `Faktura ${info.label}` : 'Faktura';
  }
  if (ext.doc_kind === 'receipt') return 'Paragon / sprzedaż';
  if (ext.doc_kind === 'order') return 'Zamówienie / dostawa';
  return 'Dokument';
}

export function openScanDocumentModal({ defaultKind = 'auto', onApply = null, targetForm = null } = {}) {
  const DOC_KINDS = [
    { id: 'auto', label: 'Automatycznie' },
    { id: 'invoice', label: 'Faktura (FZ/FS)' },
    { id: 'receipt', label: 'Paragon / sprzedaż' },
    { id: 'order', label: 'Zamówienie / dostawa' }
  ];

  const state = {
    docKind: DOC_KINDS.some((k) => k.id === defaultKind) ? defaultKind : 'auto',
    file: null,
    previewUrl: null,
    busy: false,
    result: null,
    error: null,
    settings: null
  };

  const statusSlot = h('div');
  const kindsWrap = h('div', { class: 'chip-group' });
  const dropSlot = h('div');
  const actionsSlot = h('div');
  const resultSlot = h('div');
  const footerSlot = h('div', { class: 'modal-foot-right' });

  function paintModeNotice() {
    const s = state.settings;
    if (!s) {
      statusSlot.replaceChildren();
      return;
    }
    const keyless = Boolean(s.keyless_mode) || !s.active_provider || s.active_provider === 'none';
    if (keyless) {
      if (state.result?.requires_api_key) {
        statusSlot.replaceChildren();
        return;
      }
      mount(
        statusSlot,
        h(
          'div',
          { class: 'scan-mode-strip' },
          h(
            'div',
            { class: 'chip-group' },
            badge('Tryb lokalny (bez klucza)', 'ok', 'key'),
            h('span', { class: 'line-row-sub' }, 'Odczyt prawdziwych zdjęć wymaga klucza API. Symulacja działa bez klucza.')
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-ghost btn-sm',
              onclick: () => {
                close();
                navigateTo('ustawienia');
              }
            },
            icon('settings', 13),
            'Ustawienia'
          )
        )
      );
      return;
    }
    const provLabels = { gemini: 'Gemini', anthropic: 'Anthropic', openai: 'OpenAI', custom: 'Własny' };
    const provName = provLabels[s.active_provider] || s.active_provider;
    mount(
      statusSlot,
      h(
        'div',
        { class: 'scan-mode-strip' },
        h(
          'div',
          { class: 'chip-group' },
          badge(`Vision: ${provName}`, 'accent', 'zap'),
          s.active_model && badge(s.active_model, 'neutral')
        ),
        h('span', { class: 'line-row-sub' }, 'Gotowe do odczytu zdjęć i PDF')
      )
    );
  }

  function revokePreview() {
    if (state.previewUrl) {
      URL.revokeObjectURL(state.previewUrl);
      state.previewUrl = null;
    }
  }

  function setFile(file) {
    revokePreview();
    state.file = file || null;
    state.error = null;
    state.result = null;
    if (file && file.type && file.type.startsWith('image/')) {
      state.previewUrl = URL.createObjectURL(file);
    }
    paintDropzone();
    paintActions();
    paintResult();
  }

  const fileInput = h('input', {
    type: 'file',
    accept: 'image/*,.pdf',
    hidden: true,
    onchange: (e) => {
      const f = e.target.files?.[0];
      if (f) setFile(f);
      e.target.value = '';
    }
  });

  function paintKinds() {
    kindsWrap.replaceChildren(
      ...DOC_KINDS.map((k) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip',
            'aria-pressed': String(state.docKind === k.id),
            onclick: () => {
              state.docKind = k.id;
              paintKinds();
            }
          },
          k.label
        )
      )
    );
  }

  function paintDropzone() {
    if (!state.file) {
      const dz = h(
        'div',
        {
          class: 'dropzone scan-dropzone',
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
            dz.classList.add('is-drag');
          },
          ondragleave: () => dz.classList.remove('is-drag'),
          ondrop: (e) => {
            e.preventDefault();
            dz.classList.remove('is-drag');
            const f = e.dataTransfer?.files?.[0];
            if (f) setFile(f);
          }
        },
        icon('camera', 26),
        h('div', { class: 'dropzone-title' }, 'Upuść zdjęcie lub skan dokumentu'),
        h('div', { class: 'dropzone-sub' }, 'JPG, PNG, WEBP lub PDF · faktura, paragon albo dostawa')
      );
      dropSlot.replaceChildren(dz);
      return;
    }

    dropSlot.replaceChildren(
      h(
        'div',
        { class: 'scan-file-card' },
        state.previewUrl
          ? h('img', { class: 'scan-thumb', src: state.previewUrl, alt: state.file.name })
          : h('div', { class: 'scan-file-icon' }, icon('file', 26)),
        h(
          'div',
          { class: 'scan-file-meta' },
          h('strong', { class: 'scan-file-name' }, state.file.name),
          h('span', { class: 'line-row-sub' }, `${formatBytes(state.file.size)}${state.file.type ? ` · ${state.file.type}` : ''}`)
        ),
        h(
          'div',
          { class: 'chip-group' },
          h('button', { type: 'button', class: 'btn btn-sm', disabled: state.busy, onclick: () => fileInput.click() }, 'Zmień plik'),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-ghost btn-icon',
              disabled: state.busy,
              'aria-label': 'Usuń plik',
              onclick: () => setFile(null)
            },
            icon('x', 14)
          )
        )
      )
    );
  }

  async function runScan() {
    if (!state.file || state.busy) return;
    state.busy = true;
    state.error = null;
    state.result = null;
    paintDropzone();
    paintActions();
    paintResult();
    try {
      const fd = new FormData();
      fd.append('file', state.file);
      fd.append('doc_kind', state.docKind);
      if (store.activeShopId) fd.append('shop_id', String(store.activeShopId));
      const res = await api.post('/documents/scan', fd);
      state.result = res;
    } catch (err) {
      state.error = err?.message || 'Nie udało się odczytać dokumentu';
    } finally {
      state.busy = false;
      paintDropzone();
      paintActions();
      paintResult();
    }
  }

  async function runSampleScan() {
    if (state.busy) return;
    state.busy = true;
    state.error = null;
    state.result = null;
    paintDropzone();
    paintActions();
    paintResult();
    try {
      const sampleKind = state.docKind === 'auto' ? 'invoice' : state.docKind;
      const res = await api.post('/documents/scan-sample', {
        doc_kind: sampleKind,
        shop_id: store.activeShopId || undefined
      });
      state.result = res;
    } catch (err) {
      state.error = err?.message || 'Nie udało się uruchomić symulacji skanu';
    } finally {
      state.busy = false;
      paintDropzone();
      paintActions();
      paintResult();
    }
  }

  function openTargetForm(ext, forceTarget = null) {
    close();
    if (onApply) {
      onApply(ext, state.result);
      return;
    }
    if (forceTarget === 'pz') {
      openReceiptModal({ prefill: ext });
      return;
    }
    if (targetForm === 'pz' && (ext.doc_kind === 'order' || ext.doc_kind === 'invoice')) {
      openReceiptModal({ prefill: ext });
      return;
    }
    if (ext.doc_kind === 'receipt') {
      openSaleModal({ prefill: ext });
    } else if (ext.doc_kind === 'order') {
      openOrderModal({ prefill: ext });
    } else {
      openInvoiceModal({ prefill: ext });
    }
  }

  function paintActions() {
    actionsSlot.replaceChildren(
      h(
        'div',
        { class: 'scan-actions-row' },
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-primary',
            disabled: state.busy || !state.file,
            onclick: runScan
          },
          icon('camera', 15),
          state.busy ? 'Odczytywanie...' : 'Odczytaj dokument'
        ),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-soft',
            disabled: state.busy,
            onclick: runSampleScan
          },
          icon('wand', 14),
          'Przykładowy skan (symulacja)'
        )
      )
    );
  }

  function confidenceBadge(item) {
    if (!item.product_id) return badge('Pozycja ręczna', 'neutral');
    const raw = Number(item.match_confidence ?? 0);
    const pct = Math.round(raw <= 1 ? raw * 100 : raw);
    if (pct >= 85) return badge(`Dopasowano ${pct}%`, 'ok');
    if (pct >= 50) return badge(`Sprawdź ${pct}%`, 'warn');
    return badge(`${pct}%`, 'neutral');
  }

  function paintFooter() {
    const ext = state.result?.extracted;
    if (!ext) {
      footerSlot.replaceChildren(
        h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Zamknij')
      );
      return;
    }
    const showPzAlt = !onApply && targetForm !== 'pz' && (ext.doc_kind === 'order' || (ext.doc_kind === 'invoice' && ext.doc_type === 'purchase'));
    mount(
      footerSlot,
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Zamknij'),
      showPzAlt &&
        h(
          'button',
          { type: 'button', class: 'btn btn-soft', onclick: () => openTargetForm(ext, 'pz') },
          icon('inbox', 14),
          'Otwórz jako PZ'
        ),
      h(
        'button',
        { type: 'button', class: 'btn btn-primary', onclick: () => openTargetForm(ext) },
        icon('check', 14),
        'Otwórz w formularzu do zatwierdzenia'
      )
    );
  }

  function paintResult() {
    paintFooter();
    paintModeNotice();
    if (state.busy) {
      resultSlot.replaceChildren(
        h('div', { class: 'loading-state', style: { padding: '22px' } }, h('div', { class: 'spinner' }), h('span', null, 'Odczytywanie pozycji z dokumentu...'))
      );
      return;
    }
    if (state.error) {
      resultSlot.replaceChildren(h('div', { class: 'warn-box' }, h('span', null, state.error)));
      return;
    }
    const res = state.result;
    if (!res) {
      resultSlot.replaceChildren();
      return;
    }
    if (res.requires_api_key) {
      resultSlot.replaceChildren(
        h(
          'div',
          { class: 'scan-keyless-box' },
          h(
            'div',
            { class: 'scan-keyless-head' },
            badge('Tryb lokalny (bez klucza)', 'ok', 'key'),
            res.filename && h('span', { class: 'line-row-sub' }, res.filename)
          ),
          h(
            'p',
            { class: 'scan-keyless-text' },
            res.message || 'Odczyt zdjęć dokumentów wymaga skonfigurowania opcjonalnego klucza API w Ustawieniach. Możesz też przetestować pełny przepływ na przykładowym skanie.'
          ),
          h(
            'div',
            { class: 'chip-group' },
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-primary btn-sm',
                onclick: () => {
                  close();
                  navigateTo('ustawienia');
                }
              },
              icon('settings', 14),
              'Przejdź do Ustawień'
            ),
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-soft btn-sm',
                onclick: runSampleScan
              },
              icon('wand', 14),
              'Wypróbuj symulację'
            )
          )
        )
      );
      return;
    }

    const ext = res.extracted;
    if (!ext) {
      resultSlot.replaceChildren(
        h('div', { class: 'warn-box' }, h('span', null, res.message || 'Nie rozpoznano danych na dokumencie.'))
      );
      return;
    }

    const items = Array.isArray(ext.items) ? ext.items : [];
    const warnings = Array.isArray(ext.warnings) ? ext.warnings : [];
    const metaFields = [
      ext.doc_number && { k: 'Numer', v: ext.doc_number },
      ext.counterparty && { k: 'Kontrahent', v: ext.counterparty },
      ext.counterparty_nip && { k: 'NIP', v: ext.counterparty_nip },
      ext.issue_date && { k: 'Data wystawienia', v: fmt.date(ext.issue_date) },
      ext.due_date && { k: 'Termin płatności', v: fmt.date(ext.due_date) },
      ext.payment_method && { k: 'Płatność', v: PAYMENT[ext.payment_method]?.label || ext.payment_method }
    ].filter(Boolean);

    const modeBadge = res.mode === 'simulation'
      ? badge('Symulacja (dane ze sklepu)', 'warn', 'wand')
      : badge(`Vision: ${res.provider || 'LLM'}${res.model ? ` · ${res.model}` : ''}`, 'accent', 'zap');

    resultSlot.replaceChildren(
      h(
        'div',
        { class: 'scan-result-box' },
        h(
          'div',
          { class: 'scan-result-head' },
          h('div', { class: 'chip-group' }, modeBadge, badge(scanDocLabel(ext), 'neutral')),
          h('span', { class: 'section-meta' }, `${items.length} ${fmt.plural(items.length, 'pozycja', 'pozycje', 'pozycji')}`)
        ),
        metaFields.length > 0 &&
          h(
            'div',
            { class: 'scan-meta-grid' },
            metaFields.map((m) =>
              h(
                'div',
                { class: 'scan-meta-item' },
                h('span', { class: 'scan-meta-label' }, m.k),
                h('strong', { class: 'scan-meta-val' }, m.v)
              )
            )
          ),
        warnings.length > 0 && h('div', { class: 'warn-box' }, warnings.map((w) => h('span', null, w))),
        items.length > 0
          ? h(
              'div',
              { class: 'scan-items-list' },
              items.map((it) =>
                h(
                  'div',
                  { class: 'scan-item-row' },
                  h(
                    'div',
                    { class: 'scan-item-main' },
                    h('div', { class: 'line-row-name' }, it.matched_name || it.raw_name || 'Pozycja'),
                    h(
                      'div',
                      { class: 'line-row-sub' },
                      [
                        it.matched_name && it.raw_name && it.matched_name !== it.raw_name ? `Odczyt: ${it.raw_name}` : null,
                        it.ean ? `EAN: ${it.ean}` : null
                      ].filter(Boolean).join(' · ')
                    )
                  ),
                  h(
                    'div',
                    { class: 'scan-item-nums num' },
                    h('strong', null, `${fmt.num(it.qty)} ${it.unit || 'szt'}`),
                    h('span', { class: 'line-row-sub' }, `${fmt.money(it.unit_price_net)} netto · VAT ${fmt.vat(it.vat_rate)}`)
                  ),
                  confidenceBadge(it)
                )
              )
            )
          : h('div', { class: 'empty-state', style: { padding: '14px' } }, 'Nie wykryto pozycji towarowych')
      )
    );
  }

  paintKinds();
  paintDropzone();
  paintActions();
  paintResult();

  const { close } = openModal({
    title: 'Skanuj zdjęcie dokumentu',
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      fileInput,
      statusSlot,
      field('Rodzaj dokumentu', kindsWrap),
      dropSlot,
      actionsSlot,
      resultSlot
    ),
    footer: footerSlot,
    onClose: revokePreview
  });

  api.get('/settings').then((cfg) => {
    state.settings = cfg;
    paintModeNotice();
  }).catch(() => {});
}

function shopPickerField(selectedId, onChange) {
  if (!isMultiShop()) return null;
  const shops = selectedShops();
  return field(
    'Sklep docelowy',
    h(
      'select',
      { class: 'select', onchange: (e) => onChange(e.target.value ? Number(e.target.value) : store.activeShopId) },
      shops.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(selectedId) }, s.name))
    ),
    true
  );
}

export function openAddHubModal() {
  const actions = [
    {
      title: 'Nowe zamówienie',
      hint: 'Do dostawcy lub z braków',
      ic: 'clipboard',
      tone: 'accent',
      run: () => openOrderModal()
    },
    {
      title: 'Przyjęcie dostawy (PZ)',
      hint: 'Wprowadź towar na magazyn',
      ic: 'inbox',
      tone: 'ok',
      run: () => openReceiptModal()
    },
    {
      title: 'Nowa sprzedaż',
      hint: 'Paragon z kasy',
      ic: 'cart',
      tone: 'accent',
      run: () => openSaleModal()
    },
    {
      title: 'Nowa faktura lub zwrot',
      hint: 'FZ, FS albo FK',
      ic: 'file',
      tone: 'warn',
      run: () => openInvoiceModal()
    },
    {
      title: 'Nowy produkt',
      hint: 'Dodaj towar do kartoteki',
      ic: 'package',
      tone: 'neutral',
      run: () => openProductModal()
    },
    {
      title: 'Dostawca lub przedstawiciel',
      hint: 'Nowa hurtownia lub opiekun',
      ic: 'users',
      tone: 'neutral',
      run: () => openSupplierOrRepModal()
    },
    {
      title: 'Nowa kasa POS',
      hint: 'Podłącz stanowisko kasowe',
      ic: 'monitor',
      tone: 'neutral',
      run: () => openRegisterModal()
    },
    {
      title: 'Importuj plik',
      hint: 'CSV, JSON, EPP, JPK_MAG',
      ic: 'upload',
      tone: 'ok',
      run: () => navigateTo('import')
    },
    {
      title: 'Skanuj zdjęcie dokumentu',
      hint: 'Odczytaj fakturę, paragon lub dostawę ze zdjęcia albo PDF',
      ic: 'camera',
      tone: 'accent',
      wide: true,
      run: () => openScanDocumentModal({ defaultKind: 'auto' })
    }
  ];

  const { close } = openModal({
    title: 'Dodaj',
    body: h(
      'div',
      { class: 'hub-grid' },
      actions.map((a) =>
        h(
          'button',
          {
            type: 'button',
            class: ['hub-tile', a.wide && 'hub-tile-wide'],
            onclick: () => {
              close();
              a.run();
            }
          },
          h('span', { class: ['hub-icon', `tone-${a.tone}`] }, icon(a.ic, 20)),
          h(
            'span',
            { class: 'hub-text' },
            h('span', { class: 'hub-title' }, a.title),
            h('span', { class: 'hub-hint' }, a.hint)
          )
        )
      )
    )
  });
}

export function openReceiveConfirmModal({ title = 'Potwierdź przyjęcie dostawy (PZ)', docNumber = '', supplierName = '', expectedDate = '', items = [], onConfirm }) {
  const rows = (items || []).map((it) => ({
    product_id: it.product_id ?? it.id ?? null,
    name: it.product_name || it.name || it.raw_name || `#${it.product_id || ''}`,
    sku: it.sku || '',
    unit: it.unit || 'szt',
    ordered_qty: Number(it.qty) || 0,
    qty: Number(it.qty) || 0,
    unit_cost: Number(it.unit_cost ?? it.unit_price ?? it.unit_price_net ?? 0)
  }));

  const summaryEl = h('div', { class: 'summary-strip' });
  const listEl = h('div', { class: 'line-items' });
  const confirmBtn = h('button', { type: 'button', class: 'btn btn-primary', onclick: submit }, icon('check', 14), 'Potwierdź przyjęcie na magazyn');

  function renderSummary() {
    const activeRows = rows.filter((r) => toNum(r.qty) > 0);
    const changed = rows.filter((r) => toNum(r.qty) !== r.ordered_qty).length;
    const total = round2(activeRows.reduce((s, r) => s + toNum(r.qty) * toNum(r.unit_cost), 0));
    summaryEl.replaceChildren(
      h(
        'div',
        { class: 'chip-group' },
        h('span', null, `${activeRows.length} z ${rows.length} pozycji`),
        changed > 0 && badge(`Zmieniono ilość: ${changed}`, 'warn')
      ),
      h('strong', { class: 'num', style: { fontSize: '15px' } }, `Razem netto: ${fmt.money(total)}`)
    );
  }

  function renderRows() {
    if (!rows.length) {
      listEl.replaceChildren(h('div', { class: 'empty-state', style: { padding: '16px' } }, 'Brak pozycji na dokumencie. Po potwierdzeniu przyjęcie zostanie zapisane z pozycjami dokumentu.'));
    } else {
      listEl.replaceChildren(
        h(
          'div',
          { class: 'line-head-pz' },
          h('span', null, 'Produkt'),
          h('span', { class: 'col-right' }, 'Zamówiono'),
          h('span', { class: 'col-right' }, 'Dostarczono'),
          h('span', { class: 'col-right' }, 'Cena netto'),
          h('span', { class: 'col-right' }, 'Wartość')
        ),
        ...rows.map((r) => {
          const totalCell = h('div', { class: 'line-total' }, fmt.money(toNum(r.qty) * toNum(r.unit_cost)));
          return h(
            'div',
            { class: 'line-row line-row-pz' },
            h(
              'div',
              { style: { minWidth: '0' } },
              h('div', { class: 'line-row-name' }, r.name),
              r.sku && h('div', { class: 'line-row-sub' }, r.sku)
            ),
            h('span', { class: 'num line-row-sub col-right' }, `${fmt.num(r.ordered_qty)} ${r.unit}`),
            h('input', {
              type: 'number',
              class: 'line-input',
              min: '0',
              step: '1',
              value: String(r.qty),
              'aria-label': `Dostarczona ilość ${r.name}`,
              oninput: (e) => {
                r.qty = Math.max(0, toNum(e.target.value));
                totalCell.textContent = fmt.money(r.qty * toNum(r.unit_cost));
                renderSummary();
              }
            }),
            h('input', {
              type: 'number',
              class: 'line-input',
              min: '0',
              step: '0.01',
              value: String(round2(r.unit_cost)),
              'aria-label': `Cena zakupu ${r.name}`,
              oninput: (e) => {
                r.unit_cost = Math.max(0, toNum(e.target.value));
                totalCell.textContent = fmt.money(toNum(r.qty) * r.unit_cost);
                renderSummary();
              }
            }),
            totalCell
          );
        })
      );
    }
    renderSummary();
  }

  let busy = false;
  async function submit() {
    if (busy) return;
    const valid = rows.filter((r) => r.product_id && toNum(r.qty) > 0);
    if (rows.length > 0 && !valid.length) {
      toast('Ustaw ilość większą od zera dla przynajmniej jednej pozycji', 'crit');
      return;
    }
    busy = true;
    confirmBtn.disabled = true;
    try {
      await onConfirm(
        valid.map((r) => ({
          product_id: Number(r.product_id),
          qty: toNum(r.qty),
          unit_cost: round2(toNum(r.unit_cost))
        }))
      );
      close();
    } catch (err) {
      toastError(err);
      busy = false;
      confirmBtn.disabled = false;
    }
  }

  renderRows();

  const { close } = openModal({
    title,
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      h(
        'div',
        { class: 'summary-strip' },
        h(
          'div',
          null,
          h('strong', null, supplierName || 'Dostawca'),
          h('div', { class: 'line-row-sub' }, [docNumber, expectedDate ? `Termin: ${fmt.date(expectedDate)}` : null].filter(Boolean).join(' · '))
        ),
        badge('Sprawdź dostarczone ilości', 'accent', 'inbox')
      ),
      listEl,
      summaryEl
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      confirmBtn
    )
  });
}

export async function openConfirmOrderReceiveModal(order) {
  let fullOrder = order;
  if (!Array.isArray(order?.items) || !order.items.length) {
    try {
      const res = await api.get('/orders?order_type=supplier&status=sent');
      const found = (res?.items || []).find((o) => o.id === order.id);
      if (found) fullOrder = found;
    } catch {}
  }

  openReceiveConfirmModal({
    title: `Przyjęcie dostawy: ${fullOrder.order_number || ''}`,
    docNumber: fullOrder.order_number || '',
    supplierName: fullOrder.counterparty_name || fullOrder.supplier_name || 'Dostawca',
    expectedDate: fullOrder.expected_date || '',
    items: fullOrder.items || [],
    onConfirm: async (receivedItems) => {
      const payload = { status: 'received' };
      if (receivedItems.length) payload.received_items = receivedItems;
      await api.patch(`/orders/${fullOrder.id}/status`, payload);
      emit('data-changed');
      toast(`Przyjęto dostawę ${fullOrder.order_number || 'PZ'} na magazyn`, 'ok');
    }
  });
}

export function openConfirmInvoiceReceiveModal(invoice) {
  const linkable = (invoice.items || []).filter((it) => it.product_id);
  openReceiveConfirmModal({
    title: `Przyjęcie towaru z faktury ${invoice.doc_number || ''}`,
    docNumber: invoice.doc_number || '',
    supplierName: invoice.counterparty || 'Dostawca',
    expectedDate: invoice.issue_date || '',
    items: linkable.length ? linkable : (invoice.items || []),
    onConfirm: async (receivedItems) => {
      const body = receivedItems.length ? { items: receivedItems } : {};
      const out = await api.post(`/invoices/${invoice.id}/receive-pz`, body);
      emit('data-changed');
      toast(`Utworzono przyjęcie ${out?.receipt?.doc_number || 'PZ'}`, 'ok');
    }
  });
}

function showEmailDraftModal({ orderNumber, subject, body }) {
  const { close } = openModal({
    title: `Zamówienie ${orderNumber}`,
    body: h(
      'div',
      { class: 'view', style: { gap: '12px' } },
      h('div', { class: 'summary-strip' }, h('strong', null, subject || `Zamówienie ${orderNumber}`)),
      h('div', { class: 'email-preview' }, body || '')
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h(
        'button',
        {
          type: 'button',
          class: 'btn btn-soft',
          onclick: async () => {
            try {
              await navigator.clipboard.writeText(`${subject ? `${subject}\n\n` : ''}${body || ''}`);
              toast('Skopiowano treść', 'ok');
            } catch {
              toast('Nie udało się skopiować', 'crit');
            }
          }
        },
        icon('copy', 14),
        'Kopiuj treść'
      ),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: () => close() }, 'Gotowe')
    )
  });
}

export async function openOrderModal({ supplierId = null, orderType = 'supplier', prefillItems = [], fromRefill = false, refillMeta = null, prefill = null } = {}) {
  let suppliers = [];
  try {
    const res = await api.get('/suppliers');
    suppliers = res?.items || [];
  } catch {}

  const matchedSupId = supplierId || matchSupplierId(suppliers, prefill) || suppliers[0]?.id || '';
  const scanRawItems = Array.isArray(prefill?.items) ? prefill.items : [];
  const unmatchedScanNames = scanRawItems.filter((it) => !it.product_id).map((it) => it.raw_name || 'Pozycja');
  const sourceItems = prefillItems.length ? prefillItems : scanRawItems.filter((it) => it.product_id);

  const state = {
    shopId: refillMeta?.shop_id || store.activeShopId,
    orderType: fromRefill ? 'supplier' : orderType,
    supplierId: matchedSupId,
    salesRepId: '',
    counterpartyName: prefill?.counterparty || '',
    expectedDate: prefill?.due_date || prefill?.expected_date || isoDate(addDays(refillMeta?.lead_time_days || 2)),
    notes: prefill?.notes || (prefill?.doc_number ? `Ze skanu: ${prefill.doc_number}` : ''),
    items: sourceItems.map((it) => ({
      product_id: it.product_id ?? it.id,
      name: it.matched_name || it.name || it.product_name || it.raw_name || '',
      sku: it.sku || it.ean || '',
      brand: it.brand || '',
      variant_size: it.variant_size || '',
      pack_size: Number(it.pack_size) || 1,
      unit: it.unit || 'szt',
      qty: Number(it.qty) || Number(it.suggested_order_qty) || Number(it.pack_size) || 1,
      unit_price: Number(it.unit_price ?? it.unit_price_net ?? it.purchase_price ?? 0)
    }))
  };

  function currentSupplier() {
    return suppliers.find((s) => String(s.id) === String(state.supplierId)) || null;
  }

  function syncDefaultRep() {
    const sup = currentSupplier();
    state.salesRepId = sup?.reps?.[0]?.id ? String(sup.reps[0].id) : '';
  }
  syncDefaultRep();

  const linesWrap = h('div', { class: 'line-items' });
  const totalWrap = h('div', { class: 'summary-strip' });
  const headerFields = h('div', { class: 'form-grid' });
  const typeToggle = h('div', { class: 'chip-group' });
  const loadRefillBtn = h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: loadSupplierRefills }, icon('inbox', 14), 'Wczytaj braki dostawcy');
  const picker = productSearchPicker({
    supplierId: state.orderType === 'supplier' ? state.supplierId : null,
    onPick: (p) => {
      const existing = state.items.find((i) => i.product_id === p.id);
      const step = Number(p.pack_size) > 1 ? Number(p.pack_size) : 1;
      if (existing) {
        existing.qty = round2(existing.qty + step);
      } else {
        state.items.push({
          product_id: p.id,
          name: p.name,
          sku: p.sku || '',
          brand: p.brand || '',
          variant_size: p.variant_size || '',
          pack_size: step,
          unit: p.unit || 'szt',
          qty: Number(p.suggested_order_qty) > 0 ? Number(p.suggested_order_qty) : step,
          unit_price: Number(state.orderType === 'customer' ? p.sell_price : p.purchase_price) || 0
        });
      }
      renderLines();
    }
  });

  function calcTotal() {
    return round2(state.items.reduce((sum, i) => sum + toNum(i.qty) * toNum(i.unit_price), 0));
  }

  function renderSummary() {
    const total = calcTotal();
    const sup = currentSupplier();
    const minOrder = Number(refillMeta?.min_order_pln ?? sup?.min_order_pln ?? 0);
    const belowMin = state.orderType === 'supplier' && minOrder > 0 && total < minOrder;
    totalWrap.replaceChildren(
      h('span', null, `${state.items.length} ${fmt.plural(state.items.length, 'pozycja', 'pozycje', 'pozycji')}`),
      h(
        'div',
        { style: { display: 'flex', alignItems: 'center', gap: '10px' } },
        belowMin && badge(`Min. ${fmt.moneyWhole(minOrder)}`, 'warn'),
        h('strong', { class: 'num', style: { fontSize: '15px' } }, `Razem netto: ${fmt.money(total)}`)
      )
    );
  }

  function renderLines() {
    if (!state.items.length) {
      linesWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '20px' } }, h('span', null, 'Dodaj produkty wyszukiwarką lub wczytaj braki')));
    } else {
      linesWrap.replaceChildren(
        ...state.items.map((item, idx) => {
          const step = item.pack_size > 1 ? item.pack_size : 1;
          const totalEl = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_price)));
          const qtyInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: '0.01',
            step: String(step),
            value: String(item.qty),
            title: step > 1 ? `Opakowanie: ${step} ${item.unit}` : 'Ilość',
            oninput: (e) => {
              item.qty = Math.max(0, toNum(e.target.value));
              totalEl.textContent = fmt.money(item.qty * toNum(item.unit_price));
              renderSummary();
            }
          });
          const priceInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: '0',
            step: '0.01',
            value: String(round2(item.unit_price)),
            oninput: (e) => {
              item.unit_price = Math.max(0, toNum(e.target.value));
              totalEl.textContent = fmt.money(toNum(item.qty) * item.unit_price);
              renderSummary();
            }
          });
          return h(
            'div',
            { class: 'line-row' },
            h(
              'div',
              { style: { minWidth: '0' } },
              h('div', { class: 'line-row-name' }, item.name),
              h('div', { class: 'line-row-sub' }, [item.brand, item.variant_size, step > 1 ? `opak. ${step}` : null, item.sku].filter(Boolean).join(' · '))
            ),
            qtyInput,
            priceInput,
            totalEl,
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-ghost btn-icon',
                'aria-label': 'Usuń pozycję',
                onclick: () => {
                  state.items.splice(idx, 1);
                  renderLines();
                }
              },
              icon('x', 14)
            )
          );
        })
      );
    }
    renderSummary();
  }

  async function loadSupplierRefills() {
    if (!state.supplierId) return;
    try {
      const dash = await api.get('/dashboard');
      const refill = (dash?.supplier_refills || []).find((r) => String(r.supplier_id) === String(state.supplierId));
      let items = refill?.items || [];
      if (!items.length) {
        const res = await api.get(`/products${qs({ supplier_id: state.supplierId, stock_filter: 'low', page: 1, page_size: 50 })}`);
        items = (res?.items || []).map((p) => ({
          product_id: p.id,
          name: p.name,
          sku: p.sku,
          brand: p.brand,
          variant_size: p.variant_size,
          pack_size: p.pack_size || 1,
          unit: p.unit || 'szt',
          qty: Number(p.suggested_order_qty) > 0 ? Number(p.suggested_order_qty) : Math.max(1, (Number(p.min_stock) || 1) * 2 - (Number(p.stock_qty) || 0)),
          unit_price: Number(p.purchase_price) || 0
        }));
      }
      if (!items.length) {
        toast('Brak niskich stanów dla tego dostawcy');
        return;
      }
      state.items = items.map((it) => ({
        product_id: it.product_id,
        name: it.name,
        sku: it.sku || '',
        brand: it.brand || '',
        variant_size: it.variant_size || '',
        pack_size: Number(it.pack_size) || 1,
        unit: it.unit || 'szt',
        qty: Number(it.qty) || 1,
        unit_price: Number(it.unit_price) || 0
      }));
      renderLines();
      toast(`Wczytano ${state.items.length} pozycji`, 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  function renderHeaderFields() {
    if (!fromRefill) {
      typeToggle.replaceChildren(
        h('button', { type: 'button', class: 'chip', 'aria-pressed': String(state.orderType === 'supplier'), onclick: () => { state.orderType = 'supplier'; picker.setSupplierId(state.supplierId); renderHeaderFields(); renderSummary(); } }, 'Do dostawcy'),
        h('button', { type: 'button', class: 'chip', 'aria-pressed': String(state.orderType === 'customer'), onclick: () => { state.orderType = 'customer'; picker.setSupplierId(null); renderHeaderFields(); renderSummary(); } }, 'Od klienta')
      );
      loadRefillBtn.hidden = state.orderType !== 'supplier';
    }
    const shopFld = !fromRefill ? shopPickerField(state.shopId, (id) => { state.shopId = id; }) : null;
    if (state.orderType === 'supplier') {
      const sup = currentSupplier();
      const supSelect = h(
        'select',
        {
          class: 'select',
          disabled: fromRefill,
          onchange: (e) => {
            state.supplierId = e.target.value ? Number(e.target.value) : '';
            syncDefaultRep();
            picker.setSupplierId(state.supplierId);
            renderHeaderFields();
            renderSummary();
          }
        },
        suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(state.supplierId) }, s.name))
      );
      const reps = sup?.reps || [];
      const repSelect = h(
        'select',
        {
          class: 'select',
          onchange: (e) => { state.salesRepId = e.target.value; }
        },
        h('option', { value: '' }, 'Brak przedstawiciela'),
        reps.map((r) => h('option', { value: String(r.id), selected: String(r.id) === String(state.salesRepId) }, `${r.full_name}${r.phone ? ` (${r.phone})` : ''}`))
      );
      mount(
        headerFields,
        shopFld,
        field('Dostawca', supSelect),
        field('Przedstawiciel', repSelect),
        field('Data dostawy', h('input', { type: 'date', class: 'input', value: state.expectedDate, onchange: (e) => { state.expectedDate = e.target.value; } })),
        field('Uwagi', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalne uwagi', value: state.notes, oninput: (e) => { state.notes = e.target.value; } }))
      );
    } else {
      mount(
        headerFields,
        shopFld,
        field('Klient', h('input', { type: 'text', class: 'input', placeholder: 'Nazwa klienta lub firmy', value: state.counterpartyName, oninput: (e) => { state.counterpartyName = e.target.value; } })),
        field('Termin realizacji', h('input', { type: 'date', class: 'input', value: state.expectedDate, onchange: (e) => { state.expectedDate = e.target.value; } })),
        field('Uwagi', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalne uwagi', value: state.notes, oninput: (e) => { state.notes = e.target.value; } }), true)
      );
    }
  }

  let busy = false;
  async function submit(status) {
    if (busy) return;
    const validItems = state.items.filter((i) => toNum(i.qty) > 0);
    if (!validItems.length) {
      toast('Dodaj przynajmniej jedną pozycję', 'crit');
      return;
    }
    if (state.orderType === 'customer' && !state.counterpartyName.trim()) {
      toast('Podaj nazwę klienta', 'crit');
      return;
    }
    busy = true;
    try {
      if (fromRefill && state.supplierId) {
        const res = await api.post('/orders/from-refill', {
          shop_id: state.shopId || undefined,
          supplier_id: Number(state.supplierId),
          status,
          items: validItems.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_price: toNum(i.unit_price) }))
        });
        close();
        emit('data-changed');
        toast(status === 'sent' ? 'Wysłano zamówienie' : 'Zapisano szkic', 'ok');
        if (res?.email_body) {
          showEmailDraftModal({
            orderNumber: res?.order?.order_number || '',
            subject: res.email_subject,
            body: res.email_body
          });
        }
      } else {
        await api.post('/orders', {
          shop_id: state.shopId || undefined,
          order_type: state.orderType,
          supplier_id: state.orderType === 'supplier' && state.supplierId ? Number(state.supplierId) : null,
          sales_rep_id: state.orderType === 'supplier' && state.salesRepId ? Number(state.salesRepId) : null,
          counterparty_name: state.orderType === 'customer' ? state.counterpartyName.trim() : undefined,
          expected_date: state.expectedDate || undefined,
          notes: state.notes.trim() || undefined,
          status,
          items: validItems.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_price: toNum(i.unit_price) }))
        });
        close();
        emit('data-changed');
        toast(status === 'sent' ? 'Wysłano zamówienie' : 'Zapisano szkic', 'ok');
      }
    } catch (err) {
      toastError(err);
    } finally {
      busy = false;
    }
  }

  renderHeaderFields();
  renderLines();

  const refillInfo = refillMeta
    ? h(
        'div',
        { class: 'summary-strip' },
        h('div', null, h('strong', null, refillMeta.supplier_name), h('div', { class: 'line-row-sub' }, [refillMeta.rep_name, refillMeta.rep_phone].filter(Boolean).join(' · '))),
        h('div', { class: 'chip-group' }, refillMeta.delivery_days && badge(`${refillMeta.delivery_days}${refillMeta.cutoff_hour ? ` · do ${refillMeta.cutoff_hour}` : ''}`, 'accent'))
      )
    : null;

  let closeModal = null;
  const { close } = openModal({
    title: fromRefill ? `Szkic zamówienia: ${refillMeta?.supplier_name || 'Dostawca'}` : 'Nowe zamówienie',
    headAction: !fromRefill ? scanTriggerButton('order', 'order', () => closeModal) : null,
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      scanPrefillBanner(prefill, unmatchedScanNames),
      !fromRefill && h(
        'div',
        { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '10px', flexWrap: 'wrap' } },
        typeToggle,
        loadRefillBtn
      ),
      refillInfo,
      headerFields,
      picker.el,
      linesWrap,
      totalWrap
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-soft', onclick: () => submit('draft') }, 'Zapisz szkic'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: () => submit('sent') }, icon('send', 14), 'Wyślij zamówienie')
    )
  });
  closeModal = close;
}

export async function openProductSuppliersModal(product, suppliers = null) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }

  let current = product;
  const listWrap = h('div', { class: 'view', style: { gap: '8px' } });
  const addState = {
    supplier_id: '',
    sales_rep_id: '',
    purchase_price: round2(product?.purchase_price || 0),
    lead_time_days: 2,
    is_primary: false
  };

  function linkedList() {
    if (Array.isArray(current?.suppliers) && current.suppliers.length) return current.suppliers;
    if (current?.supplier_id) {
      return [
        {
          supplier_id: current.supplier_id,
          supplier_name: current.supplier_name || 'Dostawca',
          sales_rep_id: current.sales_rep_id || null,
          sales_rep_name: current.sales_rep_name || null,
          purchase_price: current.purchase_price ?? 0,
          lead_time_days: 2,
          is_primary: true
        }
      ];
    }
    return [];
  }

  function renderLinks() {
    const items = linkedList();
    if (!items.length) {
      listWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '16px' } }, 'Brak przypisanych dostawców'));
      return;
    }
    listWrap.replaceChildren(
      ...items.map((link) =>
        h(
          'div',
          { class: 'sup-link-row' },
          h(
            'div',
            { style: { minWidth: '0', flex: '1' } },
            h(
              'div',
              { class: 'exp-title-row' },
              h('strong', null, link.supplier_name || `Dostawca #${link.supplier_id}`),
              link.is_primary && badge('Główny', 'accent')
            ),
            h(
              'div',
              { class: 'line-row-sub' },
              [
                link.sales_rep_name ? `Opiekun: ${link.sales_rep_name}` : null,
                `Zakup: ${fmt.money(link.purchase_price)}`,
                link.lead_time_days ? `Dostawa: ${link.lead_time_days} dni` : null
              ].filter(Boolean).join(' · ')
            )
          ),
          h(
            'div',
            { class: 'exp-right' },
            !link.is_primary &&
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-soft btn-sm',
                  onclick: async () => {
                    try {
                      const res = await api.post(`/products/${current.id}/suppliers`, {
                        supplier_id: link.supplier_id,
                        sales_rep_id: link.sales_rep_id || null,
                        purchase_price: link.purchase_price,
                        lead_time_days: link.lead_time_days || 2,
                        is_primary: true
                      });
                      if (res?.item) current = res.item;
                      renderLinks();
                      emit('data-changed');
                      toast('Ustawiono głównego dostawcę', 'ok');
                    } catch (err) {
                      toastError(err);
                    }
                  }
                },
                'Ustaw główny'
              ),
            !link.is_primary &&
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-ghost btn-icon',
                  'aria-label': 'Usuń dostawcę',
                  onclick: async () => {
                    try {
                      const res = await api.del(`/products/${current.id}/suppliers/${link.supplier_id}`);
                      if (res?.item) current = res.item;
                      renderLinks();
                      emit('data-changed');
                      toast('Usunięto powiązanie dostawcy');
                    } catch (err) {
                      toastError(err);
                    }
                  }
                },
                icon('trash', 14)
              )
          )
        )
      )
    );
  }

  const supSelect = h(
    'select',
    {
      class: 'select',
      onchange: (e) => {
        addState.supplier_id = e.target.value;
        const sup = suppliers.find((s) => String(s.id) === String(addState.supplier_id));
        if (sup?.lead_time_days != null) {
          addState.lead_time_days = sup.lead_time_days;
          leadInput.value = String(sup.lead_time_days);
        }
      }
    },
    h('option', { value: '' }, 'Wybierz dostawcę...'),
    suppliers.map((s) => h('option', { value: String(s.id) }, s.name))
  );
  const priceInput = h('input', {
    type: 'number',
    class: 'input',
    step: '0.01',
    min: '0',
    value: String(addState.purchase_price),
    oninput: (e) => { addState.purchase_price = e.target.value; }
  });
  const leadInput = h('input', {
    type: 'number',
    class: 'input',
    min: '0',
    value: String(addState.lead_time_days),
    oninput: (e) => { addState.lead_time_days = e.target.value; }
  });

  async function addLink() {
    if (!addState.supplier_id) {
      toast('Wybierz dostawcę', 'crit');
      return;
    }
    try {
      const res = await api.post(`/products/${current.id}/suppliers`, {
        supplier_id: Number(addState.supplier_id),
        purchase_price: round2(toNum(addState.purchase_price)),
        lead_time_days: Math.max(0, Math.round(toNum(addState.lead_time_days))),
        is_primary: addState.is_primary
      });
      if (res?.item) current = res.item;
      supSelect.value = '';
      addState.supplier_id = '';
      renderLinks();
      emit('data-changed');
      toast('Dodano dostawcę produktu', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  renderLinks();

  const { close } = openModal({
    title: `Dostawcy: ${product.name}`,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      listWrap,
      h(
        'div',
        { class: 'sup-add-box' },
        h('div', { class: 'field-label', style: { marginBottom: '8px' } }, 'Dodaj lub zaktualizuj dostawcę'),
        h(
          'div',
          { class: 'form-grid-3' },
          field('Dostawca', supSelect),
          field('Cena zakupu netto (zł)', priceInput),
          field('Czas dostawy (dni)', leadInput)
        ),
        h(
          'div',
          { style: { display: 'flex', justifyContent: 'flex-end', marginTop: '10px' } },
          h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: addLink }, icon('plus', 14), 'Przypisz dostawcę')
        )
      )
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn btn-primary', onclick: () => close() }, 'Zamknij')
    )
  });
}

export async function openProductModal(product = null, { categories = [], suppliers = null } = {}) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }

  const isEdit = Boolean(product?.id);
  const f = {
    shop_id: product?.shop_id || store.activeShopId,
    name: product?.name || '',
    brand: product?.brand || '',
    manufacturer: product?.manufacturer || '',
    variant_size: product?.variant_size || '',
    pack_size: product?.pack_size ?? 1,
    sku: product?.sku || '',
    ean: product?.ean || '',
    plu: product?.plu || '',
    category: product?.category || '',
    subcategory: product?.subcategory || '',
    unit: product?.unit || 'szt',
    purchase_price: product?.purchase_price ?? 0,
    sell_price: product?.sell_price ?? 0,
    vat_rate: product?.vat_rate ?? 0.23,
    stock_qty: product?.stock_qty ?? 0,
    min_stock: product?.min_stock ?? 5,
    shelf_life_days: product?.shelf_life_days ?? '',
    supplier_id: product?.supplier_id ?? '',
    sales_rep_id: product?.sales_rep_id ?? ''
  };

  const extraSuppliers = Array.isArray(product?.suppliers)
    ? product.suppliers
        .filter((s) => !s.is_primary && String(s.supplier_id) !== String(f.supplier_id))
        .map((s) => ({
          supplier_id: Number(s.supplier_id),
          supplier_name: s.supplier_name || suppliers.find((x) => x.id === s.supplier_id)?.name || '',
          purchase_price: Number(s.purchase_price ?? f.purchase_price) || 0,
          lead_time_days: Number(s.lead_time_days ?? 2) || 2
        }))
    : [];

  const catListId = 'cat-datalist-modal';
  const vatVal = Number(f.vat_rate) > 1 ? Number(f.vat_rate) / 100 : Number(f.vat_rate);
  const repSelect = h('select', { class: 'select', onchange: (e) => { f.sales_rep_id = e.target.value; } });
  const extraSupWrap = h('div', { class: 'view', style: { gap: '8px' } });

  function fillReps() {
    const sup = suppliers.find((s) => String(s.id) === String(f.supplier_id));
    const reps = sup ? sup.reps || [] : suppliers.flatMap((s) => s.reps || []);
    repSelect.replaceChildren(
      h('option', { value: '' }, 'Brak'),
      ...reps.map((r) => h('option', { value: String(r.id), selected: String(r.id) === String(f.sales_rep_id) }, r.full_name))
    );
  }
  fillReps();

  function renderExtraSuppliers() {
    const addSupSelect = h(
      'select',
      { class: 'select', style: { minHeight: '34px', padding: '4px 10px' } },
      h('option', { value: '' }, 'Dodaj kolejnego dostawcę...'),
      suppliers
        .filter((s) => String(s.id) !== String(f.supplier_id) && !extraSuppliers.some((e) => e.supplier_id === s.id))
        .map((s) => h('option', { value: String(s.id) }, s.name))
    );
    const addPriceInput = h('input', {
      type: 'number',
      class: 'input',
      style: { minHeight: '34px', padding: '4px 10px' },
      step: '0.01',
      min: '0',
      placeholder: 'Cena zakupu',
      value: String(round2(toNum(f.purchase_price)))
    });
    const addLeadInput = h('input', {
      type: 'number',
      class: 'input',
      style: { minHeight: '34px', padding: '4px 10px' },
      min: '0',
      placeholder: 'Dni',
      value: '2'
    });

    mount(
      extraSupWrap,
      h('div', { class: 'field-label' }, 'Dodatkowi dostawcy (opcjonalnie)'),
      extraSuppliers.length > 0 &&
        h(
          'div',
          { class: 'view', style: { gap: '6px' } },
          extraSuppliers.map((es, idx) =>
            h(
              'div',
              { class: 'sup-link-row' },
              h(
                'div',
                { style: { minWidth: '0', flex: '1' } },
                h('strong', null, es.supplier_name || `Dostawca #${es.supplier_id}`),
                h('div', { class: 'line-row-sub' }, `Zakup: ${fmt.money(es.purchase_price)} · Dostawa: ${es.lead_time_days} dni`)
              ),
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-ghost btn-icon',
                  'aria-label': 'Usuń dostawcę',
                  onclick: () => {
                    extraSuppliers.splice(idx, 1);
                    renderExtraSuppliers();
                  }
                },
                icon('x', 14)
              )
            )
          )
        ),
      h(
        'div',
        { class: 'sup-inline-add' },
        addSupSelect,
        addPriceInput,
        addLeadInput,
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-soft btn-sm',
            onclick: () => {
              const sid = Number(addSupSelect.value);
              if (!sid) return;
              const sup = suppliers.find((s) => s.id === sid);
              extraSuppliers.push({
                supplier_id: sid,
                supplier_name: sup?.name || '',
                purchase_price: round2(toNum(addPriceInput.value)),
                lead_time_days: Math.max(0, Math.round(toNum(addLeadInput.value) || sup?.lead_time_days || 2))
              });
              renderExtraSuppliers();
            }
          },
          icon('plus', 13),
          'Dodaj'
        )
      )
    );
  }
  renderExtraSuppliers();

  async function save() {
    if (!f.name.trim()) {
      toast('Podaj nazwę produktu', 'crit');
      return;
    }
    const suppliersPayload = [];
    if (f.supplier_id) {
      const primarySup = suppliers.find((s) => String(s.id) === String(f.supplier_id));
      suppliersPayload.push({
        supplier_id: Number(f.supplier_id),
        sales_rep_id: f.sales_rep_id ? Number(f.sales_rep_id) : null,
        purchase_price: round2(toNum(f.purchase_price)),
        lead_time_days: primarySup?.lead_time_days ?? 2,
        is_primary: true
      });
    }
    for (const es of extraSuppliers) {
      if (String(es.supplier_id) === String(f.supplier_id)) continue;
      suppliersPayload.push({
        supplier_id: es.supplier_id,
        purchase_price: round2(es.purchase_price),
        lead_time_days: es.lead_time_days,
        is_primary: false
      });
    }

    const skuVal = f.sku.trim() || (!isEdit ? `SKU-${Date.now().toString().slice(-6)}` : undefined);
    const payload = {
      shop_id: !isEdit ? f.shop_id || undefined : undefined,
      name: f.name.trim(),
      brand: f.brand.trim(),
      manufacturer: f.manufacturer.trim(),
      variant_size: f.variant_size.trim(),
      pack_size: Math.max(1, Math.round(toNum(f.pack_size) || 1)),
      sku: skuVal,
      ean: f.ean.trim() || null,
      plu: f.plu.trim() || null,
      category: f.category.trim() || 'Bez kategorii',
      subcategory: f.subcategory.trim(),
      unit: f.unit.trim() || 'szt',
      purchase_price: round2(toNum(f.purchase_price)),
      sell_price: round2(toNum(f.sell_price)),
      vat_rate: Number(f.vat_rate) <= 1 ? Math.round(Number(f.vat_rate) * 100) : Number(f.vat_rate),
      stock_qty: round2(toNum(f.stock_qty)),
      min_stock: round2(toNum(f.min_stock)),
      shelf_life_days: f.shelf_life_days === '' ? null : Math.max(1, Math.round(toNum(f.shelf_life_days))),
      supplier_id: f.supplier_id ? Number(f.supplier_id) : null,
      sales_rep_id: f.sales_rep_id ? Number(f.sales_rep_id) : null,
      suppliers: suppliersPayload.length ? suppliersPayload : undefined
    };
    try {
      if (isEdit) await api.put(`/products/${product.id}`, payload);
      else await api.post('/products', payload);
      close();
      emit('data-changed');
      toast(isEdit ? 'Zapisano produkt' : 'Dodano produkt', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  async function remove() {
    const ok = await confirmDialog({
      title: 'Usuń produkt',
      message: `Usunąć "${product.name}" z kartoteki?`,
      confirmLabel: 'Usuń',
      danger: true
    });
    if (!ok) return;
    try {
      await api.del(`/products/${product.id}`);
      close();
      emit('data-changed');
      toast('Usunięto produkt');
    } catch (err) {
      toastError(err);
    }
  }

  const form = h(
    'div',
    { class: 'view', style: { gap: '14px' } },
    h(
      'div',
      { class: 'form-grid' },
      h('datalist', { id: catListId }, categories.map((c) => h('option', { value: c }))),
      !isEdit && shopPickerField(f.shop_id, (id) => { f.shop_id = id; }),
      field('Nazwa produktu', h('input', { type: 'text', class: 'input', value: f.name, oninput: (e) => { f.name = e.target.value; } }), true),
      field('Marka', h('input', { type: 'text', class: 'input', value: f.brand, oninput: (e) => { f.brand = e.target.value; } })),
      field('Producent', h('input', { type: 'text', class: 'input', value: f.manufacturer, oninput: (e) => { f.manufacturer = e.target.value; } })),
      field('Wielkość / wariant', h('input', { type: 'text', class: 'input', placeholder: 'np. 1L, 250g', value: f.variant_size, oninput: (e) => { f.variant_size = e.target.value; } })),
      field('Opakowanie zbiorcze', h('input', { type: 'number', class: 'input', min: '1', value: String(f.pack_size), oninput: (e) => { f.pack_size = e.target.value; } })),
      field('SKU', h('input', { type: 'text', class: 'input', value: f.sku, oninput: (e) => { f.sku = e.target.value; } })),
      field('EAN', h('input', { type: 'text', class: 'input', value: f.ean, oninput: (e) => { f.ean = e.target.value; } })),
      field('Kategoria', h('input', { type: 'text', class: 'input', list: catListId, value: f.category, oninput: (e) => { f.category = e.target.value; } })),
      field('Podkategoria', h('input', { type: 'text', class: 'input', value: f.subcategory, oninput: (e) => { f.subcategory = e.target.value; } })),
      field('Cena zakupu netto (zł)', h('input', { type: 'number', class: 'input', step: '0.01', value: String(f.purchase_price), oninput: (e) => { f.purchase_price = e.target.value; } })),
      field('Cena sprzedaży brutto (zł)', h('input', { type: 'number', class: 'input', step: '0.01', value: String(f.sell_price), oninput: (e) => { f.sell_price = e.target.value; } })),
      field(
        'Stawka VAT',
        h(
          'select',
          { class: 'select', onchange: (e) => { f.vat_rate = Number(e.target.value); } },
          [
            { v: 0.05, l: '5%' },
            { v: 0.08, l: '8%' },
            { v: 0.23, l: '23%' },
            { v: 0, l: '0%' }
          ].map((o) => h('option', { value: String(o.v), selected: Math.abs(vatVal - o.v) < 0.01 }, o.l))
        )
      ),
      field('Jednostka', h('input', { type: 'text', class: 'input', value: f.unit, oninput: (e) => { f.unit = e.target.value; } })),
      field('Stan obecny', h('input', { type: 'number', class: 'input', step: '0.1', value: String(f.stock_qty), oninput: (e) => { f.stock_qty = e.target.value; } })),
      field('Stan minimalny', h('input', { type: 'number', class: 'input', step: '0.1', value: String(f.min_stock), oninput: (e) => { f.min_stock = e.target.value; } })),
      field(
        'Główny dostawca',
        h(
          'select',
          {
            class: 'select',
            onchange: (e) => {
              f.supplier_id = e.target.value;
              f.sales_rep_id = '';
              fillReps();
              renderExtraSuppliers();
            }
          },
          h('option', { value: '' }, 'Brak'),
          suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(f.supplier_id) }, s.name))
        )
      ),
      field('Przedstawiciel', repSelect),
      field('PLU', h('input', { type: 'text', class: 'input', value: f.plu, oninput: (e) => { f.plu = e.target.value; } })),
      field('Termin przydatności (dni)', h('input', { type: 'number', class: 'input', min: '0', value: String(f.shelf_life_days), oninput: (e) => { f.shelf_life_days = e.target.value; } }))
    ),
    extraSupWrap
  );

  const { close } = openModal({
    title: isEdit ? 'Edycja produktu' : 'Nowy produkt',
    wide: true,
    body: form,
    footer: [
      isEdit && h('button', { type: 'button', class: 'btn btn-danger', onclick: remove }, icon('trash', 14), 'Usuń'),
      h(
        'div',
        { class: 'modal-foot-right' },
        h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
        h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, isEdit ? 'Zapisz zmiany' : 'Dodaj produkt')
      )
    ]
  });
}

export function openAutoCategorizeModal() {
  let onlyUncategorized = true;
  const content = h('div', { class: 'view', style: { gap: '14px' } });
  const applyBtn = h('button', { type: 'button', class: 'btn btn-primary', disabled: true, onclick: apply }, icon('wand', 14), 'Zastosuj');

  async function runPreview() {
    applyBtn.disabled = true;
    content.replaceChildren(h('div', { class: 'loading-state', style: { padding: '24px' } }, h('div', { class: 'spinner' }), h('span', null, 'Analiza kartoteki...')));
    try {
      const res = await api.post('/products/auto-categorize', { dry_run: true, only_uncategorized: onlyUncategorized });
      const count = Number(res?.categorized_count) || 0;
      const unchanged = Number(res?.unchanged_count) || 0;
      const methods = res?.method_counts || {};
      const verifiedLlm = Number(res?.verified_llm_count ?? methods.llm_verified ?? 0);
      const breakdown = res?.breakdown || [];
      const samples = res?.samples || [];
      applyBtn.disabled = count === 0;
      mount(
        content,
        h(
          'div',
          { class: 'summary-strip' },
          h('span', null, 'Do przypisania: ', h('strong', { class: 'num' }, fmt.num(count)), ' · Bez zmian: ', h('strong', { class: 'num' }, fmt.num(unchanged))),
          h(
            'div',
            { class: 'chip-group' },
            methods.rules ? badge(`Reguły: ${methods.rules}`, 'accent') : null,
            methods.taxonomy ? badge(`Słownik: ${methods.taxonomy}`, 'ok') : null,
            methods.similarity ? badge(`Podobieństwo: ${methods.similarity}`, 'neutral') : null,
            verifiedLlm > 0 ? badge(`Zweryfikowane: ${verifiedLlm}`, 'accent') : null
          )
        ),
        breakdown.length > 0 && h('div', { class: 'chip-group' }, breakdown.slice(0, 12).map((b) => badge(`${b.category}: ${b.count}`, 'neutral'))),
        samples.length > 0 &&
          h(
            'div',
            { class: 'table-wrap' },
            h(
              'table',
              { class: 'mini-table' },
              h('thead', null, h('tr', null, h('th', null, 'Produkt'), h('th', null, 'Było'), h('th', null, 'Nowa kategoria'), h('th', { class: 'col-right' }, 'Pewność'))),
              h(
                'tbody',
                null,
                samples.slice(0, 14).map((s) =>
                  h(
                    'tr',
                    null,
                    h('td', null, s.name),
                    h('td', { style: { color: 'var(--muted)' } }, s.old_category || 'Brak'),
                    h('td', null, badge(s.new_category, 'accent')),
                    h('td', { class: 'col-right' }, s.confidence != null ? fmt.pct(Number(s.confidence) <= 1 ? Number(s.confidence) * 100 : s.confidence) : '-')
                  )
                )
              )
            )
          )
      );
    } catch (err) {
      content.replaceChildren(h('div', { class: 'error-state', style: { padding: '20px' } }, err?.message || 'Błąd analizy'));
    }
  }

  async function apply() {
    applyBtn.disabled = true;
    try {
      const res = await api.post('/products/auto-categorize', { dry_run: false, only_uncategorized: onlyUncategorized });
      close();
      emit('data-changed');
      toast(`Skategoryzowano ${fmt.num(res?.categorized_count || 0)} produktów`, 'ok');
    } catch (err) {
      applyBtn.disabled = false;
      toastError(err);
    }
  }

  const toggle = h(
    'label',
    { class: 'check-row' },
    h('input', {
      type: 'checkbox',
      class: 'checkbox',
      checked: true,
      onchange: (e) => {
        onlyUncategorized = e.target.checked;
        runPreview();
      }
    }),
    'Tylko produkty bez kategorii'
  );

  const { close } = openModal({
    title: 'Auto-kategoryzacja',
    wide: true,
    body: h('div', { class: 'view', style: { gap: '14px' } }, toggle, content),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      applyBtn
    )
  });

  runPreview();
}

export function openBulkCategoryModal(productIds, categories = [], onDone = null) {
  let category = categories[0] || '';
  let subcategory = '';
  const listId = 'bulk-cat-list';

  async function save() {
    if (!category.trim()) {
      toast('Wybierz kategorię', 'crit');
      return;
    }
    try {
      const res = await api.post('/products/bulk-category', {
        product_ids: productIds,
        category: category.trim(),
        subcategory: subcategory.trim() || undefined
      });
      close();
      onDone?.();
      emit('data-changed');
      toast(`Zaktualizowano ${fmt.num(res?.updated_count ?? productIds.length)} produktów`, 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  const { close } = openModal({
    title: `Przypisz kategorię (${productIds.length})`,
    small: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '12px' } },
      h('datalist', { id: listId }, categories.map((c) => h('option', { value: c }))),
      field('Kategoria', h('input', { type: 'text', class: 'input', list: listId, value: category, oninput: (e) => { category = e.target.value; } })),
      field('Podkategoria (opcjonalnie)', h('input', { type: 'text', class: 'input', value: subcategory, oninput: (e) => { subcategory = e.target.value; } }))
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Zapisz')
    )
  });
}

export async function openSaleModal({ registers = null, prefill = null } = {}) {
  if (!registers) {
    try {
      const res = await api.get('/pos/registers');
      registers = res?.items || [];
    } catch {
      registers = [];
    }
  }
  const scanRawItems = Array.isArray(prefill?.items) ? prefill.items : [];
  const unmatchedScanNames = scanRawItems.filter((it) => !it.product_id).map((it) => it.raw_name || 'Pozycja');
  const state = {
    shopId: store.activeShopId,
    registerId: registers[0]?.id || '',
    cashierName: 'Kasjer 1',
    paymentMethod: prefill?.payment_method && PAYMENT[prefill.payment_method] ? prefill.payment_method : 'card',
    items: scanRawItems
      .filter((it) => it.product_id)
      .map((it) => {
        const rawVat = Number(it.vat_rate ?? 23);
        const vatRate = rawVat > 1 ? rawVat / 100 : rawVat;
        const unitPrice = it.unit_price != null
          ? round2(Number(it.unit_price))
          : round2((Number(it.unit_price_net) || 0) * (1 + vatRate));
        return {
          product_id: Number(it.product_id),
          name: it.matched_name || it.raw_name || '',
          unit: it.unit || 'szt',
          stock_qty: it.stock_qty ?? null,
          qty: Number(it.qty) || 1,
          unit_price: unitPrice
        };
      })
  };

  const linesWrap = h('div', { class: 'line-items' });
  const totalWrap = h('div', { class: 'summary-strip' });
  const payWrap = h('div', { class: 'chip-group' });

  function renderPay() {
    payWrap.replaceChildren(
      ...Object.entries(PAYMENT).map(([key, info]) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip',
            'aria-pressed': String(state.paymentMethod === key),
            onclick: () => { state.paymentMethod = key; renderPay(); }
          },
          icon(info.icon, 14),
          info.label
        )
      )
    );
  }

  function renderTotal() {
    const total = round2(state.items.reduce((sum, i) => sum + toNum(i.qty) * toNum(i.unit_price), 0));
    totalWrap.replaceChildren(
      h('span', null, `${state.items.length} ${fmt.plural(state.items.length, 'pozycja', 'pozycje', 'pozycji')}`),
      h('strong', { class: 'num', style: { fontSize: '16px' } }, `Do zapłaty: ${fmt.money(total)}`)
    );
  }

  function renderLines() {
    if (!state.items.length) {
      linesWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '18px' } }, 'Wyszukaj i dodaj towary do paragonu'));
    } else {
      linesWrap.replaceChildren(
        ...state.items.map((item, idx) => {
          const lineTotal = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_price)));
          return h(
            'div',
            { class: 'line-row' },
            h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.name), h('div', { class: 'line-row-sub' }, item.stock_qty != null ? `Stan: ${fmt.num(item.stock_qty)} ${item.unit}` : item.unit)),
            h('input', {
              type: 'number',
              class: 'line-input',
              min: '0.01',
              step: '1',
              value: String(item.qty),
              oninput: (e) => {
                item.qty = Math.max(0, toNum(e.target.value));
                lineTotal.textContent = fmt.money(item.qty * toNum(item.unit_price));
                renderTotal();
              }
            }),
            h('input', {
              type: 'number',
              class: 'line-input',
              min: '0',
              step: '0.01',
              value: String(round2(item.unit_price)),
              oninput: (e) => {
                item.unit_price = Math.max(0, toNum(e.target.value));
                lineTotal.textContent = fmt.money(toNum(item.qty) * item.unit_price);
                renderTotal();
              }
            }),
            lineTotal,
            h('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-label': 'Usuń', onclick: () => { state.items.splice(idx, 1); renderLines(); } }, icon('x', 14))
          );
        })
      );
    }
    renderTotal();
  }

  const picker = productSearchPicker({
    onPick: (p) => {
      const existing = state.items.find((i) => i.product_id === p.id);
      if (existing) existing.qty = round2(existing.qty + 1);
      else state.items.push({ product_id: p.id, name: p.name, unit: p.unit || 'szt', stock_qty: p.stock_qty, qty: 1, unit_price: Number(p.sell_price) || 0 });
      renderLines();
    }
  });

  async function save() {
    const valid = state.items.filter((i) => toNum(i.qty) > 0);
    if (!valid.length) {
      toast('Dodaj towar do sprzedaży', 'crit');
      return;
    }
    try {
      await api.post('/sales', {
        shop_id: state.shopId || undefined,
        payment_method: state.paymentMethod,
        register_id: state.registerId ? Number(state.registerId) : null,
        cashier_name: state.cashierName.trim() || undefined,
        items: valid.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_price: toNum(i.unit_price) }))
      });
      close();
      emit('data-changed');
      toast('Zapisano sprzedaż', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  renderPay();
  renderLines();

  let closeModal = null;
  const { close } = openModal({
    title: 'Nowa sprzedaż',
    headAction: scanTriggerButton('receipt', 'sale', () => closeModal),
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      scanPrefillBanner(prefill, unmatchedScanNames),
      h(
        'div',
        { class: 'form-grid' },
        shopPickerField(state.shopId, (id) => { state.shopId = id; }),
        field(
          'Kasa POS',
          h(
            'select',
            { class: 'select', onchange: (e) => { state.registerId = e.target.value; } },
            h('option', { value: '' }, 'Domyślna'),
            registers.map((r) => h('option', { value: String(r.id), selected: String(r.id) === String(state.registerId) }, `${r.name} (${r.code})`))
          )
        ),
        field('Kasjer', h('input', { type: 'text', class: 'input', value: state.cashierName, oninput: (e) => { state.cashierName = e.target.value; } }))
      ),
      field('Płatność', payWrap),
      picker.el,
      linesWrap,
      totalWrap
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, icon('check', 14), 'Zapisz paragon')
    )
  });
  closeModal = close;
}

export async function openReceiptModal({ suppliers = null, prefill = null } = {}) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }
  const scanRawItems = Array.isArray(prefill?.items) ? prefill.items : [];
  const unmatchedScanNames = scanRawItems.filter((it) => !it.product_id).map((it) => it.raw_name || 'Pozycja');
  const state = {
    shopId: store.activeShopId,
    supplierId: matchSupplierId(suppliers, prefill) || suppliers[0]?.id || '',
    docNumber: prefill?.doc_number || '',
    notes: prefill?.notes || (prefill?.counterparty ? `Ze skanu: ${prefill.counterparty}` : ''),
    items: scanRawItems
      .filter((it) => it.product_id)
      .map((it) => ({
        product_id: Number(it.product_id),
        name: it.matched_name || it.raw_name || '',
        sku: it.sku || it.ean || '',
        unit: it.unit || 'szt',
        qty: Number(it.qty) || 1,
        unit_cost: round2(Number(it.unit_price_net ?? it.unit_cost ?? it.unit_price ?? 0))
      }))
  };

  const linesWrap = h('div', { class: 'line-items' });
  const totalWrap = h('div', { class: 'summary-strip' });

  function renderTotal() {
    const total = round2(state.items.reduce((sum, i) => sum + toNum(i.qty) * toNum(i.unit_cost), 0));
    totalWrap.replaceChildren(
      h('span', null, `${state.items.length} ${fmt.plural(state.items.length, 'pozycja', 'pozycje', 'pozycji')}`),
      h('strong', { class: 'num', style: { fontSize: '15px' } }, `Wartość netto: ${fmt.money(total)}`)
    );
  }

  function renderLines() {
    if (!state.items.length) {
      linesWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '18px' } }, 'Wyszukaj towary z dostawy'));
    } else {
      linesWrap.replaceChildren(
        ...state.items.map((item, idx) => {
          const lineTotal = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_cost)));
          return h(
            'div',
            { class: 'line-row' },
            h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.name), h('div', { class: 'line-row-sub' }, item.sku || item.unit)),
            h('input', {
              type: 'number',
              class: 'line-input',
              min: '0.01',
              step: '1',
              value: String(item.qty),
              oninput: (e) => {
                item.qty = Math.max(0, toNum(e.target.value));
                lineTotal.textContent = fmt.money(item.qty * toNum(item.unit_cost));
                renderTotal();
              }
            }),
            h('input', {
              type: 'number',
              class: 'line-input',
              min: '0',
              step: '0.01',
              value: String(round2(item.unit_cost)),
              oninput: (e) => {
                item.unit_cost = Math.max(0, toNum(e.target.value));
                lineTotal.textContent = fmt.money(toNum(item.qty) * item.unit_cost);
                renderTotal();
              }
            }),
            lineTotal,
            h('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-label': 'Usuń', onclick: () => { state.items.splice(idx, 1); renderLines(); } }, icon('x', 14))
          );
        })
      );
    }
    renderTotal();
  }

  const picker = productSearchPicker({
    onPick: (p) => {
      const existing = state.items.find((i) => i.product_id === p.id);
      const step = Number(p.pack_size) > 1 ? Number(p.pack_size) : 1;
      if (existing) existing.qty = round2(existing.qty + step);
      else state.items.push({ product_id: p.id, name: p.name, sku: p.sku || '', unit: p.unit || 'szt', qty: step, unit_cost: Number(p.purchase_price) || 0 });
      renderLines();
    }
  });

  async function save() {
    const valid = state.items.filter((i) => toNum(i.qty) > 0);
    if (!valid.length) {
      toast('Dodaj przynajmniej jedną pozycję', 'crit');
      return;
    }
    try {
      await api.post('/receipts', {
        shop_id: state.shopId || undefined,
        supplier_id: state.supplierId ? Number(state.supplierId) : null,
        doc_number: state.docNumber.trim() || undefined,
        notes: state.notes.trim() || undefined,
        items: valid.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_cost: toNum(i.unit_cost) }))
      });
      close();
      emit('data-changed');
      toast('Przyjęto dostawę PZ', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  renderLines();

  let closeModal = null;
  const { close } = openModal({
    title: 'Przyjęcie dostawy (PZ)',
    headAction: scanTriggerButton('order', 'pz', () => closeModal),
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      scanPrefillBanner(prefill, unmatchedScanNames),
      h(
        'div',
        { class: 'form-grid' },
        shopPickerField(state.shopId, (id) => { state.shopId = id; }),
        field(
          'Dostawca',
          h(
            'select',
            { class: 'select', onchange: (e) => { state.supplierId = e.target.value; } },
            h('option', { value: '' }, 'Bez dostawcy'),
            suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(state.supplierId) }, s.name))
          )
        ),
        field('Numer dokumentu', h('input', { type: 'text', class: 'input', placeholder: 'Auto PZ/...', value: state.docNumber, oninput: (e) => { state.docNumber = e.target.value; } })),
        field('Uwagi', h('input', { type: 'text', class: 'input', value: state.notes, oninput: (e) => { state.notes = e.target.value; } }), true)
      ),
      picker.el,
      linesWrap,
      totalWrap
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, icon('check', 14), 'Przyjmij PZ')
    )
  });
  closeModal = close;
}

export function openSupplierModal() {
  const f = {
    shop_id: store.activeShopId,
    name: '',
    nip: '',
    email: '',
    phone: '',
    lead_time_days: 2,
    delivery_days: 'Wt, Pt',
    cutoff_hour: '14:00',
    min_order_pln: 500,
    payment_terms_days: 14,
    notes: ''
  };

  async function save() {
    if (!f.name.trim()) {
      toast('Podaj nazwę dostawcy', 'crit');
      return;
    }
    try {
      await api.post('/suppliers', {
        shop_id: f.shop_id || undefined,
        name: f.name.trim(),
        nip: f.nip.trim(),
        email: f.email.trim(),
        phone: f.phone.trim(),
        lead_time_days: Math.max(0, Math.round(toNum(f.lead_time_days))),
        delivery_days: f.delivery_days.trim(),
        cutoff_hour: f.cutoff_hour.trim(),
        min_order_pln: round2(toNum(f.min_order_pln)),
        payment_terms_days: Math.max(0, Math.round(toNum(f.payment_terms_days))),
        notes: f.notes.trim()
      });
      close();
      emit('data-changed');
      toast('Dodano dostawcę', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  const { close } = openModal({
    title: 'Nowy dostawca',
    body: h(
      'div',
      { class: 'form-grid' },
      shopPickerField(f.shop_id, (id) => { f.shop_id = id; }),
      field('Nazwa dostawcy', h('input', { type: 'text', class: 'input', oninput: (e) => { f.name = e.target.value; } }), true),
      field('NIP', h('input', { type: 'text', class: 'input', oninput: (e) => { f.nip = e.target.value; } })),
      field('Telefon', h('input', { type: 'text', class: 'input', oninput: (e) => { f.phone = e.target.value; } })),
      field('E-mail', h('input', { type: 'email', class: 'input', oninput: (e) => { f.email = e.target.value; } })),
      field('Dni dostaw', h('input', { type: 'text', class: 'input', value: f.delivery_days, oninput: (e) => { f.delivery_days = e.target.value; } })),
      field('Godzina graniczna', h('input', { type: 'text', class: 'input', value: f.cutoff_hour, oninput: (e) => { f.cutoff_hour = e.target.value; } })),
      field('Czas dostawy (dni)', h('input', { type: 'number', class: 'input', value: String(f.lead_time_days), oninput: (e) => { f.lead_time_days = e.target.value; } })),
      field('Minimum logistyczne (zł)', h('input', { type: 'number', class: 'input', value: String(f.min_order_pln), oninput: (e) => { f.min_order_pln = e.target.value; } })),
      field('Termin płatności (dni)', h('input', { type: 'number', class: 'input', value: String(f.payment_terms_days), oninput: (e) => { f.payment_terms_days = e.target.value; } })),
      field('Uwagi', h('input', { type: 'text', class: 'input', oninput: (e) => { f.notes = e.target.value; } }), true)
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Dodaj dostawcę')
    )
  });
}

export async function openSalesRepModal({ suppliers = null, defaultSupplierId = '' } = {}) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }
  const f = {
    supplier_id: defaultSupplierId || suppliers[0]?.id || '',
    full_name: '',
    brand_scope: '',
    phone: '',
    email: '',
    visit_day: 'Wtorek',
    notes: ''
  };

  async function save() {
    if (!f.full_name.trim() || !f.supplier_id) {
      toast('Wybierz dostawcę i wpisz imię oraz nazwisko', 'crit');
      return;
    }
    try {
      await api.post('/sales-reps', {
        supplier_id: Number(f.supplier_id),
        full_name: f.full_name.trim(),
        brand_scope: f.brand_scope.trim(),
        phone: f.phone.trim(),
        email: f.email.trim(),
        visit_day: f.visit_day.trim(),
        notes: f.notes.trim()
      });
      close();
      emit('data-changed');
      toast('Dodano przedstawiciela', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  const { close } = openModal({
    title: 'Nowy przedstawiciel',
    body: h(
      'div',
      { class: 'form-grid' },
      field(
        'Dostawca',
        h(
          'select',
          { class: 'select', onchange: (e) => { f.supplier_id = e.target.value; } },
          suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(f.supplier_id) }, s.name))
        ),
        true
      ),
      field('Imię i nazwisko', h('input', { type: 'text', class: 'input', oninput: (e) => { f.full_name = e.target.value; } })),
      field('Marki / asortyment', h('input', { type: 'text', class: 'input', placeholder: 'np. Mlekpol, Łaciate', oninput: (e) => { f.brand_scope = e.target.value; } })),
      field('Telefon', h('input', { type: 'text', class: 'input', oninput: (e) => { f.phone = e.target.value; } })),
      field('E-mail', h('input', { type: 'email', class: 'input', oninput: (e) => { f.email = e.target.value; } })),
      field('Dzień wizyt', h('input', { type: 'text', class: 'input', value: f.visit_day, oninput: (e) => { f.visit_day = e.target.value; } })),
      field('Uwagi', h('input', { type: 'text', class: 'input', oninput: (e) => { f.notes = e.target.value; } }))
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Dodaj przedstawiciela')
    )
  });
}

export async function openSupplierOrRepModal() {
  let suppliers = [];
  try {
    const res = await api.get('/suppliers');
    suppliers = res?.items || [];
  } catch {}

  let mode = 'supplier';
  const sup = {
    shop_id: store.activeShopId,
    name: '',
    nip: '',
    email: '',
    phone: '',
    lead_time_days: 2,
    delivery_days: 'Wt, Pt',
    cutoff_hour: '14:00',
    min_order_pln: 500,
    payment_terms_days: 14,
    notes: ''
  };
  const rep = {
    supplier_id: suppliers[0]?.id || '',
    full_name: '',
    brand_scope: '',
    phone: '',
    email: '',
    visit_day: 'Wtorek',
    notes: ''
  };

  const tabsWrap = h('div', { class: 'chip-group' });
  const formSlot = h('div');
  const saveBtn = h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Dodaj dostawcę');

  function paint() {
    tabsWrap.replaceChildren(
      h('button', { type: 'button', class: 'chip', 'aria-pressed': String(mode === 'supplier'), onclick: () => { mode = 'supplier'; paint(); } }, icon('truck', 14), 'Nowy dostawca'),
      h('button', { type: 'button', class: 'chip', 'aria-pressed': String(mode === 'rep'), onclick: () => { mode = 'rep'; paint(); } }, icon('users', 14), 'Nowy przedstawiciel')
    );
    saveBtn.textContent = mode === 'supplier' ? 'Dodaj dostawcę' : 'Dodaj przedstawiciela';

    if (mode === 'supplier') {
      formSlot.replaceChildren(
        h(
          'div',
          { class: 'form-grid' },
          shopPickerField(sup.shop_id, (id) => { sup.shop_id = id; }),
          field('Nazwa dostawcy', h('input', { type: 'text', class: 'input', value: sup.name, oninput: (e) => { sup.name = e.target.value; } }), true),
          field('NIP', h('input', { type: 'text', class: 'input', value: sup.nip, oninput: (e) => { sup.nip = e.target.value; } })),
          field('Telefon', h('input', { type: 'text', class: 'input', value: sup.phone, oninput: (e) => { sup.phone = e.target.value; } })),
          field('E-mail', h('input', { type: 'email', class: 'input', value: sup.email, oninput: (e) => { sup.email = e.target.value; } })),
          field('Dni dostaw', h('input', { type: 'text', class: 'input', value: sup.delivery_days, oninput: (e) => { sup.delivery_days = e.target.value; } })),
          field('Godzina graniczna', h('input', { type: 'text', class: 'input', value: sup.cutoff_hour, oninput: (e) => { sup.cutoff_hour = e.target.value; } })),
          field('Czas dostawy (dni)', h('input', { type: 'number', class: 'input', value: String(sup.lead_time_days), oninput: (e) => { sup.lead_time_days = e.target.value; } })),
          field('Minimum logistyczne (zł)', h('input', { type: 'number', class: 'input', value: String(sup.min_order_pln), oninput: (e) => { sup.min_order_pln = e.target.value; } })),
          field('Termin płatności (dni)', h('input', { type: 'number', class: 'input', value: String(sup.payment_terms_days), oninput: (e) => { sup.payment_terms_days = e.target.value; } })),
          field('Uwagi', h('input', { type: 'text', class: 'input', value: sup.notes, oninput: (e) => { sup.notes = e.target.value; } }), true)
        )
      );
    } else {
      formSlot.replaceChildren(
        h(
          'div',
          { class: 'form-grid' },
          field(
            'Dostawca',
            h(
              'select',
              { class: 'select', onchange: (e) => { rep.supplier_id = e.target.value; } },
              suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(rep.supplier_id) }, s.name))
            ),
            true
          ),
          field('Imię i nazwisko', h('input', { type: 'text', class: 'input', value: rep.full_name, oninput: (e) => { rep.full_name = e.target.value; } })),
          field('Marki / asortyment', h('input', { type: 'text', class: 'input', placeholder: 'np. Mlekpol, Łaciate', value: rep.brand_scope, oninput: (e) => { rep.brand_scope = e.target.value; } })),
          field('Telefon', h('input', { type: 'text', class: 'input', value: rep.phone, oninput: (e) => { rep.phone = e.target.value; } })),
          field('E-mail', h('input', { type: 'email', class: 'input', value: rep.email, oninput: (e) => { rep.email = e.target.value; } })),
          field('Dzień wizyt', h('input', { type: 'text', class: 'input', value: rep.visit_day, oninput: (e) => { rep.visit_day = e.target.value; } })),
          field('Uwagi', h('input', { type: 'text', class: 'input', value: rep.notes, oninput: (e) => { rep.notes = e.target.value; } }))
        )
      );
    }
  }

  async function save() {
    try {
      if (mode === 'supplier') {
        if (!sup.name.trim()) {
          toast('Podaj nazwę dostawcy', 'crit');
          return;
        }
        await api.post('/suppliers', {
          shop_id: sup.shop_id || undefined,
          name: sup.name.trim(),
          nip: sup.nip.trim(),
          email: sup.email.trim(),
          phone: sup.phone.trim(),
          lead_time_days: Math.max(0, Math.round(toNum(sup.lead_time_days))),
          delivery_days: sup.delivery_days.trim(),
          cutoff_hour: sup.cutoff_hour.trim(),
          min_order_pln: round2(toNum(sup.min_order_pln)),
          payment_terms_days: Math.max(0, Math.round(toNum(sup.payment_terms_days))),
          notes: sup.notes.trim()
        });
        toast('Dodano dostawcę', 'ok');
      } else {
        if (!rep.full_name.trim() || !rep.supplier_id) {
          toast('Wybierz dostawcę i wpisz imię oraz nazwisko', 'crit');
          return;
        }
        await api.post('/sales-reps', {
          supplier_id: Number(rep.supplier_id),
          full_name: rep.full_name.trim(),
          brand_scope: rep.brand_scope.trim(),
          phone: rep.phone.trim(),
          email: rep.email.trim(),
          visit_day: rep.visit_day.trim(),
          notes: rep.notes.trim()
        });
        toast('Dodano przedstawiciela', 'ok');
      }
      close();
      emit('data-changed');
    } catch (err) {
      toastError(err);
    }
  }

  paint();

  const { close } = openModal({
    title: 'Dostawca lub przedstawiciel',
    body: h('div', { class: 'view', style: { gap: '14px' } }, tabsWrap, formSlot),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      saveBtn
    )
  });
}

export function openRegisterModal() {
  const f = {
    shop_id: store.activeShopId,
    code: '',
    name: '',
    modelPreset: POS_MODEL_PRESETS[0],
    customModel: '',
    protocolPreset: POS_PROTOCOL_PRESETS[0],
    customProtocol: ''
  };

  const customModelWrap = h('div', { hidden: true });
  const customProtocolWrap = h('div', { hidden: true });

  customModelWrap.append(
    field(
      'Własna nazwa modelu',
      h('input', {
        type: 'text',
        class: 'input',
        placeholder: 'np. Datecs WP-50, Farex Pro',
        oninput: (e) => { f.customModel = e.target.value; }
      })
    )
  );

  customProtocolWrap.append(
    field(
      'Własny protokół lub format',
      h('input', {
        type: 'text',
        class: 'input',
        placeholder: 'np. SFTP XML, JSON webhook',
        oninput: (e) => { f.customProtocol = e.target.value; }
      })
    )
  );

  async function save() {
    if (!f.code.trim() || !f.name.trim()) {
      toast('Podaj kod i nazwę kasy', 'crit');
      return;
    }
    const model = f.modelPreset === '__custom__' ? f.customModel.trim() : f.modelPreset;
    const protocol = f.protocolPreset === '__custom__' ? f.customProtocol.trim() : f.protocolPreset;
    if (!model || !protocol) {
      toast('Uzupełnij model i sposób połączenia kasy', 'crit');
      return;
    }
    try {
      await api.post('/pos/registers', {
        shop_id: f.shop_id || undefined,
        code: f.code.trim(),
        name: f.name.trim(),
        model,
        protocol
      });
      close();
      emit('data-changed');
      toast('Dodano kasę POS', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  const { close } = openModal({
    title: 'Nowa kasa POS',
    small: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '12px' } },
      shopPickerField(f.shop_id, (id) => { f.shop_id = id; }),
      field('Kod kasy', h('input', { type: 'text', class: 'input', placeholder: 'np. KASA-03', oninput: (e) => { f.code = e.target.value; } })),
      field('Nazwa stanowiska', h('input', { type: 'text', class: 'input', placeholder: 'np. Kasa 3 (Stoisko)', oninput: (e) => { f.name = e.target.value; } })),
      field(
        'Model kasy lub systemu POS',
        h(
          'select',
          {
            class: 'select',
            onchange: (e) => {
              f.modelPreset = e.target.value;
              customModelWrap.hidden = f.modelPreset !== '__custom__';
            }
          },
          POS_MODEL_PRESETS.map((m) => h('option', { value: m }, m)),
          h('option', { value: '__custom__' }, 'Inny model...')
        )
      ),
      customModelWrap,
      field(
        'Protokół lub format eksportu',
        h(
          'select',
          {
            class: 'select',
            onchange: (e) => {
              f.protocolPreset = e.target.value;
              customProtocolWrap.hidden = f.protocolPreset !== '__custom__';
            }
          },
          POS_PROTOCOL_PRESETS.map((p) => h('option', { value: p }, p)),
          h('option', { value: '__custom__' }, 'Inny...')
        )
      ),
      customProtocolWrap
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Dodaj kasę')
    )
  });
}

export async function openInvoiceModal({ suppliers = null, defaultType = 'purchase', prefill = null } = {}) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }
  const today = isoDate();
  const resolvedType = ['purchase', 'sale', 'return'].includes(prefill?.doc_type) ? prefill.doc_type : defaultType;
  const matchedSupId = matchSupplierId(suppliers, prefill);
  const matchedSup = suppliers.find((s) => String(s.id) === String(matchedSupId)) || null;
  const state = {
    shopId: store.activeShopId,
    doc_type: resolvedType,
    supplier_id: matchedSupId,
    counterparty: prefill?.counterparty || matchedSup?.name || '',
    counterparty_nip: prefill?.counterparty_nip || matchedSup?.nip || '',
    ksef_number: '',
    issue_date: prefill?.issue_date || today,
    sale_date: prefill?.issue_date || today,
    due_date: prefill?.due_date || isoDate(addDays(14)),
    payment_method: prefill?.payment_method && PAYMENT[prefill.payment_method] ? prefill.payment_method : 'transfer',
    bank_account: '',
    status: resolvedType === 'return' ? 'refunded' : 'unpaid',
    notes: prefill?.notes || (prefill?.doc_number ? `Ze skanu: ${prefill.doc_number}` : ''),
    auto_create_receipt: resolvedType === 'purchase',
    items: (prefill?.items || []).map((it) => {
      const rawVat = Number(it.vat_rate ?? 23);
      const vatDecimal = rawVat > 1 ? rawVat / 100 : rawVat;
      return {
        product_id: it.product_id || null,
        raw_name: it.matched_name || it.raw_name || '',
        ean: it.ean || null,
        qty: Number(it.qty) || 1,
        unit: it.unit || 'szt',
        unit_price_net: round2(Number(it.unit_price_net ?? it.unit_price ?? 0)),
        vat_rate: vatDecimal
      };
    })
  };

  const linesWrap = h('div', { class: 'line-items' });
  const summaryWrap = h('div', { class: 'summary-strip' });
  const pzWrap = h('div');
  const counterpartyInput = h('input', { type: 'text', class: 'input', value: state.counterparty, oninput: (e) => { state.counterparty = e.target.value; } });
  const nipInput = h('input', { type: 'text', class: 'input', value: state.counterparty_nip, oninput: (e) => { state.counterparty_nip = e.target.value; } });

  function renderPzOption() {
    if (state.doc_type !== 'purchase') {
      pzWrap.replaceChildren();
      return;
    }
    pzWrap.replaceChildren(
      h(
        'label',
        { class: 'check-row' },
        h('input', {
          type: 'checkbox',
          class: 'checkbox',
          checked: state.auto_create_receipt,
          onchange: (e) => { state.auto_create_receipt = e.target.checked; }
        }),
        'Utwórz przyjęcie PZ i zwiększ stany'
      )
    );
  }

  function renderTotals() {
    const byRate = new Map();
    let netSum = 0;
    let vatSum = 0;
    let grossSum = 0;
    for (const item of state.items) {
      const net = round2(toNum(item.qty) * toNum(item.unit_price_net));
      const rate = Number(item.vat_rate) || 0;
      const vat = round2(net * rate);
      const gross = round2(net + vat);
      netSum = round2(netSum + net);
      vatSum = round2(vatSum + vat);
      grossSum = round2(grossSum + gross);
      const key = Math.round(rate * 100);
      const cur = byRate.get(key) || { net: 0, vat: 0, gross: 0 };
      cur.net = round2(cur.net + net);
      cur.vat = round2(cur.vat + vat);
      cur.gross = round2(cur.gross + gross);
      byRate.set(key, cur);
    }
    summaryWrap.replaceChildren(
      h(
        'div',
        { class: 'vat-pills' },
        [...byRate.entries()].map(([rate, v]) => h('span', { class: 'vat-pill' }, `VAT ${rate}%: netto ${fmt.money(v.net)} · VAT ${fmt.money(v.vat)}`))
      ),
      h(
        'div',
        { style: { textAlign: 'right' } },
        h('div', { class: 'line-row-sub' }, `Netto ${fmt.money(netSum)} · VAT ${fmt.money(vatSum)}`),
        h('strong', { class: 'num', style: { fontSize: '15px' } }, `Brutto ${fmt.money(grossSum)}`)
      )
    );
  }

  function renderLines() {
    if (!state.items.length) {
      linesWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '16px' } }, 'Dodaj pozycje z kartoteki lub pozycję ręczną'));
    } else {
      linesWrap.replaceChildren(
        ...state.items.map((item, idx) => {
          const lineGross = h('div', { class: 'line-total' }, fmt.money(round2(toNum(item.qty) * toNum(item.unit_price_net) * (1 + Number(item.vat_rate || 0)))));
          const updateLine = () => {
            lineGross.textContent = fmt.money(round2(toNum(item.qty) * toNum(item.unit_price_net) * (1 + Number(item.vat_rate || 0))));
            renderTotals();
          };
          return h(
            'div',
            { class: 'line-row line-row-inv' },
            item.product_id
              ? h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.raw_name), h('div', { class: 'line-row-sub' }, item.ean || item.unit))
              : h('input', { type: 'text', class: 'line-input', placeholder: 'Nazwa pozycji', value: item.raw_name, oninput: (e) => { item.raw_name = e.target.value; } }),
            h('input', { type: 'number', class: 'line-input', min: '0.01', step: '1', value: String(item.qty), oninput: (e) => { item.qty = Math.max(0, toNum(e.target.value)); updateLine(); } }),
            h('input', { type: 'number', class: 'line-input', min: '0', step: '0.01', value: String(round2(item.unit_price_net)), oninput: (e) => { item.unit_price_net = Math.max(0, toNum(e.target.value)); updateLine(); } }),
            h(
              'select',
              { class: 'line-input', onchange: (e) => { item.vat_rate = Number(e.target.value); updateLine(); } },
              [
                { v: 0.05, l: '5%' },
                { v: 0.08, l: '8%' },
                { v: 0.23, l: '23%' },
                { v: 0, l: '0%' }
              ].map((o) => h('option', { value: String(o.v), selected: Math.abs((Number(item.vat_rate) || 0) - o.v) < 0.01 }, o.l))
            ),
            lineGross,
            h('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-label': 'Usuń', onclick: () => { state.items.splice(idx, 1); renderLines(); } }, icon('x', 14))
          );
        })
      );
    }
    renderTotals();
  }

  const picker = productSearchPicker({
    onPick: (p) => {
      const rate = Number(p.vat_rate) > 1 ? Number(p.vat_rate) / 100 : Number(p.vat_rate ?? 0.23);
      state.items.push({
        product_id: p.id,
        raw_name: p.name,
        ean: p.ean || null,
        qty: Number(p.pack_size) > 1 ? Number(p.pack_size) : 1,
        unit: p.unit || 'szt',
        unit_price_net: Number(state.doc_type === 'sale' ? round2((Number(p.sell_price) || 0) / (1 + rate)) : p.purchase_price) || 0,
        vat_rate: rate
      });
      renderLines();
    }
  });

  async function save() {
    if (!state.counterparty.trim()) {
      toast('Podaj nazwę kontrahenta', 'crit');
      return;
    }
    const valid = state.items.filter((i) => toNum(i.qty) > 0 && (i.product_id || i.raw_name.trim()));
    if (!valid.length) {
      toast('Dodaj przynajmniej jedną pozycję', 'crit');
      return;
    }
    try {
      await api.post('/invoices', {
        shop_id: state.shopId || undefined,
        doc_type: state.doc_type,
        counterparty: state.counterparty.trim(),
        counterparty_nip: state.counterparty_nip.trim(),
        ksef_number: state.ksef_number.trim(),
        supplier_id: state.supplier_id ? Number(state.supplier_id) : null,
        issue_date: state.issue_date || undefined,
        sale_date: state.sale_date || undefined,
        due_date: state.due_date || undefined,
        payment_method: state.payment_method,
        bank_account: state.bank_account.trim(),
        status: state.status,
        notes: state.notes.trim(),
        auto_create_receipt: state.doc_type === 'purchase' && state.auto_create_receipt,
        items: valid.map((i) => ({
          product_id: i.product_id || null,
          raw_name: i.raw_name.trim(),
          ean: i.ean || '',
          qty: toNum(i.qty),
          unit: i.unit || 'szt',
          unit_price_net: round2(toNum(i.unit_price_net)),
          vat_rate: Number(i.vat_rate) <= 1 ? Math.round(Number(i.vat_rate) * 100) : Number(i.vat_rate)
        }))
      });
      close();
      emit('data-changed');
      toast('Zapisano fakturę', 'ok');
    } catch (err) {
      toastError(err);
    }
  }

  renderPzOption();
  renderLines();

  let closeModal = null;
  const { close } = openModal({
    title: 'Nowa faktura lub zwrot',
    headAction: scanTriggerButton('invoice', 'invoice', () => closeModal),
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      scanPrefillBanner(prefill),
      h(
        'div',
        { class: 'form-grid' },
        shopPickerField(state.shopId, (id) => { state.shopId = id; }),
        field(
          'Typ dokumentu',
          h(
            'select',
            {
              class: 'select',
              onchange: (e) => {
                state.doc_type = e.target.value;
                if (state.doc_type === 'return') state.status = 'refunded';
                renderPzOption();
              }
            },
            [
              { v: 'purchase', l: 'Faktura zakupu (FZ)' },
              { v: 'sale', l: 'Faktura sprzedaży (FS)' },
              { v: 'return', l: 'Korekta / zwrot (FK)' }
            ].map((o) => h('option', { value: o.v, selected: state.doc_type === o.v }, o.l))
          )
        ),
        field(
          'Dostawca z listy (opcjonalnie)',
          h(
            'select',
            {
              class: 'select',
              onchange: (e) => {
                state.supplier_id = e.target.value;
                const sup = suppliers.find((s) => String(s.id) === String(state.supplier_id));
                if (sup) {
                  state.counterparty = sup.name;
                  state.counterparty_nip = sup.nip || '';
                  counterpartyInput.value = sup.name;
                  nipInput.value = sup.nip || '';
                }
              }
            },
            h('option', { value: '' }, 'Wpisz ręcznie'),
            suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(state.supplier_id) }, s.name))
          )
        ),
        field('Kontrahent', counterpartyInput),
        field('NIP kontrahenta', nipInput),
        field('Numer KSeF', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalny numer KSeF', oninput: (e) => { state.ksef_number = e.target.value; } })),
        field(
          'Status płatności',
          h(
            'select',
            { class: 'select', onchange: (e) => { state.status = e.target.value; } },
            [
              { v: 'unpaid', l: 'Nieopłacona' },
              { v: 'paid', l: 'Opłacona' },
              { v: 'overdue', l: 'Po terminie' },
              { v: 'refunded', l: 'Zwrot' }
            ].map((o) => h('option', { value: o.v, selected: state.status === o.v }, o.l))
          )
        )
      ),
      h(
        'div',
        { class: 'form-grid-3' },
        field('Data wystawienia', h('input', { type: 'date', class: 'input', value: state.issue_date, onchange: (e) => { state.issue_date = e.target.value; } })),
        field('Data sprzedaży', h('input', { type: 'date', class: 'input', value: state.sale_date, onchange: (e) => { state.sale_date = e.target.value; } })),
        field('Termin płatności', h('input', { type: 'date', class: 'input', value: state.due_date, onchange: (e) => { state.due_date = e.target.value; } }))
      ),
      h(
        'div',
        { class: 'form-grid' },
        field(
          'Forma płatności',
          h(
            'select',
            { class: 'select', onchange: (e) => { state.payment_method = e.target.value; } },
            Object.entries(PAYMENT).map(([k, v]) => h('option', { value: k, selected: state.payment_method === k }, v.label))
          )
        ),
        field('Numer konta', h('input', { type: 'text', class: 'input', oninput: (e) => { state.bank_account = e.target.value; } }))
      ),
      pzWrap,
      h(
        'div',
        { style: { display: 'flex', alignItems: 'center', gap: '8px' } },
        h('div', { style: { flex: '1' } }, picker.el),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-soft',
            onclick: () => {
              state.items.push({ product_id: null, raw_name: '', ean: null, qty: 1, unit: 'szt', unit_price_net: 0, vat_rate: 0.23 });
              renderLines();
            }
          },
          icon('plus', 14),
          'Własna pozycja'
        )
      ),
      linesWrap,
      summaryWrap
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Zapisz fakturę')
    )
  });
  closeModal = close;
}
