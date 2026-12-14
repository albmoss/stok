const THEME_KEY = 'stok.theme';

function readTheme() {
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === 'light' || saved === 'dark') return saved;
  } catch {}
  return 'light';
}

export const store = {
  theme: readTheme(),
  shops: [],
  activeShopId: null,
  selectedShopIds: [],
  allSelected: false,
  navIntent: {}
};

const listeners = new Map();

export function on(event, fn) {
  if (!listeners.has(event)) listeners.set(event, new Set());
  listeners.get(event).add(fn);
  return () => listeners.get(event)?.delete(fn);
}

export function emit(event, payload) {
  for (const fn of listeners.get(event) || []) fn(payload);
}

export function setTheme(next) {
  const value = next === 'dark' ? 'dark' : 'light';
  store.theme = value;
  document.documentElement.dataset.theme = value;
  try {
    localStorage.setItem(THEME_KEY, value);
  } catch {}
  emit('theme', value);
}

export function toggleTheme() {
  setTheme(store.theme === 'dark' ? 'light' : 'dark');
}

export function syncShopState(data) {
  const shops = Array.isArray(data?.shops) ? data.shops : [];
  store.shops = shops;
  const activeId = data?.active_shop_id ?? shops[0]?.id ?? null;
  store.activeShopId = activeId;
  const validIds = new Set(shops.map((s) => s.id));
  const rawSelected = Array.isArray(data?.selected_shop_ids)
    ? data.selected_shop_ids.filter((id) => validIds.has(id))
    : [];
  store.selectedShopIds = rawSelected.length ? rawSelected : (activeId != null ? [activeId] : []);
  store.allSelected = Boolean(
    data?.all_selected ?? (shops.length > 0 && store.selectedShopIds.length >= shops.length)
  );
}

export function activeShop() {
  return store.shops.find((s) => s.id === store.activeShopId) || store.shops[0] || null;
}

export function selectedShops() {
  const set = new Set(store.selectedShopIds);
  const picked = store.shops.filter((s) => set.has(s.id));
  if (picked.length) return picked;
  const one = activeShop();
  return one ? [one] : [];
}

export function isMultiShop() {
  return store.selectedShopIds.length > 1;
}

export function navigateTo(viewId, intent = null) {
  if (intent) store.navIntent[viewId] = intent;
  const target = `#/${viewId}`;
  if (location.hash === target) emit('rerender');
  else location.hash = target;
}

export function consumeIntent(viewId) {
  const val = store.navIntent[viewId] || null;
  delete store.navIntent[viewId];
  return val;
}
