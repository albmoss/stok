import { h, mount, fmt, isoDate, addDays, round2, toNum } from './dom.js';
import { icon, iconByKey, categoryIcon, CATEGORY_ICON_CHOICES } from './icons.js';
import { api, qs } from './api.js';
import { store, emit, navigateTo, isMultiShop, selectedShops, syncShopState, activeShop } from './store.js';
import { PAYMENT, INVOICE_TYPE, POS_MODEL_PRESETS, POS_PROTOCOL_PRESETS } from './labels.js';
import { badge, statusBadge, field, openModal, confirmDialog, toast, toastError, loadingState, errorState, productSearchPicker, weekdayPicker, searchableSelect, parseWeekdaySelection } from './ui.js';
import { mountSettingsContent } from './views/ustawienia.js';

function qtyStepForUnit(unit) {
  const u = String(unit || '').trim().toLowerCase();
  if (u === 'kg' || u === 'l' || u === 'm' || u === 'mb' || u === 'm2' || u === 'm3') return '0.5';
  return '1';
}

function suffixedInput(inputEl, suffix) {
  return h('div', { class: 'line-input-unit' }, inputEl, h('span', { class: 'input-suffix' }, suffix));
}

function lineHeadRow(cols, extraClass = '') {
  return h(
    'div',
    { class: ['line-head', extraClass] },
    cols.map((c) => h('span', { class: c.right ? 'col-right' : null }, c.label))
  );
}

function openMailtoLink(email, subject, body) {
  const to = String(email || '').trim();
  const params = new URLSearchParams();
  if (subject) params.set('subject', subject);
  if (body) params.set('body', body);
  const href = `mailto:${encodeURIComponent(to)}?${params.toString().replace(/\+/g, '%20')}`;
  const a = document.createElement('a');
  a.href = href;
  a.style.display = 'none';
  document.body.append(a);
  a.click();
  a.remove();
}

function buildOrderMessage({ format = 'email', orderNumber = '', shopName = '', expectedDate = '', items = [], notes = '' }) {
  const shop = shopName || activeShop()?.name || 'Sklep';
  const valid = (items || []).filter((it) => toNum(it.qty) > 0);
  const totalNet = round2(valid.reduce((s, it) => s + toNum(it.qty) * toNum(it.unit_price ?? it.unit_cost ?? 0), 0));
  const subject = `Zamówienie${orderNumber ? ` ${orderNumber}` : ''} (${shop})`;

  if (format === 'short') {
    const lines = [
      `Zamówienie ${shop}${expectedDate ? ` (dostawa ${fmt.dateShort(expectedDate)})` : ''}:`
    ];
    valid.forEach((it, idx) => {
      const name = it.name || it.product_name || 'Produkt';
      lines.push(`${idx + 1}. ${name} - ${fmt.num(it.qty)} ${it.unit || 'szt'}`);
    });
    if (totalNet > 0) lines.push(`Razem netto: ${fmt.money(totalNet)}`);
    if (notes && notes.trim()) lines.push(`Uwagi: ${notes.trim()}`);
    return { subject, body: lines.join('\n') };
  }

  const lines = [
    'Dzień dobry,',
    '',
    `proszę o przygotowanie zamówienia dla ${shop}${expectedDate ? ` (preferowana dostawa: ${fmt.date(expectedDate)})` : ''}:`,
    ''
  ];
  for (const it of valid) {
    const name = it.name || it.product_name || 'Produkt';
    const unit = it.unit || 'szt';
    const price = toNum(it.unit_price ?? it.unit_cost ?? 0);
    const pricePart = price > 0 ? ` (${fmt.money(price)} netto)` : '';
    lines.push(`- ${name}: ${fmt.num(it.qty)} ${unit}${pricePart}`);
  }
  lines.push('');
  lines.push(`Razem netto: ${fmt.money(totalNet)}`);
  if (notes && notes.trim()) {
    lines.push(`Uwagi: ${notes.trim()}`);
  }
  lines.push('');
  lines.push('Pozdrawiam,');
  lines.push(shop);
  return { subject, body: lines.join('\n') };
}

function createOrderMessageEditor({ getContext, initialSubject = null, initialBody = null }) {
  let format = 'email';
  let userEdited = Boolean(initialBody);
  const ctx0 = getContext();
  const initialDraft = buildOrderMessage({ format, ...ctx0 });
  let subjectVal = initialSubject != null ? initialSubject : initialDraft.subject;
  let bodyVal = initialBody != null ? initialBody : initialDraft.body;

  const formatWrap = h('div', { class: 'chip-group' });
  const resetBtn = h(
    'button',
    {
      type: 'button',
      class: 'btn btn-ghost btn-sm',
      hidden: !userEdited,
      onclick: () => {
        userEdited = false;
        syncFromContext(true);
      }
    },
    icon('refresh', 13),
    'Odśwież z pozycji'
  );

  const subjectInput = h('input', {
    type: 'text',
    class: 'input',
    value: subjectVal,
    placeholder: 'Temat wiadomości',
    oninput: (e) => {
      subjectVal = e.target.value;
      userEdited = true;
      resetBtn.hidden = false;
    }
  });
  const subjectField = field('Temat', subjectInput);

  const bodyArea = h('textarea', {
    class: 'textarea order-msg-textarea',
    rows: '11',
    value: bodyVal,
    oninput: (e) => {
      bodyVal = e.target.value;
      userEdited = true;
      resetBtn.hidden = false;
    }
  });

  function paintFormats() {
    formatWrap.replaceChildren(
      h(
        'button',
        {
          type: 'button',
          class: 'chip chip-xs',
          'aria-pressed': String(format === 'email'),
          onclick: () => {
            format = 'email';
            userEdited = false;
            syncFromContext(true);
            paintFormats();
          }
        },
        icon('mail', 12),
        'Szkic maila'
      ),
      h(
        'button',
        {
          type: 'button',
          class: 'chip chip-xs',
          'aria-pressed': String(format === 'short'),
          onclick: () => {
            format = 'short';
            userEdited = false;
            syncFromContext(true);
            paintFormats();
          }
        },
        icon('clipboard', 12),
        'Krótka lista (SMS / komunikator)'
      )
    );
    subjectField.hidden = format !== 'email';
  }

  function syncFromContext(force = false) {
    if (userEdited && !force) return;
    const built = buildOrderMessage({ format, ...getContext() });
    subjectVal = built.subject;
    bodyVal = built.body;
    subjectInput.value = subjectVal;
    bodyArea.value = bodyVal;
    resetBtn.hidden = !userEdited;
  }

  async function copyMessage() {
    const text = bodyArea.value || '';
    try {
      await navigator.clipboard.writeText(text);
      toast('Skopiowano treść zamówienia', 'ok');
    } catch {
      toast('Nie udało się skopiować treści', 'crit');
    }
  }

  function openInMailApp() {
    const ctx = getContext();
    openMailtoLink(ctx.supplierEmail || '', subjectInput.value || '', bodyArea.value || '');
  }

  paintFormats();

  const el = h(
    'div',
    { class: 'order-msg-box' },
    h(
      'div',
      { class: 'order-msg-top' },
      formatWrap,
      resetBtn
    ),
    subjectField,
    field('Treść wiadomości (możesz dowolnie edytować)', bodyArea),
    h(
      'div',
      { class: 'order-msg-actions' },
      h(
        'button',
        { type: 'button', class: 'btn btn-soft btn-sm', onclick: copyMessage },
        icon('copy', 13),
        'Kopiuj treść'
      ),
      h(
        'button',
        { type: 'button', class: 'btn btn-sm', onclick: openInMailApp },
        icon('mail', 13),
        'Otwórz w poczcie'
      )
    )
  );

  return {
    el,
    syncFromContext,
    getValues: () => ({
      format,
      subject: subjectInput.value || '',
      body: bodyArea.value || ''
    })
  };
}

let settingsModalHandle = null;

export function openSettingsModal() {
  if (settingsModalHandle?.dlg?.open) {
    settingsModalHandle.dlg.focus();
    return settingsModalHandle;
  }
  const bodyWrap = h('div', { class: 'view settings-modal-body', style: { gap: '16px' } }, loadingState('Wczytywanie ustawień...'));

  const handle = openModal({
    title: 'Ustawienia',
    wide: true,
    body: bodyWrap,
    onClose: () => {
      settingsModalHandle = null;
      emit('settings-modal', false);
    }
  });
  settingsModalHandle = handle;
  emit('settings-modal', true);

  async function load() {
    bodyWrap.replaceChildren(loadingState('Wczytywanie ustawień...'));
    try {
      await mountSettingsContent(bodyWrap, { inModal: true });
    } catch (err) {
      bodyWrap.replaceChildren(errorState(err, load));
    }
  }
  load();
  return handle;
}

export function openNewShopModal() {
  const SHOP_KINDS = [
    { id: 'grocery_small', label: 'Spożywczy' },
    { id: 'home_medium', label: 'Wielobranżowy / Dom i ogród' },
    { id: 'custom', label: 'Inny' }
  ];
  const START_MODES = [
    {
      id: 'empty',
      title: 'Pusty sklep',
      hint: 'Czysta baza z gotową kasą KASA-01',
      ic: 'store',
      tone: 'accent',
      cta: 'Utwórz pusty sklep'
    },
    {
      id: 'import',
      title: 'Wczytaj bazę z pliku (CSV / JSON / EPP)',
      hint: 'Utworzy sklep i od razu otworzy import pliku',
      ic: 'upload',
      tone: 'ok',
      cta: 'Utwórz i przejdź do importu'
    },
    {
      id: 'sample',
      title: 'Załaduj gotowy sklep przykładowy',
      hint: 'Gotowa kartoteka produktów, dostawców i sprzedaży',
      ic: 'layers',
      tone: 'warn',
      cta: 'Załaduj przykładowy sklep'
    }
  ];
  const SAMPLES = [
    { key: 'grocery_small', name: 'Delikatesy Zielony Róg', sub: 'Sklep spożywczy · 520 SKU' },
    { key: 'home_medium', name: 'Dom i Ogród Kwadrat', sub: 'Wielobranżowy · 1 050 SKU' }
  ];

  const state = {
    name: '',
    kind: 'grocery_small',
    mode: 'empty',
    sampleKey: 'grocery_small',
    busy: false
  };

  const fieldsSlot = h('div');
  const modesSlot = h('div');
  const sampleSlot = h('div');
  const submitBtn = h('button', { type: 'button', class: 'btn btn-primary', onclick: submit }, 'Utwórz pusty sklep');

  const nameInput = h('input', {
    type: 'text',
    class: 'input',
    placeholder: 'np. Sklep Spożywczy Centrum',
    value: state.name,
    oninput: (e) => { state.name = e.target.value; },
    onkeydown: (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        submit();
      }
    }
  });

  function paintFields() {
    if (state.mode === 'sample') {
      fieldsSlot.replaceChildren();
      return;
    }
    const kindChips = h(
      'div',
      { class: 'chip-group' },
      SHOP_KINDS.map((k) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip',
            'aria-pressed': String(state.kind === k.id),
            onclick: () => {
              state.kind = k.id;
              paintFields();
            }
          },
          k.label
        )
      )
    );
    fieldsSlot.replaceChildren(
      h(
        'div',
        { class: 'view', style: { gap: '12px' } },
        field('Nazwa sklepu', nameInput),
        field('Rodzaj sklepu', kindChips)
      )
    );
  }

  function paintSamplePicker() {
    if (state.mode !== 'sample') {
      sampleSlot.replaceChildren();
      return;
    }
    sampleSlot.replaceChildren(
      field(
        'Wybierz sklep przykładowy',
        h(
          'div',
          { class: 'shop-sample-grid' },
          SAMPLES.map((s) =>
            h(
              'button',
              {
                type: 'button',
                class: ['shop-start-card', state.sampleKey === s.key && 'is-active'],
                'aria-pressed': String(state.sampleKey === s.key),
                onclick: () => {
                  state.sampleKey = s.key;
                  paintSamplePicker();
                }
              },
              h('span', { class: 'hub-icon tone-accent' }, icon('store', 18)),
              h(
                'span',
                { class: 'hub-text' },
                h('span', { class: 'hub-title' }, s.name),
                h('span', { class: 'hub-hint' }, s.sub)
              )
            )
          )
        )
      )
    );
  }

  function paintModes() {
    modesSlot.replaceChildren(
      field(
        'Jak chcesz zacząć?',
        h(
          'div',
          { class: 'shop-start-list' },
          START_MODES.map((m) =>
            h(
              'button',
              {
                type: 'button',
                class: ['shop-start-card', state.mode === m.id && 'is-active'],
                'aria-pressed': String(state.mode === m.id),
                onclick: () => {
                  state.mode = m.id;
                  paintModes();
                  paintFields();
                  paintSamplePicker();
                  updateSubmitLabel();
                }
              },
              h('span', { class: ['hub-icon', `tone-${m.tone}`] }, icon(m.ic, 19)),
              h(
                'span',
                { class: 'hub-text' },
                h('span', { class: 'hub-title' }, m.title),
                h('span', { class: 'hub-hint' }, m.hint)
              ),
              state.mode === m.id && h('span', { class: 'shop-start-check' }, icon('check', 15))
            )
          )
        )
      )
    );
  }

  function updateSubmitLabel() {
    const def = START_MODES.find((m) => m.id === state.mode) || START_MODES[0];
    submitBtn.textContent = state.busy ? 'Tworzenie...' : def.cta;
    submitBtn.disabled = state.busy;
  }

  async function submit() {
    if (state.busy) return;
    if (state.mode !== 'sample' && !state.name.trim()) {
      toast('Wpisz nazwę nowego sklepu', 'crit');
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
        toast(`Załadowano ${res?.shop?.name || 'sklep przykładowy'}`, 'ok');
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
          toast(`Utworzono sklep "${res?.shop?.name || state.name.trim()}". Wczytaj plik z bazą.`, 'ok');
        } else {
          emit('shop-switched', { gotoView: 'pulpit' });
          toast(`Utworzono sklep "${res?.shop?.name || state.name.trim()}"`, 'ok');
        }
      }
    } catch (err) {
      toastError(err);
      state.busy = false;
      updateSubmitLabel();
    }
  }

  paintModes();
  paintFields();
  paintSamplePicker();
  updateSubmitLabel();

  const { close } = openModal({
    title: 'Dodaj nowy sklep',
    body: h('div', { class: 'view', style: { gap: '16px' } }, modesSlot, fieldsSlot, sampleSlot),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      submitBtn
    )
  });

  setTimeout(() => {
    if (state.mode !== 'sample') nameInput.focus();
  }, 40);
}

