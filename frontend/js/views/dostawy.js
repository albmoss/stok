import { h, mount, fmt, debounce } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { badge, statusBadge, statusMeta, statPill, pageHeader, shopTag, emptyState, loadingState, errorState, paginationBar } from '../ui.js';
import { openConfirmOrderReceiveModal } from '../modals.js';

const state = {
  q: '',
  page: 1,
  page_size: 25,
  expanded: new Set()
};

export default {
  id: 'dostawy',
  label: 'Dostawy',
  icon: 'truck',

  resetState() {
    state.q = '';
    state.page = 1;
    state.expanded.clear();
  },

  async render(root) {
    const ordersRes = await api.get('/orders?order_type=supplier&status=sent');
    const openOrders = ordersRes?.items || [];

    const pulseEl = h('div', { class: 'pulse-pills' });
    const historySlot = h('div');
    let fetchToken = 0;

    function paintPulse(receiptsTotal = 0) {
      pulseEl.replaceChildren(
        statPill({
          iconName: 'truck',
          value: fmt.num(openOrders.length),
          label: fmt.plural(openOrders.length, 'dostawa w drodze', 'dostawy w drodze', 'dostaw w drodze'),
          tone: openOrders.length > 0 ? 'accent' : null
        }),
        statPill({
          iconName: 'inbox',
          value: fmt.num(receiptsTotal),
          label: fmt.plural(receiptsTotal, 'dokument PZ', 'dokumenty PZ', 'dokumentów PZ')
        })
      );
    }

    const searchInput = h('input', {
      type: 'search',
      class: 'search-input',
      placeholder: 'Szukaj numeru PZ, dostawcy lub produktu...',
      value: state.q
    });
    const clearBtn = h(
      'button',
      {
        type: 'button',
        class: 'search-clear',
        hidden: !state.q,
        'aria-label': 'Wyczyść',
        onclick: () => {
          state.q = '';
          searchInput.value = '';
          clearBtn.hidden = true;
          state.page = 1;
          loadReceipts();
        }
      },
      icon('x', 14)
    );

    const debouncedSearch = debounce(() => {
      state.page = 1;
      loadReceipts();
    }, 200);

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      debouncedSearch();
    });

    async function loadReceipts() {
      const token = ++fetchToken;
      historySlot.replaceChildren(loadingState());
      try {
        const res = await api.get(`/receipts${qs({ q: state.q.trim(), page: state.page, page_size: state.page_size })}`);
        if (token !== fetchToken) return;
        const receipts = res?.items || [];
        const total = Number(res?.total ?? receipts.length);
        const page = Number(res?.page) || state.page;
        const totalPages = Math.max(1, Number(res?.total_pages) || 1);
        paintPulse(total);

        if (!receipts.length) {
          historySlot.replaceChildren(h('div', { class: 'surface' }, emptyState(state.q.trim() ? 'Brak dokumentów PZ pasujących do wyszukiwania' : 'Brak dokumentów PZ')));
          return;
        }

        const list = h(
          'div',
          { class: 'cards-stack' },
          receipts.map((r) => {
            const isOpen = state.expanded.has(r.id);
            const items = r.items || [];
            const chevron = h('span', { class: ['exp-chevron', isOpen && 'is-open'] }, icon('chevronRight', 15));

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
                  class: 'exp-head exp-head-compact',
                  onclick: () => {
                    if (state.expanded.has(r.id)) state.expanded.delete(r.id);
                    else state.expanded.add(r.id);
                    const openNow = state.expanded.has(r.id);
                    bodyEl.hidden = !openNow;
                    chevron.classList.toggle('is-open', openNow);
                  }
                },
                chevron,
                h(
                  'div',
                  { class: 'exp-main' },
                  h(
                    'div',
                    { class: 'exp-title-row' },
                    h('span', { class: 'exp-title' }, r.doc_number),
                    r.order_id && badge(`Zamówienie #${r.order_id}`, 'accent'),
                    r.invoice_id && badge(`Faktura #${r.invoice_id}`, 'ok'),
                    shopTag(r.shop_name)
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
        );

        const pager = totalPages > 1 || total > state.page_size
          ? h(
              'div',
              { class: 'surface surface-flush', style: { marginTop: '12px' } },
              paginationBar({
                page,
                totalPages,
                total,
                unitLabel: 'dok.',
                onPage: (next) => {
                  state.page = next;
                  loadReceipts();
                  window.scrollTo({ top: 0, behavior: 'smooth' });
                }
              })
            )
          : null;

        mount(historySlot, list, pager);
      } catch (err) {
        if (token !== fetchToken) return;
        historySlot.replaceChildren(errorState(err, loadReceipts));
      }
    }

    const head = pageHeader({
      iconName: 'truck',
      tone: 'cyan',
      title: 'Dostawy i przyjęcia PZ',
      statsSlot: pulseEl
    });

    const delivMeta = statusMeta('deliveries');
    const openSection = openOrders.length
      ? h(
          'section',
          { class: 'surface surface-card' },
          h(
            'div',
            { class: 'surface-card-head' },
            h('h2', { class: 'section-title' }, icon(delivMeta.icon, 17), 'Zamówienia gotowe do przyjęcia'),
            statusBadge('deliveries', `${openOrders.length} w drodze`)
          ),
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
                  h(
                    'div',
                    { class: 'exp-title-row' },
                    shopTag(o.shop_name),
                    h('span', { class: 'list-row-title' }, `${o.order_number} · ${o.counterparty_name}`)
                  ),
                  h('span', { class: 'list-row-sub' }, `${(o.items || []).length} poz. · ${fmt.money(o.total_pln)} · termin ${fmt.date(o.expected_date)}`)
                ),
                h(
                  'div',
                  { class: 'list-row-right' },
                  h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => openConfirmOrderReceiveModal(o) }, icon('check', 14), 'Przyjmij PZ')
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
      h('div', { class: 'filter-row' }, h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn)),
      historySlot
    );

    paintPulse(0);
    mount(root, head, openSection, historySection);
    await loadReceipts();
  }
};
