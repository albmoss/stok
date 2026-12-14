import math
import re
import unicodedata
from datetime import date, datetime
from difflib import SequenceMatcher

_POLISH_L = str.maketrans({"ł": "l", "Ł": "L"})
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:,[0-9]+)?")
_CURRENCY_RE = re.compile(r"(z[łl]|pln|eur|€|\$)", re.IGNORECASE)
_SCI_RE = re.compile(r"^-?\d+(?:[.,]\d+)?[eE][+-]?\d+$")


def fold(text) -> str:
    if text is None:
        return ""
    value = str(text).translate(_POLISH_L)
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return value.lower()


def tokens(text) -> list[str]:
    return _TOKEN_RE.findall(fold(text))


def slug(text) -> str:
    return re.sub(r"[^a-z0-9]+", "_", fold(text)).strip("_")


def _common_prefix(a: str, b: str) -> int:
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def plural(n: int, one: str, few: str, many: str) -> str:
    if n == 1:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def stem(token: str) -> str:
    base = re.sub(r"[aeiouy]+$", "", token)
    return re.sub(r"i?e(?=[a-z]$)", "", base)


def token_similarity(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if any(ch.isdigit() for ch in a) or any(ch.isdigit() for ch in b):
        return 0.0
    shortest = min(len(a), len(b))
    if shortest < 3:
        return 0.0
    prefix = _common_prefix(a, b)
    if prefix >= 4 or (prefix == shortest and shortest >= 3):
        return 0.75 + 0.25 * prefix / max(len(a), len(b))
    if shortest >= 4 and len(stem(a)) >= 3 and stem(a) == stem(b):
        return 0.85
    ratio = SequenceMatcher(None, a, b).ratio()
    if ratio >= 0.8:
        return ratio * 0.9
    if prefix >= 3 and shortest >= 5 and ratio >= 0.7:
        return 0.7
    return 0.0


def match_tokens(query: list[str], target_text: str) -> list[float]:
    target = [t for t in tokens(target_text) if len(t) >= 2]
    if not query or not target:
        return [0.0 for _ in query]
    return [max(token_similarity(q, t) for t in target) for q in query]


def parse_number(value) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    text = str(value).strip().replace("\xa0", " ")
    if not text:
        return None
    text = _CURRENCY_RE.sub("", text).replace(" ", "").replace("'", "")
    if _SCI_RE.match(text):
        try:
            return float(text.replace(",", "."))
        except ValueError:
            return None
    text = re.sub(r"[^0-9,.\-]", "", text)
    if not re.search(r"\d", text):
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", "") if text.count(",") > 1 else text.replace(",", ".")
    elif text.count(".") > 1:
        text = text.replace(".", "")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _group_thousands(integer: int) -> str:
    raw = f"{integer:,}"
    return raw.replace(",", " ")


def fmt_number(value: float, decimals: int = 2, trim: bool = False) -> str:
    value = float(value or 0)
    negative = value < 0
    rounded = round(abs(value), decimals)
    integer = int(rounded)
    fraction = rounded - integer
    text = _group_thousands(integer)
    if decimals > 0:
        frac_text = f"{fraction:.{decimals}f}"[2:]
        if trim:
            frac_text = frac_text.rstrip("0")
        if frac_text:
            text = f"{text},{frac_text}"
    return f"-{text}" if negative and rounded else text


def fmt_pln(value: float) -> str:
    return f"{fmt_number(value, 2)} zł"


def fmt_qty(value: float, unit: str = "szt") -> str:
    return f"{fmt_number(value, 2, trim=True)} {unit}".strip()


def fmt_days(days: float | None, lang: str = "pl") -> str:
    if days is None:
        return "brak sprzedaży" if lang == "pl" else "no sales"
    if lang == "en":
        text = f"{days:.1f}".rstrip("0").rstrip(".")
        return f"{text} day" + ("" if days == 1 else "s")
    text = fmt_number(days, 1, trim=True)
    if days != int(days):
        return f"{text} dnia"
    if int(days) == 1:
        return "1 dzień"
    return f"{text} dni"


def fmt_date(value) -> str:
    if not value:
        return ""
    if isinstance(value, (date, datetime)):
        d = value
    else:
        try:
            d = datetime.fromisoformat(str(value))
        except ValueError:
            return str(value)
    return d.strftime("%d.%m.%Y")


def no_dashes(text: str) -> str:
    text = re.sub(r"\s*[\u2014\u2013]\s*", ", ", text)
    text = re.sub(r"\s+-\s+", ", ", text)
    return text