export function openNewCategoryModal({ onCreated = null, shopId = null } = {}) {
  const state = {
    shop_id: shopId || store.activeShopId,
    name: '',
    icon_key: 'tag',
    busy: false
  };

  const iconsSlot = h('div', { class: 'icon-picker-grid' });
  const saveBtn = h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, icon('plus', 14), 'Dodaj kategorię');

  const nameInput = h('input', {
    type: 'text',
    class: 'input',
    placeholder: 'np. Produkty bio, Sezonowe, Dla dzieci',
    oninput: (e) => { state.name = e.target.value; },
    onkeydown: (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        save();
      }
    }
  });

  function paintIcons() {
    iconsSlot.replaceChildren(
      ...CATEGORY_ICON_CHOICES.map((c) =>
        h(
          'button',
          {
            type: 'button',
            class: ['icon-pick-btn', state.icon_key === c.key && 'is-active'],
            'aria-pressed': String(state.icon_key === c.key),
            onclick: () => {
              state.icon_key = c.key;
              paintIcons();
            }
          },
          iconByKey(c.key, 18),
          h('span', { class: 'icon-pick-label' }, c.label)
        )
      )
    );
  }

  async function save() {
    if (state.busy) return;
    const cleanName = state.name.trim();
    if (!cleanName) {
      toast('Podaj nazwę kategorii', 'crit');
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
      if (onCreated) onCreated(item);
      else emit('data-changed');
      toast(`Dodano kategorię "${item.name}"`, 'ok');
    } catch (err) {
      toastError(err);
      state.busy = false;
      saveBtn.disabled = false;
    }
  }

  paintIcons();

  const { close } = openModal({
    title: 'Nowa kategoria',
    small: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      shopPickerField(state.shop_id, (id) => { state.shop_id = id; }),
      field('Nazwa kategorii', nameInput),
      field('Wybierz ikonę', iconsSlot)
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      saveBtn
    )
  });

  setTimeout(() => nameInput.focus(), 40);
}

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
                openSettingsModal();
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
                  openSettingsModal();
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

export function openOrderMessageModal({
  orderNumber = '',
  supplierName = '',
  supplierEmail = '',
  shopName = '',
  expectedDate = '',
  items = [],
  notes = '',
  subject = null,
  body = null
} = {}) {
  const editor = createOrderMessageEditor({
    getContext: () => ({
      orderNumber,
      shopName: shopName || activeShop()?.name || 'Sklep',
      supplierName,
      supplierEmail,
      expectedDate,
      items,
      notes
    }),
    initialSubject: subject,
    initialBody: body
  });

  const { close } = openModal({
    title: orderNumber ? `Treść zamówienia ${orderNumber}` : 'Treść zamówienia',
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '12px' } },
      (supplierName || supplierEmail) &&
        h(
          'div',
          { class: 'summary-strip' },
          h(
            'div',
            null,
            h('strong', null, supplierName || 'Dostawca'),
            supplierEmail && h('div', { class: 'line-row-sub' }, supplierEmail)
          ),
          items.length > 0 && badge(`${items.length} ${fmt.plural(items.length, 'pozycja', 'pozycje', 'pozycji')}`, 'neutral')
        ),
      editor.el
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn btn-primary', onclick: () => close() }, 'Gotowe')
    )
  });
}

export async function openOrderModal({
  supplierId = null,
  shopId = null,
  orderType = 'supplier',
  prefillItems = [],
  fromRefill = false,
  refillMeta = null,
  prefill = null,
  existingOrder = null
} = {}) {
  const isEdit = Boolean(existingOrder?.id);
  let suppliers = [];
  try {
    const res = await api.get('/suppliers');
    suppliers = res?.items || [];
  } catch {}

  const matchedSupId = isEdit
    ? (existingOrder.supplier_id ?? '')
    : (supplierId != null && supplierId !== ''
      ? supplierId
      : (matchSupplierId(suppliers, prefill) || suppliers[0]?.id || ''));
  const initialSup = suppliers.find((s) => String(s.id) === String(matchedSupId)) || null;
  const scanRawItems = Array.isArray(prefill?.items) ? prefill.items : [];
  const unmatchedScanNames = scanRawItems.filter((it) => !it.product_id).map((it) => it.raw_name || 'Pozycja');
  const sourceItems = isEdit
    ? (existingOrder.items || [])
    : (prefillItems.length ? prefillItems : scanRawItems.filter((it) => it.product_id));

  const state = {
    shopId: (isEdit ? existingOrder.shop_id : null) || shopId || refillMeta?.shop_id || initialSup?.shop_id || store.activeShopId,
    orderType: isEdit ? (existingOrder.order_type || 'supplier') : (fromRefill ? 'supplier' : orderType),
    supplierId: matchedSupId,
    salesRepId: isEdit && existingOrder.sales_rep_id ? String(existingOrder.sales_rep_id) : '',
    counterpartyName: isEdit ? (existingOrder.counterparty_name || '') : (prefill?.counterparty || ''),
    expectedDate: (isEdit ? existingOrder.expected_date : null) || prefill?.due_date || prefill?.expected_date || isoDate(addDays(refillMeta?.lead_time_days || initialSup?.lead_time_days || 2)),
    notes: isEdit ? (existingOrder.notes || '') : (prefill?.notes || (prefill?.doc_number ? `Ze skanu: ${prefill.doc_number}` : '')),
    activeTab: 'items',
    items: sourceItems.map((it) => ({
      product_id: it.product_id ?? it.id,
      name: it.matched_name || it.name || it.product_name || it.raw_name || '',
      sku: it.sku || it.ean || '',
      brand: it.brand || '',
      variant_size: it.variant_size || '',
      pack_size: Number(it.pack_size) || 1,
      unit: it.unit || 'szt',
      qty: Number(it.qty) || Number(it.suggested_order_qty) || Number(it.pack_size) || 1,
      unit_price: Number(it.unit_price ?? it.unit_price_net ?? it.purchase_price ?? 0),
      reason: it.reason || ''
    }))
  };

  function currentSupplier() {
    return suppliers.find((s) => String(s.id) === String(state.supplierId)) || null;
  }

  function currentShopName() {
    const found = store.shops.find((s) => String(s.id) === String(state.shopId));
    return found?.name || refillMeta?.shop_name || activeShop()?.name || 'Sklep';
  }

  function syncDefaultRep() {
    if (isEdit && state.salesRepId) return;
    const sup = currentSupplier();
    state.salesRepId = sup?.reps?.[0]?.id ? String(sup.reps[0].id) : '';
  }
  syncDefaultRep();

  const linesWrap = h('div', { class: 'line-items' });
  const totalWrap = h('div', { class: 'summary-strip' });
  const headerFields = h('div', { class: 'form-grid' });
  const typeToggle = h('div', { class: 'chip-group' });
  const loadRefillBtn = h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: loadSupplierRefills }, icon('inbox', 14), 'Wczytaj braki dostawcy');

  const msgEditor = createOrderMessageEditor({
    getContext: () => {
      const sup = currentSupplier();
      return {
        shopName: currentShopName(),
        supplierName: sup?.name || refillMeta?.supplier_name || '',
        supplierEmail: sup?.email || refillMeta?.email || '',
        expectedDate: state.expectedDate,
        items: state.items,
        notes: state.notes
      };
    }
  });

  const modalTabsSlot = h('div');
  const itemsPane = h('div', { class: 'view', style: { gap: '14px' } });
  const messagePane = h('div', { class: 'view', style: { gap: '12px' }, hidden: true });

  function renderMessageSection() {
    if (state.orderType !== 'supplier') {
      state.activeTab = 'items';
      modalTabsSlot.replaceChildren();
      itemsPane.hidden = false;
      messagePane.hidden = true;
      return;
    }
    const itemsCount = state.items.filter((i) => toNum(i.qty) > 0).length;
    modalTabsSlot.replaceChildren(
      h(
        'div',
        { class: 'sub-tabs', role: 'tablist', 'aria-label': 'Widok zamówienia' },
        h(
          'button',
          {
            type: 'button',
            role: 'tab',
            class: 'sub-tab',
            'aria-selected': String(state.activeTab === 'items'),
            onclick: () => {
              state.activeTab = 'items';
              renderMessageSection();
            }
          },
          `Pozycje zamówienia (${itemsCount})`
        ),
        h(
          'button',
          {
            type: 'button',
            role: 'tab',
            class: 'sub-tab',
            'aria-selected': String(state.activeTab === 'message'),
            onclick: () => {
              state.activeTab = 'message';
              msgEditor.syncFromContext(false);
              renderMessageSection();
            }
          },
          icon('mail', 13),
          'Wiadomość (mail / SMS)'
        )
      )
    );
    itemsPane.hidden = state.activeTab !== 'items';
    messagePane.hidden = state.activeTab !== 'message';
    if (state.activeTab === 'message') {
      msgEditor.syncFromContext(false);
    }
  }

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
          unit_price: Number(state.orderType === 'customer' ? p.sell_price : p.purchase_price) || 0,
          reason: ''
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
        belowMin && statusBadge('low', `Poniżej min. ${fmt.moneyWhole(minOrder)}`),
        h('strong', { class: 'num', style: { fontSize: '15px' } }, `${state.orderType === 'customer' ? 'Razem brutto' : 'Razem netto'}: ${fmt.money(total)}`)
      )
    );
    msgEditor.syncFromContext(false);
    renderMessageSection();
  }

  function renderLines() {
    if (!state.items.length) {
      linesWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '20px' } }, h('span', null, 'Dodaj produkty wyszukiwarką lub wczytaj braki')));
    } else {
      const unitLabel = state.orderType === 'customer' ? 'Cena brutto (zł)' : 'Cena netto (zł)';
      linesWrap.replaceChildren(
        lineHeadRow([
          { label: 'Produkt' },
          { label: 'Ilość', right: true },
          { label: unitLabel, right: true },
          { label: 'Wartość', right: true },
          { label: '' }
        ]),
        ...state.items.map((item, idx) => {
          const step = qtyStepForUnit(item.unit);
          const totalEl = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_price)));
          const qtyInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: step === '0.5' ? '0.1' : '1',
            step,
            value: String(item.qty),
            'aria-label': `Ilość ${item.name}`,
            title: item.pack_size > 1 ? `Opakowanie zbiorcze: ${item.pack_size} ${item.unit}` : `Ilość (${item.unit})`,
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
            'aria-label': `Cena ${item.name}`,
            oninput: (e) => {
              item.unit_price = Math.max(0, toNum(e.target.value));
              totalEl.textContent = fmt.money(toNum(item.qty) * item.unit_price);
              renderSummary();
            }
          });
          const metaLine = [item.brand, item.variant_size, item.pack_size > 1 ? `opak. ${item.pack_size}` : null, item.sku].filter(Boolean).join(' · ');
          return h(
            'div',
            { class: 'line-row' },
            h(
              'div',
              { style: { minWidth: '0' } },
              h('div', { class: 'line-row-name' }, item.name),
              metaLine && h('div', { class: 'line-row-sub' }, metaLine),
              item.reason && h('div', { class: 'line-row-reason' }, item.reason)
            ),
            suffixedInput(qtyInput, item.unit || 'szt'),
            suffixedInput(priceInput, 'zł'),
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
          unit_price: Number(p.purchase_price) || 0,
          reason: `stan ${fmt.num(p.stock_qty)}, min. ${fmt.num(p.min_stock)}`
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
        unit_price: Number(it.unit_price) || 0,
        reason: it.reason || ''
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
        h('button', { type: 'button', class: 'chip', 'aria-pressed': String(state.orderType === 'supplier'), onclick: () => { state.orderType = 'supplier'; picker.setSupplierId(state.supplierId); renderHeaderFields(); renderLines(); renderMessageSection(); } }, 'Do dostawcy'),
        h('button', { type: 'button', class: 'chip', 'aria-pressed': String(state.orderType === 'customer'), onclick: () => { state.orderType = 'customer'; picker.setSupplierId(null); renderHeaderFields(); renderLines(); renderMessageSection(); } }, 'Od klienta')
      );
      loadRefillBtn.hidden = state.orderType !== 'supplier';
    }
    const shopFld = !fromRefill ? shopPickerField(state.shopId, (id) => { state.shopId = id; msgEditor.syncFromContext(false); }) : null;
    if (state.orderType === 'supplier') {
      const sup = currentSupplier();
      const supPicker = searchableSelect({
        options: suppliers.length
          ? suppliers.map((s) => ({
              value: String(s.id),
              label: isMultiShop() && s.shop_name ? `${s.name} (${s.shop_name})` : s.name,
              sub: [s.nip ? `NIP ${s.nip}` : null, s.delivery_days ? `Dostawy: ${s.delivery_days}` : null].filter(Boolean).join(' · '),
              keywords: [s.nip, s.email, s.phone, s.shop_name].filter(Boolean).join(' ')
            }))
          : [],
        value: state.supplierId ? String(state.supplierId) : '',
        placeholder: suppliers.length ? 'Wybierz dostawcę...' : 'Brak dostawców w bazie',
        searchPlaceholder: 'Szukaj dostawcy po nazwie lub NIP...',
        disabled: fromRefill || !suppliers.length,
        onChange: (val) => {
          state.supplierId = val ? Number(val) : '';
          const pickedSup = currentSupplier();
          if (pickedSup?.shop_id) state.shopId = pickedSup.shop_id;
          syncDefaultRep();
          picker.setSupplierId(state.supplierId);
          renderHeaderFields();
          renderSummary();
        }
      });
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
        field('Dostawca', supPicker.el),
        field('Przedstawiciel', repSelect),
        field('Data dostawy', h('input', { type: 'date', class: 'input', value: state.expectedDate, onchange: (e) => { state.expectedDate = e.target.value; msgEditor.syncFromContext(false); } })),
        field('Uwagi', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalne uwagi', value: state.notes, oninput: (e) => { state.notes = e.target.value; msgEditor.syncFromContext(false); } }))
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
      const sup = currentSupplier();
      const editedMsg = msgEditor.getValues();
      if (isEdit) {
        await api.put(`/orders/${existingOrder.id}`, {
          supplier_id: state.orderType === 'supplier' && state.supplierId ? Number(state.supplierId) : null,
          sales_rep_id: state.orderType === 'supplier' && state.salesRepId ? Number(state.salesRepId) : null,
          counterparty_name: state.orderType === 'customer' ? state.counterpartyName.trim() : undefined,
          expected_date: state.expectedDate || undefined,
          notes: state.notes.trim(),
          status,
          items: validItems.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_price: toNum(i.unit_price) }))
        });
        close();
        emit('data-changed');
        toast(status === 'sent' ? 'Zapisano i oznaczono jako wysłane' : 'Zapisano zmiany w zamówieniu', 'ok');
        if (state.orderType === 'supplier' && status === 'sent') {
          openOrderMessageModal({
            orderNumber: existingOrder.order_number || '',
            supplierName: sup?.name || existingOrder.counterparty_name || '',
            supplierEmail: sup?.email || '',
            shopName: currentShopName(),
            expectedDate: state.expectedDate,
            items: validItems,
            notes: state.notes,
            subject: editedMsg.subject || null,
            body: editedMsg.body || null
          });
        }
      } else if (fromRefill && state.supplierId) {
        const res = await api.post('/orders/from-refill', {
          shop_id: state.shopId || undefined,
          supplier_id: Number(state.supplierId),
          sales_rep_id: state.salesRepId ? Number(state.salesRepId) : null,
          expected_date: state.expectedDate || undefined,
          notes: state.notes.trim() || undefined,
          status,
          items: validItems.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_price: toNum(i.unit_price) }))
        });
        close();
        emit('data-changed');
        toast(status === 'sent' ? 'Wysłano zamówienie' : 'Zapisano szkic', 'ok');
        if (res?.email_body || status === 'sent') {
          openOrderMessageModal({
            orderNumber: res?.order?.order_number || '',
            supplierName: sup?.name || refillMeta?.supplier_name || '',
            supplierEmail: sup?.email || refillMeta?.email || '',
            shopName: currentShopName(),
            expectedDate: state.expectedDate,
            items: validItems,
            notes: state.notes,
            subject: editedMsg.subject || res?.email_subject || null,
            body: editedMsg.body || res?.email_body || null
          });
        }
      } else {
        const res = await api.post('/orders', {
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
        if (state.orderType === 'supplier' && status === 'sent') {
          openOrderMessageModal({
            orderNumber: res?.item?.order_number || res?.order?.order_number || res?.order_number || '',
            supplierName: sup?.name || '',
            supplierEmail: sup?.email || '',
            shopName: currentShopName(),
            expectedDate: state.expectedDate,
            items: validItems,
            notes: state.notes,
            subject: editedMsg.subject || null,
            body: editedMsg.body || null
          });
        }
      }
    } catch (err) {
      toastError(err);
    } finally {
      busy = false;
    }
  }

  renderHeaderFields();
  renderLines();
  renderMessageSection();

  const refillInfo = refillMeta
    ? h(
        'div',
        { class: 'summary-strip' },
        h(
          'div',
          null,
          h('strong', null, refillMeta.supplier_name),
          h('div', { class: 'line-row-sub' }, [refillMeta.rep_name, refillMeta.rep_phone].filter(Boolean).join(' · ')),
          refillMeta.cover_rule && h('div', { class: 'line-row-sub' }, refillMeta.cover_rule)
        ),
        h('div', { class: 'chip-group' }, refillMeta.delivery_days && badge(`${refillMeta.delivery_days}${refillMeta.cutoff_hour ? ` · do ${refillMeta.cutoff_hour}` : ''}`, 'accent'))
      )
    : null;

  mount(
    itemsPane,
    scanPrefillBanner(prefill, unmatchedScanNames),
    !fromRefill && !isEdit &&
      h(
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
  );
  messagePane.replaceChildren(msgEditor.el);

  let closeModal = null;
  const { close } = openModal({
    title: isEdit
      ? `Edycja zamówienia ${existingOrder.order_number || ''}`
      : (fromRefill ? `Zamówienie do: ${refillMeta?.supplier_name || 'Dostawca'}` : 'Nowe zamówienie'),
    headAction: !fromRefill && !isEdit ? scanTriggerButton('order', 'order', () => closeModal) : null,
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      modalTabsSlot,
      itemsPane,
      messagePane
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      isEdit
        ? h('button', { type: 'button', class: 'btn btn-soft', onclick: () => submit(existingOrder.status === 'sent' ? 'sent' : 'draft') }, icon('check', 14), 'Zapisz zmiany')
        : h('button', { type: 'button', class: 'btn btn-soft', onclick: () => submit('draft') }, 'Zapisz szkic'),
      (!isEdit || existingOrder.status === 'draft') &&
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => submit('sent') }, icon('send', 14), isEdit ? 'Zapisz i wyślij' : 'Wyślij zamówienie')
    )
  });
  closeModal = close;
}

