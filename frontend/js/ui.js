import { h, fmt, debounce } from './dom.js';
import { icon } from './icons.js';
import { api, qs } from './api.js';
import { isMultiShop } from './store.js';

export function badge(label, tone = 'neutral', ic = null) {
  return h('span', { class: ['badge', `tone-${tone}`] }, ic && icon(ic, 12), label);
}

export function shopTag(shopName) {
  if (!isMultiShop() || !shopName) return null;
  return h('span', { class: 'shop-tag', title: shopName }, icon('store', 11), shopName);
}

export function supplierAvatar(name, seed = 0) {
  const label = String(name || '?').trim();
  const words = label.split(/\s+/).filter(Boolean);
  const initials = words.length >= 2
    ? `${words[0][0]}${words[1][0]}`.toUpperCase()
    : label.slice(0, 2).toUpperCase();
  let hash = Number(seed) || 0;
  for (let i = 0; i < label.length; i += 1) hash = (hash * 31 + label.charCodeAt(i)) % 997;
  const tone = Math.abs(hash) % 6;
  return h('span', { class: ['sup-avatar', `sup-tone-${tone}`], 'aria-hidden': 'true' }, initials || 'D');
}

export function loadingState(text = 'Wczytywanie...') {
  return h('div', { class: 'loading-state' }, h('div', { class: 'spinner', 'aria-hidden': 'true' }), h('span', null, text));
}

export function emptyState(title, action = null) {
  return h('div', { class: 'empty-state' }, h('p', { class: 'empty-title' }, title), action);
}

export function errorState(err, onRetry) {
  return h(
    'div',
    { class: 'error-state' },
    icon('alert', 22),
    h('p', { class: 'empty-title' }, err?.message || 'Błąd wczytywania danych'),
    onRetry && h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: onRetry }, icon('refresh', 14), 'Ponów')
  );
}

const toastStack = () => document.getElementById('toast-stack');

export function toast(message, tone = 'default') {
  const stack = toastStack();
  if (!stack) return;
  const el = h('div', { class: ['toast', tone !== 'default' && `tone-${tone}`] }, message);
  stack.append(el);
  setTimeout(() => el.remove(), 3400);
}

export function toastError(err) {
  toast(err?.message || 'Nie udało się zapisać zmian', 'crit');
}

export function clearToasts() {
  toastStack()?.replaceChildren();
}

export function openModal({ title, body, footer = null, headAction = null, wide = false, small = false, onClose = null }) {
  const dlg = h(
    'dialog',
    { class: ['modal', wide && 'modal-wide', small && 'modal-sm'] },
    h(
      'div',
      { class: 'modal-head' },
      h('h2', { class: 'modal-title' }, title),
      h(
        'div',
        { class: 'modal-head-right' },
        headAction,
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-ghost btn-icon',
            'aria-label': 'Zamknij',
            onclick: () => close()
          },
          icon('x', 16)
        )
      )
    ),
    h('div', { class: 'modal-body' }, body),
    footer && h('div', { class: 'modal-foot' }, footer)
  );

  function close() {
    if (dlg.open) dlg.close();
  }

  dlg.addEventListener('click', (e) => {
    if (e.target === dlg) close();
  });

  dlg.addEventListener('close', () => {
    dlg.remove();
    onClose?.();
  });

  document.body.append(dlg);
  dlg.showModal();
  return { dlg, close };
}

export function confirmDialog({ title, message, confirmLabel = 'Potwierdź', danger = false }) {
  return new Promise((resolve) => {
    let settled = false;
    const finish = (val) => {
      if (settled) return;
      settled = true;
      resolve(val);
    };
    const { close } = openModal({
      title,
      small: true,
      body: h('p', { style: { margin: '0', color: 'var(--ink-2)' } }, message),
      footer: h(
        'div',
        { class: 'modal-foot-right' },
        h('button', { type: 'button', class: 'btn', onclick: () => { finish(false); close(); } }, 'Anuluj'),
        h('button', {
          type: 'button',
          class: ['btn', danger ? 'btn-danger' : 'btn-primary'],
          onclick: () => { finish(true); close(); }
        }, confirmLabel)
      ),
      onClose: () => finish(false)
    });
  });
}

