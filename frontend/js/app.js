import { h, fmt } from './dom.js';
import { icon } from './icons.js';
import { api } from './api.js';
import { store, on, toggleTheme, activeShop } from './store.js';
import { loadingState, errorState, toast, toastError, clearToasts } from './ui.js';
import { openOrderModal } from './modals.js';
import pulpit from './views/pulpit.js';
import magazyn from './views/magazyn.js';
import zamowienia from './views/zamowienia.js';
import dostawy from './views/dostawy.js';
import sprzedaz from './views/sprzedaz.js';
import faktury from './views/faktury.js';
import importView from './views/import.js';

const views = [pulpit, magazyn, zamowienia, dostawy, sprzedaz, faktury, importView];
const main = document.getElementById('main');
const pillNav = document.getElementById('pill-nav');
const shopSlot = document.getElementById('shop-switcher');
const rightSlot = document.getElementById('topbar-right');
let renderToken = 0;
let shopMenu = null;

function currentView() {
  const id = location.hash.replace(/^#\/?/, '').split('?')[0];
  return views.find((v) => v.id === id) || pulpit;
}

function paintNav() {
  const active = currentView().id;
  pillNav.replaceChildren(
    ...views.map((v) =>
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
  rightSlot.replaceChildren(
    h(
      'button',
      {
        type: 'button',
        class: 'icon-pill',
        title: isDark ? 'Tryb jasny' : 'Tryb ciemny',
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
        onclick: () => openOrderModal()
      },
      icon('plus', 15),
      'Zamówienie'
    )
  );
}

async function loadSampleShop(sampleKey) {
  try {
    const res = await api.post('/shops/load-sample', { sample_key: sampleKey });
    store.activeShopId = res?.active_shop_id ?? store.activeShopId;
    for (const v of views) v.resetState?.();
    await loadShops();
    toast(`Załadowano ${res?.shop?.name || 'sklep'}`, 'ok');
    render();
  } catch (err) {
    toastError(err);
  }
}

async function switchShop(id) {
  try {
    const res = await api.post('/shops/switch', { shop_id: id });
    store.activeShopId = res?.active_shop_id ?? id;
    for (const v of views) v.resetState?.();
    await loadShops();
    toast(activeShop()?.name || 'Zmieniono sklep');
    render();
  } catch (err) {
    toastError(err);
  }
}

function paintShops() {
  const shop = activeShop();
  const menuId = 'shop-menu';
  const trigger = h(
    'button',
    { type: 'button', class: 'shop-pill', popovertarget: menuId, 'aria-haspopup': 'menu' },
    icon('store', 14),
    h('span', { class: 'shop-pill-name' }, shop?.name || 'Wybierz sklep'),
    shop && h('span', { class: 'shop-pill-meta' }, `${fmt.num(shop.product_count)} SKU`),
    icon('chevronDown', 13)
  );

  shopMenu?.remove();
  const hasGrocery = store.shops.some((s) => s.kind === 'grocery_small');
  const hasHome = store.shops.some((s) => s.kind === 'home_medium');

  shopMenu = h(
    'div',
    { id: menuId, class: 'menu', popover: 'auto', role: 'menu', 'aria-label': 'Sklepy' },
    h('div', { class: 'menu-title' }, 'Sklepy'),
    store.shops.map((s) =>
      h(
        'button',
        {
          type: 'button',
          role: 'menuitemradio',
          class: 'menu-item',
          'aria-checked': String(s.id === store.activeShopId),
          onclick: () => {
            shopMenu.hidePopover();
            if (s.id !== store.activeShopId) switchShop(s.id);
          }
        },
        h('span', { class: 'menu-check' }, s.id === store.activeShopId && icon('check', 14)),
        h(
          'span',
          { class: 'menu-main' },
          h('span', { class: 'menu-name' }, s.name),
          h('span', { class: 'menu-sub' }, `${fmt.num(s.product_count)} SKU · ${fmt.num(s.low_stock_count)} niskich`)
        )
      )
    ),
    (!hasGrocery || !hasHome) && h('div', { class: 'menu-sep' }),
    !hasGrocery &&
      h(
        'button',
        {
          type: 'button',
          class: 'menu-item',
          onclick: () => {
            shopMenu.hidePopover();
            loadSampleShop('grocery_small');
          }
        },
        h('span', { class: 'menu-check' }, icon('plus', 14)),
        h('span', { class: 'menu-main' }, h('span', { class: 'menu-name' }, 'Delikatesy Zielony Róg'), h('span', { class: 'menu-sub' }, 'Załaduj 520 SKU'))
      ),
    !hasHome &&
      h(
        'button',
        {
          type: 'button',
          class: 'menu-item',
          onclick: () => {
            shopMenu.hidePopover();
            loadSampleShop('home_medium');
          }
        },
        h('span', { class: 'menu-check' }, icon('plus', 14)),
        h('span', { class: 'menu-main' }, h('span', { class: 'menu-name' }, 'Dom i Ogród Kwadrat'), h('span', { class: 'menu-sub' }, 'Załaduj 1 050 SKU'))
      ),
    h('div', { class: 'menu-sep' }),
    h(
      'a',
      {
        class: 'menu-item',
        href: '#/import',
        onclick: () => shopMenu.hidePopover()
      },
      h('span', { class: 'menu-check' }, icon('upload', 14)),
      h('span', { class: 'menu-main' }, h('span', { class: 'menu-name' }, 'Importuj plik'))
    )
  );

  shopMenu.addEventListener('toggle', (e) => {
    if (e.newState !== 'open') return;
    const r = trigger.getBoundingClientRect();
    const width = Math.max(r.width, 280);
    shopMenu.style.width = `${width}px`;
    shopMenu.style.top = `${r.bottom + 8}px`;
    shopMenu.style.left = `${Math.max(12, Math.min(r.left, window.innerWidth - width - 12))}px`;
  });

  shopSlot.replaceChildren(trigger);
  document.body.append(shopMenu);
}

async function loadShops() {
  try {
    const data = await api.get('/shops');
    store.shops = data?.shops || [];
    store.activeShopId = data?.active_shop_id ?? store.shops[0]?.id ?? null;
  } catch {
    store.shops = [];
  }
  paintShops();
}

async function render({ soft = false } = {}) {
  const view = currentView();
  const token = ++renderToken;
  document.title = `${view.label} | Stok`;
  paintNav();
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
on('shops-refresh', () => loadShops());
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