export async function openMultiSupplierOrderModal(groups = [], { onAllDone = null } = {}) {
  if (!Array.isArray(groups) || !groups.length) return;
  let suppliers = [];
  try {
    const res = await api.get('/suppliers');
    suppliers = res?.items || [];
  } catch {}

  const steps = groups.map((g) => {
    const matchedSup = g.supplier_id ? suppliers.find((s) => String(s.id) === String(g.supplier_id)) : null;
    return {
      supplierId: g.supplier_id ? Number(g.supplier_id) : '',
      supplierName: matchedSup?.name || g.supplier_name || 'Bez przypisanego dostawcy',
      shopId: g.shop_id || matchedSup?.shop_id || store.activeShopId,
      expectedDate: isoDate(addDays(matchedSup?.lead_time_days || 2)),
      notes: '',
      saveStatus: 'sent',
      status: 'pending',
      items: (g.items || []).map((it) => ({
        product_id: it.product_id ?? it.id,
        name: it.name || it.product_name || '',
        sku: it.sku || '',
        brand: it.brand || '',
        variant_size: it.variant_size || '',
        pack_size: Number(it.pack_size) || 1,
        unit: it.unit || 'szt',
        qty: Number(it.qty) || Number(it.suggested_order_qty) || Number(it.pack_size) || 1,
        unit_price: Number(it.unit_price ?? it.purchase_price ?? 0)
      }))
    };
  });

  let activeIdx = 0;
  let savedCount = 0;
  let busy = false;

  const stepsBarSlot = h('div');
  const bodySlot = h('div', { class: 'view', style: { gap: '14px' } });
  const footerSlot = h('div', { class: 'modal-foot-right' });

  function getSup(step) {
    return suppliers.find((s) => String(s.id) === String(step.supplierId)) || null;
  }

  function getShopName(step) {
    const found = store.shops.find((s) => String(s.id) === String(step.shopId));
    return found?.name || activeShop()?.name || 'Sklep';
  }

  function paintStepsBar() {
    stepsBarSlot.replaceChildren(
      h(
        'div',
        { class: 'wizard-steps' },
        steps.map((st, idx) => {
          const isCurrent = idx === activeIdx;
          const isDone = st.status === 'done';
          const isSkipped = st.status === 'skipped';
          const sup = getSup(st);
          const name = sup?.name || st.supplierName;
          return h(
            'button',
            {
              type: 'button',
              class: ['wizard-step', isCurrent && 'is-active', isDone && 'is-done', isSkipped && 'is-skipped'],
              disabled: busy,
              onclick: () => {
                if (st.status === 'done') return;
                activeIdx = idx;
                paintAll();
              }
            },
            h('span', { class: 'wizard-step-num' }, isDone ? icon('check', 12) : `Zamówienie ${idx + 1} z ${steps.length}`),
            h('span', { class: 'wizard-step-label' }, `${name} (${st.items.length} poz.)`)
          );
        })
      )
    );
  }

  function advanceOrFinish() {
    const nextIdx = steps.findIndex((s, i) => i > activeIdx && s.status === 'pending');
    if (nextIdx !== -1) {
      activeIdx = nextIdx;
      paintAll();
      return;
    }
    const anyPending = steps.findIndex((s) => s.status === 'pending');
    if (anyPending !== -1) {
      activeIdx = anyPending;
      paintAll();
      return;
    }
    close();
    if (savedCount > 0) {
      onAllDone?.();
      emit('data-changed');
      toast(`Zapisano ${savedCount} ${fmt.plural(savedCount, 'zamówienie', 'zamówienia', 'zamówień')}`, 'ok');
    }
  }

  async function saveCurrentStep() {
    if (busy) return;
    const step = steps[activeIdx];
    if (!step.supplierId) {
      toast('Wybierz dostawcę dla tego zamówienia', 'crit');
      return;
    }
    const valid = step.items.filter((i) => toNum(i.qty) > 0);
    if (!valid.length) {
      toast('Dodaj przynajmniej jedną pozycję z ilością większą od zera', 'crit');
      return;
    }
    busy = true;
    paintFooter();
    try {
      const sup = getSup(step);
      await api.post('/orders', {
        shop_id: step.shopId || undefined,
        order_type: 'supplier',
        supplier_id: Number(step.supplierId),
        sales_rep_id: sup?.reps?.[0]?.id ? Number(sup.reps[0].id) : null,
        expected_date: step.expectedDate || undefined,
        notes: step.notes.trim() || undefined,
        status: step.saveStatus,
        items: valid.map((i) => ({ product_id: i.product_id, qty: toNum(i.qty), unit_price: toNum(i.unit_price) }))
      });
      step.status = 'done';
      savedCount += 1;
      emit('data-changed');
      toast(`Zapisano zamówienie: ${sup?.name || step.supplierName}`, 'ok');
      busy = false;
      advanceOrFinish();
    } catch (err) {
      toastError(err);
      busy = false;
      paintFooter();
    }
  }

  function skipCurrentStep() {
    if (busy) return;
    steps[activeIdx].status = 'skipped';
    advanceOrFinish();
  }

  function paintFooter() {
    const nextIdx = steps.findIndex((s, i) => i > activeIdx && s.status === 'pending');
    const fallbackIdx = nextIdx === -1 ? steps.findIndex((s, i) => i !== activeIdx && s.status === 'pending') : nextIdx;
    const isLast = fallbackIdx === -1;
    const nextNum = fallbackIdx + 1;
    const saveLabel = isLast
      ? 'Zapisz ostatnie zamówienie'
      : `Zapisz i przejdź do następnego (${nextNum} z ${steps.length})`;

    footerSlot.replaceChildren(
      h('button', { type: 'button', class: 'btn', disabled: busy, onclick: () => { if (savedCount > 0) onAllDone?.(); close(); } }, 'Zamknij'),
      h('button', { type: 'button', class: 'btn btn-ghost', disabled: busy, onclick: skipCurrentStep }, 'Pomiń ten krok'),
      h(
        'button',
        { type: 'button', class: 'btn btn-primary', disabled: busy, onclick: saveCurrentStep },
        icon(isLast ? 'check' : 'chevronRight', 14),
        busy ? 'Zapisywanie...' : saveLabel
      )
    );
  }

  function paintStepBody() {
    const step = steps[activeIdx];
    const sup = getSup(step);
    const linesWrap = h('div', { class: 'line-items' });
    const summaryWrap = h('div', { class: 'summary-strip' });

    const msgEditor = createOrderMessageEditor({
      getContext: () => {
        const sNow = getSup(step);
        return {
          shopName: getShopName(step),
          supplierName: sNow?.name || step.supplierName,
          supplierEmail: sNow?.email || '',
          expectedDate: step.expectedDate,
          items: step.items,
          notes: step.notes
        };
      }
    });

    function paintSummary() {
      const total = round2(step.items.reduce((acc, i) => acc + toNum(i.qty) * toNum(i.unit_price), 0));
      const sNow = getSup(step);
      const minOrder = Number(sNow?.min_order_pln || 0);
      const belowMin = minOrder > 0 && total < minOrder;
      summaryWrap.replaceChildren(
        h('span', null, `${step.items.length} ${fmt.plural(step.items.length, 'pozycja', 'pozycje', 'pozycji')}`),
        h(
          'div',
          { style: { display: 'flex', alignItems: 'center', gap: '10px' } },
          belowMin && statusBadge('low', `Poniżej min. ${fmt.moneyWhole(minOrder)}`),
          h('strong', { class: 'num', style: { fontSize: '15px' } }, `Razem netto: ${fmt.money(total)}`)
        )
      );
      msgEditor.syncFromContext(false);
    }

    function paintLines() {
      if (!step.items.length) {
        linesWrap.replaceChildren(h('div', { class: 'empty-state', style: { padding: '16px' } }, 'Brak pozycji w tym kroku'));
      } else {
        linesWrap.replaceChildren(
          lineHeadRow([
            { label: 'Produkt' },
            { label: 'Ilość', right: true },
            { label: 'Cena netto (zł)', right: true },
            { label: 'Wartość', right: true },
            { label: '' }
          ]),
          ...step.items.map((item, idx) => {
            const qtyStep = qtyStepForUnit(item.unit);
            const totalEl = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_price)));
            const qtyInput = h('input', {
              type: 'number',
              class: 'line-input',
              min: qtyStep === '0.5' ? '0.1' : '1',
              step: qtyStep,
              value: String(item.qty),
              'aria-label': `Ilość ${item.name}`,
              oninput: (e) => {
                item.qty = Math.max(0, toNum(e.target.value));
                totalEl.textContent = fmt.money(item.qty * toNum(item.unit_price));
                paintSummary();
              }
            });
            const priceInput = h('input', {
              type: 'number',
              class: 'line-input',
              min: '0',
              step: '0.01',
              value: String(round2(item.unit_price)),
              'aria-label': `Cena netto ${item.name}`,
              oninput: (e) => {
                item.unit_price = Math.max(0, toNum(e.target.value));
                totalEl.textContent = fmt.money(toNum(item.qty) * item.unit_price);
                paintSummary();
              }
            });
            const meta = [item.brand, item.variant_size, item.pack_size > 1 ? `opak. ${item.pack_size}` : null, item.sku].filter(Boolean).join(' · ');
            return h(
              'div',
              { class: 'line-row' },
              h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.name), meta && h('div', { class: 'line-row-sub' }, meta)),
              suffixedInput(qtyInput, item.unit || 'szt'),
              suffixedInput(priceInput, 'zł'),
              totalEl,
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-ghost btn-icon',
                  'aria-label': 'Usuń pozycję',
                  onclick: () => {
                    step.items.splice(idx, 1);
                    paintStepsBar();
                    paintLines();
                  }
                },
                icon('x', 14)
              )
            );
          })
        );
      }
      paintSummary();
    }

    const sentChip = h(
      'button',
      {
        type: 'button',
        class: 'chip chip-xs',
        'aria-pressed': String(step.saveStatus === 'sent'),
        onclick: () => {
          step.saveStatus = 'sent';
          sentChip.setAttribute('aria-pressed', 'true');
          draftChip.setAttribute('aria-pressed', 'false');
        }
      },
      icon('send', 12),
      'Oznacz jako wysłane'
    );
    const draftChip = h(
      'button',
      {
        type: 'button',
        class: 'chip chip-xs',
        'aria-pressed': String(step.saveStatus === 'draft'),
        onclick: () => {
          step.saveStatus = 'draft';
          sentChip.setAttribute('aria-pressed', 'false');
          draftChip.setAttribute('aria-pressed', 'true');
        }
      },
      'Zapisz jako szkic'
    );
    const statusChips = h('div', { class: 'chip-group' }, sentChip, draftChip);

    const supHeader = sup
      ? h(
          'div',
          { class: 'summary-strip' },
          h(
            'div',
            null,
            h('strong', null, sup.name),
            h('div', { class: 'line-row-sub' }, [sup.email, sup.phone, sup.delivery_days ? `Dostawy: ${sup.delivery_days}` : null].filter(Boolean).join(' · '))
          ),
          statusChips
        )
      : h(
          'div',
          { class: 'form-grid' },
          field(
            'Przypisz dostawcę dla tych produktów',
            searchableSelect({
              options: [
                { value: '', label: 'Bez przypisanego dostawcy' },
                ...suppliers.map((s) => ({
                  value: String(s.id),
                  label: s.name,
                  sub: [s.nip ? `NIP ${s.nip}` : null, s.delivery_days || null].filter(Boolean).join(' · ')
                }))
              ],
              value: step.supplierId ? String(step.supplierId) : '',
              placeholder: 'Wybierz dostawcę...',
              searchPlaceholder: 'Szukaj dostawcy...',
              onChange: (val) => {
                step.supplierId = val ? Number(val) : '';
                const picked = getSup(step);
                if (picked) {
                  step.supplierName = picked.name;
                  if (picked.shop_id) step.shopId = picked.shop_id;
                }
                paintStepsBar();
                paintSummary();
              }
            }).el
          ),
          field('Status zapisu', statusChips)
        );

    const metaFields = h(
      'div',
      { class: 'form-grid' },
      field('Data dostawy', h('input', { type: 'date', class: 'input', value: step.expectedDate, onchange: (e) => { step.expectedDate = e.target.value; msgEditor.syncFromContext(false); } })),
      field('Uwagi', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalne uwagi', value: step.notes, oninput: (e) => { step.notes = e.target.value; msgEditor.syncFromContext(false); } }))
    );

    paintLines();
    bodySlot.replaceChildren(supHeader, metaFields, linesWrap, summaryWrap, msgEditor.el);
  }

  function paintAll() {
    paintStepsBar();
    paintStepBody();
    paintFooter();
  }

  const { close } = openModal({
    title: `Zamówienia dla ${steps.length} dostawców`,
    wide: true,
    body: h('div', { class: 'view', style: { gap: '14px' } }, stepsBarSlot, bodySlot),
    footer: footerSlot
  });

  paintAll();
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

  const supPicker = searchableSelect({
    options: [
      { value: '', label: 'Wybierz dostawcę...' },
      ...suppliers.map((s) => ({
        value: String(s.id),
        label: s.name,
        sub: [s.nip ? `NIP ${s.nip}` : null, s.delivery_days ? `Dostawy: ${s.delivery_days}` : null].filter(Boolean).join(' · ')
      }))
    ],
    value: addState.supplier_id,
    placeholder: 'Wybierz dostawcę...',
    searchPlaceholder: 'Szukaj dostawcy...',
    onChange: (val) => {
      addState.supplier_id = val;
      const sup = suppliers.find((s) => String(s.id) === String(addState.supplier_id));
      if (sup?.lead_time_days != null) {
        addState.lead_time_days = sup.lead_time_days;
        leadInput.value = String(sup.lead_time_days);
      }
    }
  });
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
      supPicker.setValue('');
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
          field('Dostawca', supPicker.el),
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
  const [supResult, catResult] = await Promise.all([
    suppliers ? Promise.resolve(suppliers) : api.get('/suppliers').then((r) => r?.items || []).catch(() => []),
    api.get('/categories').then((r) => r?.items || []).catch(() => [])
  ]);
  suppliers = supResult;

  const catMap = new Map();
  for (const c of catResult || []) {
    if (!c?.name) continue;
    catMap.set(c.name, { name: c.name, icon_key: c.icon_key || null, count: Number(c.product_count ?? c.count ?? 0) });
  }
  for (const rawName of [...(categories || []), product?.category || '']) {
    if (!rawName || catMap.has(rawName)) continue;
    catMap.set(rawName, { name: rawName, icon_key: null, count: null });
  }

  const isEdit = Boolean(product?.id);
  const rawVat = product?.vat_rate ?? 23;
  const initialVatPct = Number(rawVat) > 0 && Number(rawVat) <= 1 ? round2(Number(rawVat) * 100) : round2(Number(rawVat));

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
    vat_pct: Number.isFinite(initialVatPct) ? initialVatPct : 23,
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
          sales_rep_id: s.sales_rep_id ? Number(s.sales_rep_id) : null,
          supplier_name: s.supplier_name || suppliers.find((x) => x.id === s.supplier_id)?.name || '',
          purchase_price: Number(s.purchase_price ?? f.purchase_price) || 0,
          lead_time_days: Number(s.lead_time_days ?? 2) || 2
        }))
    : [];

  const extraSupWrap = h('div', { class: 'view', style: { gap: '8px' } });

  function buildCategoryOptions() {
    const sorted = [...catMap.values()].sort((a, b) => a.name.localeCompare(b.name, 'pl'));
    return [
      { value: '', label: 'Bez kategorii', iconName: 'tag' },
      ...sorted.map((c) => ({
        value: c.name,
        label: c.name,
        categoryName: c.name,
        iconKey: c.icon_key,
        count: c.count
      }))
    ];
  }

  const catPicker = searchableSelect({
    options: buildCategoryOptions(),
    value: f.category,
    placeholder: 'Wybierz kategorię...',
    searchPlaceholder: 'Szukaj kategorii...',
    showIcons: true,
    addNewLabel: 'Dodaj kategorię',
    onChange: (val) => {
      f.category = val;
    },
    onAddNew: () => {
      openNewCategoryModal({
        shopId: f.shop_id,
        onCreated: (item) => {
          if (item?.name) {
            catMap.set(item.name, { name: item.name, icon_key: item.icon_key || null, count: 0 });
            f.category = item.name;
            catPicker.setOptions(buildCategoryOptions());
            catPicker.setValue(item.name);
          }
        }
      });
    }
  });

  const UNIT_PRESETS = ['szt', 'kg', 'g', 'l', 'ml', 'op', 'kpl', 'm', 'm2', 'para', 'rolka'];
  const unitPillsWrap = h('div', { class: 'unit-pills-wrap' });
  const unitCustomInput = h('input', {
    type: 'text',
    class: 'input unit-custom-input',
    placeholder: 'Własna jednostka',
    value: f.unit,
    'aria-label': 'Jednostka miary',
    oninput: (e) => {
      f.unit = e.target.value;
      paintUnitPills();
    }
  });

  function paintUnitPills() {
    const cur = String(f.unit || '').trim().toLowerCase();
    unitPillsWrap.replaceChildren(
      ...UNIT_PRESETS.map((u) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip chip-xs',
            'aria-pressed': String(cur === u),
            onclick: () => {
              f.unit = u;
              unitCustomInput.value = u;
              paintUnitPills();
            }
          },
          u
        )
      )
    );
  }
  paintUnitPills();

  const VAT_PRESETS = [0, 5, 8, 23];
  const vatPillsWrap = h('div', { class: 'chip-group' });
  const vatCustomInput = h('input', {
    type: 'number',
    class: 'input vat-num-input',
    min: '0',
    max: '100',
    step: '0.5',
    value: String(f.vat_pct),
    'aria-label': 'Własna stawka VAT w procentach',
    oninput: (e) => {
      f.vat_pct = Math.max(0, Math.min(100, toNum(e.target.value)));
      paintVatPills();
    }
  });

  function paintVatPills() {
    const cur = Number(f.vat_pct);
    vatPillsWrap.replaceChildren(
      ...VAT_PRESETS.map((rate) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip chip-xs',
            'aria-pressed': String(Math.abs(cur - rate) < 0.01),
            onclick: () => {
              f.vat_pct = rate;
              vatCustomInput.value = String(rate);
              paintVatPills();
            }
          },
          `${rate}%`
        )
      )
    );
  }
  paintVatPills();

  function buildRepOptions() {
    const sup = suppliers.find((s) => String(s.id) === String(f.supplier_id));
    const supReps = sup ? (sup.reps || []).map((r) => ({ ...r, _supName: sup.name, _priority: true })) : [];
    const seen = new Set(supReps.map((r) => String(r.id)));
    const otherReps = suppliers.flatMap((s) =>
      (s.reps || [])
        .filter((r) => !seen.has(String(r.id)))
        .map((r) => ({ ...r, _supName: s.name, _priority: false }))
    );
    const list = sup && supReps.length ? [...supReps, ...otherReps] : [...supReps, ...otherReps];
    return [
      { value: '', label: 'Brak przedstawiciela' },
      ...list.map((r) => ({
        value: String(r.id),
        label: r.full_name,
        sub: [r.brand_scope, r._supName, r.phone].filter(Boolean).join(' · '),
        keywords: [r.full_name, r.brand_scope, r._supName, r.phone, r.email].filter(Boolean).join(' ')
      }))
    ];
  }

  const repPicker = searchableSelect({
    options: buildRepOptions(),
    value: f.sales_rep_id ? String(f.sales_rep_id) : '',
    placeholder: 'Wybierz przedstawiciela...',
    searchPlaceholder: 'Szukaj po imieniu, nazwisku lub marce...',
    onChange: (val) => {
      f.sales_rep_id = val;
    }
  });

  const primarySupPicker = searchableSelect({
    options: [
      { value: '', label: 'Brak dostawcy' },
      ...suppliers.map((s) => ({
        value: String(s.id),
        label: isMultiShop() && s.shop_name ? `${s.name} (${s.shop_name})` : s.name,
        sub: [s.nip ? `NIP ${s.nip}` : null, s.delivery_days ? `Dostawy: ${s.delivery_days}` : null].filter(Boolean).join(' · '),
        keywords: [s.name, s.nip, s.email, s.phone, s.shop_name].filter(Boolean).join(' ')
      }))
    ],
    value: f.supplier_id ? String(f.supplier_id) : '',
    placeholder: 'Wybierz głównego dostawcę...',
    searchPlaceholder: 'Wpisz nazwę hurtowni lub NIP...',
    onChange: (val) => {
      f.supplier_id = val;
      const pickedSup = suppliers.find((s) => String(s.id) === String(val));
      const repIds = new Set((pickedSup?.reps || []).map((r) => String(r.id)));
      if (f.sales_rep_id && pickedSup && repIds.size > 0 && !repIds.has(String(f.sales_rep_id))) {
        f.sales_rep_id = '';
      }
      repPicker.setOptions(buildRepOptions());
      repPicker.setValue(f.sales_rep_id ? String(f.sales_rep_id) : '');
      renderExtraSuppliers();
    }
  });

  function renderExtraSuppliers() {
    let pickedExtraId = '';
    const available = suppliers.filter(
      (s) => String(s.id) !== String(f.supplier_id) && !extraSuppliers.some((e) => e.supplier_id === s.id)
    );
    const addSupPicker = searchableSelect({
      options: [
        { value: '', label: 'Dodaj kolejnego dostawcę...' },
        ...available.map((s) => ({
          value: String(s.id),
          label: s.name,
          sub: [s.nip ? `NIP ${s.nip}` : null, s.delivery_days || null].filter(Boolean).join(' · ')
        }))
      ],
      value: '',
      placeholder: 'Dodaj kolejnego dostawcę...',
      searchPlaceholder: 'Szukaj dostawcy...',
      onChange: (val) => {
        pickedExtraId = val;
        const sup = suppliers.find((s) => String(s.id) === String(val));
        if (sup?.lead_time_days != null) addLeadInput.value = String(sup.lead_time_days);
      }
    });
    const addPriceInput = h('input', {
      type: 'number',
      class: 'input',
      style: { minHeight: '36px', padding: '4px 10px' },
      step: '0.01',
      min: '0',
      placeholder: 'Cena zakupu',
      value: String(round2(toNum(f.purchase_price)))
    });
    const addLeadInput = h('input', {
      type: 'number',
      class: 'input',
      style: { minHeight: '36px', padding: '4px 10px' },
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
        addSupPicker.el,
        addPriceInput,
        addLeadInput,
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-soft btn-sm',
            onclick: () => {
              const sid = Number(pickedExtraId);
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

  let saving = false;
  async function save() {
    if (saving) return;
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
        purchase_price: Math.max(0, round2(toNum(f.purchase_price))),
        lead_time_days: primarySup?.lead_time_days ?? 2,
        is_primary: true
      });
    }
    for (const es of extraSuppliers) {
      if (String(es.supplier_id) === String(f.supplier_id)) continue;
      suppliersPayload.push({
        supplier_id: es.supplier_id,
        sales_rep_id: es.sales_rep_id ?? null,
        purchase_price: Math.max(0, round2(es.purchase_price)),
        lead_time_days: es.lead_time_days,
        is_primary: false
      });
    }

    const skuVal = f.sku.trim() || (!isEdit ? `SKU-${Date.now().toString().slice(-6)}` : undefined);
    const shelfRaw = String(f.shelf_life_days ?? '').trim();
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
      purchase_price: Math.max(0, round2(toNum(f.purchase_price))),
      sell_price: Math.max(0, round2(toNum(f.sell_price))),
      vat_rate: Math.max(0, Math.min(100, round2(toNum(f.vat_pct)))),
      stock_qty: Math.max(0, round2(toNum(f.stock_qty))),
      min_stock: Math.max(0, round2(toNum(f.min_stock))),
      shelf_life_days: shelfRaw === '' ? null : Math.max(0, Math.round(toNum(shelfRaw))),
      supplier_id: f.supplier_id ? Number(f.supplier_id) : null,
      sales_rep_id: f.sales_rep_id ? Number(f.sales_rep_id) : null,
      suppliers: suppliersPayload
    };
    saving = true;
    try {
      if (isEdit) await api.put(`/products/${product.id}`, payload);
      else await api.post('/products', payload);
      close();
      emit('data-changed');
      toast(isEdit ? 'Zapisano produkt' : 'Dodano produkt', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      saving = false;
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

  function modalSection(icName, title, ...children) {
    return h(
      'section',
      { class: 'prod-modal-section' },
      h('h3', { class: 'prod-modal-sec-head' }, icon(icName, 15), title),
      ...children
    );
  }

  const form = h(
    'div',
    { class: 'view', style: { gap: '16px' } },
    modalSection(
      'package',
      'Dane produktu',
      h(
        'div',
        { class: 'form-grid' },
        !isEdit && shopPickerField(f.shop_id, (id) => { f.shop_id = id; }),
        field('Nazwa produktu', h('input', { type: 'text', class: 'input', value: f.name, oninput: (e) => { f.name = e.target.value; } }), true),
        field('Marka', h('input', { type: 'text', class: 'input', value: f.brand, oninput: (e) => { f.brand = e.target.value; } })),
        field('Producent', h('input', { type: 'text', class: 'input', value: f.manufacturer, oninput: (e) => { f.manufacturer = e.target.value; } })),
        field('Wielkość / wariant', h('input', { type: 'text', class: 'input', placeholder: 'np. 1L, 250g', value: f.variant_size, oninput: (e) => { f.variant_size = e.target.value; } })),
        field('Opakowanie zbiorcze', h('input', { type: 'number', class: 'input', min: '1', value: String(f.pack_size), oninput: (e) => { f.pack_size = e.target.value; } })),
        field('SKU', h('input', { type: 'text', class: 'input', value: f.sku, oninput: (e) => { f.sku = e.target.value; } })),
        field('EAN', h('input', { type: 'text', class: 'input', value: f.ean, oninput: (e) => { f.ean = e.target.value; } })),
        field('PLU', h('input', { type: 'text', class: 'input', value: f.plu, oninput: (e) => { f.plu = e.target.value; } }))
      )
    ),
    modalSection(
      'tag',
      'Kategoria i jednostka',
      h(
        'div',
        { class: 'form-grid' },
        field('Kategoria', catPicker.el),
        field('Podkategoria', h('input', { type: 'text', class: 'input', value: f.subcategory, oninput: (e) => { f.subcategory = e.target.value; } })),
        field(
          'Jednostka',
          h('div', { class: 'unit-control-box' }, unitPillsWrap, unitCustomInput),
          true
        )
      )
    ),
    modalSection(
      'banknote',
      'Ceny i VAT',
      h(
        'div',
        { class: 'form-grid' },
        field('Cena zakupu netto (zł)', h('input', { type: 'number', class: 'input', step: '0.01', min: '0', value: String(f.purchase_price), oninput: (e) => { f.purchase_price = e.target.value; } })),
        field('Cena sprzedaży brutto (zł)', h('input', { type: 'number', class: 'input', step: '0.01', min: '0', value: String(f.sell_price), oninput: (e) => { f.sell_price = e.target.value; } })),
        field(
          'Stawka VAT',
          h(
            'div',
            { class: 'vat-control-row' },
            vatPillsWrap,
            suffixedInput(vatCustomInput, '%')
          ),
          true
        )
      )
    ),
    modalSection(
      'layers',
      'Stan magazynowy',
      h(
        'div',
        { class: 'form-grid-3' },
        field('Stan obecny', h('input', { type: 'number', class: 'input', step: '0.1', min: '0', value: String(f.stock_qty), oninput: (e) => { f.stock_qty = e.target.value; } })),
        field('Stan minimalny', h('input', { type: 'number', class: 'input', step: '0.1', min: '0', value: String(f.min_stock), oninput: (e) => { f.min_stock = e.target.value; } })),
        field('Termin przydatności (dni)', h('input', { type: 'number', class: 'input', min: '0', value: String(f.shelf_life_days), oninput: (e) => { f.shelf_life_days = e.target.value; } }))
      )
    ),
    modalSection(
      'truck',
      'Dostawcy i przedstawiciel',
      h(
        'div',
        { class: 'form-grid' },
        field('Główny dostawca', primarySupPicker.el),
        field('Przedstawiciel handlowy', repPicker.el)
      ),
      extraSupWrap
    )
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

export async function openBulkCategoryModal(productIds, categories = [], onDone = null) {
  let apiCats = [];
  try {
    const res = await api.get('/categories');
    apiCats = res?.items || [];
  } catch {}
  const catMap = new Map();
  for (const c of apiCats) {
    if (c?.name) catMap.set(c.name, { name: c.name, icon_key: c.icon_key || null, count: Number(c.product_count ?? 0) });
  }
  for (const rawName of categories || []) {
    if (rawName && !catMap.has(rawName)) catMap.set(rawName, { name: rawName, icon_key: null, count: null });
  }

  function buildOpts() {
    return [...catMap.values()]
      .sort((a, b) => a.name.localeCompare(b.name, 'pl'))
      .map((c) => ({ value: c.name, label: c.name, categoryName: c.name, iconKey: c.icon_key, count: c.count }));
  }

  let opts = buildOpts();
  let category = opts[0]?.value || '';
  let subcategory = '';

  const catPicker = searchableSelect({
    options: opts,
    value: category,
    placeholder: 'Wybierz kategorię...',
    searchPlaceholder: 'Szukaj kategorii...',
    showIcons: true,
    addNewLabel: 'Dodaj kategorię',
    onChange: (val) => { category = val; },
    onAddNew: () => {
      openNewCategoryModal({
        onCreated: (item) => {
          if (item?.name) {
            catMap.set(item.name, { name: item.name, icon_key: item.icon_key || null, count: 0 });
            category = item.name;
            catPicker.setOptions(buildOpts());
            catPicker.setValue(item.name);
          }
        }
      });
    }
  });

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
      field('Kategoria', catPicker.el),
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
    receiptFormat: 'paper',
    eparagonKid: '',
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
  const formatWrap = h('div', { class: 'chip-group' });
  const kidInput = h('input', {
    type: 'text',
    class: 'input',
    placeholder: 'Kod KID z aplikacji e-Paragony MF (opcjonalnie)',
    value: state.eparagonKid,
    oninput: (e) => { state.eparagonKid = e.target.value; }
  });
  const kidWrap = h('div', { hidden: true }, field('Kod KID (HUB Paragonowy MF)', kidInput));

  function renderFormat() {
    formatWrap.replaceChildren(
      h(
        'button',
        {
          type: 'button',
          class: 'chip chip-xs',
          'aria-pressed': String(state.receiptFormat === 'paper'),
          onclick: () => {
            state.receiptFormat = 'paper';
            kidWrap.hidden = true;
            renderFormat();
          }
        },
        icon('receipt', 13),
        'Papierowy'
      ),
      h(
        'button',
        {
          type: 'button',
          class: 'chip chip-xs',
          'aria-pressed': String(state.receiptFormat === 'e_paragon'),
          onclick: () => {
            state.receiptFormat = 'e_paragon';
            kidWrap.hidden = false;
            renderFormat();
          }
        },
        icon('phone', 13),
        'e-Paragon (HUB MF)'
      )
    );
  }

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
        lineHeadRow([
          { label: 'Produkt' },
          { label: 'Ilość', right: true },
          { label: 'Cena brutto (zł)', right: true },
          { label: 'Wartość', right: true },
          { label: '' }
        ]),
        ...state.items.map((item, idx) => {
          const step = qtyStepForUnit(item.unit);
          const lineTotal = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_price)));
          const qtyInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: step === '0.5' ? '0.1' : '1',
            step,
            value: String(item.qty),
            'aria-label': `Ilość ${item.name}`,
            oninput: (e) => {
              item.qty = Math.max(0, toNum(e.target.value));
              lineTotal.textContent = fmt.money(item.qty * toNum(item.unit_price));
              renderTotal();
            }
          });
          const priceInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: '0',
            step: '0.01',
            value: String(round2(item.unit_price)),
            'aria-label': `Cena ${item.name}`,
            oninput: (e) => {
              item.unit_price = Math.max(0, toNum(e.target.value));
              lineTotal.textContent = fmt.money(toNum(item.qty) * item.unit_price);
              renderTotal();
            }
          });
          return h(
            'div',
            { class: 'line-row' },
            h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.name), h('div', { class: 'line-row-sub' }, item.stock_qty != null ? `Stan: ${fmt.num(item.stock_qty)} ${item.unit}` : item.unit)),
            suffixedInput(qtyInput, item.unit || 'szt'),
            suffixedInput(priceInput, 'zł'),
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
        receipt_format: state.receiptFormat,
        eparagon_kid: state.receiptFormat === 'e_paragon' ? state.eparagonKid.trim() : '',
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
  renderFormat();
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
      field('Forma paragonu', formatWrap),
      kidWrap,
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
        lineHeadRow([
          { label: 'Produkt' },
          { label: 'Ilość', right: true },
          { label: 'Cena netto (zł)', right: true },
          { label: 'Wartość', right: true },
          { label: '' }
        ]),
        ...state.items.map((item, idx) => {
          const step = qtyStepForUnit(item.unit);
          const lineTotal = h('div', { class: 'line-total' }, fmt.money(toNum(item.qty) * toNum(item.unit_cost)));
          const qtyInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: step === '0.5' ? '0.1' : '1',
            step,
            value: String(item.qty),
            'aria-label': `Ilość ${item.name}`,
            oninput: (e) => {
              item.qty = Math.max(0, toNum(e.target.value));
              lineTotal.textContent = fmt.money(item.qty * toNum(item.unit_cost));
              renderTotal();
            }
          });
          const costInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: '0',
            step: '0.01',
            value: String(round2(item.unit_cost)),
            'aria-label': `Cena netto ${item.name}`,
            oninput: (e) => {
              item.unit_cost = Math.max(0, toNum(e.target.value));
              lineTotal.textContent = fmt.money(toNum(item.qty) * item.unit_cost);
              renderTotal();
            }
          });
          return h(
            'div',
            { class: 'line-row' },
            h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.name), h('div', { class: 'line-row-sub' }, item.sku || item.unit)),
            suffixedInput(qtyInput, item.unit || 'szt'),
            suffixedInput(costInput, 'zł'),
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
          searchableSelect({
            options: [
              { value: '', label: 'Bez dostawcy' },
              ...suppliers.map((s) => ({
                value: String(s.id),
                label: s.name,
                sub: s.nip ? `NIP ${s.nip}` : ''
              }))
            ],
            value: state.supplierId ? String(state.supplierId) : '',
            placeholder: 'Wybierz dostawcę...',
            searchPlaceholder: 'Szukaj dostawcy...',
            onChange: (val) => { state.supplierId = val; }
          }).el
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

