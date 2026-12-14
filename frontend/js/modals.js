import { h, fmt, isoDate, addDays, round2, toNum } from './dom.js';
import { icon } from './icons.js';
import { api, qs } from './api.js';
import { emit } from './store.js';
import { PAYMENT } from './labels.js';
import { badge, field, openModal, confirmDialog, toast, toastError, productSearchPicker } from './ui.js';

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

export async function openOrderModal({ supplierId = null, orderType = 'supplier', prefillItems = [], fromRefill = false, refillMeta = null } = {}) {
  let suppliers = [];
  try {
    const res = await api.get('/suppliers');
    suppliers = res?.items || [];
  } catch {}

  const state = {
    orderType: fromRefill ? 'supplier' : orderType,
    supplierId: supplierId || suppliers[0]?.id || '',
    salesRepId: '',
    counterpartyName: '',
    expectedDate: isoDate(addDays(refillMeta?.lead_time_days || 2)),
    notes: '',
    items: (prefillItems || []).map((it) => ({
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
      headerFields.replaceChildren(
        field('Dostawca', supSelect),
        field('Przedstawiciel', repSelect),
        field('Data dostawy', h('input', { type: 'date', class: 'input', value: state.expectedDate, onchange: (e) => { state.expectedDate = e.target.value; } })),
        field('Uwagi', h('input', { type: 'text', class: 'input', placeholder: 'Opcjonalne uwagi', value: state.notes, oninput: (e) => { state.notes = e.target.value; } }))
      );
    } else {
      headerFields.replaceChildren(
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

  const { close } = openModal({
    title: fromRefill ? `Zamówienie: ${refillMeta?.supplier_name || 'Dostawca'}` : 'Nowe zamówienie',
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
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

  const catListId = 'cat-datalist-modal';
  const vatVal = Number(f.vat_rate) > 1 ? Number(f.vat_rate) / 100 : Number(f.vat_rate);
  const repSelect = h('select', { class: 'select', onchange: (e) => { f.sales_rep_id = e.target.value; } });

  function fillReps() {
    const sup = suppliers.find((s) => String(s.id) === String(f.supplier_id));
    const reps = sup ? sup.reps || [] : suppliers.flatMap((s) => s.reps || []);
    repSelect.replaceChildren(
      h('option', { value: '' }, 'Brak'),
      ...reps.map((r) => h('option', { value: String(r.id), selected: String(r.id) === String(f.sales_rep_id) }, r.full_name))
    );
  }
  fillReps();

  async function save() {
    if (!f.name.trim()) {
      toast('Podaj nazwę produktu', 'crit');
      return;
    }
    const payload = {
      name: f.name.trim(),
      brand: f.brand.trim() || null,
      manufacturer: f.manufacturer.trim() || null,
      variant_size: f.variant_size.trim() || null,
      pack_size: Math.max(1, Math.round(toNum(f.pack_size) || 1)),
      sku: f.sku.trim() || null,
      ean: f.ean.trim() || null,
      plu: f.plu.trim() || null,
      category: f.category.trim() || 'Inne',
      subcategory: f.subcategory.trim() || null,
      unit: f.unit.trim() || 'szt',
      purchase_price: round2(toNum(f.purchase_price)),
      sell_price: round2(toNum(f.sell_price)),
      vat_rate: Number(f.vat_rate),
      stock_qty: round2(toNum(f.stock_qty)),
      min_stock: round2(toNum(f.min_stock)),
      shelf_life_days: f.shelf_life_days === '' ? null : Math.max(0, Math.round(toNum(f.shelf_life_days))),
      supplier_id: f.supplier_id ? Number(f.supplier_id) : null,
      sales_rep_id: f.sales_rep_id ? Number(f.sales_rep_id) : null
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
    { class: 'form-grid' },
    h('datalist', { id: catListId }, categories.map((c) => h('option', { value: c }))),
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
      'Dostawca',
      h(
        'select',
        {
          class: 'select',
          onchange: (e) => {
            f.supplier_id = e.target.value;
            f.sales_rep_id = '';
            fillReps();
          }
        },
        h('option', { value: '' }, 'Brak'),
        suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(f.supplier_id) }, s.name))
      )
    ),
    field('Przedstawiciel', repSelect),
    field('PLU', h('input', { type: 'text', class: 'input', value: f.plu, oninput: (e) => { f.plu = e.target.value; } })),
    field('Termin przydatności (dni)', h('input', { type: 'number', class: 'input', min: '0', value: String(f.shelf_life_days), oninput: (e) => { f.shelf_life_days = e.target.value; } }))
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
      const breakdown = res?.breakdown || [];
      const samples = res?.samples || [];
      applyBtn.disabled = count === 0;
      content.replaceChildren(
        h(
          'div',
          { class: 'summary-strip' },
          h('span', null, `Do przypisania: `, h('strong', { class: 'num' }, fmt.num(count)), ` · Bez zmian: `, h('strong', { class: 'num' }, fmt.num(unchanged))),
          h(
            'div',
            { class: 'chip-group' },
            methods.rules ? badge(`Reguły: ${methods.rules}`, 'accent') : null,
            methods.taxonomy ? badge(`Taksonomia: ${methods.taxonomy}`, 'ok') : null,
            methods.similarity ? badge(`Podobieństwo: ${methods.similarity}`, 'neutral') : null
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

export async function openSaleModal({ registers = null } = {}) {
  if (!registers) {
    try {
      const res = await api.get('/pos/registers');
      registers = res?.items || [];
    } catch {
      registers = [];
    }
  }
  const state = {
    registerId: registers[0]?.id || '',
    cashierName: 'Kasjer 1',
    paymentMethod: 'card',
    items: []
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
            h('div', { style: { minWidth: '0' } }, h('div', { class: 'line-row-name' }, item.name), h('div', { class: 'line-row-sub' }, `Stan: ${fmt.num(item.stock_qty)} ${item.unit}`)),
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

  const { close } = openModal({
    title: 'Nowa sprzedaż',
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      h(
        'div',
        { class: 'form-grid' },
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
}

export async function openReceiptModal({ suppliers = null } = {}) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }
  const state = {
    supplierId: suppliers[0]?.id || '',
    docNumber: '',
    notes: '',
    items: []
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

  const { close } = openModal({
    title: 'Ręczne przyjęcie PZ',
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      h(
        'div',
        { class: 'form-grid' },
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
}

export function openSupplierModal() {
  const f = {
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
        name: f.name.trim(),
        nip: f.nip.trim() || null,
        email: f.email.trim() || null,
        phone: f.phone.trim() || null,
        lead_time_days: Math.max(0, Math.round(toNum(f.lead_time_days))),
        delivery_days: f.delivery_days.trim() || null,
        cutoff_hour: f.cutoff_hour.trim() || null,
        min_order_pln: round2(toNum(f.min_order_pln)),
        payment_terms_days: Math.max(0, Math.round(toNum(f.payment_terms_days))),
        notes: f.notes.trim() || null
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
        brand_scope: f.brand_scope.trim() || null,
        phone: f.phone.trim() || null,
        email: f.email.trim() || null,
        visit_day: f.visit_day.trim() || null,
        notes: f.notes.trim() || null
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

export function openRegisterModal() {
  const f = { code: '', name: '', model: 'Posnet Thermal XL', protocol: 'PC-POS CSV' };

  async function save() {
    if (!f.code.trim() || !f.name.trim()) {
      toast('Podaj kod i nazwę kasy', 'crit');
      return;
    }
    try {
      await api.post('/pos/registers', {
        code: f.code.trim(),
        name: f.name.trim(),
        model: f.model.trim() || 'POS',
        protocol: f.protocol.trim() || 'CSV'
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
      field('Kod kasy', h('input', { type: 'text', class: 'input', placeholder: 'np. KASA-03', oninput: (e) => { f.code = e.target.value; } })),
      field('Nazwa', h('input', { type: 'text', class: 'input', placeholder: 'np. Kasa 3 (Stoisko)', oninput: (e) => { f.name = e.target.value; } })),
      field('Model', h('input', { type: 'text', class: 'input', value: f.model, oninput: (e) => { f.model = e.target.value; } })),
      field('Protokół / integracja', h('input', { type: 'text', class: 'input', value: f.protocol, oninput: (e) => { f.protocol = e.target.value; } }))
    ),
    footer: h(
      'div',
      { class: 'modal-foot-right' },
      h('button', { type: 'button', class: 'btn', onclick: () => close() }, 'Anuluj'),
      h('button', { type: 'button', class: 'btn btn-primary', onclick: save }, 'Dodaj kasę')
    )
  });
}

export async function openInvoiceModal({ suppliers = null, defaultType = 'purchase' } = {}) {
  if (!suppliers) {
    try {
      const res = await api.get('/suppliers');
      suppliers = res?.items || [];
    } catch {
      suppliers = [];
    }
  }
  const today = isoDate();
  const state = {
    doc_type: defaultType,
    supplier_id: '',
    counterparty: '',
    counterparty_nip: '',
    ksef_number: '',
    issue_date: today,
    sale_date: today,
    due_date: isoDate(addDays(14)),
    payment_method: 'transfer',
    bank_account: '',
    status: defaultType === 'return' ? 'refunded' : 'unpaid',
    notes: '',
    auto_create_receipt: defaultType === 'purchase',
    items: []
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
        doc_type: state.doc_type,
        counterparty: state.counterparty.trim(),
        counterparty_nip: state.counterparty_nip.trim() || null,
        ksef_number: state.ksef_number.trim() || null,
        supplier_id: state.supplier_id ? Number(state.supplier_id) : null,
        issue_date: state.issue_date || undefined,
        sale_date: state.sale_date || undefined,
        due_date: state.due_date || undefined,
        payment_method: state.payment_method,
        bank_account: state.bank_account.trim() || null,
        status: state.status,
        notes: state.notes.trim() || null,
        auto_create_receipt: state.doc_type === 'purchase' && state.auto_create_receipt,
        items: valid.map((i) => ({
          product_id: i.product_id || null,
          raw_name: i.raw_name.trim(),
          ean: i.ean || null,
          qty: toNum(i.qty),
          unit: i.unit || 'szt',
          unit_price_net: round2(toNum(i.unit_price_net)),
          vat_rate: Number(i.vat_rate)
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

  const { close } = openModal({
    title: 'Nowa faktura / zwrot',
    wide: true,
    body: h(
      'div',
      { class: 'view', style: { gap: '14px' } },
      h(
        'div',
        { class: 'form-grid' },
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
            suppliers.map((s) => h('option', { value: String(s.id) }, s.name))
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
}
