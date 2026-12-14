import { h, mount, fmt, debounce, toNum } from '../dom.js';
import { icon, categoryIcon } from '../icons.js';
import { api, qs } from '../api.js';
import { store, consumeIntent, emit } from '../store.js';
import { statusBadge, statusMeta, statPill, pageHeader, shopTag, emptyState, loadingState, errorState, stockBar, daysBadge, paginationBar, searchableSelect, toast, toastError } from '../ui.js';
import { openProductModal, openProductSuppliersModal, openOrderModal, openMultiSupplierOrderModal, openAutoCategorizeModal, openBulkCategoryModal, openNewCategoryModal } from '../modals.js';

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

    const [supRes, catRes] = await Promise.all([
      api.get('/suppliers').catch(() => ({ items: [] })),
      api.get('/categories').catch(() => ({ items: [] }))
    ]);
    const suppliers = supRes?.items || [];
    let dynamicCategories = catRes?.items || [];

    let lastData = null;
    let fetchToken = 0;

    const pulseEl = h('div', { class: 'pulse-pills' });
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
          paintResetBtn();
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
      paintResetBtn();
      debouncedSearch();
    });

    function mergedCategories() {
      const byName = new Map();
      for (const c of dynamicCategories) {
        if (!c?.name) continue;
        byName.set(c.name, {
          name: c.name,
          icon_key: c.icon_key || null,
          count: Number(c.product_count ?? c.count ?? 0)
        });
      }
      const metaList = Array.isArray(lastData?.category_meta) ? lastData.category_meta : [];
      for (const m of metaList) {
        if (!m?.name) continue;
        const existing = byName.get(m.name);
        byName.set(m.name, {
          name: m.name,
          icon_key: m.icon_key || existing?.icon_key || null,
          count: Number(m.count ?? existing?.count ?? 0)
        });
      }
      const rawCats = Array.isArray(lastData?.categories) ? lastData.categories : [];
      const rawCounts = lastData?.category_counts;
      const countsMap = Array.isArray(rawCounts)
        ? Object.fromEntries(rawCounts.filter((x) => x?.category).map((x) => [x.category, Number(x.count ?? 0)]))
        : (rawCounts || {});
      for (const name of rawCats) {
        if (!name || byName.has(name)) continue;
        byName.set(name, {
          name,
          icon_key: null,
          count: Number(countsMap[name] ?? 0)
        });
      }
      return [...byName.values()].sort((a, b) => a.name.localeCompare(b.name, 'pl'));
    }

    function iconKeyForCategory(name) {
      if (!name) return null;
      const found = mergedCategories().find((c) => c.name === name);
      return found?.icon_key || null;
    }

    function buildCategoryFilterOptions() {
      const cats = mergedCategories();
      const totalProducts = cats.reduce((sum, c) => sum + (Number(c.count) || 0), 0);
      return [
        { value: '', label: 'Wszystkie kategorie', iconName: 'layers', count: totalProducts > 0 ? totalProducts : null },
        ...cats.map((c) => ({
          value: c.name,
          label: c.name,
          categoryName: c.name,
          iconKey: c.icon_key,
          count: c.count
        }))
      ];
    }

    const catPicker = searchableSelect({
      variant: 'pill',
      showIcons: true,
      options: buildCategoryFilterOptions(),
      value: state.category,
      placeholder: 'Wszystkie kategorie',
      searchPlaceholder: 'Szukaj kategorii...',
      ariaLabel: 'Kategoria',
      addNewLabel: 'Nowa kategoria',
      onChange: (val) => {
        state.category = val;
        state.page = 1;
        paintResetBtn();
        loadList();
      },
      onAddNew: () => {
        openNewCategoryModal({
          onCreated: async (item) => {
            try {
              const fresh = await api.get('/categories');
              dynamicCategories = fresh?.items || dynamicCategories;
            } catch {}
            if (item?.name) {
              state.category = item.name;
              state.page = 1;
            }
            catPicker.setOptions(buildCategoryFilterOptions());
            catPicker.setValue(state.category);
            paintResetBtn();
            loadList();
          }
        });
      }
    });

    const brandPicker = searchableSelect({
      variant: 'pill',
      options: [{ value: '', label: 'Wszystkie marki' }],
      value: state.brand,
      placeholder: 'Wszystkie marki',
      searchPlaceholder: 'Szukaj marki...',
      ariaLabel: 'Marka',
      onChange: (val) => {
        state.brand = val;
        state.page = 1;
        paintResetBtn();
        loadList();
      }
    });

    const supPicker = searchableSelect({
      variant: 'pill',
      options: [
        { value: '', label: 'Wszyscy dostawcy' },
        ...suppliers.map((s) => ({
          value: String(s.id),
          label: s.name,
          sub: s.nip ? `NIP ${s.nip}` : '',
          count: s.product_count != null ? Number(s.product_count) : null
        }))
      ],
      value: state.supplier_id ? String(state.supplier_id) : '',
      placeholder: 'Wszyscy dostawcy',
      searchPlaceholder: 'Szukaj dostawcy...',
      ariaLabel: 'Dostawca',
      onChange: (val) => {
        state.supplier_id = val;
        state.page = 1;
        paintResetBtn();
        loadList();
      }
    });

    const sortSelect = h(
      'select',
      {
        class: 'select-pill',
        'aria-label': 'Sortowanie',
        onchange: (e) => {
          state.sort = e.target.value;
          state.page = 1;
          loadList();
        }
      },
      [
        { v: 'urgency', l: 'Pilność' },
        { v: 'name', l: 'Nazwa A-Z' },
        { v: 'stock_asc', l: 'Stan rosnąco' },
        { v: 'stock_desc', l: 'Stan malejąco' },
        { v: 'sales_desc', l: 'Sprzedaż 7d' }
      ].map((o) => h('option', { value: o.v, selected: state.sort === o.v }, o.l))
    );

    const resetFiltersBtn = h(
      'button',
      {
        type: 'button',
        class: 'btn btn-ghost btn-sm',
        hidden: true,
        onclick: () => {
          state.q = '';
          state.category = '';
          state.brand = '';
          state.supplier_id = '';
          state.stock_filter = 'all';
          state.page = 1;
          searchInput.value = '';
          clearBtn.hidden = true;
          catPicker.setValue('');
          brandPicker.setValue('');
          supPicker.setValue('');
          paintResetBtn();
          paintStatusChips(Number(lastData?.uncategorized_count) || 0);
          loadList();
        }
      },
      icon('x', 13),
      'Wyczyść filtry'
    );

    function paintResetBtn() {
      const hasAny = Boolean(state.q.trim() || state.category || state.brand || state.supplier_id || state.stock_filter !== 'all');
      resetFiltersBtn.hidden = !hasAny;
    }

    const statusChips = h('div', { class: 'chip-group' });

    function paintStatusChips(uncatCount = 0) {
      const lowMeta = statusMeta('low');
      const outMeta = statusMeta('out');
      const uncatMeta = statusMeta('uncategorized');
      const defs = [
        { v: 'all', l: 'Wszystkie', ic: null, tone: null },
        { v: 'low', l: 'Niski stan', ic: lowMeta.icon, tone: lowMeta.tone },
        { v: 'out', l: 'Brak', ic: outMeta.icon, tone: outMeta.tone },
        { v: 'uncategorized', l: uncatCount > 0 ? `Bez kategorii (${uncatCount})` : 'Bez kategorii', ic: uncatMeta.icon, tone: uncatMeta.tone }
      ];
      mount(
        statusChips,
        ...defs.map((d) =>
          h(
            'button',
            {
              type: 'button',
              class: ['chip', d.tone && `chip-tone-${d.tone}`],
              'aria-pressed': String(state.stock_filter === d.v),
              onclick: () => {
                state.stock_filter = d.v;
                state.page = 1;
                paintResetBtn();
                paintStatusChips(uncatCount);
                loadList();
              }
            },
            d.ic && icon(d.ic, 13),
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

    function openSelectedOrderFlow(selectedItems) {
      const groupMap = new Map();
      for (const p of selectedItems) {
        const key = p.supplier_id ? String(p.supplier_id) : '__none__';
        if (!groupMap.has(key)) {
          groupMap.set(key, {
            supplier_id: p.supplier_id || null,
            supplier_name: p.supplier_name || 'Bez przypisanego dostawcy',
            shop_id: p.shop_id || store.activeShopId,
            items: []
          });
        }
        groupMap.get(key).items.push({
          product_id: p.id,
          name: p.name,
          sku: p.sku,
          brand: p.brand,
          variant_size: p.variant_size,
          pack_size: p.pack_size || 1,
          unit: p.unit || 'szt',
          qty: Number(p.suggested_order_qty) > 0 ? Number(p.suggested_order_qty) : Number(p.pack_size) || 1,
          unit_price: Number(p.purchase_price) || 0
        });
      }
      const groups = [...groupMap.values()];
      if (groups.length === 1) {
        const g = groups[0];
        openOrderModal({
          supplierId: g.supplier_id,
          shopId: g.shop_id,
          prefillItems: g.items
        });
      } else {
        openMultiSupplierOrderModal(groups, {
          onAllDone: () => {
            state.selected.clear();
            paintTable();
            paintBulkBar();
          }
        });
      }
    }

    function paintBulkBar() {
      const count = state.selected.size;
      if (!count) {
        bulkSlot.replaceChildren();
        return;
      }
      const selectedItems = [...state.selected.values()];
      const uniqueSupCount = new Set(selectedItems.map((p) => (p.supplier_id ? String(p.supplier_id) : '__none__'))).size;
      const orderBtnLabel = uniqueSupCount > 1 ? `Zamów zaznaczone (${uniqueSupCount} dost.)` : 'Zamów zaznaczone';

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
              onclick: () => openSelectedOrderFlow(selectedItems)
            },
            icon('clipboard', 14),
            orderBtnLabel
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-soft',
              onclick: () =>
                openBulkCategoryModal(
                  selectedItems.map((p) => p.id),
                  mergedCategories().map((c) => c.name),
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
              const catIcKey = iconKeyForCategory(p.category);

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
                      shopTag(p.shop_name),
                      h('span', { class: 'prod-name prod-name-clip', title: p.name }, p.name)
                    ),
                    subParts.length > 0 && h('span', { class: 'prod-sub prod-sub-clip', title: subParts.join(' · ') }, subParts.join(' · '))
                  )
                ),
                h(
                  'td',
                  null,
                  h(
                    'div',
                    { class: 'cat-cell' },
                    isUncat
                      ? statusBadge('uncategorized', p.category || 'Bez kategorii')
                      : h(
                          'span',
                          { class: 'badge tone-neutral' },
                          categoryIcon(p.category, catIcKey, 12),
                          p.category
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
                      h('span', { class: 'sup-cell-name', title: p.supplier_name || '' }, p.supplier_name || '-'),
                      extraSupCount > 0 &&
                        h(
                          'button',
                          {
                            type: 'button',
                            class: 'sup-more-pill',
                            title: `Pokaż wszystkich dostawców (+${extraSupCount})`,
                            onclick: () => openProductSuppliersModal(p, suppliers)
                          },
                          `+${extraSupCount}`
                        )
                    ),
                    p.sales_rep_name && h('span', { class: 'prod-sub' }, p.sales_rep_name)
                  )
                ),
                h('td', null, makeStockCell(p)),
                h('td', null, daysBadge(p.days_left, p.stock_qty, p.min_stock, p.avg_daily_sales, p.unit)),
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
                      onclick: () => openProductModal(p, { categories: mergedCategories().map((c) => c.name), suppliers })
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

        catPicker.setOptions(buildCategoryFilterOptions());
        catPicker.setValue(state.category);

        const brands = data?.brands || [];
        brandPicker.setOptions([
          { value: '', label: 'Wszystkie marki' },
          ...brands.map((b) => ({ value: b, label: b }))
        ]);
        brandPicker.setValue(state.brand);

        const uncat = Number(data?.uncategorized_count) || 0;
        const totalNum = Number(data?.total ?? 0);
        mount(
          pulseEl,
          statPill({
            iconName: 'package',
            value: fmt.num(totalNum),
            label: fmt.plural(totalNum, 'pozycja', 'pozycje', 'pozycji')
          }),
          uncat > 0 &&
            statPill({
              iconName: 'tag',
              value: fmt.num(uncat),
              label: 'bez kategorii',
              tone: 'warn',
              onclick: () => {
                state.stock_filter = state.stock_filter === 'uncategorized' ? 'all' : 'uncategorized';
                state.page = 1;
                paintResetBtn();
                paintStatusChips(uncat);
                loadList();
              }
            })
        );

        paintResetBtn();
        paintStatusChips(uncat);
        paintTable();
        paintBulkBar();
      } catch (err) {
        if (token !== fetchToken) return;
        tableSurface.replaceChildren(errorState(err, loadList));
      }
    }

    const head = pageHeader({
      iconName: 'package',
      tone: 'accent',
      title: 'Magazyn',
      statsSlot: pulseEl
    });

    const filterBar = h(
      'div',
      { class: 'mag-toolbar surface' },
      h(
        'div',
        { class: 'mag-toolbar-row' },
        h('div', { class: 'search-wrap' }, icon('search', 16), searchInput, clearBtn),
        statusChips
      ),
      h(
        'div',
        { class: 'mag-toolbar-row mag-toolbar-filters' },
        catPicker.el,
        brandPicker.el,
        supPicker.el,
        sortSelect,
        resetFiltersBtn
      )
    );

    paintResetBtn();
    root.replaceChildren(head, filterBar, tableSurface, bulkSlot);
    paintStatusChips(0);
    await loadList();
  }
};