function buildVisitScheduleControl(initialValue, onChange) {
  const raw = String(initialValue || '');
  const low = raw.toLowerCase();
  let freq = low.includes('telefon')
    ? 'on_call'
    : low.includes('2')
      ? 'biweekly'
      : 'weekly';
  let daysVal = parseWeekdaySelection(raw).join(', ');

  const FREQ_OPTIONS = [
    { id: 'weekly', label: 'Co tydzień' },
    { id: 'biweekly', label: 'Co 2 tygodnie' },
    { id: 'on_call', label: 'Na telefon' }
  ];

  function serialize() {
    if (freq === 'on_call') {
      return daysVal ? `${daysVal} (na telefon)` : 'Na telefon';
    }
    if (!daysVal) return '';
    if (freq === 'biweekly') return `${daysVal} (co 2 tyg.)`;
    return `${daysVal} (co tydzień)`;
  }

  function emitChange() {
    onChange(serialize());
  }

  const daysControl = weekdayPicker({
    selectedDays: daysVal,
    multiple: true,
    onChange: (val) => {
      daysVal = val;
      if (daysVal && freq === 'on_call') {
        freq = 'weekly';
        paintFreq();
      }
      emitChange();
    }
  });

  const freqWrap = h('div', { class: 'chip-group' });
  function paintFreq() {
    freqWrap.replaceChildren(
      ...FREQ_OPTIONS.map((opt) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip chip-xs',
            'aria-pressed': String(freq === opt.id),
            onclick: () => {
              freq = opt.id;
              if (freq === 'on_call') {
                daysVal = '';
                daysControl.setDays('');
              }
              paintFreq();
              emitChange();
            }
          },
          opt.label
        )
      )
    );
  }

  paintFreq();
  emitChange();

  return h('div', { class: 'visit-schedule-box' }, daysControl.el, freqWrap);
}

