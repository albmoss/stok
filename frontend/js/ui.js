import { h, fmt, parseDate, debounce, fold } from './dom.js';
import { icon, iconByKey, categoryIcon } from './icons.js';
import { api, qs } from './api.js';
import { store, isMultiShop } from './store.js';
import { PAYMENT } from './labels.js';

export const STATUS_META = {
  low: { icon: 'alertTriangle', tone: 'warn', label: 'Niski stan' },
  out: { icon: 'alertCircle', tone: 'crit', label: 'Brak' },
  uncategorized: { icon: 'tag', tone: 'warn', label: 'Bez kategorii' },
  deliveries: { icon: 'truck', tone: 'accent', label: 'Dostawy w drodze' },
  unpaid: { icon: 'fileText', tone: 'warn', label: 'Nieopłacone' },
  overdue: { icon: 'alertCircle', tone: 'crit', label: 'Po terminie' },
  ok: { icon: 'check', tone: 'ok', label: 'OK' }
};

export function statusMeta(kind) {
  return STATUS_META[kind] || { icon: null, tone: 'neutral', label: '' };
}

export function badge(label, tone = 'neutral', ic = null) {
  return h('span', { class: ['badge', `tone-${tone}`] }, ic && icon(ic, 12), label);
}

export function statusBadge(kind, label = null, { tone = null, size = 12 } = {}) {
  const meta = statusMeta(kind);
  const resolvedTone = tone || meta.tone;
  const text = label != null ? label : meta.label;
  return h('span', { class: ['badge', `tone-${resolvedTone}`] }, meta.icon && icon(meta.icon, size), text);
}

export function shopMetaFor(shopIdOrName) {
  const list = [...(store.shops || [])].sort((a, b) => Number(a.id) - Number(b.id));
  if (!list.length) return null;
  let idx = -1;
  if (typeof shopIdOrName === 'number' || /^\d+$/.test(String(shopIdOrName ?? ''))) {
    const idNum = Number(shopIdOrName);
    idx = list.findIndex((s) => Number(s.id) === idNum);
  } else if (shopIdOrName) {
    const needle = String(shopIdOrName).trim().toLowerCase();
    idx = list.findIndex((s) => String(s.name || '').trim().toLowerCase() === needle);
  }
  if (idx < 0) return null;
  const shop = list[idx];
  return { id: shop.id, name: shop.name, num: idx + 1, tone: idx % 5 };
}

export function shopNumBadge(shopIdOrName, { compact = false } = {}) {
  const meta = shopMetaFor(shopIdOrName);
  if (!meta) return null;
  return h(
    'span',
    {
      class: ['shop-num', `shop-tone-${meta.tone}`, compact && 'is-compact'],
      title: `Sklep #${meta.num}: ${meta.name}`
    },
    `#${meta.num}`
  );
}

export function shopTag(shopName) {
  if (!isMultiShop() || !shopName) return null;
  const meta = shopMetaFor(shopName);
  if (meta) {
    return h(
      'span',
      { class: ['shop-num', `shop-tone-${meta.tone}`, 'is-compact'], title: `Sklep #${meta.num}: ${meta.name}` },
      `#${meta.num}`
    );
  }
  return h('span', { class: 'shop-tag', title: shopName }, icon('store', 11), shopName);
}

export function statPill({ iconName = null, value = null, label = '', tone = null, onclick = null, title = null } = {}) {
  const isBtn = typeof onclick === 'function';
  const tag = isBtn ? 'button' : 'span';
  const attrs = {
    class: ['pulse-pill', !isBtn && 'is-static', tone && `tone-${tone}`],
    title: title || undefined
  };
  if (isBtn) {
    attrs.type = 'button';
    attrs.onclick = onclick;
  }
  return h(
    tag,
    attrs,
    iconName && icon(iconName, 14),
    value != null && h('strong', null, String(value)),
    label || null
  );
}

