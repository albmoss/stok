import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api, qs } from '../api.js';
import { emit } from '../store.js';
import { INVOICE_STATUS, INVOICE_TYPE, PAYMENT, statusBadge } from '../labels.js';
import { badge, emptyState, toast, toastError } from '../ui.js';
import { openInvoiceModal } from '../modals.js';

const state = {
  filter: 'all',
  expanded: new Set()
};

export default {
  id: 'faktury',
  label: 'Faktury',
  icon: 'file',

  resetState() {
    state.filter = 'all';
    state.expanded.clear();
  },

  async render(root) {
    const params = {};
    if (state.filter === 'purchase' || state.filter === 'sale' || state.filter === 'return') params.doc_type = state.filter;
    else if (state.filter === 'unpaid') params.status = 'unpaid';

    const res = await api.get(`/invoices${qs(params)}`);
    const invoices = res?.items || [];

    async function patchInvoice(inv, payload, msg) {
      try {
        await api.patch(`/invoices/${inv.id}`, payload);
        emit('data-changed');
        toast(msg, 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    async function receivePz(inv) {
      try {
        const out = await api.post(`/invoices/${inv.id}/receive-pz`, {});
        emit('data-changed');
        toast(`Utworzono przyjęcie ${out?.receipt?.doc_number || 'PZ'}`, 'ok');
      } catch (err) {
        toastError(err);
      }
    }

    const unpaidSum = invoices.filter((i) => i.status === 'unpaid' || i.status === 'overdue').reduce((s, i) => s + (Number(i.total_gross) || 0), 0);

    const head = h(
      'div',
      { class: 'page-head' },
      h(
        'div',
        { class: 'page-head-main' },
        h('h1', { class: 'page-title' }, 'Faktury i zwroty'),
        h(
          'div',
          { class: 'pulse-line' },
          h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(invoices.length)), 'dokumentów'),
          unpaidSum > 0 && h('span', { class: 'pulse-item tone-warn' }, 'do zapłaty:', h('strong', null, fmt.money(unpaidSum)))
        )
      ),
      h(
        'div',
        { class: 'page-actions' },
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => openInvoiceModal() }, icon('plus', 15), 'Nowa faktura / zwrot')
      )
    );

    const filters = [
      { k: 'all', l: 'Wszystkie' },
      { k: 'purchase', l: 'Zakupu (FZ)' },
      { k: 'sale', l: 'Sprzedaży (FS)' },
      { k: 'return', l: 'Zwroty (FK)' },
      { k: 'unpaid', l: 'Nieopłacone' }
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
              this.render(root);
            }
          },
          f.l
        )
      )
    );

    const list = invoices.length
      ? h(
          'div',
          { class: 'cards-stack' },
          invoices.map((inv) => {
            const st = statusBadge(INVOICE_STATUS, inv.status);
            const dt = statusBadge(INVOICE_TYPE, inv.doc_type);
            const pay = PAYMENT[inv.payment_method]?.label || inv.payment_method || '';
            const items = inv.items || [];
            const vatRows = inv.vat_breakdown || [];
            const canReceivePz = inv.doc_type === 'purchase' && !inv.linked_receipt_id && items.length > 0;
            const isOpen = state.expanded.has(inv.id);

            const bodyEl = h(
              'div',
              { class: 'exp-body', hidden: !isOpen },
              h(
                'div',
                { class: 'exp-sub' },
                inv.counterparty_nip && h('span', null, `NIP: ${inv.counterparty_nip}`),
                inv.issue_date && h('span', null, `Wystawiono: ${fmt.date(inv.issue_date)}`),
                inv.sale_date && h('span', null, `Sprzedaż: ${fmt.date(inv.sale_date)}`),
                inv.due_date && h('span', null, `Termin: ${fmt.date(inv.due_date)}`),
                pay && h('span', null, `Płatność: ${pay}`),
                inv.bank_account && h('span', null, `Konto: ${inv.bank_account}`)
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
              'article',
              { class: 'exp-card' },
              h(
                'div',
                {
                  class: 'exp-head',
                  onclick: (e) => {
                    if (e.target.closest('button')) return;
                    if (state.expanded.has(inv.id)) state.expanded.delete(inv.id);
                    else state.expanded.add(inv.id);
                    bodyEl.hidden = !state.expanded.has(inv.id);
                  }
                },
                h(
                  'div',
                  { class: 'exp-main' },
                  h(
                    'div',
                    { class: 'exp-title-row' },
                    h('span', { class: 'exp-title' }, inv.doc_number),
                    badge(dt.short || dt.label, dt.tone),
                    badge(st.label, st.tone),
                    inv.ksef_number && badge(`KSeF ${inv.ksef_number}`, 'neutral'),
                    inv.linked_receipt_id && badge(`PZ #${inv.linked_receipt_id}`, 'ok')
                  ),
                  h(
                    'div',
                    { class: 'exp-sub' },
                    h('span', null, inv.counterparty),
                    inv.counterparty_nip && h('span', null, `NIP ${inv.counterparty_nip}`),
                    inv.due_date && h('span', null, `Termin: ${fmt.date(inv.due_date)}`)
                  )
                ),
                h(
                  'div',
                  { class: 'exp-right' },
                  h(
                    'div',
                    { style: { textAlign: 'right' } },
                    h('div', { class: 'exp-amount' }, fmt.money(inv.total_gross)),
                    h('div', { class: 'price-sub' }, `netto ${fmt.money(inv.total_net)}`)
                  ),
                  canReceivePz &&
                    h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => receivePz(inv) }, icon('inbox', 13), 'Przyjmij towar (PZ)'),
                  inv.status !== 'paid' && inv.doc_type !== 'return' &&
                    h('button', { type: 'button', class: 'btn btn-soft btn-sm', onclick: () => patchInvoice(inv, { status: 'paid' }, 'Oznaczono jako opłaconą') }, icon('check', 13), 'Opłać'),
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
              bodyEl
            );
          })
        )
      : h('div', { class: 'surface' }, emptyState('Brak faktur w tym widoku'));

    root.replaceChildren(head, chips, list);
  }
};
