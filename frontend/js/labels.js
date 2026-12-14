export const ORDER_STATUS = {
  draft: { label: 'Szkic', tone: 'neutral' },
  sent: { label: 'Wysłane', tone: 'accent' },
  received: { label: 'Przyjęte', tone: 'ok' },
  cancelled: { label: 'Anulowane', tone: 'muted' }
};

export const INVOICE_STATUS = {
  paid: { label: 'Opłacona', tone: 'ok' },
  unpaid: { label: 'Nieopłacona', tone: 'warn' },
  overdue: { label: 'Po terminie', tone: 'crit' },
  refunded: { label: 'Zwrot', tone: 'neutral' }
};

export const INVOICE_TYPE = {
  purchase: { label: 'Zakupu (FZ)', short: 'FZ', tone: 'accent' },
  sale: { label: 'Sprzedaży (FS)', short: 'FS', tone: 'ok' },
  return: { label: 'Zwrot (FK)', short: 'FK', tone: 'warn' }
};

export const PAYMENT = {
  card: { label: 'Karta', icon: 'card' },
  cash: { label: 'Gotówka', icon: 'banknote' },
  blik: { label: 'BLIK', icon: 'wallet' },
  transfer: { label: 'Przelew', icon: 'file' }
};

export const ORDER_TYPE = {
  supplier: 'Do dostawcy',
  customer: 'Od klienta'
};

export const IMPORT_KIND = {
  catalog: { label: 'Kartoteka towarów', tone: 'accent' },
  pos_sales: { label: 'Paragony POS', tone: 'ok' },
  jpk_mag: { label: 'Dokumenty JPK_MAG', tone: 'warn' }
};

export const EVENT_STATUS = {
  pending: { label: 'W kolejce', tone: 'warn' },
  done: { label: 'Przetworzone', tone: 'ok' },
  failed: { label: 'Błąd', tone: 'crit' }
};

export const REGISTER_STATUS = {
  online: { label: 'Online', tone: 'ok' },
  offline: { label: 'Offline', tone: 'muted' }
};

export const IMPORT_FIELDS = [
  { key: 'name', label: 'Nazwa', required: true },
  { key: 'sku', label: 'SKU' },
  { key: 'ean', label: 'EAN' },
  { key: 'plu', label: 'PLU' },
  { key: 'brand', label: 'Marka' },
  { key: 'manufacturer', label: 'Producent' },
  { key: 'variant_size', label: 'Wielkość' },
  { key: 'pack_size', label: 'Opak. zbiorcze' },
  { key: 'category', label: 'Kategoria' },
  { key: 'subcategory', label: 'Podkategoria' },
  { key: 'unit', label: 'Jednostka' },
  { key: 'stock_qty', label: 'Stan' },
  { key: 'min_stock', label: 'Stan min.' },
  { key: 'purchase_price', label: 'Cena zakupu' },
  { key: 'sell_price', label: 'Cena sprzedaży' },
  { key: 'vat_rate', label: 'VAT' },
  { key: 'supplier_name', label: 'Dostawca' }
];

export function statusBadge(map, key) {
  return map[key] || { label: key || '-', tone: 'neutral' };
}
