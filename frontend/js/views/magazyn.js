import { h, mount, fmt, debounce, toNum } from '../dom.js';
import { icon, categoryIcon } from '../icons.js';
import { api, qs } from '../api.js';
import { consumeIntent, emit } from '../store.js';
import { badge, shopTag, emptyState, loadingState, errorState, stockBar, daysBadge, paginationBar, toast, toastError } from '../ui.js';
import { openProductModal, openProductSuppliersModal, openOrderModal, openAutoCategorizeModal, openBulkCategoryModal } from '../modals.js';

const state = {
  q: '',
  category: '',
  brand: '',
  supplier_id: '',
  stock_filter: 'all',
  sort: 'urgency',
  page: 1,
  page_size: 50,
  selected: new Map()
};

export default {
  id: 'magazyn',
  label: 'Magazyn',
  icon: 'package',

  resetState() {
    state.q = '';
    state.category = '';
    state.brand = '';
    state.supplier_id = '';
    state.stock_filter = 'all';
    state.sort = 'urgency';
    state.page = 1;
    state.selected.clear();
  },

  async render(root) {
    const intent = consumeIntent('magazyn');
    if (intent) {
      if (intent.category !== undefined) state.category = intent.category;
      if (intent.stock_filter !== undefined) state.stock_filter = intent.stock_filter;
      if (intent.supplier_id !== undefined) state.supplier_id = intent.supplier_id;
      if (intent.q !== undefined) state.q = intent.q;
      state.page = 1;
    }

    let suppliers = [];
    try {
      const sRes = await api.get('/suppliers');
      suppliers = sRes?.items || [];
    } catch {}

    let lastData = null;
    let fetchToken = 0;

    const pulseEl = h('div', { class: 'pulse-line' });
    const tableSurface = h('div', { class: 'surface surface-flush' });
    const bulkSlot = h('div');

    const searchInput = h('input', {
      type: 'search',
      class: 'search-input',
      placeholder: 'Szukaj produktu, marki, SKU lub EAN...',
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
          loadList();
        }
      },
      icon('x', 14)
    );

    const debouncedSearch = debounce(() => {
      state.page = 1;
      loadList();
    }, 180);

    searchInput.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearBtn.hidden = !state.q;
      debouncedSearch();
    });

    const catSelect = h('select', { class: 'select-pill', 'aria-label': 'Kategoria', onchange: (e) => { state.category = e.target.value; state.page = 1; loadList(); } });
    const brandSelect = h('select', { class: 'select-pill', 'aria-label': 'Marka', onchange: (e) => { state.brand = e.target.value; state.page = 1; loadList(); } });
    const supSelect = h(
      'select',
      { class: 'select-pill', 'aria-label': 'Dostawca', onchange: (e) => { state.supplier_id = e.target.value; state.page = 1; loadList(); } },
      h('option', { value: '' }, 'Wszyscy dostawcy'),
      suppliers.map((s) => h('option', { value: String(s.id), selected: String(s.id) === String(state.supplier_id) }, s.name))
    );
    const sortSelect = h(
      'select',
      { class: 'select-pill', 'aria-label': 'Sortowanie', onchange: (e) => { state.sort = e.target.value; state.page = 1; loadList(); } },
      [
        { v: 'urgency', l: 'Pilność' },
        { v: 'name', l: 'Nazwa A-Z' },
        { v: 'stock_asc', l: 'Stan rosnąco' },
        { v: 'stock_desc', l: 'Stan malejąco' },
        { v: 'sales_desc', l: 'Sprzedaż 7d' }
      ].map((o) => h('option', { value: o.v, selected: state.sort === o.v }, o.l))
    );

    const statusChips = h('div', { class: 'chip-group' });

    function paintStatusChips(uncatCount = 0) {
      const defs = [
        { v: 'all', l: 'Wszystkie' },
        { v: 'low', l: 'Niski stan' },
        { v: 'out', l: 'Brak' },
        { v: 'uncategorized', l: uncatCount > 0 ? `Bez kategorii (${uncatCount})` : 'Bez kategorii' }
      ];
      mount(
        statusChips,
        ...defs.map((d) =>
          h(
            'button',
            {
              type: 'button',
              class: 'chip',
              'aria-pressed': String(state.stock_filter === d.v),
              onclick: () => {
                state.stock_filter = d.v;
                state.page = 1;
                paintStatusChips(uncatCount);
                loadList();
              }
            },
            d.l
          )
        ),
        (uncatCount > 0 || state.stock_filter === 'uncategorized') &&
          h(
            'button',
            {
              type: 'button',
              class: 'chip chip-utility',
              onclick: () => openAutoCategorizeModal()
            },
            icon('wand', 13),
            uncatCount > 0 ? `Auto-kategoryzuj (${uncatCount})` : 'Auto-kategoryzuj'
          )
      );
    }

    function paintBulkBar() {
      const count = state.selected.size;
      if (!count) {
        bulkSlot.replaceChildren();
        return;
      }
      const selectedItems = [...state.selected.values()];
      const firstSupplierId = selectedItems.find((p) => p.supplier_id)?.supplier_id || null;
      bulkSlot.replaceChildren(
        h(
          'div',
          { class: 'bulk-bar' },
          h('span', { class: 'bulk-count' }, `Zaznaczono ${count}`),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-primary',
              onclick: () =>
                openOrderModal({
                  supplierId: firstSupplierId,
                  prefillItems: selectedItems.map((p) => ({
                    product_id: p.id,
                    name: p.name,
                    sku: p.sku,
                    brand: p.brand,
                    variant_size: p.variant_size,
                    pack_size: p.pack_size || 1,
                    unit: p.unit || 'szt',
                    qty: Number(p.suggested_order_qty) > 0 ? Number(p.suggested_order_qty) : Number(p.pack_size) || 1,
                    unit_price: Number(p.purchase_price) || 0
                  }))
                })
            },
            icon('clipboard', 14),
            'Utwórz zamówienie'
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-soft',
              onclick: () =>
                openBulkCategoryModal(
                  selectedItems.map((p) => p.id),
                  lastData?.categories || [],
                  () => state.selected.clear()
                )
            },
            icon('tag', 14),
            'Przypisz kategorię'
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-ghost',
              onclick: () => {
                state.selected.clear();
                paintTable();
                paintBulkBar();
              }
            },
            'Odznacz'
          )
        )
      );
    }

    function makeStockCell(p) {
      const cell = h('div', { class: 'stock-cell' });

      function showDisplay() {
        cell.replaceChildren(
          h(
            'button',
            {
              type: 'button',
              class: 'stock-trigger',
              title: 'Kliknij aby zmienić stan',
              onclick: showEditor
            },
            h('span', { class: 'stock-qty' }, fmt.num(p.stock_qty)),
            h('span', { class: 'stock-min' }, `/ ${fmt.num(p.min_stock)} ${p.unit || 'szt'}`)
          ),
          stockBar(p.stock_qty, p.min_stock)
        );
      }

      function showEditor() {
        const input = h('input', {
          type: 'number',
          class: 'inline-stock-input',
          step: '1',
          min: '0',
          value: String(p.stock_qty)
        });

        async function commit() {
          const val = Math.max(0, toNum(input.value));
          if (val === Number(p.stock_qty)) {
            showDisplay();
            return;
          }
          try {
            const res = await api.patch(`/products/${p.id}/stock`, { set_qty: val, reason: 'Korekta ręczna' });
            Object.assign(p, res?.item || { stock_qty: val });
            showDisplay();
            emit('shops-refresh');
            toast('Zaktualizowano stan', 'ok');
          } catch (err) {
            toastError(err);
            showDisplay();
          }
        }

        input.addEventListener('keydown', (e) => {
          if (e.key === 'Enter') commit();
          if (e.key === 'Escape') showDisplay();
        });

        cell.replaceChildren(
          h(
            'div',
            { class: 'inline-stock' },
            input,
            h('button', { type: 'button', class: 'btn btn-primary btn-icon', style: { width: '26px', height: '26px' }, 'aria-label': 'Zapisz stan', onclick: commit }, icon('check', 13)),
            h('button', { type: 'button', class: 'btn btn-ghost btn-icon', style: { width: '26px', height: '26px' }, 'aria-label': 'Anuluj', onclick: showDisplay }, icon('x', 13))
          ),
          stockBar(p.stock_qty, p.min_stock)
        );
        input.focus();
        input.select();
      }

      showDisplay();
      return cell;
    }

    function paintTable() {
      const data = lastData;
      if (!data) return;
      const items = data.items || [];
      const total = Number(data.total) || 0;
      const page = Number(data.page) || 1;
      const totalPages = Math.max(1, Number(data.total_pages) || 1);

      if (!items.length) {
        tableSurface.replaceChildren(emptyState('Brak produktów spełniających filtry'));
        return;
      }

      const allOnPageSelected = items.length > 0 && items.every((p) => state.selected.has(p.id));
      const headCheck = h('input', {
        type: 'checkbox',
        class: 'checkbox',
        checked: allOnPageSelected,
        'aria-label': 'Zaznacz stronę',
        onchange: (e) => {
          if (e.target.checked) for (const p of items) state.selected.set(p.id, p);
          else for (const p of items) state.selected.delete(p.id);
          paintTable();
          paintBulkBar();
        }
      });

      const table = h(
        'div',
        { class: 'table-wrap' },
        h(
          'table',
          { class: 'data-table data-table-compact' },
          h(
            'thead',
            null,
            h(
              'tr',
              null,
              h('th', { class: 'col-check' }, headCheck),
              h('th', null, 'Produkt'),
              h('th', null, 'Kategoria'),
              h('th', null, 'Dostawca'),
              h('th', null, 'Stan'),
              h('th', null, 'Zapas'),
              h('th', { class: 'col-right' }, 'Cena'),
              h('th', { class: 'col-right' }, '')
            )
          ),
          h(
            'tbody',
            null,
            items.map((p) => {
              const checked = state.selected.has(p.id);
              const subParts = [p.brand, p.variant_size, Number(p.pack_size) > 1 ? `opak. ${p.pack_size}` : null, p.sku].filter(Boolean);
              const extraSupCount = Array.isArray(p.suppliers) && p.suppliers.length > 1 ? p.suppliers.length - 1 : 0;
              const isUncat = !p.category || p.category === 'Inne' || p.category === 'Bez kategorii';

              const row = h(
                'tr',
                { class: checked ? 'is-selected' : null },
                h(
                  'td',
                  { class: 'col-check' },
                  h('input', {
                    type: 'checkbox',
                    class: 'checkbox',
                    checked,
                    'aria-label': `Zaznacz ${p.name}`,
                    onchange: (e) => {
                      if (e.target.checked) state.selected.set(p.id, p);
                      else state.selected.delete(p.id);
                      row.classList.toggle('is-selected', e.target.checked);
                      paintBulkBar();
                    }
                  })
                ),
                h(
                  'td',
                  null,
                  h(
                    'div',
                    { class: 'prod-cell' },
                    h(
                      'div',
                      { class: 'prod-name-row' },
                      h('span', { class: 'prod-name' }, p.name),
                      shopTag(p.shop_name)
                    ),
                    subParts.length > 0 && h('span', { class: 'prod-sub' }, subParts.join(' · '))
                  )
                ),
                h(
                  'td',
                  null,
                  h(
                    'div',
                    { class: 'cat-cell' },
                    h(
                      'span',
                      { class: ['badge', isUncat ? 'tone-warn' : 'tone-neutral'] },
                      categoryIcon(p.category, 13),
                      p.category || 'Bez kategorii'
                    ),
                    p.subcategory && h('span', { class: 'cat-sub' }, p.subcategory)
                  )
                ),
                h(
                  'td',
                  null,
                  h(
                    'div',
                    { class: 'prod-cell', style: { minWidth: '140px' } },
                    h(
                      'div',
                      { class: 'sup-cell-row' },
                      h('span', { class: 'prod-name', style: { fontWeight: '500' } }, p.supplier_name || '-'),
                      extraSupCount > 0 &&
                        h(
                          'button',
                          {
                            type: 'button',
                            class: 'sup-more-pill',
                            title: 'Pokaż wszystkich dostawców tego produktu',
                            onclick: () => openProductSuppliersModal(p, suppliers)
                          },
                          `+${extraSupCount} ${fmt.plural(extraSupCount, 'dostawca', 'dostawców', 'dostawców')}`
                        )
                    ),
                    p.sales_rep_name && h('span', { class: 'prod-sub' }, p.sales_rep_name)
                  )
                ),
                h('td', null, makeStockCell(p)),
                h('td', null, daysBadge(p.days_left, p.stock_qty)),
                h(
                  'td',
                  { class: 'col-right' },
                  h(
                    'div',
                    { class: 'price-cell' },
                    h('span', { class: 'price-main' }, fmt.money(p.sell_price)),
                    h('span', { class: 'price-sub' }, `zakup ${fmt.money(p.purchase_price)} · VAT ${fmt.vat(p.vat_rate)}`)
                  )
                ),
                h(
                  'td',
                  { class: 'col-right' },
                  h(
                    'button',
                    {
                      type: 'button',
                      class: 'btn btn-ghost btn-icon',
                      title: 'Edytuj produkt',
                      'aria-label': `Edytuj ${p.name}`,
                      onclick: () => openProductModal(p, { categories: lastData?.categories || [], suppliers })
                    },
                    icon('pencil', 15)
                  )
                )
              );
              return row;
            })
          )
        )
      );

      const pagination = paginationBar({
        page,
        totalPages,
        total,
        unitLabel: 'poz.',
        onPage: (nextPage) => {
          state.page = nextPage;
          loadList();
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }
      });

      tableSurface.replaceChildren(table, pagination);
    }

    async function loadList() {
      const token = ++fetchToken;
      if (!lastData) tableSurface.replaceChildren(loadingState());
      try {
        const data = await api.get(
          `/products${qs({
            q: state.q.trim(),
            category: state.category,
            brand: state.brand,
            supplier_id: state.supplier_id,
            stock_filter: state.stock_filter,
            sort: state.sort,
            page: state.page,
            page_size: state.page_size
          })}`
        );
        if (token !== fetchToken) return;
        lastData = data;

        const cats = data?.categories || [];
        catSelect.replaceChildren(
          h('option', { value: '' }, 'Wszystkie kategorie'),
          ...cats.map((c) => h('option', { value: c, selected: c === state.category }, c))
        );

        const brands = data?.brands || [];
        brandSelect.replaceChildren(
          h('option', { value: '' }, 'Wszystkie marki'),
          ...brands.map((b) => h('option', { value: b, selected: b === state.brand }, b))
        );

        const uncat = Number(data?.uncategorized_count) || 0;
        mount(
          pulseEl,
          h('span', { class: 'pulse-item' }, h('strong', null, fmt.num(data?.total ?? 0)), 'pozycji w widoku'),
          uncat > 0 && h('span', { class: 'pulse-item tone-warn' }, h('strong', null, fmt.num(uncat)), 'bez kategorii')
        );

        paintStatusChips(uncat);
        paintTable();
        paintBulkBar();
      } catch (err) {
        if (token !== fetchToken) return;
        tableSurface.replaceChildren(errorState(err, loadList));
      }
    }

    const head = h(
      'div',
      { class: 'page-head' },
      h('div', { class: 'page-head-main' }, h('h1', { class: 'page-title' }, 'Magazyn'), pulseEl)
    );

    const filterBar = h(
      'div',
      { class: 'filter-bar' },
      h(
        'div',
        { class: 'filter-row' },
        h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn),
        catSelect,
        brandSelect,
        supSelect,
        sortSelect
      ),
      statusChips
    );

    root.replaceChildren(head, filterBar, tableSurface, bulkSlot);
    paintStatusChips(0);
    await loadList();
  }
};
