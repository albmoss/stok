import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { navigateTo } from '../store.js';
import { PAYMENT, REGISTER_STATUS, statusBadge } from '../labels.js';
import { badge, emptyState, barChart7d } from '../ui.js';
import { openSaleModal, openRegisterModal } from '../modals.js';

const state = {
  days: 30,
  register_id: '',
  page: 1,
  page_size: 50,
  expanded: new Set()
};

export default {
  id: 'sprzedaz',
  label: 'Sprzedaż',
  icon: 'trend',

  resetState() {
    state.days = 30;
    state.register_id = '';
    state.page = 1;
    state.expanded.clear();
  },

  async render(root) {
    const [regRes, salesRes, dashRes] = await Promise.all([
      api.get('/pos/registers'),
      api.get(`/sales${qs({ days: state.days, register_id: state.register_id, page: state.page, page_size: state.page_size })}`),
      api.get('/dashboard')
    ]);

    const registers = regRes?.items || [];
    const sales = salesRes?.items || [];
    const summary = salesRes?.summary || {};
    const total = Number(salesRes?.total) || sales.length;
    const page = Number(salesRes?.page) || 1;
    const totalPages = Math.max(1, Number(salesRes?.total_pages) || 1);
    const salesByDay = dashRes?.sales_by_day || [];

    const head = h(
      'div',
      { class: 'page-head' },
      h(
        'div',
        { class: 'page-head-main' },
        h('h1', { class: 'page-title' }, 'Sprzedaż i kasy POS'),
        h(
          'div',
          { class: 'pulse-line' },
          h('span', { class: 'pulse-item' }, h('strong', null, fmt.moneyWhole(summary.total_pln ?? 0)), `utarg (${state.days} dni)`),
          h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(summary.count ?? total)), 'paragonów'),
          h('span', { class: 'pulse-item' }, 'śr. koszyk:', h('strong', null, fmt.money(summary.avg_basket_pln ?? 0)))
        )
      ),
      h(
        'div',
        { class: 'page-actions' },
        h('button', { type: 'button', class: 'btn', onclick: () => navigateTo('import') }, icon('upload', 15), 'Importuj paragony'),
        h('button', { type: 'button', class: 'btn btn-soft', onclick: () => openRegisterModal() }, icon('monitor', 15), '+ Kasa POS'),
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => openSaleModal({ registers }) }, icon('plus', 15), 'Nowa sprzedaż')
      )
    );

    const posSection = h(
      'section',
      { class: 'pair-grid' },
      h(
        'div',
        { class: 'surface' },
        h('div', { class: 'section-head', style: { marginBottom: '12px' } }, h('h2', { class: 'section-title' }, icon('monitor', 17), 'Podłączone kasy POS'), h('span', { class: 'section-meta' }, `${registers.length} kas`)),
        registers.length
          ? h(
              'div',
              { class: 'pos-strip' },
              registers.map((r) => {
                const st = statusBadge(REGISTER_STATUS, r.status);
                return h(
                  'div',
                  { class: 'pos-card' },
                  h('div', { class: 'pos-card-top' }, h('span', { class: 'pos-name' }, r.name), badge(st.label, st.tone)),
                  h('span', { class: 'pos-model' }, [r.code, r.model].filter(Boolean).join(' · ')),
                  h('span', { class: 'pos-model' }, r.last_sync_at ? `Sync: ${fmt.dateTime(r.last_sync_at)}` : 'Brak synchronizacji'),
                  h('div', { class: 'pos-stats' }, h('span', { class: 'pos-total' }, fmt.money(r.today_total_pln)), h('span', { class: 'pos-count' }, `${fmt.num(r.today_receipts)} par. dziś`))
                );
              })
            )
          : emptyState('Brak skonfigurowanych kas')
      ),
      h(
        'div',
        { class: 'surface' },
        h('div', { class: 'section-head', style: { marginBottom: '12px' } }, h('h2', { class: 'section-title' }, icon('trend', 17), 'Utarg ostatnich 7 dni')),
        barChart7d(salesByDay)
      )
    );

    const filterRow = h(
      'div',
      { class: 'filter-row' },
      h(
        'div',
        { class: 'chip-group' },
        [
          { d: 7, l: '7 dni' },
          { d: 30, l: '30 dni' }
        ].map((o) =>
          h(
            'button',
            {
              type: 'button',
              class: 'chip',
              'aria-pressed': String(state.days === o.d),
              onclick: () => {
                state.days = o.d;
                state.page = 1;
                this.render(root);
              }
            },
            o.l
          )
        )
      ),
      h(
        'select',
        {
          class: 'select-pill',
          'aria-label': 'Filtruj po kasie',
          onchange: (e) => {
            state.register_id = e.target.value;
            state.page = 1;
            this.render(root);
          }
        },
        h('option', { value: '' }, 'Wszystkie kasy'),
        registers.map((r) => h('option', { value: String(r.id), selected: String(r.id) === String(state.register_id) }, `${r.name} (${r.code})`))
      )
    );

    const receiptsList = sales.length
      ? h(
          'div',
          { class: 'cards-stack' },
          sales.map((s) => {
            const pay = PAYMENT[s.payment_method] || { label: s.payment_method || '-', icon: 'card' };
            const isOpen = state.expanded.has(s.id);
            const items = s.items || [];
            const bodyEl = h(
              'div',
              { class: 'exp-body', hidden: !isOpen },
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
                            h('td', null, it.product_name || it.name || `#${it.product_id}`),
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
                  onclick: () => {
                    if (state.expanded.has(s.id)) state.expanded.delete(s.id);
                    else state.expanded.add(s.id);
                    bodyEl.hidden = !state.expanded.has(s.id);
                  }
                },
                h(
                  'div',
                  { class: 'exp-main' },
                  h(
                    'div',
                    { class: 'exp-title-row' },
                    h('span', { class: 'exp-title' }, s.receipt_no || `Paragon #${s.id}`),
                    s.register_name && badge(s.register_name, 'accent'),
                    badge(pay.label, 'neutral', pay.icon)
                  ),
                  h(
                    'div',
                    { class: 'exp-sub' },
                    s.fiscal_number && h('span', null, `Fisk.: ${s.fiscal_number}`),
                    s.cashier_name && h('span', null, `Kasjer: ${s.cashier_name}`),
                    h('span', null, `${items.length} poz.`),
                    h('span', null, fmt.dateTime(s.sold_at))
                  )
                ),
                h('div', { class: 'exp-right' }, h('span', { class: 'exp-amount' }, fmt.money(s.total_pln)))
              ),
              bodyEl
            );
          })
        )
      : h('div', { class: 'surface' }, emptyState('Brak paragonów w wybranym okresie'));

    const pager = totalPages > 1
      ? h(
          'div',
          { class: 'surface surface-flush' },
          h(
            'div',
            { class: 'pagination', style: { borderTop: '0' } },
            h('span', { class: 'pagination-info' }, `Strona ${page} z ${totalPages} (${fmt.num(total)} par.)`),
            h(
              'div',
              { class: 'pagination-btns' },
              h('button', { type: 'button', class: 'btn btn-sm', disabled: page <= 1, onclick: () => { state.page = Math.max(1, page - 1); this.render(root); } }, icon('chevronLeft', 14), 'Poprzednia'),
              h('button', { type: 'button', class: 'btn btn-sm', disabled: page >= totalPages, onclick: () => { state.page = Math.min(totalPages, page + 1); this.render(root); } }, 'Następna', icon('chevronRight', 14))
            )
          )
        )
      : null;

    root.replaceChildren(head, posSection, filterRow, receiptsList, pager);
  }
};