export function pageHeader({ iconName, tone = 'accent', title, titlePrefix = null, stats = null, statsSlot = null, extra = null, actions = null }) {
  const statsEl = statsSlot || (Array.isArray(stats) && stats.length ? h('div', { class: 'pulse-pills' }, stats) : null);
  return h(
    'div',
    { class: 'page-head' },
    h(
      'div',
      { class: 'page-head-main' },
      h(
        'div',
        { class: 'page-title-row' },
        iconName && h('span', { class: ['page-icon', `page-icon-${tone}`], 'aria-hidden': 'true' }, icon(iconName, 19)),
        titlePrefix,
        h('h1', { class: 'page-title' }, title)
      ),
      statsEl,
      extra
    ),
    actions && h('div', { class: 'page-actions' }, actions)
  );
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

export function openModal({ title, body, footer = null, headAction = null, wide = false, xl = false, small = false, onClose = null }) {
  const dlg = h(
    'dialog',
    { class: ['modal', wide && 'modal-wide', xl && 'modal-xl', small && 'modal-sm'] },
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

export function daysBadge(daysLeft, stockQty, minStock = 0, avgDaily = null, unit = 'szt') {
  const qty = Number(stockQty) || 0;
  const min = Number(minStock) || 0;
  const hasAvg = avgDaily != null && avgDaily !== '' && Number.isFinite(Number(avgDaily)) && Number(avgDaily) > 0;
  const avgNum = hasAvg ? Number(avgDaily) : 0;
  const unitLabel = unit || 'szt';
  const unitDisp = unitLabel === 'szt' || unitLabel === 'op' ? `${unitLabel}.` : unitLabel;
  const avgText = avgNum > 0
    ? `${avgNum >= 10 ? fmt.num(Math.round(avgNum)) : fmt.one(avgNum)} ${unitDisp}/dzień`
    : '';

  if (qty <= 0) {
    const el = statusBadge('out', 'Brak');
    el.title = avgText ? `Brak towaru na stanie (sprzedaż ~${avgText})` : 'Brak towaru na stanie';
    return el;
  }

  const hasDays = daysLeft != null && daysLeft !== '' && Number.isFinite(Number(daysLeft));
  if (!hasDays || (avgDaily != null && avgDaily !== '' && Number(avgDaily) <= 0)) {
    const el = min > 0 && qty <= min ? statusBadge('low', 'Niski stan') : badge('Brak ruchu', 'muted');
    el.title = 'Brak sprzedaży w ostatnich 30 dniach';
    return el;
  }

  const d = Number(daysLeft);
  const label = fmt.daysLeft(d, avgDaily);
  const roundedDays = Math.max(1, Math.round(d));
  const dayWord = roundedDays === 1 ? 'dzień' : 'dni';
  const durationTip = d < 1
    ? 'mniej niż 1 dzień'
    : d >= 60
      ? 'ponad 60 dni'
      : `ok. ${roundedDays} ${dayWord}`;
  const tip = avgText
    ? `Zapas na ${durationTip} przy sprzedaży ~${avgText}`
    : `Szacowany zapas: ${durationTip}`;

  let el;
  if (d <= 2) el = statusBadge('out', label);
  else if (d <= 6 || (min > 0 && qty <= min)) el = statusBadge('low', label);
  else el = badge(label, 'ok');
  el.title = tip;
  return el;
}

export function barChart(days, { compact = false, onSelectDay = null, selectedDate = null } = {}) {
  const raw = Array.isArray(days) ? days : [];
  if (!raw.length) return emptyState('Brak danych sprzedaży');

  let bars = raw.map((d) => ({
    date: d.date,
    dates: [d.date],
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
      const peak = slice.reduce((best, x) => ((Number(x.revenue_pln) || 0) >= (Number(best.revenue_pln) || 0) ? x : best), last);
      bars.push({
        date: peak.date,
        dates: slice.map((x) => x.date),
        label: fmt.dateShort(first.date),
        tip: `${fmt.dateShort(first.date)} - ${fmt.dateShort(last.date)}: ${fmt.money(sumRev)} (${fmt.num(sumUnits)} szt.)`,
        value: sumRev
      });
    }
  }

  const max = Math.max(...bars.map((b) => b.value), 1);
  const dense = bars.length > 10;
  const labelStep = bars.length > 16 ? Math.ceil(bars.length / 6) : bars.length > 10 ? 2 : 1;
  const interactive = typeof onSelectDay === 'function';

  return h(
    'div',
    {
      class: ['chart-bars', compact && 'is-compact', dense && 'is-dense', interactive && 'is-interactive'],
      style: { gridTemplateColumns: `repeat(${bars.length}, minmax(0, 1fr))` }
    },
    bars.map((b, idx) => {
      const pct = b.value > 0 ? Math.max(8, Math.round((b.value / max) * 100)) : 4;
      const showLabel = idx === 0 || idx === bars.length - 1 || idx % labelStep === 0;
      const valText = b.value >= 1000 ? `${fmt.one(b.value / 1000)}k` : fmt.num(Math.round(b.value));
      const isSelected = Boolean(selectedDate && b.dates.includes(selectedDate));
      const children = [
        !dense && h('span', { class: 'chart-val' }, valText),
        h('div', { class: 'chart-track' }, h('div', { class: ['chart-fill', b.value === 0 && 'is-zero'], style: { height: `${pct}%` } })),
        h('span', { class: 'chart-day' }, showLabel ? b.label : '')
      ];
      if (interactive) {
        return h(
          'button',
          {
            type: 'button',
            class: ['chart-col', 'chart-col-btn', isSelected && 'is-selected'],
            title: `${b.tip} (kliknij po szczegóły)`,
            'aria-pressed': String(isSelected),
            'aria-label': b.tip,
            onclick: () => onSelectDay(b.date)
          },
          ...children
        );
      }
      return h('div', { class: 'chart-col', title: b.tip }, ...children);
    })
  );
}

export function barChart7d(days, opts = {}) {
  return barChart(Array.isArray(days) ? days.slice(-7) : [], { compact: true, ...opts });
}

const longDayFmt = new Intl.DateTimeFormat('pl-PL', { weekday: 'long', day: 'numeric', month: 'long' });

export function formatLongDay(dateStr) {
  const d = parseDate(dateStr);
  if (!d) return dateStr || '-';
  const raw = longDayFmt.format(d);
  return raw ? raw[0].toUpperCase() + raw.slice(1) : dateStr;
}

export function salesDayDrawer({ date, registerId = '', compact = false, onClose, onShowReceipts }) {
  const box = h('div', { class: ['day-drawer', compact && 'is-compact'] }, loadingState('Wczytywanie podsumowania dnia...'));

  api
    .get(`/sales/day${qs({ date, register_id: registerId || '' })}`)
    .then((data) => {
      if (!box.isConnected) return;
      const payments = Array.isArray(data?.payment_breakdown) ? data.payment_breakdown : [];
      const topProducts = Array.isArray(data?.top_products) ? data.top_products.slice(0, 5) : [];
      const receiptsCount = Number(data?.receipts_count) || 0;

      const drawerNodes = [
        h(
          'div',
          { class: 'day-drawer-head' },
          h(
            'div',
            { class: 'day-drawer-title-wrap' },
            h('span', { class: 'day-drawer-date' }, formatLongDay(data?.date || date)),
            h('span', { class: 'day-drawer-sub num' }, fmt.date(data?.date || date))
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-ghost btn-icon',
              'aria-label': 'Zamknij szczegóły dnia',
              onclick: () => onClose?.()
            },
            icon('x', 14)
          )
        ),
        h(
          'div',
          { class: 'day-drawer-metrics' },
          h(
            'div',
            { class: 'day-metric' },
            h('span', { class: 'day-metric-label' }, 'Utarg'),
            h('strong', { class: 'day-metric-val num' }, fmt.money(data?.total_pln ?? 0))
          ),
          h(
            'div',
            { class: 'day-metric' },
            h('span', { class: 'day-metric-label' }, 'Paragony'),
            h('strong', { class: 'day-metric-val num' }, `${fmt.num(receiptsCount)} (${fmt.num(data?.units_sold ?? 0)} szt.)`)
          ),
          h(
            'div',
            { class: 'day-metric' },
            h('span', { class: 'day-metric-label' }, 'Śr. koszyk'),
            h('strong', { class: 'day-metric-val num' }, fmt.money(data?.avg_basket_pln ?? 0))
          )
        ),
        payments.length > 0 &&
          h(
            'div',
            { class: 'chip-group' },
            payments.map((p) => {
              const meta = PAYMENT[p.method] || { label: p.method || 'Inne', icon: 'card' };
              return badge(`${meta.label}: ${fmt.money(p.total_pln)} (${fmt.num(p.count)})`, 'neutral', meta.icon);
            })
          ),
        topProducts.length > 0
          ? h(
              'div',
              { class: 'day-top-products' },
              h('div', { class: 'day-top-title' }, 'Top produkty tego dnia'),
              h(
                'div',
                { class: 'day-top-list' },
                topProducts.map((tp, idx) =>
                  h(
                    'div',
                    { class: 'day-top-row' },
                    h('span', { class: 'day-top-rank num' }, `${idx + 1}.`),
                    h('span', { class: 'day-top-name' }, tp.name),
                    h('span', { class: 'day-top-qty num' }, `${fmt.num(tp.qty)} ${tp.unit || 'szt'}`),
                    h('strong', { class: 'day-top-rev num' }, fmt.money(tp.revenue_pln))
                  )
                )
              )
            )
          : h('div', { class: 'section-meta' }, 'Brak sprzedanych produktów tego dnia'),
        onShowReceipts &&
          h(
            'div',
            { class: 'day-drawer-foot' },
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-soft btn-sm',
                onclick: () => onShowReceipts(data?.date || date)
              },
              icon('receipt', 13),
              'Pokaż paragony z tego dnia'
            )
          )
      ].filter(Boolean);
      box.replaceChildren(...drawerNodes);
    })
    .catch((err) => {
      if (!box.isConnected) return;
      box.replaceChildren(
        h(
          'div',
          { class: 'day-drawer-head' },
          h('span', { class: 'section-meta' }, err?.message || 'Nie udało się pobrać danych dnia'),
          h('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-label': 'Zamknij', onclick: () => onClose?.() }, icon('x', 14))
        )
      );
    });

  return box;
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
      let data = await api.get(`/products${qs({ q: query, supplier_id: supplierId || '', page: 1, page_size: 15 })}`);
      if (id !== reqId) return;
      let items = data?.items || [];
      if (!items.length && supplierId) {
        data = await api.get(`/products${qs({ q: query, page: 1, page_size: 15 })}`);
        if (id !== reqId) return;
        items = data?.items || [];
      }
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

export const WEEKDAY_PILLS = [
  { code: 'Pn', full: 'Poniedziałek', aliases: ['pn', 'pon', 'poniedzialek'] },
  { code: 'Wt', full: 'Wtorek', aliases: ['wt', 'wto', 'wtorek'] },
  { code: 'Śr', full: 'Środa', aliases: ['sr', 'sro', 'sroda'] },
  { code: 'Cz', full: 'Czwartek', aliases: ['cz', 'czw', 'czwartek'] },
  { code: 'Pt', full: 'Piątek', aliases: ['pt', 'pia', 'piatek'] },
  { code: 'Sb', full: 'Sobota', aliases: ['sb', 'sob', 'sobota'] },
  { code: 'Nd', full: 'Niedziela', aliases: ['nd', 'nie', 'niedz', 'niedziela'] }
];

export function parseWeekdaySelection(input) {
  const tokens = Array.isArray(input)
    ? input
    : String(input || '')
        .split(/[,;/|]+|\s+/)
        .map((t) => t.trim())
        .filter(Boolean);
  const picked = new Set();
  for (const raw of tokens) {
    const f = fold(raw).replace(/[^a-z]/g, '');
    if (!f) continue;
    const match = WEEKDAY_PILLS.find((d) => d.aliases.some((a) => f === a || (a.length >= 3 && f.startsWith(a))));
    if (match) picked.add(match.code);
  }
  return WEEKDAY_PILLS.filter((d) => picked.has(d.code)).map((d) => d.code);
}

export function serializeWeekdays(days) {
  const ordered = parseWeekdaySelection(days);
  return ordered.join(', ');
}

export function weekdayPicker({ selectedDays = '', multiple = true, onChange = null } = {}) {
  let selected = new Set(parseWeekdaySelection(selectedDays));
  const wrap = h('div', { class: 'weekday-picker', role: 'group', 'aria-label': 'Wybór dni tygodnia' });

  function getDays() {
    return WEEKDAY_PILLS.filter((d) => selected.has(d.code)).map((d) => d.code);
  }

  function getValue() {
    return getDays().join(', ');
  }

  function paint() {
    wrap.replaceChildren(
      ...WEEKDAY_PILLS.map((d) => {
        const active = selected.has(d.code);
        return h(
          'button',
          {
            type: 'button',
            class: ['weekday-pill', active && 'is-active'],
            title: d.full,
            'aria-label': d.full,
            'aria-pressed': String(active),
            onclick: () => {
              if (multiple) {
                if (active) selected.delete(d.code);
                else selected.add(d.code);
              } else {
                if (active) selected.clear();
                else selected = new Set([d.code]);
              }
              paint();
              onChange?.(getValue(), getDays());
            }
          },
          d.code
        );
      })
    );
  }

  paint();

  return {
    el: wrap,
    getDays,
    getValue,
    setDays(next) {
      selected = new Set(parseWeekdaySelection(next));
      paint();
    }
  };
}

export function searchableSelect({
  options = [],
  value = '',
  placeholder = 'Wybierz...',
  searchPlaceholder = 'Szukaj...',
  emptyLabel = 'Brak wyników',
  onChange = null,
  onAddNew = null,
  addNewLabel = 'Dodaj...',
  showIcons = false,
  variant = 'input',
  ariaLabel = '',
  disabled = false
} = {}) {
  let opts = Array.isArray(options) ? options : [];
  let currentVal = value == null ? '' : String(value);
  let isOpen = false;
  let query = '';
  let activeIdx = 0;

  const MAX_VISIBLE = 120;

  function renderOptIcon(opt, size = 14) {
    if (!showIcons) return null;
    if (opt?.iconEl) return opt.iconEl.cloneNode(true);
    if (opt?.iconName) return icon(opt.iconName, size);
    if (opt?.categoryName) return categoryIcon(opt.categoryName, opt.iconKey || null, size);
    if (opt?.iconKey) return iconByKey(opt.iconKey, size);
    return null;
  }

  const trigger = h('button', {
    type: 'button',
    class: variant === 'pill' ? 'select-pill ss-trigger ss-trigger-pill' : 'select ss-trigger',
    disabled,
    'aria-haspopup': 'listbox',
    'aria-expanded': 'false',
    'aria-label': ariaLabel || placeholder
  });

  const searchInput = h('input', {
    type: 'search',
    class: 'ss-search',
    placeholder: searchPlaceholder,
    autocomplete: 'off',
    spellcheck: 'false'
  });

  const listEl = h('div', { class: 'ss-list', role: 'listbox' });
  const footerEl = h('div', { class: 'ss-footer', hidden: !onAddNew });
  const popover = h(
    'div',
    { class: 'ss-popover', hidden: true },
    h('div', { class: 'ss-search-wrap' }, icon('search', 14), searchInput),
    listEl,
    footerEl
  );

  const root = h('div', { class: ['searchable-select', variant === 'pill' && 'is-pill'] }, trigger, popover);

  function selectedOption() {
    return opts.find((o) => String(o.value ?? '') === currentVal) || null;
  }

  function filteredOptions() {
    const q = fold(query.trim());
    if (!q) return opts;
    return opts.filter((o) => {
      const hay = o._hay ?? fold([o.label, o.sub, o.keywords].filter(Boolean).join(' '));
      o._hay = hay;
      return hay.includes(q);
    });
  }

  function paintTrigger() {
    const sel = selectedOption();
    const labelText = sel ? sel.label : placeholder;
    const ic = sel ? renderOptIcon(sel, 14) : (showIcons ? icon('layers', 14) : null);
    const parts = [
      ic && h('span', { class: 'ss-trigger-ic' }, ic),
      h('span', { class: ['ss-trigger-label', !sel && 'is-placeholder'] }, labelText),
      icon('chevronDown', 13)
    ].filter(Boolean);
    trigger.replaceChildren(...parts);
    trigger.classList.toggle('is-filtered', Boolean(currentVal));
    trigger.setAttribute('aria-expanded', String(isOpen));
  }

  function selectItem(opt) {
    currentVal = String(opt?.value ?? '');
    close({ focusTrigger: true });
    paintTrigger();
    onChange?.(currentVal, opt || null);
  }

  function paintFooter() {
    if (!onAddNew) {
      footerEl.hidden = true;
      footerEl.replaceChildren();
      return;
    }
    footerEl.hidden = false;
    footerEl.replaceChildren(
      h(
        'button',
        {
          type: 'button',
          class: 'menu-item menu-item-accent ss-add-btn',
          onclick: (e) => {
            e.stopPropagation();
            const qSnapshot = query.trim();
            close({ focusTrigger: false });
            onAddNew(qSnapshot);
          }
        },
        h('span', { class: 'menu-check' }, icon('plus', 14)),
        h('span', { class: 'menu-name' }, addNewLabel)
      )
    );
  }

  function paintList() {
    const matches = filteredOptions();
    const visible = matches.slice(0, MAX_VISIBLE);
    if (activeIdx >= visible.length) activeIdx = Math.max(0, visible.length - 1);

    if (!visible.length) {
      listEl.replaceChildren(h('div', { class: 'ss-empty' }, emptyLabel));
      return;
    }

    const nodes = visible.map((opt, idx) => {
      const isSelected = String(opt.value ?? '') === currentVal;
      const isActive = idx === activeIdx;
      const ic = renderOptIcon(opt, 15);
      return h(
        'button',
        {
          type: 'button',
          role: 'option',
          class: ['ss-option', isSelected && 'is-selected', isActive && 'is-highlighted'],
          'aria-selected': String(isSelected),
          onmouseenter: () => {
            activeIdx = idx;
            for (const child of listEl.children) child.classList.remove('is-highlighted');
            listEl.children[idx]?.classList.add('is-highlighted');
          },
          onclick: (e) => {
            e.stopPropagation();
            selectItem(opt);
          }
        },
        ic && h('span', { class: 'ss-ic' }, ic),
        h(
          'span',
          { class: 'ss-opt-main' },
          h('span', { class: 'ss-opt-label' }, opt.label),
          opt.sub && h('span', { class: 'ss-opt-sub' }, opt.sub)
        ),
        opt.count != null && h('span', { class: 'ss-count num' }, fmt.num(opt.count)),
        isSelected && h('span', { class: 'menu-check' }, icon('check', 13))
      );
    });

    if (matches.length > MAX_VISIBLE) {
      nodes.push(
        h(
          'div',
          { class: 'ss-more' },
          `Pokazano ${MAX_VISIBLE} z ${fmt.num(matches.length)} wyników · wpisz więcej znaków`
        )
      );
    }

    listEl.replaceChildren(...nodes);
  }

  function positionPopover() {
    popover.classList.remove('is-up');
    const rect = trigger.getBoundingClientRect();
    const width = Math.min(Math.max(rect.width, 270), Math.min(360, window.innerWidth - 32));
    const left = Math.max(16, Math.min(rect.left, window.innerWidth - width - 16));
    const spaceBelow = window.innerHeight - rect.bottom - 12;
    const spaceAbove = rect.top - 12;
    const openUp = spaceBelow < 260 && spaceAbove > spaceBelow;
    popover.style.left = `${Math.round(left)}px`;
    popover.style.width = `${Math.round(width)}px`;
    if (openUp) {
      popover.classList.add('is-up');
      popover.style.top = 'auto';
      popover.style.bottom = `${Math.round(window.innerHeight - rect.top + 6)}px`;
    } else {
      popover.style.bottom = 'auto';
      popover.style.top = `${Math.round(rect.bottom + 6)}px`;
    }
  }

  function onWindowScroll(e) {
    if (!isOpen) return;
    if (e.target && popover.contains(e.target)) return;
    close();
  }

  function onWindowResize() {
    if (isOpen) positionPopover();
  }

  function open() {
    if (disabled || isOpen) return;
    isOpen = true;
    query = '';
    searchInput.value = '';
    activeIdx = 0;
    popover.hidden = false;
    positionPopover();
    paintTrigger();
    paintList();
    paintFooter();
    window.addEventListener('scroll', onWindowScroll, true);
    window.addEventListener('resize', onWindowResize);
    requestAnimationFrame(() => {
      searchInput.focus();
    });
  }

  function close({ focusTrigger = false } = {}) {
    if (!isOpen) return;
    isOpen = false;
    popover.hidden = true;
    window.removeEventListener('scroll', onWindowScroll, true);
    window.removeEventListener('resize', onWindowResize);
    paintTrigger();
    if (focusTrigger) trigger.focus();
  }

  trigger.addEventListener('click', (e) => {
    e.stopPropagation();
    if (isOpen) close();
    else open();
  });

  trigger.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      if (!isOpen) open();
    }
  });

  searchInput.addEventListener('input', (e) => {
    query = e.target.value;
    activeIdx = 0;
    paintList();
  });

  searchInput.addEventListener('keydown', (e) => {
    const matches = filteredOptions().slice(0, MAX_VISIBLE);
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (matches.length) {
        activeIdx = (activeIdx + 1) % matches.length;
        paintList();
        listEl.children[activeIdx]?.scrollIntoView({ block: 'nearest' });
      }
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (matches.length) {
        activeIdx = (activeIdx - 1 + matches.length) % matches.length;
        paintList();
        listEl.children[activeIdx]?.scrollIntoView({ block: 'nearest' });
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (matches[activeIdx]) selectItem(matches[activeIdx]);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      close({ focusTrigger: true });
    }
  });

  function onDocClick(e) {
    if (!root.isConnected) {
      document.removeEventListener('click', onDocClick);
      return;
    }
    if (isOpen && !root.contains(e.target)) close();
  }
  document.addEventListener('click', onDocClick);

  paintTrigger();
  paintFooter();

  return {
    el: root,
    getValue: () => currentVal,
    setValue(next) {
      currentVal = next == null ? '' : String(next);
      paintTrigger();
      if (isOpen) paintList();
    },
    setOptions(nextOpts) {
      opts = Array.isArray(nextOpts) ? nextOpts : [];
      paintTrigger();
      if (isOpen) paintList();
    },
    setDisabled(val) {
      disabled = Boolean(val);
      trigger.disabled = disabled;
      if (disabled) close();
    },
    close
  };
}
