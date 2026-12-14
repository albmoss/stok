import { h, mount, fmt, debounce } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { consumeIntent, emit } from '../store.js';
import { INVOICE_STATUS, INVOICE_TYPE, PAYMENT, statusBadge as labelStatus } from '../labels.js';
import { badge, statusBadge, statusMeta, statPill, pageHeader, shopTag, emptyState, loadingState, errorState, paginationBar, toast, toastError } from '../ui.js';
import { openConfirmInvoiceReceiveModal, openKsefModal, openKsefSendResultModal, openAccountingExportModal } from '../modals.js';

const state = {
  q: '',
  filter: 'all',
  page: 1,
  page_size: 25,
  expanded: new Set()
};

export default {
  id: 'faktury',
  label: 'Faktury',
  icon: 'file',

  resetState() {
    state.q = '';
    state.filter = 'all';
    state.page = 1;
    state.expanded.clear();
  },

  async render(root) {
    const intent = consumeIntent('faktury');
    if (intent) {
      if (intent.filter !== undefined) state.filter = intent.filter;
      if (intent.q !== undefined) state.q = intent.q;
      state.page = 1;
    }

    const pulseEl = h('div', { class: 'pulse-pills' });
    const chipsWrap = h('div', { class: 'chip-group' });
    const listSlot = h('div');
    let fetchToken = 0;

    const searchInput = h('input', {
      type: 'search',
      class: 'search-input',
      placeholder: 'Szukaj numeru, kontrahenta, NIP, KSeF lub produktu...',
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
          loadInvoices();
        }
      },
      icon('x', 14)
    );

    const debouncedSearch = debounce(() => {
      state.page = 1;
      loadInvoices();
    }, 200);

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      debouncedSearch();
    });

    async function patchInvoice(inv, payload, msg) {
      try {
        await api.patch(`/invoices/${inv.id}`, payload);
        emit('data-changed');
        toast(msg, 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    async function verifyVat(inv) {
      try {
        const res = await api.post(`/invoices/${inv.id}/verify-vat`, {});
        if (res?.ok) {
          emit('data-changed');
          const statusLabel = res.vat_check_status === 'verified_account_ok'
            ? 'Biała Lista OK (konto zweryfikowane)'
            : res.vat_check_status === 'verified_account_mismatch'
              ? 'Uwaga: konto bankowe nie jest na Białej Liście'
              : `Biała Lista MF: ${res.subject?.status_vat || res.vat_check_status}`;
          toast(statusLabel, res.vat_check_status === 'verified_account_mismatch' ? 'crit' : 'ok');
        } else {
          toast(res?.error || 'Nie udało się sprawdzić Białej Listy MF', 'crit');
        }
      } catch (err) {
        toastError(err);
      }
    }

    async function sendToKsef(inv, offlineMode = false) {
      try {
        const res = await api.post(`/invoices/${inv.id}/ksef-send`, { offline_mode: offlineMode });
        emit('data-changed');
        openKsefSendResultModal(res);
      } catch (err) {
        toastError(err);
      }
    }

    function paintChips() {
      const unpaidMeta = statusMeta('unpaid');
      const filters = [
        { k: 'all', l: 'Wszystkie', ic: null, tone: null },
        { k: 'purchase', l: 'Zakupu (FZ)', ic: null, tone: null },
        { k: 'sale', l: 'Sprzedaży (FS)', ic: null, tone: null },
        { k: 'return', l: 'Zwroty (FK)', ic: null, tone: null },
        { k: 'unpaid', l: 'Nieopłacone', ic: unpaidMeta.icon, tone: unpaidMeta.tone }
      ];
      chipsWrap.replaceChildren(
        ...filters.map((f) =>
          h(
            'button',
            {
              type: 'button',
              class: ['chip', f.tone && `chip-tone-${f.tone}`],
              'aria-pressed': String(state.filter === f.k),
              onclick: () => {
                state.filter = f.k;
                state.page = 1;
                paintChips();
                loadInvoices();
              }
            },
            f.ic && icon(f.ic, 13),
            f.l
          )
        )
      );
    }

    async function loadInvoices() {
      const token = ++fetchToken;
      listSlot.replaceChildren(loadingState());
      const params = {
        q: state.q.trim(),
        page: state.page,
        page_size: state.page_size
      };
      if (state.filter === 'purchase' || state.filter === 'sale' || state.filter === 'return') {
        params.doc_type = state.filter;
      } else if (state.filter === 'unpaid') {
        params.status = 'unpaid';
      }

      try {
        const res = await api.get(`/invoices${qs(params)}`);
        if (token !== fetchToken) return;
        const invoices = res?.items || [];
        const total = Number(res?.total ?? invoices.length);
        const page = Number(res?.page) || state.page;
        const totalPages = Math.max(1, Number(res?.total_pages) || 1);
        const summary = res?.summary || null;

        const unpaidGross = summary?.unpaid_gross_pln ??
          invoices.filter((i) => i.status === 'unpaid' || i.status === 'overdue').reduce((s, i) => s + (Number(i.total_gross) || 0), 0);
        const overdueCount = Number(summary?.overdue_count || 0);

        const docsCount = Number(summary?.total_count ?? total);
        mount(
          pulseEl,
          statPill({
            iconName: 'fileText',
            value: fmt.num(docsCount),
            label: fmt.plural(docsCount, 'dokument', 'dokumenty', 'dokumentów')
          }),
          unpaidGross > 0 &&
            statPill({
              iconName: 'fileText',
              value: fmt.money(unpaidGross),
              label: 'do zapłaty',
              tone: 'warn',
              onclick: () => {
                state.filter = state.filter === 'unpaid' ? 'all' : 'unpaid';
                state.page = 1;
                paintChips();
                loadInvoices();
              }
            }),
          overdueCount > 0 &&
            statPill({
              iconName: 'alertCircle',
              value: fmt.num(overdueCount),
              label: 'po terminie',
              tone: 'crit',
              onclick: () => {
                state.filter = 'unpaid';
                state.page = 1;
                paintChips();
                loadInvoices();
              }
            })
        );

        if (!invoices.length) {
          listSlot.replaceChildren(h('div', { class: 'surface' }, emptyState('Brak faktur w tym widoku')));
          return;
        }

        const stack = h(
          'div',
          { class: 'invoice-rows surface surface-flush' },
          invoices.map((inv) => {
            const st = labelStatus(INVOICE_STATUS, inv.status);
            const dt = labelStatus(INVOICE_TYPE, inv.doc_type);
            const invStatusEl = inv.status === 'unpaid'
              ? statusBadge('unpaid', st.label)
              : inv.status === 'overdue'
                ? statusBadge('overdue', st.label)
                : inv.status === 'paid'
                  ? statusBadge('ok', st.label)
                  : badge(st.label, st.tone);
            const pay = PAYMENT[inv.payment_method]?.label || inv.payment_method || '';
            const items = inv.items || [];
            const vatRows = inv.vat_breakdown || [];
            const canReceivePz = inv.doc_type === 'purchase' && !inv.linked_receipt_id && items.length > 0;
            const isOpen = state.expanded.has(inv.id);
            const chevron = h('span', { class: ['exp-chevron', isOpen && 'is-open'] }, icon('chevronRight', 15));

            const bodyEl = h(
              'div',
              { class: 'exp-body', hidden: !isOpen },
              h(
                'div',
                { class: 'inv-detail-top' },
                h(
                  'div',
                  { class: 'exp-sub' },
                  inv.ksef_number && h('span', null, `KSeF: ${inv.ksef_number}`),
                  inv.issue_date && h('span', null, `Wystawiono: ${fmt.date(inv.issue_date)}`),
                  inv.sale_date && h('span', null, `Sprzedaż: ${fmt.date(inv.sale_date)}`),
                  pay && h('span', null, `Płatność: ${pay}`),
                  inv.bank_account && h('span', null, `Konto: ${inv.bank_account}`),
                  inv.linked_receipt_id && badge(`Powiązane PZ #${inv.linked_receipt_id}`, 'ok'),
                  inv.vat_request_id && badge(`ID MF: ${inv.vat_request_id}`, inv.vat_check_status === 'verified_account_mismatch' ? 'crit' : 'ok')
                ),
                h(
                  'div',
                  { class: 'chip-group' },
                  canReceivePz &&
                    h(
                      'button',
                      {
                        type: 'button',
                        class: 'btn btn-soft btn-sm',
                        onclick: () => openConfirmInvoiceReceiveModal(inv)
                      },
                      icon('inbox', 13),
                      'Przyjmij towar (PZ)'
                    ),
                  inv.counterparty_nip &&
                    h(
                      'button',
                      {
                        type: 'button',
                        class: 'btn btn-ghost btn-sm',
                        onclick: () => verifyVat(inv)
                      },
                      icon('check', 13),
                      'Biała Lista'
                    ),
                  h(
                    'a',
                    {
                      class: 'btn btn-ghost btn-sm',
                      href: `/api/invoices/${inv.id}/fa3-xml`
                    },
                    icon('fileText', 13),
                    'FA(3) XML'
                  ),
                  inv.doc_type === 'sale' &&
                    h(
                      'button',
                      {
                        type: 'button',
                        class: 'btn btn-soft btn-sm',
                        onclick: () => sendToKsef(inv, true)
                      },
                      icon('send', 13),
                      'KSeF / offline24'
                    ),
                  h(
                    'button',
                    {
                      type: 'button',
                      class: ['btn', 'btn-sm', inv.accounting_exported ? 'btn-soft' : 'btn-ghost'],
                      onclick: () => patchInvoice(inv, { accounting_exported: !inv.accounting_exported }, inv.accounting_exported ? 'Cofnięto eksport do księgowości' : 'Oznaczono dla księgowości')
                    },
                    inv.accounting_exported ? icon('check', 13) : icon('file', 13),
                    'Księgowość'
                  )
                )
              ),
              vatRows.length > 0 &&
                h(
                  'div',
                  { class: 'vat-pills' },
                  vatRows.map((v) => h('span', { class: 'vat-pill' }, `VAT ${fmt.vat(v.vat_rate)}: netto ${fmt.money(v.net)} · VAT ${fmt.money(v.vat)} · brutto ${fmt.money(v.gross)}`))
                ),
              h(
                'div',
                { class: 'summary-strip' },
                h('span', null, `Netto: ${fmt.money(inv.total_net)} · VAT: ${fmt.money(inv.total_vat)}`),
                h('strong', { class: 'num' }, `Brutto: ${fmt.money(inv.total_gross)}`)
              ),
              items.length > 0 &&
                h(
                  'div',
                  { class: 'table-wrap' },
                  h(
                    'table',
                    { class: 'mini-table' },
                    h('thead', null, h('tr', null, h('th', null, 'Pozycja'), h('th', { class: 'col-right' }, 'Ilość'), h('th', { class: 'col-right' }, 'Netto'), h('th', { class: 'col-right' }, 'VAT'), h('th', { class: 'col-right' }, 'Brutto'))),
                    h(
                      'tbody',
                      null,
                      items.map((it) =>
                        h(
                          'tr',
                          null,
                          h('td', null, it.product_name || it.raw_name || '-'),
                          h('td', { class: 'col-right' }, `${fmt.num(it.qty)} ${it.unit || 'szt'}`),
                          h('td', { class: 'col-right' }, fmt.money(it.net_total ?? it.qty * it.unit_price_net)),
                          h('td', { class: 'col-right' }, fmt.vat(it.vat_rate)),
                          h('td', { class: 'col-right' }, fmt.money(it.gross_total))
                        )
                      )
                    )
                  )
                ),
              inv.notes && h('div', { class: 'section-meta' }, `Uwagi: ${inv.notes}`)
            );

            return h(
              'div',
              { class: 'inv-row-item' },
              h(
                'div',
                {
                  class: 'inv-compact-row',
                  onclick: (e) => {
                    if (e.target.closest('button')) return;
                    if (state.expanded.has(inv.id)) state.expanded.delete(inv.id);
                    else state.expanded.add(inv.id);
                    const openNow = state.expanded.has(inv.id);
                    bodyEl.hidden = !openNow;
                    chevron.classList.toggle('is-open', openNow);
                  }
                },
                chevron,
                h('span', { class: 'inv-doc-ic', 'aria-hidden': 'true' }, icon('file', 15)),
                h('span', { class: 'inv-doc-no num' }, inv.doc_number),
                badge(dt.short || dt.label, dt.tone),
                inv.ksef_status &&
                  badge(
                    inv.ksef_status === 'offline24' ? 'offline24' : 'KSeF',
                    inv.ksef_status === 'error' ? 'crit' : 'accent'
                  ),
                inv.vat_check_status &&
                  badge(
                    inv.vat_check_status === 'verified_account_mismatch' ? 'Konto!' : 'VAT OK',
                    inv.vat_check_status === 'verified_account_mismatch' ? 'crit' : 'ok',
                    inv.vat_check_status === 'verified_account_mismatch' ? 'alertTriangle' : 'check'
                  ),
                h(
                  'div',
                  { class: 'inv-party' },
                  h('span', { class: 'inv-party-name', title: inv.counterparty }, inv.counterparty),
                  inv.counterparty_nip && h('span', { class: 'inv-party-nip num' }, `NIP ${inv.counterparty_nip}`)
                ),
                shopTag(inv.shop_name),
                inv.due_date && h('span', { class: 'inv-due num' }, fmt.dateShort(inv.due_date)),
                invStatusEl,
                h('span', { class: 'inv-gross num' }, fmt.money(inv.total_gross)),
                h(
                  'div',
                  { class: 'inv-actions' },
                  canReceivePz &&
                    h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => openConfirmInvoiceReceiveModal(inv) }, icon('inbox', 13), 'Przyjmij PZ'),
                  inv.status !== 'paid' && inv.doc_type !== 'return' &&
                    h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => patchInvoice(inv, { status: 'paid' }, 'Oznaczono jako opłaconą') }, icon('check', 13), 'Opłać')
                )
              ),
              bodyEl
            );
          }),
          totalPages > 1 || total > state.page_size
            ? paginationBar({
                page,
                totalPages,
                total,
                unitLabel: 'dok.',
                onPage: (next) => {
                  state.page = next;
                  loadInvoices();
                  window.scrollTo({ top: 0, behavior: 'smooth' });
                }
              })
            : null
        );

        listSlot.replaceChildren(stack);
      } catch (err) {
        if (token !== fetchToken) return;
        listSlot.replaceChildren(errorState(err, loadInvoices));
      }
    }

    const head = pageHeader({
      iconName: 'fileText',
      tone: 'warn',
      title: 'Faktury i zwroty',
      statsSlot: pulseEl,
      actions: [
        h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => openKsefModal() }, icon('send', 13), 'KSeF 2.0'),
        h('button', { type: 'button', class: 'btn btn-sm', onclick: () => openAccountingExportModal() }, icon('upload', 13), 'Eksport dla księgowej')
      ]
    });

    const filterBar = h(
      'div',
      { class: 'filter-bar' },
      h('div', { class: 'filter-row' }, h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn)),
      chipsWrap
    );

    paintChips();
    root.replaceChildren(head, filterBar, listSlot);
    await loadInvoices();
  }
};