export function field(label, control, full = false) {
  return h('label', { class: ['field', full && 'field-full'] }, h('span', { class: 'field-label' }, label), control);
}

export function stockTone(stock, minStock) {
  const s = Number(stock) || 0;
  const m = Number(minStock) || 0;
  if (s <= 0) return 'crit';
  if (m > 0 && s <= m) return s <= m * 0.45 ? 'crit' : 'warn';
  return 'ok';
}

export function stockBar(stock, minStock) {
  const s = Math.max(0, Number(stock) || 0);
  const m = Math.max(1, Number(minStock) || 1);
  const pct = Math.min(100, Math.round((s / (m * 2)) * 100));
  const tone = stockTone(s, minStock);
  return h('div', { class: 'stock-bar' }, h('div', { class: ['stock-bar-fill', `tone-${tone}`], style: { width: `${s > 0 ? Math.max(8, pct) : 0}%` } }));
}

export function daysBadge(daysLeft, stockQty) {
  if ((Number(stockQty) || 0) <= 0) return badge('Brak', 'crit');
  const d = Number(daysLeft);
  if (!Number.isFinite(d) || d >= 999) return badge('99+ dni', 'neutral');
  if (d <= 2) return badge(fmt.days(d), 'crit');
  if (d <= 6) return badge(fmt.days(d), 'warn');
  return badge(fmt.days(d), 'ok');
}

export function barChart(days, { compact = false } = {}) {
  const raw = Array.isArray(days) ? days : [];
  if (!raw.length) return emptyState('Brak danych sprzedaży');

  let bars = raw.map((d) => ({
    label: raw.length <= 7 ? (fmt.weekday(d.date) || fmt.dateShort(d.date)) : fmt.dateShort(d.date),
    tip: `${fmt.date(d.date)}: ${fmt.money(d.revenue_pln)} (${fmt.num(d.units)} szt.)`,
    value: Number(d.revenue_pln) || 0
  }));

  if (raw.length > 35) {
    const bucketSize = Math.ceil(raw.length / 18);
    bars = [];
    for (let i = 0; i < raw.length; i += bucketSize) {
      const slice = raw.slice(i, i + bucketSize);
      const sumRev = slice.reduce((a, x) => a + (Number(x.revenue_pln) || 0), 0);
      const sumUnits = slice.reduce((a, x) => a + (Number(x.units) || 0), 0);
      const first = slice[0];
      const last = slice[slice.length - 1];
      bars.push({
        label: fmt.dateShort(first.date),
        tip: `${fmt.dateShort(first.date)} - ${fmt.dateShort(last.date)}: ${fmt.money(sumRev)} (${fmt.num(sumUnits)} szt.)`,
        value: sumRev
      });
    }
  }

  const max = Math.max(...bars.map((b) => b.value), 1);
  const dense = bars.length > 10;
  const labelStep = bars.length > 16 ? Math.ceil(bars.length / 6) : bars.length > 10 ? 2 : 1;

  return h(
    'div',
    {
      class: ['chart-bars', compact && 'is-compact', dense && 'is-dense'],
      style: { gridTemplateColumns: `repeat(${bars.length}, minmax(0, 1fr))` }
    },
    bars.map((b, idx) => {
      const pct = b.value > 0 ? Math.max(8, Math.round((b.value / max) * 100)) : 4;
      const showLabel = idx === 0 || idx === bars.length - 1 || idx % labelStep === 0;
      const valText = b.value >= 1000 ? `${fmt.one(b.value / 1000)}k` : fmt.num(Math.round(b.value));
      return h(
        'div',
        { class: 'chart-col', title: b.tip },
        !dense && h('span', { class: 'chart-val' }, valText),
        h('div', { class: 'chart-track' }, h('div', { class: ['chart-fill', b.value === 0 && 'is-zero'], style: { height: `${pct}%` } })),
        h('span', { class: 'chart-day' }, showLabel ? b.label : '')
      );
    })
  );
}

