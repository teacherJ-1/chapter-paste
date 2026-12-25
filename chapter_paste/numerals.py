"""Numeral parsing, title normalization, and encoding-aware text loading."""

import re
from typing import Optional

_CJK_DIGITS = {
    "〇": 0, "零": 0,
    "一": 1, "二": 2, "两": 2, "兩": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}
_CJK_UNITS = {"十": 10, "百": 100, "千": 1000}
_CJK_WAN = {"万", "萬"}
CJK_NUMERAL_CHARS = "".join(_CJK_DIGITS) + "".join(_CJK_UNITS) + "".join(_CJK_WAN)

_ROMAN_RE = re.compile(
    r"^M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})$",
    re.IGNORECASE,
)
_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
_TITLE_NORM_RE = re.compile(r'[\s\\/:*?"<>|？：！!·—–\-_.,，。\'’‘“”`~]+')


def _parse_cjk_section(text: str) -> Optional[int]:
    if not text:
        return None
    if all(ch in _CJK_DIGITS for ch in text):
        if len(text) > 1 and any(ch in ("两", "兩") for ch in text):
            return None
        value = 0
        for ch in text:
            value = value * 10 + _CJK_DIGITS[ch]
        return value

    total = 0
    digit: Optional[int] = None
    last_unit: Optional[int] = None
    saw_zero = False
    for ch in text:
        if ch in ("零", "〇"):
            if digit is not None:
                return None
            saw_zero = True
            continue
        if ch in _CJK_DIGITS:
            if digit is not None:
                return None
            digit = _CJK_DIGITS[ch]
            continue
        unit = _CJK_UNITS.get(ch)
        if unit is None:
            return None
        if last_unit is not None and unit >= last_unit:
            return None
        if digit is None:
            if unit != 10 or (total > 0 and not saw_zero):
                return None
            factor = 1
        else:
            factor = digit
        total += factor * unit
        digit = None
        last_unit = unit
        saw_zero = False

    if digit is not None:
        if not saw_zero and last_unit is not None and last_unit >= 100:
            total += digit * (last_unit // 10)
        else:
            total += digit
    return total


def parse_cjk_numeral(text: str) -> Optional[int]:
    """Parse Chinese numerals (e.g. 一, 十二, 一百零三, 二百五, 两百零一, 〇)."""
    cleaned = text.strip()
    if not cleaned:
        return None
    if any(ch not in _CJK_DIGITS and ch not in _CJK_UNITS and ch not in _CJK_WAN for ch in cleaned):
        return None
    for wan in _CJK_WAN:
        if wan in cleaned:
            parts = cleaned.split(wan)
            if len(parts) != 2 or not parts[0]:
                return None
            high = _parse_cjk_section(parts[0])
            if high is None:
                return None
            tail = parts[1]
            if not tail:
                return high * 10000
            saw_zero = tail[0] in ("零", "〇")
            if saw_zero:
                tail = tail[1:]
            low = _parse_cjk_section(tail)
            if low is None:
                return None
            if not saw_zero and len(tail) == 1 and tail in _CJK_DIGITS:
                low *= 1000
            return high * 10000 + low
    return _parse_cjk_section(cleaned)


def parse_roman_numeral(text: str) -> Optional[int]:
    """Parse a canonical Roman numeral (I..MMMCMXCIX)."""
    cleaned = text.strip()
    if not cleaned or not _ROMAN_RE.match(cleaned):
        return None
    upper = cleaned.upper()
    total = 0
    prev = 0
    for ch in reversed(upper):
        val = _ROMAN_VALUES[ch]
        total = total - val if val < prev else total + val
        prev = val
    return total if total > 0 else None


def normalize_title_for_match(title: str) -> str:
    """Strip punctuation and Windows-illegal characters for loose title comparison."""
    return _TITLE_NORM_RE.sub("", title).casefold()


def _prefer_cp1252(raw: bytes) -> bool:
    """Return True when non-UTF-8 bytes look like ASCII-dominant CP1252 rather than GB18030."""
    try:
        raw.decode("cp1252")
    except UnicodeDecodeError:
        return False
    try:
        raw.decode("gb18030")
    except UnicodeDecodeError:
        return True

    # Smart quotes and accented Latin bytes in CP1252 can accidentally form valid
    # GBK two-byte sequences when followed by ASCII letters (0x40..0x7E). Count
    # genuine GB2312 double-high pairs (0xA1..0xFE, 0xA1..0xFE) to distinguish them.
    length = len(raw)
    if length == 0:
        return False
    ascii_count = sum(1 for b in raw if b < 0x80)
    gb_pairs = 0
    non_gb_high = 0
    idx = 0
    while idx < length:
        byte = raw[idx]
        if byte >= 0x80:
            if idx + 1 < length and 0xA1 <= byte <= 0xFE and 0xA1 <= raw[idx + 1] <= 0xFE:
                gb_pairs += 1
                idx += 2
            else:
                non_gb_high += 1
                idx += 1
        else:
            idx += 1
    if gb_pairs == 0 and non_gb_high > 0:
        return True
    return (ascii_count / length) >= 0.65 and non_gb_high > gb_pairs


def read_text_auto(path: str) -> str:
    """Read UTF-32/UTF-16 BOM, UTF-8, CP1252, or GB18030 text and remove NUL bytes."""
    with open(path, "rb") as stream:
        prefix = stream.read(4)
        raw = prefix + stream.read()
    # UTF-32-LE BOM (\xff\xfe\x00\x00) shares the UTF-16-LE prefix (\xff\xfe), so check it first.
    if prefix.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        text = raw.decode("utf-32", errors="replace")
    elif prefix.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            candidates = ("cp1252", "gb18030") if _prefer_cp1252(raw) else ("gb18030", "cp1252")
            for encoding in candidates:
                try:
                    text = raw.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                text = raw.decode("utf-8", errors="replace")
    return text.replace("\x00", "")
