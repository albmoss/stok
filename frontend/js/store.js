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

export function activeShop() {
  return store.shops.find((s) => s.id === store.activeShopId) || store.shops[0] || null;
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