export function barChart7d(days) {
  return barChart(Array.isArray(days) ? days.slice(-7) : [], { compact: true });
}

export function paginationBar({ page, totalPages, total, unitLabel = 'poz.', onPage }) {
  const safePage = Math.max(1, Number(page) || 1);
  const safeTotalPages = Math.max(1, Number(totalPages) || 1);
  return h(
    'div',
    { class: 'pagination' },
    h('span', { class: 'pagination-info' }, `Strona ${safePage} z ${safeTotalPages} (${fmt.num(total || 0)} ${unitLabel})`),
    h(
      'div',
      { class: 'pagination-btns' },
      h(
        'button',
        {
          type: 'button',
          class: 'btn btn-sm',
          disabled: safePage <= 1,
          onclick: () => onPage(Math.max(1, safePage - 1))
        },
        icon('chevronLeft', 14),
        'Poprzednia'
      ),
      h(
        'button',
        {
          type: 'button',
          class: 'btn btn-sm',
          disabled: safePage >= safeTotalPages,
          onclick: () => onPage(Math.min(safeTotalPages, safePage + 1))
        },
        'Następna',
        icon('chevronRight', 14)
      )
    )
  );
}

export function productSearchPicker({ placeholder = 'Szukaj produktu po nazwie, marce, SKU lub EAN...', supplierId = null, onPick }) {
  const results = h('div', { class: 'picker-results', hidden: true });
  const input = h('input', { type: 'search', class: 'input', placeholder, autocomplete: 'off' });
  let reqId = 0;

  async function search(q) {
    const query = q.trim();
    if (!query) {
      results.hidden = true;
      results.replaceChildren();
      return;
    }
    const id = ++reqId;
    try {
      const data = await api.get(`/products${qs({ q: query, supplier_id: supplierId || '', page: 1, page_size: 15 })}`);
      if (id !== reqId) return;
      const items = data?.items || [];
      if (!items.length) {
        results.replaceChildren(h('div', { class: 'picker-item', style: { color: 'var(--muted)', cursor: 'default' } }, 'Brak wyników'));
      } else {
        results.replaceChildren(
          ...items.map((p) =>
            h(
              'button',
              {
                type: 'button',
                class: 'picker-item',
                onclick: () => {
                  onPick(p);
                  input.value = '';
                  results.hidden = true;
                  results.replaceChildren();
                  input.focus();
                }
              },
              h(
                'div',
                { style: { minWidth: '0' } },
                h('div', { class: 'line-row-name' }, p.name),
                h('div', { class: 'line-row-sub' }, [p.brand, p.variant_size, p.sku, `Stan: ${fmt.num(p.stock_qty)} ${p.unit || 'szt'}`].filter(Boolean).join(' · '))
              ),
              h('span', { class: 'num', style: { fontWeight: '700', whiteSpace: 'nowrap' } }, fmt.money(p.purchase_price || p.sell_price))
            )
          )
        );
      }
      results.hidden = false;
    } catch {
      results.hidden = true;
    }
  }

  const debounced = debounce(search, 180);
  input.addEventListener('input', () => debounced(input.value));
  input.addEventListener('focus', () => {
    if (input.value.trim()) search(input.value);
  });

  const box = h('div', { class: 'picker-box' }, input, results);
  function onDocClick(e) {
    if (!box.isConnected) {
      document.removeEventListener('click', onDocClick);
      return;
    }
    if (!box.contains(e.target)) results.hidden = true;
  }
  document.addEventListener('click', onDocClick);

  return { el: box, input, setSupplierId(id) { supplierId = id; } };
}
