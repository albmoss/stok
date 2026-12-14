import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { emit, navigateTo } from '../store.js';
import { REGISTER_STATUS, statusBadge } from '../labels.js';
import { badge, emptyState, barChart7d, toast, toastError } from '../ui.js';
import { openOrderModal, openSaleModal, openReceiptModal, openAutoCategorizeModal } from '../modals.js';

export default {
  id: 'pulpit',
  label: 'Pulpit',
  icon: 'dashboard',

  async render(root) {
    const data = await api.get('/dashboard');
    const shop = data?.shop || {};
    const k = data?.kpis || {};
    const refills = data?.supplier_refills || [];
    const categories = data?.category_health || [];
    const deliveries = data?.incoming_deliveries || [];
    const registers = data?.pos_registers || [];
    const salesByDay = data?.sales_by_day || [];

    async function receiveOrder(order) {
      try {
        await api.patch(`/orders/${order.id}/status`, { status: 'received' });
        emit('data-changed');
        toast(`Przyjęto dostawę ${order.order_number}`, 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    const pulseItems = [
      h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(k.total_products ?? 0)), 'produktów'),
      h(
        'span',
        { class: ['pulse-item', Number(k.low_stock_count) > 0 && 'tone-crit'] },
        h('span', { class: 'pulse-dot', 'aria-hidden': 'true' }),
        h('strong', null, fmt.num(k.low_stock_count ?? 0)),
        'poniżej minimum'
      ),
      Number(k.out_of_stock_count) > 0 &&
        h('span', { class: 'pulse-item tone-crit' }, h('strong', null, fmt.num(k.out_of_stock_count)), 'braków'),
      h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(k.pending_orders_count ?? 0)), fmt.plural(k.pending_orders_count ?? 0, 'dostawa w drodze', 'dostawy w drodze', 'dostaw w drodze')),
      h('span', { class: 'pulse-item' }, 'utarg 7 dni:', h('strong', null, fmt.moneyWhole(k.sales_7d_pln ?? 0))),
      Number(k.unpaid_invoices_count) > 0 &&
        h('span', { class: ['pulse-item', Number(k.overdue_invoices_count) > 0 && 'tone-warn'] }, h('strong', null, fmt.num(k.unpaid_invoices_count)), 'nieopłaconych faktur')
    ];

    const header = h(
      'div',
      { class: 'page-head' },
      h(
        'div',
        { class: 'page-head-main' },
        h('h1', { class: 'page-title' }, shop.name || 'Pulpit sklepu'),
        h('div', { class: 'pulse-line' }, pulseItems)
      ),
      h(
        'div',
        { class: 'page-actions' },
        Number(k.uncategorized_count) > 0 &&
          h(
            'button',
            { type: 'button', class: 'btn btn-soft', onclick: () => openAutoCategorizeModal() },
            icon('wand', 15),
            `Auto-kategoryzuj (${fmt.num(k.uncategorized_count)})`
          ),
        h('button', { type: 'button', class: 'btn', onclick: () => openReceiptModal() }, icon('inbox', 15), '+ Przyjęcie PZ'),
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => openSaleModal({ registers }) }, icon('cart', 15), '+ Sprzedaż')
      )
    );

    const refillsSection = h(
      'section',
      { class: 'section' },
      h(
        'div',
        { class: 'section-head' },
        h('h2', { class: 'section-title' }, icon('truck', 17), 'Zamówienia zbiorcze wg dostawcy'),
        h('span', { class: 'section-meta' }, refills.length ? `${refills.length} ${fmt.plural(refills.length, 'dostawca do uzupełnienia', 'dostawców do uzupełnienia', 'dostawców do uzupełnienia')}` : 'Stany w normie')
      ),
      refills.length
        ? h(
            'div',
            { class: 'grid-refills' },
            refills.map((r) => {
              const items = r.items || [];
              const sched = [r.delivery_days, r.cutoff_hour ? `do ${r.cutoff_hour}` : null].filter(Boolean).join(' · ');
              return h(
                'article',
                { class: 'refill-card' },
                h(
                  'div',
                  { class: 'refill-top' },
                  h(
                    'div',
                    { style: { minWidth: '0' } },
                    h('h3', { class: 'refill-name' }, r.supplier_name),
                    h(
                      'div',
                      { class: 'refill-sub' },
                      r.rep_name && h('span', null, r.rep_name),
                      r.rep_phone && h('span', { class: 'num' }, r.rep_phone)
                    )
                  ),
                  sched && badge(sched, 'neutral')
                ),
                h(
                  'div',
                  { class: 'refill-metrics' },
                  h(
                    'div',
                    { class: 'refill-count' },
                    h('span', null, `${fmt.num(r.items_count)} ${fmt.plural(r.items_count, 'pozycja', 'pozycje', 'pozycji')}`),
                    Number(r.critical_count) > 0 && badge(`${r.critical_count} pilne`, 'crit')
                  ),
                  h(
                    'div',
                    { class: 'refill-total' },
                    h('div', { class: 'refill-price' }, fmt.money(r.total_pln)),
                    Number(r.min_order_pln) > 0 &&
                      h('div', { class: ['refill-min', r.below_min_order && 'is-below'] }, r.below_min_order ? `poniżej min. ${fmt.moneyWhole(r.min_order_pln)}` : `min. ${fmt.moneyWhole(r.min_order_pln)}`)
                  )
                ),
                items.length > 0 &&
                  h(
                    'div',
                    { class: 'refill-preview' },
                    items.slice(0, 3).map((it) =>
                      h(
                        'div',
                        { class: 'refill-preview-row' },
                        h('span', { class: 'refill-preview-name' }, it.variant_size && !String(it.name || '').includes(it.variant_size) ? `${it.name} ${it.variant_size}` : it.name),
                        h('span', { class: 'refill-preview-qty' }, `${fmt.num(it.stock_qty)}/${fmt.num(it.min_stock)} -> +${fmt.num(it.qty)} ${it.unit || 'szt'}`)
                      )
                    ),
                    items.length > 3 && h('span', { class: 'section-meta' }, `+ ${items.length - 3} więcej`)
                  ),
                h(
                  'div',
                  { class: 'refill-foot' },
                  h('span', { class: 'section-meta' }, r.lead_time_days ? `Dostawa ${r.lead_time_days} ${fmt.plural(r.lead_time_days, 'dzień', 'dni', 'dni')}` : ''),
                  h(
                    'button',
                    {
                      type: 'button',
                      class: 'btn btn-primary btn-sm',
                      onclick: () => openOrderModal({ supplierId: r.supplier_id, prefillItems: items, fromRefill: true, refillMeta: r })
                    },
                    'Otwórz zamówienie'
                  )
                )
              );
            })
          )
        : h('div', { class: 'surface' }, emptyState('Wszystkie stany powyżej minimum'))
    );

    const catSection = h(
      'section',
      { class: 'section' },
      h(
        'div',
        { class: 'section-head' },
        h('h2', { class: 'section-title' }, icon('layers', 17), 'Kondycja kategorii'),
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => navigateTo('magazyn') }, 'Otwórz magazyn', icon('chevronRight', 14))
      ),
      categories.length
        ? h(
            'div',
            { class: 'cat-grid' },
            categories.map((c) => {
              const low = Number(c.low_count) || 0;
              const out = Number(c.out_count) || 0;
              return h(
                'button',
                {
                  type: 'button',
                  class: 'cat-tile',
                  onclick: () => navigateTo('magazyn', { category: c.category })
                },
                h('span', { class: 'cat-tile-name' }, c.category),
                h('span', { class: 'cat-tile-meta' }, `${fmt.num(c.total_skus)} SKU`),
                out > 0 ? badge(`${out} brak`, 'crit') : low > 0 ? badge(`${low} niskich`, 'warn') : badge('OK', 'ok')
              );
            })
          )
        : h('div', { class: 'surface' }, emptyState('Brak kategorii w kartotece'))
    );

    const deliveriesCard = h(
      'div',
      { class: 'surface' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '12px' } },
        h('h2', { class: 'section-title' }, icon('inbox', 17), 'Dostawy w drodze'),
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => navigateTo('dostawy') }, 'Wszystkie', icon('chevronRight', 14))
      ),
      deliveries.length
        ? h(
            'div',
            { class: 'list-rows' },
            deliveries.map((d) =>
              h(
                'div',
                { class: 'list-row' },
                h(
                  'div',
                  { class: 'list-row-main' },
                  h('span', { class: 'list-row-title' }, `${d.order_number} · ${d.counterparty_name}`),
                  h('span', { class: 'list-row-sub' }, `${fmt.num(d.items_count)} poz. · ${fmt.money(d.total_pln)} · termin ${fmt.dateShort(d.expected_date)}`)
                ),
                h(
                  'div',
                  { class: 'list-row-right' },
                  h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => receiveOrder(d) }, 'Przyjmij PZ')
                )
              )
            )
          )
        : emptyState('Brak otwartych dostaw')
    );

    const posCard = h(
      'div',
      { class: 'surface' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '12px' } },
        h('h2', { class: 'section-title' }, icon('monitor', 17), 'Kasy POS i utarg 7 dni'),
        h('span', { class: 'section-meta' }, `Dziś: ${fmt.moneyWhole(k.sales_today_pln ?? 0)}`)
      ),
      registers.length > 0 &&
        h(
          'div',
          { class: 'pos-strip', style: { marginBottom: '12px' } },
          registers.map((r) => {
            const st = statusBadge(REGISTER_STATUS, r.status);
            return h(
              'div',
              { class: 'pos-card' },
              h('div', { class: 'pos-card-top' }, h('span', { class: 'pos-name' }, r.name), badge(st.label, st.tone)),
              h('span', { class: 'pos-model' }, [r.code, r.last_sync_at ? `sync ${fmt.dateTime(r.last_sync_at)}` : null].filter(Boolean).join(' · ')),
              h('div', { class: 'pos-stats' }, h('span', { class: 'pos-total' }, fmt.moneyWhole(r.today_total_pln)), h('span', { class: 'pos-count' }, `${fmt.num(r.today_receipts)} par.`))
            );
          })
        ),
      barChart7d(salesByDay)
    );

    root.replaceChildren(header, refillsSection, catSection, h('section', { class: 'pair-grid' }, deliveriesCard, posCard));
  }
};
