import { h, fmt } from './dom.js';
import { icon } from './icons.js';
import { api } from './api.js';
import { store, on, toggleTheme, syncShopState, selectedShops, isMultiShop, navigateTo } from './store.js';
import { loadingState, errorState, toast, toastError, clearToasts, shopNumBadge } from './ui.js';
import { openAddHubModal, openNewShopModal, openSettingsModal } from './modals.js';
import pulpit from './views/pulpit.js';
import magazyn from './views/magazyn.js';
import zamowienia from './views/zamowienia.js';
import dostawy from './views/dostawy.js';
import sprzedaz from './views/sprzedaz.js';
import faktury from './views/faktury.js';
import dostawcy from './views/dostawcy.js';
import importView from './views/import.js';
import ustawienia from './views/ustawienia.js';

const navViews = [pulpit, magazyn, zamowienia, dostawy, sprzedaz, faktury, dostawcy];
const allViews = [...navViews, importView, ustawienia];
const main = document.getElementById('main');
const pillNav = document.getElementById('pill-nav');
const shopSlot = document.getElementById('shop-switcher');
const rightSlot = document.getElementById('topbar-right');
let renderToken = 0;
let shopMenu = null;
let scopeBusy = false;
let settingsOpen = false;
let lastViewId = 'pulpit';

