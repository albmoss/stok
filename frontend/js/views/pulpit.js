import { h, fmt, round2, toNum } from '../dom.js';
import { icon, categoryIcon } from '../icons.js';
import { api } from '../api.js';
import { navigateTo, isMultiShop, selectedShops } from '../store.js';
import { REGISTER_STATUS, statusBadge as labelStatus } from '../labels.js';
import { statusBadge, statusMeta, shopTag, shopNumBadge, pageHeader, supplierAvatar, emptyState, barChart7d, salesDayDrawer, productSearchPicker } from '../ui.js';
import { openOrderModal, openConfirmOrderReceiveModal, openSaleModal, openReceiptModal, openScanDocumentModal, openAccountingExportModal } from '../modals.js';

const state = {
  showAllRefills: false,
  showRefillHelp: false,
  expandedRefills: new Set(),
  selectedDay: ''
};

export default {
  id: 'pulpit',
  label: 'Pulpit',
  icon: 'home',

  resetState() {
    state.showAllRefills = false;
    state.showRefillHelp = false;
    state.expandedRefills.clear();
    state.selectedDay = '';
  },

  async render(root) {
    const data = await api.get('/dashboard');
    const shop = data?.shop || {};
    const k = data?.kpis || {};
    const refills = data?.supplier_refills || [];
    const categories = data?.category_health || [];
    const deliveries = data?.incoming_deliveries || [];
    const registers = data?.pos_registers || [];
    const salesByDay = data?.sales_by_day || [];

    const picked = selectedShops();
    const headingTitle = isMultiShop()
      ? (picked.length > 1 ? `Wszystkie sklepy (${picked.length})` : (shop.name || 'Pulpit sklepu'))
      : (shop.name || 'Pulpit sklepu');

    const lowMeta = statusMeta('low');
    const outMeta = statusMeta('out');
    const delivMeta = statusMeta('deliveries');
    const unpaidMeta = statusMeta('unpaid');

    const pulsePills = [
      h(
        'button',
        {
          type: 'button',
          class: 'pulse-pill',
          onclick: () => navigateTo('magazyn', { stock_filter: 'all', category: '' })
        },
        icon('package', 14),
        h('strong', null, fmt.num(k.total_products ?? 0)),
        'produktów'
      ),
      h(
        'button',
        {
          type: 'button',
          class: ['pulse-pill', Number(k.low_stock_count) > 0 && `tone-${lowMeta.tone}`],
          onclick: () => navigateTo('magazyn', { stock_filter: 'low', category: '' })
        },
        icon(lowMeta.icon, 14),
        h('strong', null, fmt.num(k.low_stock_count ?? 0)),
        'poniżej minimum'
      ),
      h(
        'button',
        {
          type: 'button',
          class: ['pulse-pill', Number(k.out_of_stock_count) > 0 && `tone-${outMeta.tone}`],
          onclick: () => navigateTo('magazyn', { stock_filter: 'out', category: '' })
        },
        icon(outMeta.icon, 14),
        h('strong', null, fmt.num(k.out_of_stock_count ?? 0)),
        fmt.plural(k.out_of_stock_count ?? 0, 'brak', 'braki', 'braków')
      ),
      h(
        'button',
        {
          type: 'button',
          class: 'pulse-pill',
          onclick: () => navigateTo('dostawy')
        },
        icon(delivMeta.icon, 14),
        h('strong', null, fmt.num(k.pending_orders_count ?? 0)),
        fmt.plural(k.pending_orders_count ?? 0, 'dostawa w drodze', 'dostawy w drodze', 'dostaw w drodze')
      ),
      h(
        'button',
        {
          type: 'button',
          class: ['pulse-pill', Number(k.unpaid_invoices_count) > 0 && (Number(k.overdue_invoices_count) > 0 ? 'tone-crit' : `tone-${unpaidMeta.tone}`)],
          onclick: () => navigateTo('faktury', { filter: 'unpaid' })
        },
        icon(unpaidMeta.icon, 14),
        h('strong', null, fmt.num(k.unpaid_invoices_count ?? 0)),
        fmt.plural(k.unpaid_invoices_count ?? 0, 'nieopłacona faktura', 'nieopłacone faktury', 'nieopłaconych faktur')
      ),
      h(
        'button',
        {
          type: 'button',
          class: 'pulse-pill tone-accent',
          onclick: () => navigateTo('sprzedaz')
        },
        icon('trend', 14),
        'Utarg 7 dni:',
        h('strong', null, fmt.moneyWhole(k.sales_7d_pln ?? 0))
      )
    ];

    const quickShortcuts = [
      { label: 'Sprzedaż', title: 'Nowa sprzedaż', ic: 'cart', run: () => openSaleModal() },
      { label: 'Przyjęcie PZ', title: 'Przyjęcie towaru (PZ)', ic: 'inbox', run: () => openReceiptModal() },
      { label: 'Zamówienie', title: 'Nowe zamówienie', ic: 'clipboard', run: () => openOrderModal() },
      { label: 'Skan', title: 'Skan dokumentu', ic: 'camera', run: () => openScanDocumentModal({ defaultKind: 'auto' }) },
      { label: 'Import', title: 'Import z kasy lub pliku', ic: 'upload', run: () => navigateTo('import') },
      { label: 'Księgowość', title: 'Eksport dla księgowej', ic: 'fileText', run: () => openAccountingExportModal() }
    ];

    const quickCard = h(
      'section',
      { class: 'surface quick-card', 'aria-label': 'Szybki dostęp' },
      h(
        'div',
        { class: 'quick-card-head' },
        h('span', { class: 'quick-card-title' }, 'Szybki dostęp')
      ),
      h(
        'div',
        { class: 'quick-tiles' },
        quickShortcuts.map((q) =>
          h(
            'button',
            {
              type: 'button',
              class: 'quick-tile',
              title: q.title,
              onclick: q.run
            },
            h('span', { class: 'quick-tile-ic', 'aria-hidden': 'true' }, icon(q.ic, 18)),
            h('span', { class: 'quick-tile-label' }, q.label)
          )
        )
      )
    );

    const titlePrefix = picked.length === 1
      ? shopNumBadge(picked[0].id)
      : picked.length > 1 && picked.length <= 4
        ? h('span', { class: 'shop-num-group' }, picked.map((s) => shopNumBadge(s.id)))
        : null;

    const header = pageHeader({
      iconName: 'home',
      tone: 'accent',
      title: headingTitle,
      titlePrefix,
      stats: pulsePills
    });

    const refillHelpSlot = h('div');
    const refillHelpBtn = h(
      'button',
      {
        type: 'button',
        class: 'chip chip-xs',
        'aria-expanded': String(state.showRefillHelp),
        'aria-pressed': String(state.showRefillHelp),
        onclick: () => {
          state.showRefillHelp = !state.showRefillHelp;
          paintRefillHelp();
        }
      },
      icon('helpCircle', 13),
      'Jak to działa'
    );

    function paintRefillHelp() {
      refillHelpBtn.setAttribute('aria-expanded', String(state.showRefillHelp));
      refillHelpBtn.setAttribute('aria-pressed', String(state.showRefillHelp));
      if (!state.showRefillHelp) {
        refillHelpSlot.replaceChildren();
        return;
      }
      refillHelpSlot.replaceChildren(
        h(
          'div',
          { class: 'info-explain-box' },
          h(
            'ul',
            { class: 'info-explain-list' },
            h('li', null, h('strong', null, 'Skąd produkty na liście: '), 'trafiają tu towary ze stanem zero, poniżej minimum albo takie, których zapas skończy się przed kolejną dostawą.'),
            h('li', null, h('strong', null, 'Skąd proponowana ilość: '), 'z tempa sprzedaży z ostatnich 7 dni i czasu dostawy hurtowni, z buforem bezpieczeństwa i zaokrągleniem do pełnego opakowania zbiorczego.'),
            h('li', null, h('strong', null, 'Co oznacza "poniżej min.": '), 'to minimum logistyczne hurtowni (najniższa kwota zamówienia na darmową lub realizowaną dostawę). W szkicu możesz łatwo dobrać inne pozycje.')
          )
        )
      );
    }

    const refillListWrap = h('div', { class: 'refill-list' });
    const refillFooterWrap = h('div');

    function paintRefills() {
      const visible = state.showAllRefills ? refills : refills.slice(0, 5);
      if (!refills.length) {
        refillListWrap.replaceChildren(emptyState('Wszystkie stany powyżej minimum'));
        refillFooterWrap.replaceChildren();
        return;
      }
      refillListWrap.replaceChildren(
        ...visible.map((r) => {
          const rowKey = `${r.shop_id || 0}:${r.supplier_id}`;
          const isOpen = state.expandedRefills.has(rowKey);
          const draftItems = (r.items || []).map((it) => ({
            ...it,
            product_id: it.product_id ?? it.id,
            qty: Number(it.qty ?? it.suggested_order_qty ?? it.pack_size ?? 1),
            unit_price: Number(it.unit_price ?? it.purchase_price ?? 0)
          }));

          const sched = [r.delivery_days, r.cutoff_hour ? `do ${r.cutoff_hour}` : null].filter(Boolean).join(' · ');
          const chevron = h('span', { class: ['exp-chevron', isOpen && 'is-open'] }, icon('chevronRight', 14));
          const badgeSlot = h('span', { class: 'refill-badge-slot' });
          const minSlot = h('span');
          const priceEl = h('span', { class: 'refill-row-price num' });
          const expandListSlot = h('div', { class: 'refill-expand-list' });

          function calcRowTotal() {
            return round2(draftItems.reduce((sum, it) => sum + Math.max(0, toNum(it.qty)) * toNum(it.unit_price), 0));
          }

          function paintRowStats() {
            const activeItems = draftItems.filter((it) => toNum(it.qty) > 0);
            const total = calcRowTotal();
            const zeroCount = activeItems.filter((it) => Number(it.stock_qty) <= 0).length;
            const critCount = Number(r.critical_count) || 0;
            const statusChildren = [
              h('span', null, `${fmt.num(activeItems.length)} poz.`)
            ];
            if (zeroCount > 0) {
              statusChildren.push(
                h('span', { class: 'quiet-sep' }, '·'),
                h('strong', { class: 'quiet-crit' }, `${zeroCount} zero`)
              );
            } else if (critCount > 0) {
              statusChildren.push(
                h('span', { class: 'quiet-sep' }, '·'),
                h('strong', { class: 'quiet-warn' }, `${critCount} pilne`)
              );
            }
            badgeSlot.replaceChildren(h('span', { class: 'quiet-refill-status' }, statusChildren));
            priceEl.textContent = fmt.money(total);

            const minOrder = Number(r.min_order_pln) || 0;
            if (minOrder > 0) {
              const below = total < minOrder;
              minSlot.className = below ? 'is-below' : '';
              minSlot.title = 'Minimum logistyczne hurtowni';
              minSlot.textContent = below ? `poniżej min. ${fmt.moneyWhole(minOrder)}` : `min. ${fmt.moneyWhole(minOrder)}`;
            } else {
              minSlot.textContent = '';
            }
          }

          function paintExpandList() {
            if (!draftItems.length) {
              expandListSlot.replaceChildren(h('div', { class: 'section-meta', style: { padding: '6px 0' } }, 'Brak pozycji na liście. Dodaj produkt poniżej.'));
              paintRowStats();
              return;
            }
            expandListSlot.replaceChildren(
              ...draftItems.map((it, idx) => {
                const u = String(it.unit || 'szt').toLowerCase();
                const step = (u === 'kg' || u === 'l' || u === 'm' || u === 'mb') ? 0.5 : 1;
                const valEl = h('strong', { class: 'refill-expand-val num' }, fmt.money(Math.max(0, toNum(it.qty)) * toNum(it.unit_price)));
                const qtyInput = h('input', {
                  type: 'number',
                  class: 'refill-qty-input num',
                  min: '0',
                  step: String(step),
                  value: String(it.qty),
                  'aria-label': `Ilość ${it.name}`,
                  oninput: (e) => {
                    it.qty = Math.max(0, toNum(e.target.value));
                    valEl.textContent = fmt.money(it.qty * toNum(it.unit_price));
                    paintRowStats();
                  }
                });
                const nudge = (delta) => {
                  const next = Math.max(0, round2(toNum(it.qty) + delta));
                  it.qty = next;
                  qtyInput.value = String(next);
                  valEl.textContent = fmt.money(next * toNum(it.unit_price));
                  paintRowStats();
                };

                return h(
                  'div',
                  { class: 'refill-expand-item' },
                  h('span', { class: 'refill-expand-name', title: it.name }, it.name),
                  h(
                    'span',
                    { class: ['refill-expand-stock', 'num', Number(it.stock_qty) <= 0 && 'is-zero'] },
                    `Stan: ${fmt.num(it.stock_qty)} ${it.unit || 'szt'}`
                  ),
                  h(
                    'div',
                    { class: 'refill-qty-ctrl' },
                    h('button', { type: 'button', class: 'refill-qty-btn', 'aria-label': 'Zmniejsz', onclick: () => nudge(-step) }, icon('minus', 11)),
                    qtyInput,
                    h('button', { type: 'button', class: 'refill-qty-btn', 'aria-label': 'Zwiększ', onclick: () => nudge(step) }, icon('plus', 11)),
                    h('span', { class: 'refill-qty-unit' }, it.unit || 'szt')
                  ),
                  valEl,
                  h(
                    'button',
                    {
                      type: 'button',
                      class: 'btn btn-ghost btn-icon refill-rm-btn',
                      title: 'Usuń z tego zamówienia',
                      'aria-label': `Usuń ${it.name}`,
                      onclick: () => {
                        draftItems.splice(idx, 1);
                        paintExpandList();
                      }
                    },
                    icon('x', 13)
                  )
                );
              })
            );
            paintRowStats();
          }

          const addPicker = productSearchPicker({
            supplierId: r.supplier_id,
            placeholder: '+ Dodaj produkt ręcznie do tego zamówienia...',
            onPick: (p) => {
              const existing = draftItems.find((x) => Number(x.product_id) === Number(p.id));
              if (existing) {
                existing.qty = round2(toNum(existing.qty) + (Number(p.pack_size) || 1));
              } else {
                draftItems.push({
                  product_id: p.id,
                  name: p.name,
                  sku: p.sku || '',
                  brand: p.brand || '',
                  variant_size: p.variant_size || '',
                  pack_size: Number(p.pack_size) || 1,
                  stock_qty: Number(p.stock_qty) || 0,
                  unit: p.unit || 'szt',
                  qty: Number(p.pack_size) || 1,
                  unit_price: Number(p.purchase_price) || 0
                });
              }
              paintExpandList();
            }
          });

          const previewEl = h(
            'div',
            { class: 'refill-expand', hidden: !isOpen },
            expandListSlot,
            h('div', { class: 'refill-expand-add' }, addPicker.el)
          );

          paintExpandList();

          return h(
            'div',
            { class: 'refill-item' },
            h(
              'div',
              {
                class: 'refill-row',
                onclick: (e) => {
                  if (e.target.closest('button')) return;
                  if (state.expandedRefills.has(rowKey)) state.expandedRefills.delete(rowKey);
                  else state.expandedRefills.add(rowKey);
                  const openNow = state.expandedRefills.has(rowKey);
                  previewEl.hidden = !openNow;
                  chevron.classList.toggle('is-open', openNow);
                }
              },
              chevron,
              supplierAvatar(r.supplier_name, r.supplier_id),
              h(
                'div',
                { class: 'refill-row-main' },
                h(
                  'div',
                  { class: 'refill-row-top' },
                  shopTag(r.shop_name),
                  h('span', { class: 'refill-row-name', title: r.supplier_name }, r.supplier_name),
                  badgeSlot
                ),
                h(
                  'div',
                  { class: 'refill-row-sub' },
                  sched && h('span', null, sched),
                  r.rep_name && h('span', null, r.rep_name),
                  Number(r.min_order_pln) > 0 && minSlot
                )
              ),
              h(
                'div',
                { class: 'refill-row-right' },
                priceEl,
                h(
                  'button',
                  {
                    type: 'button',
                    class: 'btn btn-primary btn-sm',
                    title: 'Utwórz zamówienie z wybranymi pozycjami i ilościami',
                    onclick: () => openOrderModal({
                      supplierId: r.supplier_id,
                      shopId: r.shop_id,
                      prefillItems: draftItems.filter((it) => toNum(it.qty) > 0),
                      fromRefill: true,
                      refillMeta: r
                    })
                  },
                  icon('clipboard', 13),
                  'Zamów'
                )
              )
            ),
            previewEl
          );
        })
      );

      if (refills.length > 5) {
        refillFooterWrap.replaceChildren(
          h(
            'div',
            { class: 'refill-list-more' },
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-ghost btn-sm',
                onclick: () => {
                  state.showAllRefills = !state.showAllRefills;
                  paintRefills();
                }
              },
              state.showAllRefills ? icon('chevronUp', 14) : icon('chevronDown', 14),
              state.showAllRefills ? 'Zwiń listę' : `Pokaż wszystkich (${refills.length})`
            )
          )
        );
      } else {
        refillFooterWrap.replaceChildren();
      }
    }

    paintRefillHelp();
    paintRefills();

    const refillsPanel = h(
      'section',
      { class: 'surface pulpit-main-card' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '10px' } },
        h(
          'div',
          { style: { minWidth: '0' } },
          h('h2', { class: 'section-title' }, icon('truck', 17), 'Braki do zamówienia'),
          h('div', { class: 'section-meta' }, 'Kliknij dostawcę, żeby podejrzeć brakujące produkty')
        ),
        h(
          'div',
          { class: 'chip-group' },
          refillHelpBtn,
          h('span', { class: 'section-meta' }, refills.length ? `${refills.length} ${fmt.plural(refills.length, 'dostawca', 'dostawców', 'dostawców')}` : 'Stany w normie')
        )
      ),
      refillHelpSlot,
      refillListWrap,
      refillFooterWrap
    );

    const deliveriesCard = h(
      'section',
      { class: 'surface' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '10px' } },
        h('h2', { class: 'section-title' }, icon(delivMeta.icon, 17), 'Dostawy w drodze'),
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => navigateTo('dostawy') }, 'Wszystkie', icon('chevronRight', 14))
      ),
      deliveries.length
        ? h(
            'div',
            { class: 'list-rows' },
            deliveries.slice(0, 4).map((d) =>
              h(
                'div',
                { class: 'list-row' },
                h(
                  'div',
                  { class: 'list-row-main' },
                  h(
                    'div',
                    { class: 'exp-title-row' },
                    h('span', { class: 'list-row-title' }, d.counterparty_name || d.order_number),
                    shopTag(d.shop_name)
                  ),
                  h('span', { class: 'list-row-sub' }, `${d.order_number} · ${fmt.num(d.items_count)} poz. · termin ${fmt.dateShort(d.expected_date)}`)
                ),
                h(
                  'div',
                  { class: 'list-row-right' },
                  h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => openConfirmOrderReceiveModal(d) }, 'Przyjmij PZ')
                )
              )
            )
          )
        : emptyState('Brak otwartych dostaw')
    );

    const chartSlot = h('div');
    const dayDrawerSlot = h('div');

    function paintSalesChart() {
      chartSlot.replaceChildren(
        barChart7d(salesByDay, {
          selectedDate: state.selectedDay,
          onSelectDay: (dateStr) => {
            state.selectedDay = state.selectedDay === dateStr ? '' : dateStr;
            paintSalesChart();
            paintDayDrawer();
          }
        })
      );
    }

    function paintDayDrawer() {
      if (!state.selectedDay) {
        dayDrawerSlot.replaceChildren();
        return;
      }
      dayDrawerSlot.replaceChildren(
        salesDayDrawer({
          date: state.selectedDay,
          compact: true,
          onClose: () => {
            state.selectedDay = '';
            paintSalesChart();
            paintDayDrawer();
          },
          onShowReceipts: (dateStr) => navigateTo('sprzedaz', { day: dateStr })
        })
      );
    }

    paintSalesChart();
    paintDayDrawer();

    const posCard = h(
      'section',
      { class: 'surface' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '10px' } },
        h('h2', { class: 'section-title' }, icon('monitor', 17), 'Kasy i utarg (7 dni)'),
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => navigateTo('sprzedaz') }, `Dziś: ${fmt.moneyWhole(k.sales_today_pln ?? 0)}`, icon('chevronRight', 14))
      ),
      chartSlot,
      dayDrawerSlot,
      registers.length > 0 &&
        h(
          'div',
          { class: 'pos-mini-list' },
          registers.slice(0, 4).map((r) => {
            const st = labelStatus(REGISTER_STATUS, r.status);
            return h(
              'button',
              {
                type: 'button',
                class: 'pos-mini-row',
                onclick: () => navigateTo('sprzedaz', { register_id: String(r.id) })
              },
              h('span', { class: ['status-dot', `tone-${st.tone}`], 'aria-hidden': 'true' }),
              h('span', { class: 'pos-mini-name' }, r.name),
              shopTag(r.shop_name),
              h('span', { class: 'pos-mini-val num' }, fmt.moneyWhole(r.today_total_pln)),
              h('span', { class: 'pos-mini-cnt num' }, `${fmt.num(r.today_receipts)} par.`)
            );
          })
        )
    );

    const topGrid = h(
      'div',
      { class: 'pulpit-grid' },
      refillsPanel,
      h('div', { class: 'pulpit-side' }, quickCard, deliveriesCard, posCard)
    );

    const sortedCats = [...categories].sort((a, b) => {
      const aScore = (Number(a.out_count) || 0) * 10 + (Number(a.low_count) || 0);
      const bScore = (Number(b.out_count) || 0) * 10 + (Number(b.low_count) || 0);
      if (bScore !== aScore) return bScore - aScore;
      return (Number(b.total_skus) || 0) - (Number(a.total_skus) || 0);
    });
    const shortageCats = sortedCats.filter((c) => (Number(c.out_count) || 0) > 0 || (Number(c.low_count) || 0) > 0);
    const displayCats = shortageCats.length ? sortedCats : categories;

    const catSection = h(
      'section',
      { class: 'section' },
      h(
        'div',
        { class: 'section-head' },
        h('h2', { class: 'section-title' }, icon('layers', 17), shortageCats.length ? 'Kategorie z brakami' : 'Kategorie w magazynie'),
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => navigateTo('magazyn') }, 'Cały magazyn', icon('chevronRight', 14))
      ),
      displayCats.length
        ? h(
            'div',
            { class: 'cat-grid' },
            displayCats.map((c) => {
              const low = Number(c.low_count) || 0;
              const out = Number(c.out_count) || 0;
              return h(
                'button',
                {
                  type: 'button',
                  class: 'cat-tile',
                  onclick: () => navigateTo('magazyn', { category: c.category, stock_filter: 'all' })
                },
                h('span', { class: 'cat-tile-ic' }, categoryIcon(c.category, c.icon_key, 15)),
                h('span', { class: 'cat-tile-name' }, c.category),
                h('span', { class: 'cat-tile-meta' }, `${fmt.num(c.total_skus)} SKU`),
                out > 0 ? statusBadge('out', `${out} brak`) : low > 0 ? statusBadge('low', `${low} niskich`) : statusBadge('ok', 'OK')
              );
            })
          )
        : h('div', { class: 'surface' }, emptyState('Brak kategorii w kartotece'))
    );

    root.replaceChildren(header, topGrid, catSection);
  }
};
