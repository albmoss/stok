import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { emit } from '../store.js';
import { badge, emptyState, toast, toastError } from '../ui.js';
import { openReceiptModal } from '../modals.js';

const expanded = new Set();

export default {
  id: 'dostawy',
  label: 'Dostawy',
  icon: 'truck',

  resetState() {
    expanded.clear();
  },

  async render(root) {
    const [ordersRes, receiptsRes] = await Promise.all([
      api.get('/orders?order_type=supplier&status=sent'),
      api.get('/receipts')
    ]);
    const openOrders = ordersRes?.items || [];
    const receipts = receiptsRes?.items || [];

    async function receiveOrder(order) {
      try {
        await api.patch(`/orders/${order.id}/status`, { status: 'received' });
        emit('data-changed');
        toast(`Przyjęto PZ dla ${order.order_number}`, 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    const head = h(
      'div',
      { class: 'page-head' },
      h(
        'div',
        { class: 'page-head-main' },
        h('h1', { class: 'page-title' }, 'Dostawy i przyjęcia PZ'),
        h(
          'div',
          { class: 'pulse-line' },
          h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(openOrders.length)), 'oczekujących dostaw'),
          h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(receipts.length)), 'dokumentów PZ')
        )
      ),
      h(
        'div',
        { class: 'page-actions' },
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => openReceiptModal() }, icon('plus', 15), 'Ręczne przyjęcie PZ')
      )
    );

    const openSection = openOrders.length
      ? h(
          'section',
          { class: 'section' },
          h('div', { class: 'section-head' }, h('h2', { class: 'section-title' }, icon('truck', 17), 'Zamówienia gotowe do przyjęcia')),
          h(
            'div',
            { class: 'surface' },
            h(
              'div',
              { class: 'list-rows' },
              openOrders.map((o) =>
                h(
                  'div',
                  { class: 'list-row' },
                  h(
                    'div',
                    { class: 'list-row-main' },
                    h('span', { class: 'list-row-title' }, `${o.order_number} · ${o.counterparty_name}`),
                    h('span', { class: 'list-row-sub' }, `${(o.items || []).length} poz. · ${fmt.money(o.total_pln)} · termin ${fmt.date(o.expected_date)}`)
                  ),
                  h(
                    'div',
                    { class: 'list-row-right' },
                    h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => receiveOrder(o) }, icon('check', 14), 'Przyjmij PZ')
                  )
                )
              )
            )
          )
        )
      : null;

    const historySection = h(
      'section',
      { class: 'section' },
      h('div', { class: 'section-head' }, h('h2', { class: 'section-title' }, icon('inbox', 17), 'Historia przyjęć PZ')),
      receipts.length
        ? h(
            'div',
            { class: 'cards-stack' },
            receipts.map((r) => {
              const isOpen = expanded.has(r.id);
              const items = r.items || [];
              const bodyEl = h(
                'div',
                { class: 'exp-body', hidden: !isOpen },
                r.notes && h('div', { class: 'section-meta' }, `Uwagi: ${r.notes}`),
                items.length
                  ? h(
                      'div',
                      { class: 'table-wrap' },
                      h(
                        'table',
                        { class: 'mini-table' },
                        h('thead', null, h('tr', null, h('th', null, 'Produkt'), h('th', { class: 'col-right' }, 'Ilość'), h('th', { class: 'col-right' }, 'Cena zakupu'), h('th', { class: 'col-right' }, 'Wartość'))),
                        h(
                          'tbody',
                          null,
                          items.map((it) =>
                            h(
                              'tr',
                              null,
                              h('td', null, it.product_name || it.name || `#${it.product_id}`),
                              h('td', { class: 'col-right' }, `${fmt.num(it.qty)} ${it.unit || 'szt'}`),
                              h('td', { class: 'col-right' }, fmt.money(it.unit_cost ?? it.unit_price)),
                              h('td', { class: 'col-right' }, fmt.money(it.line_total ?? it.qty * (it.unit_cost ?? it.unit_price ?? 0)))
                            )
                          )
                        )
                      )
                    )
                  : h('span', { class: 'section-meta' }, 'Brak pozycji')
              );

              return h(
                'article',
                { class: 'exp-card' },
                h(
                  'div',
                  {
                    class: 'exp-head',
                    onclick: () => {
                      if (expanded.has(r.id)) expanded.delete(r.id);
                      else expanded.add(r.id);
                      bodyEl.hidden = !expanded.has(r.id);
                    }
                  },
                  h(
                    'div',
                    { class: 'exp-main' },
                    h(
                      'div',
                      { class: 'exp-title-row' },
                      h('span', { class: 'exp-title' }, r.doc_number),
                      r.order_id && badge(`Zamówienie #${r.order_id}`, 'accent'),
                      r.invoice_id && badge(`Faktura #${r.invoice_id}`, 'ok')
                    ),
                    h(
                      'div',
                      { class: 'exp-sub' },
                      h('span', null, r.supplier_name || 'Przyjęcie ręczne'),
                      h('span', null, `${items.length} poz.`),
                      h('span', null, fmt.dateTime(r.received_at))
                    )
                  ),
                  h('div', { class: 'exp-right' }, h('span', { class: 'exp-amount' }, fmt.money(r.total_pln)))
                ),
                bodyEl
              );
            })
          )
        : h('div', { class: 'surface' }, emptyState('Brak dokumentów PZ'))
    );

    root.replaceChildren(head, openSection, historySection);
  }
};