function buildOptionalMinOrderField(obj) {
  return h(
    'details',
    { class: 'optional-details field-full', open: Number(obj.min_order_pln) > 0 || null },
    h(
      'summary',
      { class: 'optional-details-sum' },
      'Minimum logistyczne (opcjonalnie)',
      icon('chevronDown', 13)
    ),
    h(
      'div',
      { class: 'optional-details-body' },
      field(
        'Minimalna wartość zamówienia (zł)',
        suffixedInput(
          h('input', {
            type: 'number',
            class: 'input',
            min: '0',
            step: '10',
            placeholder: 'np. 500 (zostaw puste jeśli brak)',
            value: Number(obj.min_order_pln) > 0 ? String(obj.min_order_pln) : '',
            oninput: (e) => { obj.min_order_pln = e.target.value; }
          }),
          'zł'
        )
      )
    )
  );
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
    address: '',
    bank_account: '',
    vat_status: '',
    vat_checked_at: '',
    vat_request_id: '',
    lead_time_days: 2,
    delivery_days: 'Wt, Pt',
    cutoff_hour: '14:00',
    min_order_pln: '',
    payment_terms_days: 14,
    notes: ''
  };
  let vatBusy = false;
  const rep = {
    supplier_id: suppliers[0]?.id || '',
    full_name: '',
    brand_scope: '',
    phone: '',
    email: '',
    visit_day: 'Wt (co tydzień)',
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
      const daysPicker = weekdayPicker({
        selectedDays: sup.delivery_days,
        multiple: true,
        onChange: (val) => { sup.delivery_days = val; }
      });

      async function lookupNipFromMf() {
        const clean = sup.nip.replace(/\D+/g, '');
        if (clean.length !== 10 || vatBusy) {
          if (clean.length !== 10) toast('Wpisz 10-cyfrowy NIP', 'crit');
          return;
        }
        vatBusy = true;
        paint();
        try {
          const res = await api.get(`/vat/nip/${clean}`);
          if (res?.ok && res?.found) {
            if (res.name) sup.name = res.name;
            if (res.address) sup.address = res.address;
            if (Array.isArray(res.account_numbers) && res.account_numbers.length) sup.bank_account = res.account_numbers[0];
            sup.vat_status = res.status_vat || '';
            sup.vat_checked_at = res.request_date_time || res.checked_date || '';
            sup.vat_request_id = res.request_id || '';
            toast(`Pobrano z Białej Listy MF (${sup.vat_status || 'OK'})`, 'ok');
          } else {
            toast(res?.error || 'Nie znaleziono NIP w Wykazie Podatników VAT', 'crit');
          }
        } catch (err) {
          toastError(err);
        } finally {
          vatBusy = false;
          paint();
        }
      }

      const nipRow = h(
        'div',
        { class: 'inline-action-row' },
        h('input', { type: 'text', class: 'input', placeholder: '10 cyfr', value: sup.nip, oninput: (e) => { sup.nip = e.target.value; } }),
        h(
          'button',
          { type: 'button', class: 'btn btn-soft btn-sm', disabled: vatBusy, onclick: lookupNipFromMf },
          icon('search', 13),
          vatBusy ? 'Szukam...' : 'Pobierz z MF'
        )
      );

      formSlot.replaceChildren(
        h(
          'div',
          { class: 'form-grid' },
          shopPickerField(sup.shop_id, (id) => { sup.shop_id = id; }),
          field('NIP (auto-uzupełnianie z Białej Listy MF)', nipRow, true),
          sup.vat_status &&
            h(
              'div',
              { class: 'field field-full' },
              h(
                'div',
                { class: 'chip-group' },
                badge(`VAT: ${sup.vat_status}`, sup.vat_status === 'Czynny' ? 'ok' : 'warn', sup.vat_status === 'Czynny' ? 'check' : 'alertTriangle'),
                sup.vat_request_id && badge(`ID MF: ${sup.vat_request_id}`, 'neutral')
              )
            ),
          field('Nazwa dostawcy', h('input', { type: 'text', class: 'input', value: sup.name, oninput: (e) => { sup.name = e.target.value; } }), true),
          field('Telefon', h('input', { type: 'text', class: 'input', value: sup.phone, oninput: (e) => { sup.phone = e.target.value; } })),
          field('E-mail', h('input', { type: 'email', class: 'input', value: sup.email, oninput: (e) => { sup.email = e.target.value; } })),
          field('Numer konta bankowego', h('input', { type: 'text', class: 'input', placeholder: '26 cyfr (z Białej Listy)', value: sup.bank_account, oninput: (e) => { sup.bank_account = e.target.value; } }), true),
          field('Adres', h('input', { type: 'text', class: 'input', value: sup.address, oninput: (e) => { sup.address = e.target.value; } }), true),
          field('Dni dostaw', daysPicker.el, true),
          field('Godzina graniczna', h('input', { type: 'text', class: 'input', value: sup.cutoff_hour, oninput: (e) => { sup.cutoff_hour = e.target.value; } })),
          field('Czas dostawy (dni)', h('input', { type: 'number', class: 'input', min: '0', value: String(sup.lead_time_days), oninput: (e) => { sup.lead_time_days = e.target.value; } })),
          field('Termin płatności (dni)', h('input', { type: 'number', class: 'input', min: '0', value: String(sup.payment_terms_days), oninput: (e) => { sup.payment_terms_days = e.target.value; } })),
          buildOptionalMinOrderField(sup),
          field('Uwagi', h('input', { type: 'text', class: 'input', value: sup.notes, oninput: (e) => { sup.notes = e.target.value; } }), true)
        )
      );
    } else {
      const repSupPicker = searchableSelect({
        options: suppliers.map((s) => ({
          value: String(s.id),
          label: s.name,
          sub: s.nip ? `NIP ${s.nip}` : ''
        })),
        value: rep.supplier_id ? String(rep.supplier_id) : '',
        placeholder: 'Wybierz dostawcę...',
        searchPlaceholder: 'Szukaj dostawcy...',
        onChange: (val) => { rep.supplier_id = val; }
      });
      formSlot.replaceChildren(
        h(
          'div',
          { class: 'form-grid' },
          field('Dostawca', repSupPicker.el, true),
          field('Imię i nazwisko', h('input', { type: 'text', class: 'input', value: rep.full_name, oninput: (e) => { rep.full_name = e.target.value; } })),
          field('Marki / asortyment', h('input', { type: 'text', class: 'input', placeholder: 'np. Mlekpol, Łaciate', value: rep.brand_scope, oninput: (e) => { rep.brand_scope = e.target.value; } })),
          field('Telefon', h('input', { type: 'text', class: 'input', value: rep.phone, oninput: (e) => { rep.phone = e.target.value; } })),
          field('E-mail', h('input', { type: 'email', class: 'input', value: rep.email, oninput: (e) => { rep.email = e.target.value; } })),
          field('Dzień wizyt', buildVisitScheduleControl(rep.visit_day, (val) => { rep.visit_day = val; }), true),
          field('Uwagi', h('input', { type: 'text', class: 'input', value: rep.notes, oninput: (e) => { rep.notes = e.target.value; } }), true)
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
          address: sup.address.trim(),
          bank_account: sup.bank_account.trim(),
          vat_status: sup.vat_status.trim(),
          vat_checked_at: sup.vat_checked_at.trim(),
          vat_request_id: sup.vat_request_id.trim(),
          lead_time_days: Math.max(0, Math.round(toNum(sup.lead_time_days))),
          delivery_days: sup.delivery_days.trim(),
          cutoff_hour: sup.cutoff_hour.trim(),
          min_order_pln: sup.min_order_pln === '' ? 0 : round2(toNum(sup.min_order_pln)),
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
        lineHeadRow(
          [
            { label: 'Produkt' },
            { label: 'Ilość', right: true },
            { label: 'Cena netto (zł)', right: true },
            { label: 'VAT' },
            { label: 'Brutto', right: true },
            { label: '' }
          ],
          'line-head-inv'
        ),
        ...state.items.map((item, idx) => {
          const step = qtyStepForUnit(item.unit);
          const lineGross = h('div', { class: 'line-total' }, fmt.money(round2(toNum(item.qty) * toNum(item.unit_price_net) * (1 + Number(item.vat_rate || 0)))));
          const updateLine = () => {
            lineGross.textContent = fmt.money(round2(toNum(item.qty) * toNum(item.unit_price_net) * (1 + Number(item.vat_rate || 0))));
            renderTotals();
          };
          const qtyInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: step === '0.5' ? '0.1' : '1',
            step,
            value: String(item.qty),
            'aria-label': `Ilość ${item.raw_name || 'pozycji'}`,
            oninput: (e) => { item.qty = Math.max(0, toNum(e.target.value)); updateLine(); }
          });
          const priceInput = h('input', {
            type: 'number',
            class: 'line-input',
            min: '0',
            step: '0.01',
            value: String(round2(item.unit_price_net)),
            'aria-label': `Cena netto ${item.raw_name || 'pozycji'}`,
            oninput: (e) => { item.unit_price_net = Math.max(0, toNum(e.target.value)); updateLine(); }
          });
          return h(
            'div',
            { class: 'line-row line-row-inv' },
            item.product_id
              ? h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.raw_name), h('div', { class: 'line-row-sub' }, item.ean || item.unit))
              : h('input', { type: 'text', class: 'line-input', placeholder: 'Nazwa pozycji', value: item.raw_name, oninput: (e) => { item.raw_name = e.target.value; } }),
            suffixedInput(qtyInput, item.unit || 'szt'),
            suffixedInput(priceInput, 'zł'),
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
          searchableSelect({
            options: [
              { value: '', label: 'Wpisz ręcznie' },
              ...suppliers.map((s) => ({
                value: String(s.id),
                label: s.name,
                sub: s.nip ? `NIP ${s.nip}` : ''
              }))
            ],
            value: state.supplier_id ? String(state.supplier_id) : '',
            placeholder: 'Wpisz ręcznie lub wybierz...',
            searchPlaceholder: 'Szukaj dostawcy po nazwie lub NIP...',
            onChange: (val) => {
              state.supplier_id = val;
              const sup = suppliers.find((s) => String(s.id) === String(state.supplier_id));
              if (sup) {
                state.counterparty = sup.name;
                state.counterparty_nip = sup.nip || '';
                counterpartyInput.value = sup.name;
                nipInput.value = sup.nip || '';
              }
            }
          }).el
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

export function openAccountingExportModal() {
  const now = new Date();
  const firstOfMonth = new Date(now.getFullYear(), now.getMonth(), 1);
  const prevStart = new Date(now.getFullYear(), now.getMonth() - 1, 1);
  const prevEnd = new Date(now.getFullYear(), now.getMonth(), 0);
  const last30 = addDays(-29);

  const range = {
    from: isoDate(last30),
    to: isoDate(now)
  };

  const summarySlot = h('div');
  const fromInput = h('input', {
    type: 'date',
    class: 'input',
    value: range.from,
    onchange: (e) => { range.from = e.target.value; loadSummary(); }
  });
  const toInput = h('input', {
    type: 'date',
    class: 'input',
    value: range.to,
    onchange: (e) => { range.to = e.target.value; loadSummary(); }
  });

  function setPreset(a, b) {
    range.from = isoDate(a);
    range.to = isoDate(b);
    fromInput.value = range.from;
    toInput.value = range.to;
    loadSummary();
  }

  function downloadUrl(fmtKey) {
    return `/api/accounting/export?format=${encodeURIComponent(fmtKey)}&date_from=${encodeURIComponent(range.from)}&date_to=${encodeURIComponent(range.to)}`;
  }

  async function loadSummary() {
    summarySlot.replaceChildren(loadingState('Liczenie zestawienia...'));
    try {
      const s = await api.get(`/accounting/summary?date_from=${encodeURIComponent(range.from)}&date_to=${encodeURIComponent(range.to)}`);
      const p = s?.purchases || {};
      const f = s?.sales_invoices || {};
      const pos = s?.pos_receipts || {};
      const pz = s?.pz_documents || {};
      summarySlot.replaceChildren(
        h(
          'div',
          { class: 'day-drawer-metrics' },
          h(
            'div',
            { class: 'day-metric' },
            h('span', { class: 'day-metric-label' }, `Faktury zakupu (${fmt.num(p.count || 0)})`),
            h('strong', { class: 'day-metric-val num' }, fmt.money(p.gross || 0)),
            h('span', { class: 'prod-sub' }, `VAT ${fmt.money(p.vat || 0)}`)
          ),
          h(
            'div',
            { class: 'day-metric' },
            h('span', { class: 'day-metric-label' }, `Sprzedaż FS + POS`),
            h('strong', { class: 'day-metric-val num' }, fmt.money((f.gross || 0) + (pos.total_gross || 0))),
            h('span', { class: 'prod-sub' }, `${fmt.num(pos.count || 0)} par. (e-Paragony: ${fmt.num(pos.eparagon_count || 0)})`)
          ),
          h(
            'div',
            { class: 'day-metric' },
            h('span', { class: 'day-metric-label' }, 'Magazyn (PZ)'),
            h('strong', { class: 'day-metric-val num' }, `${fmt.num(pz.count || 0)} dok.`),
            h('span', { class: 'prod-sub' }, fmt.money(pz.total_pln || 0))
          )
        )
      );
    } catch (err) {
      summarySlot.replaceChildren(h('div', { class: 'section-meta' }, err?.message || 'Nie udało się pobrać podsumowania'));
    }
  }

  const { close } = openModal({
    title: 'Eksport dla księgowości',
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      h(
        'div',
        { class: 'chip-group' },
        h('button', { type: 'button', class: 'chip chip-xs', onclick: () => setPreset(firstOfMonth, now) }, 'Bieżący miesiąc'),
        h('button', { type: 'button', class: 'chip chip-xs', onclick: () => setPreset(prevStart, prevEnd) }, 'Poprzedni miesiąc'),
        h('button', { type: 'button', class: 'chip chip-xs', onclick: () => setPreset(last30, now) }, 'Ostatnie 30 dni')
      ),
      h('div', { class: 'form-grid' }, field('Od dnia', fromInput), field('Do dnia', toInput)),
      summarySlot,
      h(
        'div',
        { class: 'chip-group' },
        h('a', { class: 'btn btn-primary btn-sm', href: downloadUrl('zip'), onclick: (e) => { e.currentTarget.href = downloadUrl('zip'); } }, icon('upload', 14), 'Pełna paczka (ZIP)'),
        h('a', { class: 'btn btn-soft btn-sm', href: downloadUrl('jpk_mag'), onclick: (e) => { e.currentTarget.href = downloadUrl('jpk_mag'); } }, icon('fileText', 13), 'JPK_MAG (XML)'),
        h('a', { class: 'btn btn-sm', href: downloadUrl('vat_csv'), onclick: (e) => { e.currentTarget.href = downloadUrl('vat_csv'); } }, 'Rejestr VAT (CSV)'),
        h('a', { class: 'btn btn-sm', href: downloadUrl('sales_csv'), onclick: (e) => { e.currentTarget.href = downloadUrl('sales_csv'); } }, 'Raport kasowy (CSV)')
      )
    ),
    footer: h('div', { class: 'modal-foot-right' }, h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Zamknij'))
  });

  loadSummary();
}

export function openKsefSendResultModal(res) {
  const qr = res?.qr || null;
  const qrWrap = qr?.qr_svg ? h('div', { class: 'ksef-qr-pair' }) : null;
  if (qrWrap && qr?.qr_svg) {
    const qr1 = h('div', { class: 'ksef-qr-box' });
    qr1.innerHTML = qr.qr_svg;
    qrWrap.append(qr1);
    if (qr?.cert_signed && qr?.cert_qr_svg) {
      const qr2 = h('div', { class: 'ksef-qr-box' });
      qr2.innerHTML = qr.cert_qr_svg;
      qrWrap.append(qr2);
    }
  }
  const { close } = openModal({
    title: res?.mode === 'offline24' ? 'Faktura w trybie offline24 (KSeF)' : 'Wysyłka do KSeF 2.0',
    small: !qr?.cert_signed,
    body: h(
      'div',
      { class: 'view', style: { gap: '12px' } },
      h(
        'div',
        { class: 'chip-group' },
        badge(res?.mode === 'offline24' ? 'Tryb offline24' : (res?.ok ? 'Wysłano do KSeF' : 'Wymaga konfiguracji'), res?.ok ? 'ok' : 'warn'),
        res?.auto_fallback && badge('Auto-fallback (brak sieci)', 'warn', 'lock'),
        qr?.cert_signed && badge('Podpisano: Certyfikat Typ 2', 'ok', 'shield'),
        qr?.submit_deadline && badge(`Dosłać do: ${fmt.date(qr.submit_deadline)}`, 'accent')
      ),
      res?.message && h('div', { class: 'section-meta' }, res.message),
      res?.error && h('div', { class: 'section-meta' }, res.error),
      qrWrap,
      qr?.verification_url &&
        h(
          'div',
          { class: 'ksef-qr-meta' },
          h('span', { class: 'prod-sub' }, 'KOD I (OFFLINE):'),
          h('code', { class: 'system-code' }, qr.verification_url)
        ),
      qr?.cert_signed && qr?.cert_qr_url &&
        h(
          'div',
          { class: 'ksef-qr-meta' },
          h('span', { class: 'prod-sub' }, `KOD II (CERTYFIKAT · nr ${qr.cert_serial || ''}):`),
          h('code', { class: 'system-code' }, qr.cert_qr_url)
        ),
      res?.invoice?.id &&
        h(
          'a',
          { class: 'btn btn-soft btn-sm', href: `/api/invoices/${res.invoice.id}/fa3-xml` },
          icon('fileText', 13),
          'Pobierz plik FA(3) XML'
        )
    ),
    footer: h('div', { class: 'modal-foot-right' }, h('button', { type: 'button', class: 'btn btn-primary', onclick: () => close() }, 'Gotowe'))
  });
}

export async function openKsefModal() {
  const statusSlot = h('div');
  const resultSlot = h('div');
  let status = null;
  let busy = false;

  const fileInput = h('input', {
    type: 'file',
    accept: '.xml',
    hidden: true,
    onchange: async (e) => {
      const f = e.target.files?.[0];
      if (!f) return;
      fileInput.value = '';
      busy = true;
      paint();
      try {
        const fd = new FormData();
        fd.append('file', f);
        fd.append('doc_type', 'purchase');
        const res = await api.post('/ksef/import-xml', fd);
        emit('data-changed');
        const msg = res?.duplicate
          ? 'Ta faktura KSeF jest już w bazie'
          : `Zaimportowano fakturę FA(3) (${res?.matched_items || 0}/${res?.total_items || 0} dopasowanych pozycji)`;
        toast(msg, 'ok');
        resultSlot.replaceChildren(
          h(
            'div',
            { class: 'summary-strip' },
            h('span', null, `${res?.invoice?.doc_number || ''} · ${res?.invoice?.counterparty || ''}`),
            res?.invoice &&
              !res.invoice.linked_receipt_id &&
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-primary btn-sm',
                  onclick: () => {
                    close();
                    openConfirmInvoiceReceiveModal(res.invoice);
                  }
                },
                icon('inbox', 13),
                'Przyjmij PZ'
              )
          )
        );
      } catch (err) {
        toastError(err);
      } finally {
        busy = false;
        paint();
      }
    }
  });

  async function importSample() {
    if (busy) return;
    busy = true;
    paint();
    try {
      const res = await api.post('/ksef/import-sample', {});
      emit('data-changed');
      toast(
        res?.duplicate
          ? 'Przykładowa faktura FA(3) jest już na liście'
          : `Wczytano FA(3): dopasowano ${res?.matched_items || 0}/${res?.total_items || 0} pozycji`,
        'ok'
      );
      resultSlot.replaceChildren(
        h(
          'div',
          { class: 'summary-strip' },
          h('span', null, `${res?.invoice?.doc_number || ''} · ${res?.invoice?.counterparty || ''} (${fmt.money(res?.invoice?.total_gross || 0)})`),
          res?.invoice &&
            !res.invoice.linked_receipt_id &&
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-primary btn-sm',
                onclick: () => {
                  close();
                  openConfirmInvoiceReceiveModal(res.invoice);
                }
              },
              icon('inbox', 13),
              'Przyjmij PZ'
            )
        )
      );
    } catch (err) {
      toastError(err);
    } finally {
      busy = false;
      paint();
    }
  }

  async function syncLive() {
    if (busy) return;
    busy = true;
    paint();
    try {
      const res = await api.post('/ksef/sync', { days: 30 });
      if (res?.ok) {
        emit('data-changed');
        toast(`KSeF: pobrano ${res.imported || 0} nowych faktur`, 'ok');
      } else {
        toast(res?.error || 'Skonfiguruj NIP i token KSeF w Ustawieniach', 'crit');
      }
    } catch (err) {
      toastError(err);
    } finally {
      busy = false;
      paint();
    }
  }

  function paint() {
    statusSlot.replaceChildren(
      h(
        'div',
        { class: 'summary-strip' },
        h(
          'div',
          { class: 'chip-group' },
          badge(`Środowisko: ${(status?.env || 'test').toUpperCase()}`, 'accent'),
          status?.configured
            ? badge(`Token: ${status.masked_token || 'aktywny'}`, 'ok', 'check')
            : badge('Tryb bez tokena (pliki FA(3))', 'neutral')
        ),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-ghost btn-sm',
            onclick: () => {
              close();
              openSettingsModal();
            }
          },
          icon('settings', 13),
          'Konfiguracja KSeF'
        )
      )
    );
  }

  const { close } = openModal({
    title: 'KSeF 2.0 (e-Faktury FA(3))',
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      statusSlot,
      h(
        'div',
        { class: 'hub-grid' },
        h(
          'button',
          { type: 'button', class: 'hub-tile', disabled: busy, onclick: syncLive },
          h('span', { class: 'hub-icon page-icon-accent' }, icon('refresh', 18)),
          h('span', { class: 'hub-text' }, h('span', { class: 'hub-title' }, 'Pobierz z KSeF (live)'), h('span', { class: 'hub-hint' }, 'Synchronizacja faktur zakupu po tokenie MF'))
        ),
        h(
          'button',
          { type: 'button', class: 'hub-tile', disabled: busy, onclick: () => fileInput.click() },
          h('span', { class: 'hub-icon page-icon-ok' }, icon('upload', 18)),
          h('span', { class: 'hub-text' }, h('span', { class: 'hub-title' }, 'Wczytaj XML FA(3)'), h('span', { class: 'hub-hint' }, 'Import faktury XML i szybkie przyjęcie PZ'))
        )
      ),
      h(
        'div',
        { class: 'chip-group' },
        h('button', { type: 'button', class: 'btn btn-soft btn-sm', disabled: busy, onclick: importSample }, icon('fileText', 13), 'Wczytaj przykładową fakturę FA(3)')
      ),
      fileInput,
      resultSlot
    ),
    footer: h('div', { class: 'modal-foot-right' }, h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Zamknij'))
  });

  paint();
  try {
    status = await api.get('/ksef/status');
    paint();
  } catch {}
}

