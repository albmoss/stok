import { h, fmt, fold } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { navigateTo } from '../store.js';
import { badge, statPill, pageHeader, shopTag, supplierAvatar, emptyState } from '../ui.js';
import { openOrderModal, openSupplierOrRepModal } from '../modals.js';

const state = {
  q: '',
  expanded: new Set()
};

export default {
  id: 'dostawcy',
  label: 'Dostawcy',
  icon: 'users',

  resetState() {
    state.q = '';
    state.expanded.clear();
  },

  async render(root) {
    const res = await api.get('/suppliers');
    const suppliers = res?.items || [];
    const totalReps = suppliers.reduce((sum, s) => sum + (s.reps || []).length, 0);

    const listSlot = h('div');

    const searchInput = h('input', {
      type: 'search',
      class: 'search-input',
      placeholder: 'Szukaj dostawcy, NIP, przedstawiciela lub marki...',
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
          paintList();
        }
      },
      icon('x', 14)
    );

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      paintList();
    });

    function matches(s, query) {
      if (!query) return true;
      const hay = fold([
        s.name,
        s.nip,
        s.phone,
        s.email,
        s.delivery_days,
        s.shop_name,
        ...(s.reps || []).flatMap((r) => [r.full_name, r.brand_scope, r.phone, r.email, r.visit_day])
      ].filter(Boolean).join(' '));
      return hay.includes(query);
    }

    function paintList() {
      const q = fold(state.q.trim());
      const filtered = suppliers.filter((s) => matches(s, q));
      if (!filtered.length) {
        listSlot.replaceChildren(h('div', { class: 'surface' }, emptyState(q ? 'Brak dostawców pasujących do wyszukiwania' : 'Brak dostawców w bazie')));
        return;
      }

      const rows = filtered.map((s) => {
        const reps = s.reps || [];
        const mainRep = reps[0] || null;
        const extraReps = reps.length > 1 ? reps.length - 1 : 0;
        const isOpen = state.expanded.has(s.id);
        const chevron = h('span', { class: ['exp-chevron', isOpen && 'is-open'] }, icon('chevronRight', 15));

        const termsMeta = [
          Number(s.min_order_pln) > 0 ? `Min. ${fmt.moneyWhole(s.min_order_pln)}` : null,
          Number(s.payment_terms_days) > 0 ? `Płatność ${s.payment_terms_days} dni` : null
        ].filter(Boolean).join(' · ');

        const detailsEl = h(
          'div',
          { class: 'sup-row-details', hidden: !isOpen },
          h(
            'div',
            { class: 'sup-detail-meta' },
            s.nip && h('span', { class: 'num' }, `NIP: ${s.nip}`),
            s.phone && h('span', { class: 'num' }, `Tel: ${s.phone}`),
            s.email && h('span', null, `E-mail: ${s.email}`),
            s.notes && h('span', null, `Uwagi: ${s.notes}`)
          ),
          reps.length > 0 &&
            h(
              'div',
              { class: 'sup-detail-reps' },
              reps.map((r) =>
                h(
                  'div',
                  { class: 'rep-box' },
                  h(
                    'div',
                    { class: 'rep-head' },
                    h('span', { class: 'rep-name' }, r.full_name),
                    r.visit_day && badge(`Wizyty: ${r.visit_day}`, 'neutral')
                  ),
                  h('div', { class: 'rep-meta' }, [r.brand_scope, r.phone, r.email].filter(Boolean).join(' · '))
                )
              )
            )
        );

        return h(
          'div',
          { class: 'sup-row-item' },
          h(
            'div',
            {
              class: 'sup-row',
              onclick: (e) => {
                if (e.target.closest('button')) return;
                if (state.expanded.has(s.id)) state.expanded.delete(s.id);
                else state.expanded.add(s.id);
                const openNow = state.expanded.has(s.id);
                detailsEl.hidden = !openNow;
                chevron.classList.toggle('is-open', openNow);
              }
            },
            h(
              'div',
              { class: 'sup-col-main' },
              chevron,
              supplierAvatar(s.name, s.id),
              h(
                'div',
                { class: 'sup-col-text' },
                h(
                  'div',
                  { class: 'prod-name-row' },
                  shopTag(s.shop_name),
                  h('span', { class: 'prod-name prod-name-clip', title: s.name }, s.name)
                ),
                h('span', { class: 'prod-sub prod-sub-clip', title: [s.phone, s.email, s.nip ? `NIP ${s.nip}` : null].filter(Boolean).join(' · ') }, [s.phone, s.email].filter(Boolean).join(' · ') || (s.nip ? `NIP ${s.nip}` : ''))
              )
            ),
            h(
              'div',
              { class: 'sup-col-delivery' },
              s.delivery_days
                ? badge(`${s.delivery_days}${s.cutoff_hour ? ` do ${s.cutoff_hour}` : ''}`, 'accent', 'truck')
                : h('span', { class: 'prod-sub' }, 'Brak harmonogramu'),
              termsMeta && h('span', { class: 'prod-sub' }, termsMeta)
            ),
            h(
              'div',
              { class: 'sup-col-rep' },
              mainRep
                ? h(
                    'div',
                    { class: 'sup-col-text' },
                    h(
                      'div',
                      { class: 'sup-rep-line' },
                      h('span', { class: 'sup-rep-name' }, mainRep.full_name),
                      extraReps > 0 && badge(`+${extraReps}`, 'neutral')
                    ),
                    h('span', { class: 'prod-sub' }, [mainRep.visit_day ? `Wizyty: ${mainRep.visit_day}` : null, mainRep.phone].filter(Boolean).join(' · '))
                  )
                : h('span', { class: 'prod-sub' }, 'Brak opiekuna')
            ),
            h(
              'div',
              { class: 'sup-col-actions' },
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-ghost btn-sm',
                  title: 'Pokaż produkty od tego dostawcy',
                  onclick: () => navigateTo('magazyn', { supplier_id: String(s.id), category: '', stock_filter: 'all' })
                },
                icon('package', 13),
                `${fmt.num(s.product_count)} SKU`
              ),
              h(
                'button',
                {
                  type: 'button',
                  class: 'btn btn-soft btn-sm',
                  onclick: () => openOrderModal({ supplierId: s.id, shopId: s.shop_id })
                },
                icon('clipboard', 13),
                'Nowe zamówienie'
              )
            )
          ),
          detailsEl
        );
      });

      listSlot.replaceChildren(
        h(
          'div',
          { class: 'surface surface-flush sup-directory' },
          h(
            'div',
            { class: 'sup-dir-head' },
            h('span', null, 'Dostawca'),
            h('span', null, 'Dostawy i warunki'),
            h('span', null, 'Przedstawiciel'),
            h('span', { class: 'col-right' }, 'Akcje')
          ),
          ...rows
        )
      );
    }

    const head = pageHeader({
      iconName: 'users',
      tone: 'accent',
      title: 'Dostawcy i przedstawiciele',
      stats: [
        statPill({
          iconName: 'users',
          value: fmt.num(suppliers.length),
          label: fmt.plural(suppliers.length, 'dostawca', 'dostawców', 'dostawców')
        }),
        statPill({
          iconName: 'phone',
          value: fmt.num(totalReps),
          label: fmt.plural(totalReps, 'przedstawiciel', 'przedstawicieli', 'przedstawicieli')
        })
      ],
      actions: [
        h(
          'button',
          { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => openSupplierOrRepModal() },
          icon('plus', 14),
          'Nowy dostawca'
        )
      ]
    });

    const searchRow = h(
      'div',
      { class: 'filter-row' },
      h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn)
    );

    paintList();
    root.replaceChildren(head, searchRow, listSlot);
  }
};
