const SVG_NS = 'http://www.w3.org/2000/svg';
const LATE_PROPS = new Set(['value', 'checked', 'selected']);

function append(el, kids) {
  for (const kid of kids) {
    if (kid == null || kid === false || kid === true) continue;
    if (Array.isArray(kid)) append(el, kid);
    else if (kid instanceof Node) el.appendChild(kid);
    else el.appendChild(document.createTextNode(String(kid)));
  }
}

function isProps(value) {
  return value && typeof value === 'object' && !(value instanceof Node) && !Array.isArray(value);
}

function build(el, props, kids, isSvg) {
  const late = [];
  if (props) {
    for (const [key, val] of Object.entries(props)) {
      if (val == null || val === false) continue;
      if (key.startsWith('on') && typeof val === 'function') el.addEventListener(key.slice(2).toLowerCase(), val);
      else if (key === 'class') el.setAttribute('class', Array.isArray(val) ? val.filter(Boolean).join(' ') : val);
      else if (key === 'dataset') Object.assign(el.dataset, val);
      else if (key === 'style' && typeof val === 'object') for (const [p, v] of Object.entries(val)) {
        if (p.startsWith('--') || p.includes('-')) el.style.setProperty(p, v);
        else el.style[p] = v;
      }
      else if (key === 'ref') late.push(() => val(el));
      else if (!isSvg && LATE_PROPS.has(key)) late.push(() => { el[key] = val; });
      else el.setAttribute(key, val === true ? '' : String(val));
    }
  }
  append(el, kids);
  for (const fn of late) fn();
  return el;
}

export function h(tag, props, ...kids) {
  if (!isProps(props)) { kids.unshift(props); props = null; }
  return build(document.createElement(tag), props, kids, false);
}

export function s(tag, props, ...kids) {
  if (!isProps(props)) { kids.unshift(props); props = null; }
  return build(document.createElementNS(SVG_NS, tag), props, kids, true);
}

export function mount(el, ...kids) {
  el.textContent = '';
  append(el, kids);
  return el;
}

const plnFmt = new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'PLN', minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: 'always' });
const plnWholeFmt = new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'PLN', maximumFractionDigits: 0, useGrouping: 'always' });
const numFmt = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 2, useGrouping: 'always' });
const oneFmt = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1, useGrouping: 'always' });
const WEEKDAYS = ['Nd', 'Pn', 'Wt', 'Śr', 'Cz', 'Pt', 'Sb'];

const valid = (v) => v != null && v !== '' && !Number.isNaN(Number(v));

export const fmt = {
  money: (v) => (valid(v) ? plnFmt.format(Number(v)) : '-'),
  moneyWhole: (v) => (valid(v) ? plnWholeFmt.format(Number(v)) : '-'),
  num: (v) => (valid(v) ? numFmt.format(Number(v)) : '-'),
  one: (v) => (valid(v) ? oneFmt.format(Number(v)) : '-'),
  daysLeft(v, avgDaily = null) {
    if (!valid(v)) return 'Brak ruchu';
    if (valid(avgDaily) && Number(avgDaily) <= 0) return 'Brak ruchu';
    const n = Number(v);
    if (n < 0) return 'Brak';
    if (n < 1) return '< 1 dzień';
    if (n >= 60) return '60+ dni';
    if (n <= 13) {
      const whole = Math.max(1, Math.round(n));
      return whole === 1 ? '1 dzień' : `${whole} dni`;
    }
    if (n <= 24) {
      const weeks = Math.max(2, Math.round(n / 7));
      return `${weeks} tyg.`;
    }
    if (n <= 44) return '~1 mies.';
    return '~2 mies.';
  },
  days(v) {
    return fmt.daysLeft(v);
  },
  pct: (v) => (valid(v) ? `${Math.round(Number(v))}%` : '-'),
  vat(v) {
    if (!valid(v)) return '-';
    const n = Number(v);
    return `${Math.round(n <= 1 ? n * 100 : n)}%`;
  },
  date(value) {
    const d = parseDate(value);
    if (!d) return '-';
    return `${pad(d.getDate())}.${pad(d.getMonth() + 1)}.${d.getFullYear()}`;
  },
  dateShort(value) {
    const d = parseDate(value);
    if (!d) return '-';
    return `${pad(d.getDate())}.${pad(d.getMonth() + 1)}`;
  },
  dateTime(value) {
    const d = parseDate(value);
    if (!d) return '-';
    const time = typeof value === 'string' && value.length > 10 ? ` ${pad(d.getHours())}:${pad(d.getMinutes())}` : '';
    return `${pad(d.getDate())}.${pad(d.getMonth() + 1)}${time}`;
  },
  weekday(value) {
    const d = parseDate(value);
    return d ? WEEKDAYS[d.getDay()] : '';
  },
  plural(n, one, few, many) {
    const abs = Math.abs(Math.round(Number(n) || 0));
    if (abs === 1) return one;
    const mod10 = abs % 10;
    const mod100 = abs % 100;
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
    return many;
  }
};

function pad(n) {
  return String(n).padStart(2, '0');
}

export function parseDate(value) {
  if (!value) return null;
  if (value instanceof Date) return value;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function isoDate(date = new Date()) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function addDays(days, from = new Date()) {
  const d = new Date(from);
  d.setDate(d.getDate() + days);
  return d;
}

export function fold(text) {
  return String(text ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ł/g, 'l');
}

export function round2(n) {
  return Math.round((Number(n) || 0) * 100) / 100;
}

export function toNum(value) {
  const n = Number(String(value ?? '').replace(',', '.'));
  return Number.isFinite(n) ? n : 0;
}

export function debounce(fn, ms) {
  let t;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), ms);
  };
}

let uid = 0;
export function nextId(prefix = 'id') {
  uid += 1;
  return `${prefix}-${uid}`;
}