export async function openRegisterConnectModal(reg) {
  const f = {
    name: reg.name || '',
    model: reg.model || '',
    protocol: reg.protocol || 'Posnet',
    connection_type: reg.connection_type || 'lan_tcp',
    endpoint: reg.endpoint || '',
    watch_folder: reg.watch_folder || '',
    baud_rate: Number(reg.baud_rate) || 9600,
    webhook_token: reg.webhook_token || ''
  };
  let ports = [];
  let testOut = null;
  let busy = false;

  const modeSlot = h('div');
  const fieldsSlot = h('div');
  const statusSlot = h('div');

  const MODES = [
    { id: 'lan_tcp', label: 'Sieć LAN (IP:port)' },
    { id: 'serial_com', label: 'Kabel USB / COM' },
    { id: 'folder_watch', label: 'Folder wymiany (PC-Market / Kasiarz)' },
    { id: 'webhook', label: 'Webhook REST (POS)' }
  ];

  async function detectPorts() {
    try {
      const res = await api.get('/pos/serial-ports');
      ports = res?.ports || [];
      if (ports.length && !f.endpoint) f.endpoint = ports[0].port;
      paintFields();
      toast(ports.length ? `Wykryto porty: ${ports.map((p) => p.port).join(', ')}` : 'Nie wykryto podłączonych portów COM');
    } catch (err) {
      toastError(err);
    }
  }

  async function saveConfig({ silent = false } = {}) {
    const res = await api.put(`/pos/registers/${reg.id}`, {
      name: f.name.trim() || reg.name,
      model: f.model.trim(),
      protocol: f.protocol.trim(),
      connection_type: f.connection_type,
      endpoint: f.endpoint.trim(),
      watch_folder: f.watch_folder.trim(),
      baud_rate: Number(f.baud_rate) || 9600
    });
    if (res?.item) {
      f.webhook_token = res.item.webhook_token || f.webhook_token;
    }
    emit('data-changed');
    if (!silent) toast('Zapisano ustawienia kasy', 'ok');
    return res?.item;
  }

  async function runTest() {
    if (busy) return;
    busy = true;
    paintStatus();
    try {
      await saveConfig({ silent: true });
      testOut = await api.post(`/pos/registers/${reg.id}/test`, {});
      emit('data-changed');
    } catch (err) {
      testOut = { ok: false, message: err?.message || 'Błąd testu połączenia' };
    } finally {
      busy = false;
      paintStatus();
    }
  }

  async function pollNow() {
    if (busy) return;
    busy = true;
    paintStatus();
    try {
      await saveConfig({ silent: true });
      const res = await api.post(`/pos/registers/${reg.id}/poll-folder`, {});
      emit('data-changed');
      testOut = {
        ok: !(res?.errors?.length),
        message: `Przetworzono plików: ${res?.processed_files || 0}, wczytano paragonów: ${res?.receipts_imported || 0}`
      };
    } catch (err) {
      testOut = { ok: false, message: err?.message || 'Błąd skanowania folderu' };
    } finally {
      busy = false;
      paintStatus();
    }
  }

  async function sendTestReceipt() {
    if (busy) return;
    busy = true;
    paintStatus();
    try {
      const pRes = await api.get('/products?sort=stock_desc&page_size=1');
      const prod = pRes?.items?.[0];
      if (!prod) {
        toast('Brak produktów w sklepie do testowego paragonu', 'crit');
        return;
      }
      const res = await api.post(`/pos/registers/${reg.id}/webhook`, {
        payment_method: 'blik',
        receipt_format: 'e_paragon',
        eparagon_kid: 'KID-TEST-01',
        cashier_name: 'Test kasy',
        items: [{ sku: prod.sku, qty: 1, unit_price: prod.sell_price }]
      });
      emit('data-changed');
      testOut = { ok: true, message: `Odebrano testowy e-Paragon (${prod.name}, -1 ${prod.unit || 'szt'})` };
      toast('Odebrano testowy e-Paragon z kasy', 'ok');
    } catch (err) {
      testOut = { ok: false, message: err?.message || 'Nie udało się wysłać paragonu' };
    } finally {
      busy = false;
      paintStatus();
    }
  }

  function paintModes() {
    modeSlot.replaceChildren(
      h(
        'div',
        { class: 'chip-group' },
        MODES.map((m) =>
          h(
            'button',
            {
              type: 'button',
              class: 'chip chip-xs',
              'aria-pressed': String(f.connection_type === m.id),
              onclick: () => {
                f.connection_type = m.id;
                testOut = null;
                paintModes();
                paintFields();
                paintStatus();
              }
            },
            m.label
          )
        )
      )
    );
  }

  function paintFields() {
    const modeGuides = {
      lan_tcp: 'Wpisz adres IP i port kasy z jej menu sieciowego (np. Posnet :6001, Novitus :2001, Elzab :4001) i kliknij Testuj połączenie.',
      serial_com: 'Podłącz kasę kablem USB lub RS232, kliknij Wykryj COM i ustaw taką samą prędkość jak w menu serwisowym kasy.',
      folder_watch: 'Wskaż folder, do którego PC-Market, Kasiarz GT lub SCServer zapisuje raporty sprzedaży CSV/JSON. Stok wczyta pliki i przeniesie je do processed/.',
      webhook: 'Wklej poniższy adres i nagłówek X-POS-Token w systemie POS lub skrypcie stanowiskowym, aby każdy paragon automatycznie zdejmował stan.'
    };

    const common = h(
      'div',
      { class: 'form-grid' },
      field('Nazwa stanowiska', h('input', { type: 'text', class: 'input', value: f.name, oninput: (e) => { f.name = e.target.value; } })),
      field('Model kasy', h('input', { type: 'text', class: 'input', value: f.model, oninput: (e) => { f.model = e.target.value; } })),
      field(
        'Protokół',
        h(
          'select',
          { class: 'select', onchange: (e) => { f.protocol = e.target.value; } },
          ['Posnet', 'Novitus XML', 'Elzab STX', 'PC-POS / CSV'].map((p) => h('option', { value: p, selected: f.protocol === p }, p))
        ),
        true
      )
    );

    const guideBox = h('div', { class: 'pos-guide-box' }, modeGuides[f.connection_type] || '');

    let modeSpecific = null;
    if (f.connection_type === 'lan_tcp') {
      modeSpecific = field(
        'Adres IP i port kasy w sieci sklepu',
        h('input', {
          type: 'text',
          class: 'input',
          placeholder: 'np. 192.168.1.50:6001 (Posnet) lub 192.168.1.51:2001 (Novitus)',
          value: f.endpoint,
          oninput: (e) => { f.endpoint = e.target.value; }
        }),
        true
      );
    } else if (f.connection_type === 'serial_com') {
      modeSpecific = h(
        'div',
        { class: 'form-grid' },
        field(
          'Port COM / USB',
          h(
            'div',
            { class: 'inline-action-row' },
            h('input', {
              type: 'text',
              class: 'input',
              placeholder: 'np. COM3',
              value: f.endpoint,
              oninput: (e) => { f.endpoint = e.target.value; }
            }),
            h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: detectPorts }, icon('refresh', 13), 'Wykryj COM')
          )
        ),
        field(
          'Prędkość (Baudrate)',
          h(
            'select',
            { class: 'select', onchange: (e) => { f.baud_rate = Number(e.target.value); } },
            [9600, 19200, 38400, 57600, 115200].map((b) => h('option', { value: String(b), selected: f.baud_rate === b }, `${b} bps`))
          )
        )
      );
    } else if (f.connection_type === 'folder_watch') {
      modeSpecific = field(
        'Folder z eksportami sprzedaży (PC-Market / Kasiarz GT / SCServer)',
        h('input', {
          type: 'text',
          class: 'input',
          placeholder: 'np. C:\\Sklep\\EksportKasy',
          value: f.watch_folder,
          oninput: (e) => { f.watch_folder = e.target.value; }
        }),
        true
      );
    } else {
      const hookUrl = `${window.location.origin}/api/pos/registers/${reg.id}/webhook`;
      const sampleJson = JSON.stringify({ payment_method: 'card', receipt_format: 'paper', items: [{ ean: '5900000000000', qty: 1 }] });
      const copyVal = async (val, lbl) => {
        try {
          await navigator.clipboard.writeText(val);
          toast(`Skopiowano: ${lbl}`, 'ok');
        } catch {
          toast('Nie udało się skopiować do schowka', 'crit');
        }
      };
      modeSpecific = h(
        'div',
        { class: 'view', style: { gap: '10px' } },
        field(
          'Adres Webhook (POST JSON)',
          h(
            'div',
            { class: 'inline-action-row' },
            h('code', { class: 'system-code', style: { flex: '1', overflow: 'hidden', textOverflow: 'ellipsis' } }, hookUrl),
            h('button', { type: 'button', class: 'btn btn-sm', onclick: () => copyVal(hookUrl, 'adres webhooka') }, icon('copy', 13), 'Kopiuj')
          )
        ),
        field(
          'Nagłówek X-POS-Token',
          h(
            'div',
            { class: 'inline-action-row' },
            h('code', { class: 'system-code', style: { flex: '1', overflow: 'hidden', textOverflow: 'ellipsis' } }, f.webhook_token || 'Zapisz aby wygenerować'),
            f.webhook_token && h('button', { type: 'button', class: 'btn btn-sm', onclick: () => copyVal(f.webhook_token, 'token X-POS-Token') }, icon('copy', 13), 'Kopiuj'),
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-ghost btn-sm',
                onclick: async () => {
                  try {
                    const res = await api.put(`/pos/registers/${reg.id}`, { regenerate_token: true });
                    if (res?.item?.webhook_token) {
                      f.webhook_token = res.item.webhook_token;
                      paintFields();
                      toast('Wygenerowano nowy token kasy', 'ok');
                    }
                  } catch (err) {
                    toastError(err);
                  }
                }
              },
              icon('refresh', 13),
              'Nowy token'
            )
          )
        ),
        h(
          'div',
          { class: 'inline-action-row' },
          h('span', { class: 'section-meta' }, 'Przykład JSON do testu z zewnętrznego POS:'),
          h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => copyVal(sampleJson, 'przykład JSON') }, icon('copy', 12), 'Kopiuj JSON')
        )
      );
    }

    fieldsSlot.replaceChildren(h('div', { class: 'view', style: { gap: '12px' } }, guideBox, common, modeSpecific));
  }

  function paintStatus() {
    mount(
      statusSlot,
      h(
        'div',
        { class: 'chip-group' },
        h('button', { type: 'button', class: 'btn btn-soft btn-sm', disabled: busy, onclick: runTest }, icon('zap', 13), busy ? 'Sprawdzam...' : 'Testuj połączenie'),
        f.connection_type === 'folder_watch' &&
          h('button', { type: 'button', class: 'btn btn-sm', disabled: busy, onclick: pollNow }, icon('refresh', 13), 'Skanuj folder teraz'),
        h('button', { type: 'button', class: 'btn btn-sm', disabled: busy, onclick: sendTestReceipt }, icon('receipt', 13), 'Wyślij testowy e-Paragon')
      ),
      testOut &&
        h(
          'div',
          { class: 'summary-strip', style: { marginTop: '8px' } },
          h('span', { class: ['test-feedback', testOut.ok ? 'tone-ok' : 'tone-crit'] }, icon(testOut.ok ? 'check' : 'alertCircle', 13), testOut.message || '')
        )
    );
  }

  paintModes();
  paintFields();
  paintStatus();

  const { close } = openModal({
    title: `Połączenie kasy: ${reg.name} (${reg.code})`,
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      modeSlot,
      fieldsSlot,
      statusSlot,
      h(
        'div',
        { class: 'summary-strip' },
        h('span', { class: 'section-meta' }, 'Wyślij kartotekę towarów (PLU + PTU A/B/C/D) na kasę:'),
        h(
          'div',
          { class: 'chip-group' },
          h('a', { class: 'btn btn-sm', href: `/api/pos/plu-export?format=posnet_csv&shop_id=${reg.shop_id}` }, 'Posnet CSV'),
          h('a', { class: 'btn btn-sm', href: `/api/pos/plu-export?format=novitus_xml&shop_id=${reg.shop_id}` }, 'Novitus XML'),
          h('a', { class: 'btn btn-sm', href: `/api/pos/plu-export?format=subiekt_kasiarz_csv&shop_id=${reg.shop_id}` }, 'Kasiarz GT')
        )
      )
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Zamknij'),
      h(
        'button',
        {
          type: 'button',
          class: 'btn btn-primary',
          onclick: async () => {
            try {
              await saveConfig();
              close();
            } catch (err) {
              toastError(err);
            }
          }
        },
        icon('check', 14),
        'Zapisz połączenie'
      )
    )
  });
}
