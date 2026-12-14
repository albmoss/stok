import { h, mount, fmt, debounce } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { consumeIntent } from '../store.js';
import { PAYMENT, REGISTER_STATUS, statusBadge as labelStatus } from '../labels.js';
import { badge, statPill, pageHeader, shopTag, emptyState, loadingState, errorState, barChart, salesDayDrawer, paginationBar } from '../ui.js';
import { openRegisterConnectModal, openAccountingExportModal, openRegisterModal } from '../modals.js';

const state = {
  days: 30,
  day: '',
  selectedDay: '',
  register_id: '',
  payment_method: '',
  q: '',
  page: 1,
  page_size: 25,
  expanded: new Set()
};

export default {
  id: 'sprzedaz',
  label: 'Sprzedaż',
  icon: 'trend',

  resetState() {
    state.days = 30;
    state.day = '';
    state.selectedDay = '';
    state.register_id = '';
    state.payment_method = '';
    state.q = '';
    state.page = 1;
    state.expanded.clear();
  },

  async render(root) {
    const intent = consumeIntent('sprzedaz');
    if (intent) {
      if (intent.register_id !== undefined) state.register_id = intent.register_id;
      if (intent.days !== undefined) state.days = intent.days;
      if (intent.day !== undefined) {
        state.day = intent.day;
        state.selectedDay = intent.day;
      } else {
        state.day = '';
        state.selectedDay = '';
      }
      state.page = 1;
    }

    const regRes = await api.get('/pos/registers');
    const registers = regRes?.items || [];

    const pulseEl = h('div', { class: 'pulse-pills' });
    const regGridWrap = h('div');
    const chartWrap = h('div');
    const dayDrawerWrap = h('div');
    const chartTitleEl = h('h2', { class: 'section-title' });
    const daysChips = h('div', { class: 'chip-group' });
    const payChips = h('div', { class: 'chip-group' });
    const receiptsSlot = h('div');
    let lastSalesByDay = [];
    let fetchToken = 0;

    const searchInput = h('input', {
      type: 'search',
      class: 'search-input',
      placeholder: 'Szukaj nr paragonu, kasjera lub produktu...',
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
          loadSales();
        }
      },
      icon('x', 14)
    );

    const debouncedSearch = debounce(() => {
      state.page = 1;
      loadSales();
    }, 200);

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      debouncedSearch();
    });

    function paintChart() {
      chartWrap.replaceChildren(
        barChart(lastSalesByDay, {
          selectedDate: state.selectedDay || state.day,
          onSelectDay: (dateStr) => {
            state.selectedDay = state.selectedDay === dateStr ? '' : dateStr;
            if (!state.selectedDay && state.day === dateStr) {
              state.day = '';
              state.page = 1;
              loadSales();
              return;
            }
            paintChart();
            paintDayDrawer();
          }
        })
      );
    }

    function paintDayDrawer() {
      if (!state.selectedDay) {
        dayDrawerWrap.replaceChildren();
        return;
      }
      dayDrawerWrap.replaceChildren(
        salesDayDrawer({
          date: state.selectedDay,
          registerId: state.register_id,
          onClose: () => {
            const hadFilter = state.day === state.selectedDay;
            state.selectedDay = '';
            if (hadFilter) {
              state.day = '';
              state.page = 1;
              loadSales();
            } else {
              paintChart();
              paintDayDrawer();
            }
          },
          onShowReceipts: (dateStr) => {
            state.day = dateStr;
            state.selectedDay = dateStr;
            state.page = 1;
            loadSales();
            receiptsSlot.scrollIntoView({ behavior: 'smooth', block: 'start' });
          }
        })
      );
    }

    function paintDaysChips() {
      const ranges = [
        { d: 7, l: '7 dni' },
        { d: 14, l: '14 dni' },
        { d: 30, l: '30 dni' },
        { d: 90, l: '90 dni' }
      ];
      daysChips.replaceChildren(
        ...ranges.map((o) =>
          h(
            'button',
            {
              type: 'button',
              class: 'chip',
              'aria-pressed': String(state.days === o.d),
              onclick: () => {
                state.days = o.d;
                state.day = '';
                state.selectedDay = '';
                state.page = 1;
                paintDaysChips();
                loadSales();
              }
            },
            o.l
          )
        )
      );
    }

    function paintPayChips() {
      const options = [
        { k: '', l: 'Wszystkie płatności', ic: null },
        ...Object.entries(PAYMENT).map(([k, v]) => ({ k, l: v.label, ic: v.icon }))
      ];
      payChips.replaceChildren(
        ...options.map((o) =>
          h(
            'button',
            {
              type: 'button',
              class: 'chip',
              'aria-pressed': String(state.payment_method === o.k),
              onclick: () => {
                state.payment_method = o.k;
                state.page = 1;
                paintPayChips();
                loadSales();
              }
            },
            o.ic && icon(o.ic, 13),
            o.l
          )
        )
      );
    }

    function paintRegisters() {
      if (!registers.length) {
        regGridWrap.replaceChildren(emptyState('Brak skonfigurowanych kas POS'));
        return;
      }
      regGridWrap.replaceChildren(
        h(
          'div',
          { class: 'pos-grid-scalable' },
          registers.map((r) => {
            const st = labelStatus(REGISTER_STATUS, r.status);
            const active = String(state.register_id) === String(r.id);
            return h(
              'div',
              {
                class: ['pos-card', 'pos-card-btn', active && 'is-active'],
                role: 'button',
                tabindex: '0',
                'aria-pressed': String(active),
                onclick: (e) => {
                  if (e.target.closest('button.pos-config-btn')) return;
                  state.register_id = active ? '' : String(r.id);
                  state.page = 1;
                  paintRegisters();
                  loadSales();
                },
                onkeydown: (e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    state.register_id = active ? '' : String(r.id);
                    state.page = 1;
                    paintRegisters();
                    loadSales();
                  }
                }
              },
              h(
                'div',
                { class: 'pos-card-top' },
                h('div', { class: 'pos-name-wrap' }, shopTag(r.shop_name), h('span', { class: 'pos-name', title: r.name }, r.name)),
                badge(st.label, st.tone)
              ),
              h('div', { class: 'pos-model pos-model-clip', title: [r.code, r.model, r.endpoint].filter(Boolean).join(' · ') }, [r.code, r.model, r.endpoint || (r.watch_folder ? 'Folder wymiany' : null)].filter(Boolean).join(' · ')),
              h(
                'div',
                { class: 'pos-card-foot' },
                h(
                  'div',
                  { class: 'pos-stats-inline' },
                  h('span', { class: 'pos-total num' }, fmt.moneyWhole(r.today_total_pln)),
                  h('span', { class: 'pos-count num' }, `${fmt.num(r.today_receipts)} par. dziś`)
                ),
                h(
                  'button',
                  {
                    type: 'button',
                    class: 'btn btn-soft btn-sm pos-config-btn',
                    title: 'Połączenie kasy, test LAN/COM, folder, webhook i eksport PLU',
                    onclick: (e) => {
                      e.stopPropagation();
                      openRegisterConnectModal(r);
                    }
                  },
                  icon('settings', 13),
                  'Połącz'
                )
              )
            );
          })
        )
      );
    }

    async function loadSales() {
      const token = ++fetchToken;
      receiptsSlot.replaceChildren(loadingState());
      try {
        const res = await api.get(
          `/sales${qs({
            days: state.days,
            day: state.day,
            register_id: state.register_id,
            payment_method: state.payment_method,
            q: state.q.trim(),
            page: state.page,
            page_size: state.page_size
          })}`
        );
        if (token !== fetchToken) return;

        const sales = res?.items || [];
        const summary = res?.summary || {};
        const total = Number(res?.total ?? sales.length);
        const page = Number(res?.page) || state.page;
        const totalPages = Math.max(1, Number(res?.total_pages) || 1);
        lastSalesByDay = res?.sales_by_day || [];
        const activeReg = registers.find((r) => String(r.id) === String(state.register_id));

        mount(
          pulseEl,
          statPill({
            iconName: 'trend',
            value: fmt.moneyWhole(summary.total_pln ?? 0),
            label: state.day ? `utarg (${fmt.date(state.day)})` : `utarg (${state.days} dni)`,
            tone: 'accent'
          }),
          statPill({
            iconName: 'receipt',
            value: fmt.num(summary.count ?? total),
            label: fmt.plural(summary.count ?? total, 'paragon', 'paragony', 'paragonów')
          }),
          statPill({
            iconName: 'cart',
            value: fmt.money(summary.avg_basket_pln ?? 0),
            label: 'śr. koszyk'
          }),
          Number(summary.eparagon_count) > 0 &&
            statPill({
              iconName: 'phone',
              value: fmt.num(summary.eparagon_count),
              label: fmt.plural(summary.eparagon_count, 'e-Paragon', 'e-Paragony', 'e-Paragonów'),
              tone: 'ok'
            }),
          state.day &&
            h(
              'button',
              {
                type: 'button',
                class: 'pulse-pill tone-accent',
                onclick: () => {
                  state.day = '';
                  state.selectedDay = '';
                  state.page = 1;
                  loadSales();
                }
              },
              icon('calendar', 12),
              `Dzień: ${fmt.date(state.day)}`,
              icon('x', 12)
            ),
          activeReg &&
            h(
              'button',
              {
                type: 'button',
                class: 'pulse-pill tone-accent',
                onclick: () => {
                  state.register_id = '';
                  state.page = 1;
                  paintRegisters();
                  loadSales();
                }
              },
              `Kasa: ${activeReg.name}`,
              icon('x', 12)
            )
        );

        chartTitleEl.replaceChildren(icon('trend', 17), `Utarg z ostatnich ${state.days} dni`);
        paintChart();
        paintDayDrawer();

        if (!sales.length) {
          receiptsSlot.replaceChildren(h('div', { class: 'surface' }, emptyState(state.day ? `Brak paragonów z dnia ${fmt.date(state.day)}` : 'Brak paragonów w wybranym okresie')));
          return;
        }

        const list = h(
          'div',
          { class: 'cards-stack' },
          sales.map((s) => {
            const pay = PAYMENT[s.payment_method] || { label: s.payment_method || '-', icon: 'card' };
            const isOpen = state.expanded.has(s.id);
            const items = s.items || [];
            const chevron = h('span', { class: ['exp-chevron', isOpen && 'is-open'] }, icon('chevronRight', 15));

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
                  class: 'exp-head exp-head-compact',
                  onclick: () => {
                    if (state.expanded.has(s.id)) state.expanded.delete(s.id);
                    else state.expanded.add(s.id);
                    const openNow = state.expanded.has(s.id);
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
                    h('span', { class: 'exp-title' }, s.receipt_no || `Paragon #${s.id}`),
                    s.receipt_format === 'e_paragon' && badge('e-Paragon', 'ok', 'phone'),
                    s.register_name && badge(s.register_name, 'accent'),
                    badge(pay.label, 'neutral', pay.icon),
                    shopTag(s.shop_name)
                  ),
                  h(
                    'div',
                    { class: 'exp-sub' },
                    s.cashier_name && h('span', null, `Kasjer: ${s.cashier_name}`),
                    s.eparagon_kid && h('span', null, `KID: ${s.eparagon_kid}`),
                    s.fiscal_number && h('span', null, `Fisk.: ${s.fiscal_number}`),
                    h('span', null, `${items.length} poz.`),
                    h('span', null, fmt.dateTime(s.sold_at))
                  )
                ),
                h('div', { class: 'exp-right' }, h('span', { class: 'exp-amount' }, fmt.money(s.total_pln)))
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
                unitLabel: 'par.',
                onPage: (next) => {
                  state.page = next;
                  loadSales();
                  window.scrollTo({ top: 0, behavior: 'smooth' });
                }
              })
            )
          : null;

        mount(receiptsSlot, list, pager);
      } catch (err) {
        if (token !== fetchToken) return;
        receiptsSlot.replaceChildren(errorState(err, loadSales));
      }
    }

    const head = pageHeader({
      iconName: 'trend',
      tone: 'ok',
      title: 'Sprzedaż i kasy POS',
      statsSlot: pulseEl,
      actions: [
        daysChips,
        h('button', { type: 'button', class: 'btn btn-sm', onclick: () => openAccountingExportModal() }, icon('upload', 13), 'Księgowość')
      ]
    });

    const chartCard = h(
      'section',
      { class: 'surface' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '12px' } },
        chartTitleEl,
        h('span', { class: 'section-meta' }, 'Kliknij słupek dnia, aby zobaczyć szczegóły')
      ),
      chartWrap,
      dayDrawerWrap
    );

    const registersCard = h(
      'section',
      { class: 'surface' },
      h(
        'div',
        { class: 'section-head', style: { marginBottom: '14px' } },
        h(
          'div',
          { style: { display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' } },
          h('h2', { class: 'section-title' }, icon('monitor', 17), 'Kasy POS'),
          h('span', { class: 'section-meta' }, registers.length ? `${registers.length} ${fmt.plural(registers.length, 'kasa', 'kasy', 'kas')} · kliknij kartę aby filtrować` : 'Brak kas')
        ),
        h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => openRegisterModal() }, icon('plus', 13), 'Dodaj kasę')
      ),
      regGridWrap
    );

    const filterBar = h(
      'div',
      { class: 'filter-bar' },
      h('div', { class: 'filter-row' }, h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn)),
      payChips
    );

    paintDaysChips();
    paintPayChips();
    paintRegisters();
    root.replaceChildren(head, chartCard, registersCard, filterBar, receiptsSlot);
    await loadSales();
  }
};
