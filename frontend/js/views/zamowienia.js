import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { emit } from '../store.js';
import { ORDER_STATUS, ORDER_ORIGIN, statusBadge as labelStatus } from '../labels.js';
import { badge, statusBadge, statPill, pageHeader, shopTag, supplierAvatar, emptyState, confirmDialog, toast, toastError } from '../ui.js';
import { openConfirmOrderReceiveModal, openOrderModal, openOrderMessageModal } from '../modals.js';

const state = {
  filter: 'all',
  expanded: new Set()
};

export default {
  id: 'zamowienia',
  label: 'Zamówienia',
  icon: 'clipboard',

  resetState() {
    state.filter = 'all';
    state.expanded.clear();
  },

  async render(root) {
    const params = {};
    if (state.filter === 'supplier' || state.filter === 'customer') params.order_type = state.filter;
    else if (state.filter !== 'all') params.status = state.filter;

    const res = await api.get(`/orders${qs(params)}`);
    const orders = res?.items || [];

    async function sendOrder(order) {
      const ok = await confirmDialog({
        title: 'Wyślij zamówienie do dostawcy',
        message: `Oznaczyć zamówienie ${order.order_number} dla ${order.counterparty_name} jako wysłane i otworzyć treść do skopiowania / wysłania mailem?`,
        confirmLabel: 'Wyślij i pokaż treść'
      });
      if (!ok) return;
      try {
        await api.patch(`/orders/${order.id}/status`, { status: 'sent' });
        emit('data-changed');
        toast(`Wysłano zamówienie ${order.order_number}`, 'ok');
        if (order.order_type === 'supplier') {
          openOrderMessageModal({
            orderNumber: order.order_number || '',
            supplierName: order.counterparty_name || '',
            supplierEmail: order.supplier_email || '',
            shopName: order.shop_name || 'Sklep',
            expectedDate: order.expected_date || '',
            items: (order.items || []).map((it) => ({
              name: it.product_name || it.name || '',
              qty: it.qty,
              unit: it.unit || 'szt',
              unit_price: it.unit_price
            })),
            notes: order.notes || ''
          });
        }
      } catch (err) {
        toastError(err);
      }
    }

    async function completeCustomerOrder(order) {
      const ok = await confirmDialog({
        title: 'Zrealizuj zamówienie',
        message: `Oznaczyć zamówienie klienta ${order.order_number} jako zrealizowane?`,
        confirmLabel: 'Zrealizowano'
      });
      if (!ok) return;
      try {
        await api.patch(`/orders/${order.id}/status`, { status: 'received' });
        emit('data-changed');
        toast(`Zrealizowano ${order.order_number}`, 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    async function cancelOrder(order) {
      const ok = await confirmDialog({
        title: 'Anuluj zamówienie',
        message: `Anulować zamówienie ${order.order_number}?`,
        confirmLabel: 'Anuluj zamówienie',
        danger: true
      });
      if (!ok) return;
      try {
        await api.patch(`/orders/${order.id}/status`, { status: 'cancelled' });
        emit('data-changed');
        toast(`Anulowano ${order.order_number}`);
      } catch (err) {
        toastError(err);
      }
    }

    async function deleteOrder(order) {
      const ok = await confirmDialog({
        title: 'Usuń zamówienie',
        message: `Usunąć zamówienie ${order.order_number}?`,
        confirmLabel: 'Usuń',
        danger: true
      });
      if (!ok) return;
      try {
        await api.del(`/orders/${order.id}`);
        emit('data-changed');
        toast('Usunięto zamówienie');
      } catch (err) {
        toastError(err);
      }
    }

    const draftCount = orders.filter((o) => o.status === 'draft').length;
    const sentCount = orders.filter((o) => o.status === 'sent').length;

    const head = pageHeader({
      iconName: 'clipboard',
      tone: 'violet',
      title: 'Zamówienia',
      stats: [
        statPill({
          iconName: 'clipboard',
          value: fmt.num(orders.length),
          label: fmt.plural(orders.length, 'zamówienie', 'zamówienia', 'zamówień'),
          onclick: state.filter !== 'all' ? () => { state.filter = 'all'; this.render(root); } : null
        }),
        draftCount > 0 &&
          statPill({
            iconName: 'pencil',
            value: fmt.num(draftCount),
            label: fmt.plural(draftCount, 'szkic', 'szkice', 'szkiców'),
            tone: 'warn',
            onclick: () => { state.filter = state.filter === 'draft' ? 'all' : 'draft'; this.render(root); }
          }),
        sentCount > 0 &&
          statPill({
            iconName: 'truck',
            value: fmt.num(sentCount),
            label: fmt.plural(sentCount, 'wysłane', 'wysłane', 'wysłanych'),
            tone: 'ok',
            onclick: () => { state.filter = state.filter === 'sent' ? 'all' : 'sent'; this.render(root); }
          })
      ].filter(Boolean),
      actions: [
        h(
          'button',
          { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => openOrderModal({ orderType: state.filter === 'customer' ? 'customer' : 'supplier' }) },
          icon('plus', 14),
          'Nowe zamówienie'
        )
      ]
    });

    const filters = [
      { k: 'all', l: 'Wszystkie' },
      { k: 'supplier', l: 'Do hurtowni (zatowarowanie)' },
      { k: 'customer', l: 'Od klientów (na życzenie)' },
      { k: 'draft', l: 'Szkice' },
      { k: 'sent', l: 'Wysłane' },
      { k: 'received', l: 'Przyjęte' }
    ];

    const flowHint = h(
      'div',
      { class: 'orders-flow-hint' },
      h('span', null, h('strong', null, 'Do hurtowni: '), 'Szkic (roboczy) -> Wyślij (mail/SMS) -> Przyjmij dostawę PZ.'),
      h('span', null, h('strong', null, 'Od klientów: '), 'towar odłożony lub sprowadzany na życzenie klienta w sklepie.')
    );

    const chips = h(
      'div',
      { class: 'chip-group' },
      filters.map((f) =>
        h(
          'button',
          {
            type: 'button',
            class: 'chip',
            'aria-pressed': String(state.filter === f.k),
            onclick: () => {
              state.filter = f.k;
              this.render(root);
            }
          },
          f.l
        )
      )
    );

    const list = orders.length
      ? h(
          'div',
          { class: 'cards-stack' },
          orders.map((o) => {
            const st = labelStatus(ORDER_STATUS, o.status);
            const originKey = o.origin || (o.order_type === 'customer' ? 'customer' : 'manual');
            const origin = labelStatus(ORDER_ORIGIN, originKey);
            const orderStatusEl = o.status === 'sent'
              ? (o.order_type === 'customer'
                ? badge('Gotowe do odbioru', 'ok', 'package')
                : statusBadge('deliveries', st.label))
              : o.status === 'received'
                ? statusBadge('ok', st.label)
                : badge(st.label, st.tone);
            const isOpen = state.expanded.has(o.id);
            const items = o.items || [];
            const chevron = h('span', { class: ['exp-chevron', isOpen && 'is-open'] }, icon('chevronRight', 15));

            const bodyEl = h(
              'div',
              { class: 'exp-body', hidden: !isOpen },
              h(
                'div',
                { class: 'exp-sub' },
                o.supplier_nip && h('span', null, `NIP: ${o.supplier_nip}`),
                o.delivery_days && h('span', null, `Dostawy: ${o.delivery_days}${o.cutoff_hour ? ` do ${o.cutoff_hour}` : ''}`),
                o.sales_rep_name && h('span', null, `Opiekun: ${o.sales_rep_name}`),
                o.created_at && h('span', null, `Utworzono: ${fmt.dateTime(o.created_at)}`),
                o.notes && h('span', null, `Uwagi: ${o.notes}`)
              ),
              items.length
                ? h(
                    'div',
                    { class: 'table-wrap' },
                    h(
                      'table',
                      { class: 'mini-table' },
                      h('thead', null, h('tr', null, h('th', null, 'Produkt'), h('th', { class: 'col-right' }, 'Ilość'), h('th', { class: 'col-right' }, 'Cena'), h('th', { class: 'col-right' }, 'Wartość'))),
                      h(
                        'tbody',
                        null,
                        items.map((it) =>
                          h(
                            'tr',
                            null,
                            h('td', null, [it.product_name, it.brand, it.variant_size].filter(Boolean).join(' · ')),
                            h('td', { class: 'col-right' }, `${fmt.num(it.qty)} ${it.unit || 'szt'}`),
                            h('td', { class: 'col-right' }, fmt.money(it.unit_price)),
                            h('td', { class: 'col-right' }, fmt.money(it.line_total ?? it.qty * it.unit_price))
                          )
                        )
                      )
                    )
                  )
                : h('span', { class: 'section-meta' }, 'Brak pozycji')
            );

            return h(
              'article',
              { class: ['exp-card', `order-status-${o.status}`] },
              h(
                'div',
                {
                  class: 'exp-head',
                  onclick: (e) => {
                    if (e.target.closest('button')) return;
                    if (state.expanded.has(o.id)) state.expanded.delete(o.id);
                    else state.expanded.add(o.id);
                    const openNow = state.expanded.has(o.id);
                    bodyEl.hidden = !openNow;
                    chevron.classList.toggle('is-open', openNow);
                  }
                },
                chevron,
                supplierAvatar(o.counterparty_name, o.supplier_id || o.id),
                h(
                  'div',
                  { class: 'exp-main' },
                  h(
                    'div',
                    { class: 'exp-title-row' },
                    h('span', { class: 'exp-title' }, o.order_number),
                    badge(origin.label, origin.tone, origin.icon),
                    orderStatusEl,
                    shopTag(o.shop_name)
                  ),
                  h(
                    'div',
                    { class: 'exp-sub' },
                    h('strong', { style: { color: 'var(--ink-2)', fontWeight: '600' } }, o.counterparty_name),
                    h('span', null, `${items.length} poz.`),
                    o.expected_date && h('span', null, `Termin: ${fmt.date(o.expected_date)}`),
                    o.created_at && h('span', null, fmt.dateShort(o.created_at))
                  )
                ),
                h(
                  'div',
                  { class: 'exp-right' },
                  h('span', { class: 'exp-amount' }, fmt.money(o.total_pln)),
                  (o.status === 'draft' || o.status === 'sent') &&
                    h(
                      'button',
                      { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => openOrderModal({ existingOrder: o }) },
                      icon('pencil', 13),
                      'Edytuj'
                    ),
                  o.order_type === 'supplier' && (o.status === 'draft' || o.status === 'sent') &&
                    h(
                      'button',
                      {
                        type: 'button',
                        class: 'btn btn-ghost btn-sm',
                        title: 'Podgląd i kopiowanie treści zamówienia (mail / SMS)',
                        onclick: () =>
                          openOrderMessageModal({
                            orderNumber: o.order_number || '',
                            supplierName: o.counterparty_name || '',
                            supplierEmail: o.supplier_email || '',
                            shopName: o.shop_name || 'Sklep',
                            expectedDate: o.expected_date || '',
                            items: (o.items || []).map((it) => ({
                              name: it.product_name || it.name || '',
                              qty: it.qty,
                              unit: it.unit || 'szt',
                              unit_price: it.unit_price
                            })),
                            notes: o.notes || ''
                          })
                      },
                      icon('mail', 13),
                      'Treść'
                    ),
                  o.status === 'draft' &&
                    h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => sendOrder(o) }, icon('send', 13), o.order_type === 'supplier' ? 'Wyślij' : 'Potwierdź'),
                  o.status === 'sent' &&
                    h(
                      'button',
                      {
                        type: 'button',
                        class: 'btn btn-soft btn-sm',
                        onclick: () => (o.order_type === 'supplier' ? openConfirmOrderReceiveModal(o) : completeCustomerOrder(o))
                      },
                      icon('check', 13),
                      o.order_type === 'supplier' ? 'Przyjmij PZ' : 'Zrealizowano'
                    ),
                  (o.status === 'draft' || o.status === 'sent') &&
                    h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => cancelOrder(o) }, 'Anuluj'),
                  (o.status === 'draft' || o.status === 'cancelled') &&
                    h('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-label': 'Usuń', onclick: () => deleteOrder(o) }, icon('trash', 14))
                )
              ),
              bodyEl
            );
          })
        )
      : h('div', { class: 'surface' }, emptyState('Brak zamówień w tym widoku'));

    root.replaceChildren(head, chips, flowHint, list);
  }
};
