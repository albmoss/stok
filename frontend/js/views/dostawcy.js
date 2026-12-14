import { h, fmt, fold } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { navigateTo } from '../store.js';
import { badge, statPill, pageHeader, shopTag, supplierAvatar, emptyState } from '../ui.js';
import { openOrderModal } from '../modals.js';

const state = {
  q: ''
};

export default {
  id: 'dostawcy',
  label: 'Dostawcy',
  icon: 'users',

  resetState() {
    state.q = '';
  },

  async render(root) {
    const res = await api.get('/suppliers');
    const suppliers = res?.items || [];
    const totalReps = suppliers.reduce((sum, s) => sum + (s.reps || []).length, 0);

    const gridSlot = h('div');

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
          paintGrid();
        }
      },
      icon('x', 14)
    );

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      paintGrid();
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

    function paintGrid() {
      const q = fold(state.q.trim());
      const filtered = suppliers.filter((s) => matches(s, q));
      if (!filtered.length) {
        gridSlot.replaceChildren(h('div', { class: 'surface' }, emptyState(q ? 'Brak dostawców pasujących do wyszukiwania' : 'Brak dostawców w bazie')));
        return;
      }

      gridSlot.replaceChildren(
        h(
          'div',
          { class: 'supplier-grid' },
          filtered.map((s) => {
            const reps = s.reps || [];
            return h(
              'article',
              { class: 'supplier-card' },
              h(
                'div',
                { class: 'refill-top' },
                h(
                  'div',
                  { class: 'supplier-head-left' },
                  supplierAvatar(s.name, s.id),
                  h(
                    'div',
                    { style: { minWidth: '0' } },
                    h(
                      'div',
                      { class: 'exp-title-row' },
                      h('h3', { class: 'refill-name' }, s.name),
                      shopTag(s.shop_name)
                    ),
                    h('div', { class: 'refill-sub' }, [s.nip ? `NIP ${s.nip}` : null, s.phone, s.email].filter(Boolean).join(' · '))
                  )
                ),
                badge(`${fmt.num(s.product_count)} SKU`, 'neutral')
              ),
              h(
                'div',
                { class: 'supplier-terms-row' },
                s.delivery_days && badge(`Dostawy: ${s.delivery_days}${s.cutoff_hour ? ` do ${s.cutoff_hour}` : ''}`, 'accent', 'truck'),
                (Number(s.min_order_pln) > 0 || Number(s.payment_terms_days) > 0) &&
                  h(
                    'span',
                    { class: 'supplier-terms-meta num' },
                    [
                      Number(s.min_order_pln) > 0 ? `Min. ${fmt.moneyWhole(s.min_order_pln)}` : null,
                      Number(s.payment_terms_days) > 0 ? `Płatność ${s.payment_terms_days} dni` : null
                    ]
                      .filter(Boolean)
                      .join(' · ')
                  )
              ),
              h(
                'div',
                { class: 'rep-list' },
                reps.length
                  ? reps.map((r) =>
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
                  : h('span', { class: 'section-meta' }, 'Brak przypisanego przedstawiciela')
              ),
              h(
                'div',
                { class: 'refill-foot' },
                h(
                  'button',
                  {
                    type: 'button',
                    class: 'btn btn-ghost btn-sm',
                    onclick: () => navigateTo('magazyn', { supplier_id: String(s.id), category: '', stock_filter: 'all' })
                  },
                  icon('package', 13),
                  'Produkty'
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
            );
          })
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
      ]
    });

    const searchRow = h(
      'div',
      { class: 'filter-row' },
      h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn)
    );

    paintGrid();
    root.replaceChildren(head, searchRow, gridSlot);
  }
};
