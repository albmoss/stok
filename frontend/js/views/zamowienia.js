import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { emit } from '../store.js';
import { ORDER_STATUS, ORDER_TYPE, statusBadge } from '../labels.js';
import { badge, emptyState, confirmDialog, toast, toastError } from '../ui.js';
import { openOrderModal, openSupplierModal, openSalesRepModal } from '../modals.js';

const state = {
  tab: 'orders',
  filter: 'all',
  expanded: new Set()
};

export default {
  id: 'zamowienia',
  label: 'Zamówienia',
  icon: 'clipboard',

  resetState() {
    state.tab = 'orders';
    state.filter = 'all';
    state.expanded.clear();
  },

  async render(root) {
    const content = h('div', { class: 'view', style: { gap: '16px' } });
    const tabsWrap = h('div', { class: 'sub-tabs', role: 'tablist' });
    const actionsWrap = h('div', { class: 'page-actions' });

    function paintHeader() {
      tabsWrap.replaceChildren(
        h(
          'button',
          {
            type: 'button',
            role: 'tab',
            class: 'sub-tab',
            'aria-selected': String(state.tab === 'orders'),
            onclick: () => {
              state.tab = 'orders';
              paintHeader();
              renderTab();
            }
          },
          'Lista zamówień'
        ),
        h(
          'button',
          {
            type: 'button',
            role: 'tab',
            class: 'sub-tab',
            'aria-selected': String(state.tab === 'suppliers'),
            onclick: () => {
              state.tab = 'suppliers';
              paintHeader();
              renderTab();
            }
          },
          'Dostawcy i przedstawiciele'
        )
      );

      if (state.tab === 'orders') {
        actionsWrap.replaceChildren(
          h('button', { type: 'button', class: 'btn btn-primary', onclick: () => openOrderModal() }, icon('plus', 15), 'Nowe zamówienie')
        );
      } else {
        actionsWrap.replaceChildren(
          h('button', { type: 'button', class: 'btn btn-soft', onclick: () => openSalesRepModal() }, icon('users', 15), '+ Przedstawiciel'),
          h('button', { type: 'button', class: 'btn btn-primary', onclick: () => openSupplierModal() }, icon('plus', 15), 'Dostawca')
        );
      }
    }

    async function patchStatus(order, status) {
      try {
        await api.patch(`/orders/${order.id}/status`, { status });
        emit('data-changed');
        toast(status === 'received' ? `Przyjęto PZ dla ${order.order_number}` : `Zmieniono status ${order.order_number}`, 'ok');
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

    async function renderOrders() {
      const params = {};
      if (state.filter === 'supplier' || state.filter === 'customer') params.order_type = state.filter;
      else if (state.filter !== 'all') params.status = state.filter;
      const res = await api.get(`/orders${qs(params)}`);
      const orders = res?.items || [];

      const filters = [
        { k: 'all', l: 'Wszystkie' },
        { k: 'supplier', l: 'Do dostawców' },
        { k: 'customer', l: 'Od klientów' },
        { k: 'draft', l: 'Szkice' },
        { k: 'sent', l: 'Wysłane' },
        { k: 'received', l: 'Przyjęte' }
      ];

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
                renderOrders();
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
              const st = statusBadge(ORDER_STATUS, o.status);
              const isOpen = state.expanded.has(o.id);
              const items = o.items || [];
              const bodyEl = h(
                'div',
                { class: 'exp-body', hidden: !isOpen },
                o.notes && h('div', { class: 'section-meta' }, `Uwagi: ${o.notes}`),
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
                { class: 'exp-card' },
                h(
                  'div',
                  {
                    class: 'exp-head',
                    onclick: (e) => {
                      if (e.target.closest('button')) return;
                      if (state.expanded.has(o.id)) state.expanded.delete(o.id);
                      else state.expanded.add(o.id);
                      bodyEl.hidden = !state.expanded.has(o.id);
                    }
                  },
                  h(
                    'div',
                    { class: 'exp-main' },
                    h(
                      'div',
                      { class: 'exp-title-row' },
                      h('span', { class: 'exp-title' }, o.order_number),
                      badge(st.label, st.tone),
                      badge(ORDER_TYPE[o.order_type] || o.order_type, 'neutral')
                    ),
                    h(
                      'div',
                      { class: 'exp-sub' },
                      h('span', null, o.counterparty_name),
                      o.sales_rep_name && h('span', null, `Przedst.: ${o.sales_rep_name}`),
                      h('span', null, `${items.length} poz.`),
                      o.expected_date && h('span', null, `Termin: ${fmt.date(o.expected_date)}`),
                      o.created_at && h('span', null, `Utw.: ${fmt.dateShort(o.created_at)}`)
                    )
                  ),
                  h(
                    'div',
                    { class: 'exp-right' },
                    h('span', { class: 'exp-amount' }, fmt.money(o.total_pln)),
                    o.status === 'draft' &&
                      h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => patchStatus(o, 'sent') }, icon('send', 13), 'Wyślij'),
                    o.status === 'sent' &&
                      h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => patchStatus(o, 'received') }, icon('check', 13), o.order_type === 'supplier' ? 'Przyjmij PZ' : 'Zrealizowano'),
                    (o.status === 'draft' || o.status === 'sent') &&
                      h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => patchStatus(o, 'cancelled') }, 'Anuluj'),
                    (o.status === 'draft' || o.status === 'cancelled') &&
                      h('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-label': 'Usuń', onclick: () => deleteOrder(o) }, icon('trash', 14))
                  )
                ),
                bodyEl
              );
            })
          )
        : h('div', { class: 'surface' }, emptyState('Brak zamówień w tym widoku'));

      content.replaceChildren(chips, list);
    }

    async function renderSuppliers() {
      const res = await api.get('/suppliers');
      const suppliers = res?.items || [];
      if (!suppliers.length) {
        content.replaceChildren(h('div', { class: 'surface' }, emptyState('Brak dostawców')));
        return;
      }
      content.replaceChildren(
        h(
          'div',
          { class: 'supplier-grid' },
          suppliers.map((s) => {
            const reps = s.reps || [];
            return h(
              'article',
              { class: 'supplier-card' },
              h(
                'div',
                { class: 'refill-top' },
                h(
                  'div',
                  null,
                  h('h3', { class: 'refill-name' }, s.name),
                  h('div', { class: 'refill-sub' }, [s.nip ? `NIP ${s.nip}` : null, s.phone, s.email].filter(Boolean).join(' · '))
                ),
                badge(`${fmt.num(s.product_count)} SKU`, 'neutral')
              ),
              h(
                'div',
                { class: 'chip-group' },
                s.delivery_days && badge(`Dostawy: ${s.delivery_days}${s.cutoff_hour ? ` do ${s.cutoff_hour}` : ''}`, 'accent'),
                Number(s.min_order_pln) > 0 && badge(`Min. ${fmt.moneyWhole(s.min_order_pln)}`, 'neutral'),
                Number(s.payment_terms_days) > 0 && badge(`Płatność ${s.payment_terms_days} dni`, 'neutral')
              ),
              h(
                'div',
                { class: 'rep-list' },
                reps.length
                  ? reps.map((r) =>
                      h(
                        'div',
                        { class: 'rep-box' },
                        h('div', { class: 'rep-name' }, r.full_name),
                        h('div', { class: 'rep-meta' }, [r.brand_scope, r.phone, r.email, r.visit_day ? `Wizyty: ${r.visit_day}` : null].filter(Boolean).join(' · '))
                      )
                    )
                  : h('span', { class: 'section-meta' }, 'Brak przypisanego przedstawiciela')
              ),
              h(
                'div',
                { class: 'refill-foot' },
                h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => openSalesRepModal({ suppliers, defaultSupplierId: s.id }) }, icon('plus', 13), 'Przedstawiciel'),
                h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => openOrderModal({ supplierId: s.id }) }, 'Nowe zamówienie')
              )
            );
          })
        )
      );
    }

    async function renderTab() {
      if (state.tab === 'orders') await renderOrders();
      else await renderSuppliers();
    }

    const head = h(
      'div',
      { class: 'page-head' },
      h('div', { class: 'page-head-main' }, h('h1', { class: 'page-title' }, 'Zamówienia'), tabsWrap),
      actionsWrap
    );

    paintHeader();
    root.replaceChildren(head, content);
    await renderTab();
  }
};