function currentView() {
  const id = location.hash.replace(/^#\/?/, '').split('?')[0];
  return allViews.find((v) => v.id === id) || pulpit;
}

function paintNav() {
  const active = currentView().id;
  pillNav.replaceChildren(
    ...navViews.map((v) =>
      h(
        'a',
        { class: 'pill-nav-link', href: `#/${v.id}`, 'aria-current': v.id === active ? 'page' : null },
        v.label
      )
    )
  );
}

function paintRight() {
  const isDark = store.theme === 'dark';
  const activeId = currentView().id;
  const onImport = activeId === 'import';
  const onSettings = settingsOpen || activeId === 'ustawienia';
  rightSlot.replaceChildren(
    h(
      'button',
      {
        type: 'button',
        class: ['btn', 'btn-import', onImport && 'is-active'],
        'aria-current': onImport ? 'page' : null,
        onclick: () => navigateTo('import')
      },
      icon('upload', 15),
      'Import'
    ),
    h(
      'button',
      {
        type: 'button',
        class: ['icon-pill', onSettings && 'is-active'],
        title: 'Ustawienia',
        'aria-label': 'Ustawienia',
        'aria-haspopup': 'dialog',
        'aria-expanded': String(onSettings),
        onclick: () => openSettingsModal()
      },
      icon('settings', 16)
    ),
    h(
      'button',
      {
        type: 'button',
        class: 'icon-pill',
        title: isDark ? 'Jasny' : 'Ciemny',
        'aria-label': isDark ? 'Przełącz na tryb jasny' : 'Przełącz na tryb ciemny',
        onclick: () => toggleTheme()
      },
      icon(isDark ? 'sun' : 'moon', 16)
    ),
    h(
      'button',
      {
        type: 'button',
        class: 'btn btn-primary',
        onclick: () => openAddHubModal()
      },
      icon('plus', 15),
      'Dodaj'
    )
  );
}

function shopTriggerLabel() {
  const picked = selectedShops();
  const totalSku = picked.reduce((sum, s) => sum + (Number(s.product_count) || 0), 0);
  if (!picked.length) return { name: 'Wybierz sklep', sku: '' };
  if (picked.length === 1) return { name: picked[0].name, sku: `${fmt.num(totalSku)} SKU` };
  if (store.allSelected && picked.length === store.shops.length) {
    return { name: 'Wszystkie sklepy', sku: `${fmt.num(totalSku)} SKU` };
  }
  return { name: `${picked.length} ${fmt.plural(picked.length, 'sklep', 'sklepy', 'sklepów')}`, sku: `${fmt.num(totalSku)} SKU` };
}

async function applyShopScope(shopIds, { keepOpen = false } = {}) {
  if (scopeBusy) return;
  const clean = [...new Set(shopIds.map(Number).filter(Boolean))];
  if (!clean.length) {
    toast('Wybierz przynajmniej jeden sklep');
    return;
  }
  scopeBusy = true;
  try {
    const res = await api.post('/shops/scope', { shop_ids: clean });
    if (res?.shops) syncShopState(res);
    else {
      store.selectedShopIds = clean;
      store.activeShopId = clean[0];
      store.allSelected = store.shops.length > 0 && clean.length >= store.shops.length;
    }
    for (const v of allViews) v.resetState?.();
    paintShops({ reopen: keepOpen });
    const lbl = shopTriggerLabel();
    toast(lbl.name);
    render({ soft: true });
  } catch (err) {
    toastError(err);
  } finally {
    scopeBusy = false;
  }
}

function positionShopMenu(trigger, menu) {
  const r = trigger.getBoundingClientRect();
  const width = Math.max(r.width, 300);
  menu.style.width = `${width}px`;
  menu.style.top = `${r.bottom + 8}px`;
  menu.style.left = `${Math.max(12, Math.min(r.left, window.innerWidth - width - 12))}px`;
}

function paintShops({ reopen = false } = {}) {
  const lbl = shopTriggerLabel();
  const menuId = 'shop-menu';
  const picked = selectedShops();
  const triggerPrefix = picked.length === 1
    ? shopNumBadge(picked[0].id, { compact: true })
    : picked.length > 1 && picked.length <= 3
      ? h('span', { class: 'shop-num-group' }, picked.map((s) => shopNumBadge(s.id, { compact: true })))
      : icon('store', 14);
  const trigger = h(
    'button',
    { type: 'button', class: ['shop-pill', isMultiShop() && 'is-multi'], popovertarget: menuId, 'aria-haspopup': 'menu' },
    triggerPrefix,
    h('span', { class: 'shop-pill-name' }, lbl.name),
    lbl.sku && h('span', { class: 'shop-pill-meta' }, lbl.sku),
    icon('chevronDown', 13)
  );

  shopMenu?.remove();
  const selectedSet = new Set(store.selectedShopIds);
  const allChecked = store.shops.length > 1 && store.shops.every((s) => selectedSet.has(s.id));

  shopMenu = h(
    'div',
    { id: menuId, class: 'menu', popover: 'auto', role: 'menu', 'aria-label': 'Wybór sklepów' },
    h('div', { class: 'menu-title' }, 'Zakres sklepów'),
    store.shops.length > 1 &&
      h(
        'button',
        {
          type: 'button',
          class: ['menu-item', allChecked && 'is-checked'],
          onclick: () => {
            if (allChecked) {
              const firstId = store.activeShopId || store.shops[0]?.id;
              applyShopScope([firstId], { keepOpen: true });
            } else {
              applyShopScope(store.shops.map((s) => s.id), { keepOpen: true });
            }
          }
        },
        h('span', { class: ['menu-box', allChecked && 'is-on'] }, allChecked && icon('check', 12)),
        h(
          'span',
          { class: 'menu-main' },
          h('span', { class: 'menu-name' }, `Wszystkie sklepy (${store.shops.length})`),
          h('span', { class: 'menu-sub' }, `${fmt.num(store.shops.reduce((a, s) => a + (Number(s.product_count) || 0), 0))} SKU łącznie`)
        )
      ),
    store.shops.length > 1 && h('div', { class: 'menu-sep' }),
    store.shops.map((s) => {
      const checked = selectedSet.has(s.id);
      return h(
        'label',
        { class: ['menu-item', 'menu-check-item', checked && 'is-checked'] },
        h('input', {
          type: 'checkbox',
          class: 'checkbox',
          checked,
          onchange: () => {
            const next = new Set(store.selectedShopIds);
            if (checked) {
              if (next.size <= 1) {
                toast('Musi być zaznaczony przynajmniej jeden sklep');
                paintShops({ reopen: true });
                return;
              }
              next.delete(s.id);
            } else {
              next.add(s.id);
            }
            applyShopScope([...next], { keepOpen: true });
          }
        }),
        h(
          'span',
          { class: 'menu-main' },
          h('span', { class: 'menu-name-row' }, shopNumBadge(s.id, { compact: true }), h('span', { class: 'menu-name' }, s.name)),
          h('span', { class: 'menu-sub' }, `${fmt.num(s.product_count)} SKU · ${fmt.num(s.low_stock_count)} niskich`)
        )
      );
    }),
    h('div', { class: 'menu-sep' }),
    h(
      'button',
      {
        type: 'button',
        class: 'menu-item menu-item-accent',
        onclick: () => {
          try { shopMenu.hidePopover(); } catch {}
          openNewShopModal();
        }
      },
      h('span', { class: 'menu-check' }, icon('plus', 14)),
      h('span', { class: 'menu-main' }, h('span', { class: 'menu-name' }, 'Dodaj nowy sklep'), h('span', { class: 'menu-sub' }, 'Pusty, z pliku lub przykładowy'))
    )
  );

  shopMenu.addEventListener('toggle', (e) => {
    if (e.newState !== 'open') return;
    positionShopMenu(trigger, shopMenu);
  });

  shopSlot.replaceChildren(trigger);
  document.body.append(shopMenu);
  if (reopen) {
    try {
      shopMenu.showPopover();
      positionShopMenu(trigger, shopMenu);
    } catch {}
  }
}

async function loadShops() {
  try {
    const data = await api.get('/shops');
    syncShopState(data);
  } catch {
    store.shops = [];
  }
  paintShops();
}

async function render({ soft = false } = {}) {
  const hashId = location.hash.replace(/^#\/?/, '').split('?')[0];
  if (hashId === 'ustawienia') {
    const fallback = lastViewId && lastViewId !== 'ustawienia' ? lastViewId : 'pulpit';
    history.replaceState(null, '', `#/${fallback}`);
    if (!main.childElementCount) {
      await render({ soft: false });
    }
    openSettingsModal();
    return;
  }
  const view = currentView();
  lastViewId = view.id;
  const token = ++renderToken;
  document.title = `${view.label} | Stok`;
  paintNav();
  paintRight();
  const root = h('div', { class: `view view-${view.id}` });
  if (!soft) {
    root.append(loadingState());
    main.replaceChildren(root);
  }
  const scrollY = window.scrollY;
  try {
    await view.render(root);
  } catch (err) {
    if (token !== renderToken) return;
    root.replaceChildren(errorState(err, () => render()));
  }
  if (token !== renderToken) return;
  if (soft) {
    main.replaceChildren(root);
    window.scrollTo(0, scrollY);
  }
}

on('theme', () => paintRight());
on('settings-modal', (open) => {
  settingsOpen = Boolean(open);
  paintRight();
});
on('shops-refresh', () => loadShops());
on('shop-switched', async (opts = {}) => {
  for (const v of allViews) v.resetState?.();
  await loadShops();
  if (opts?.gotoView) {
    navigateTo(opts.gotoView, opts.intent || null);
  } else {
    render();
  }
});
on('data-changed', () => {
  loadShops();
  render({ soft: true });
});
on('rerender', () => render({ soft: true }));

window.addEventListener('hashchange', () => {
  clearToasts();
  render();
  window.scrollTo(0, 0);
});

document.documentElement.dataset.theme = store.theme;
paintRight();
paintNav();
await loadShops();
render();
