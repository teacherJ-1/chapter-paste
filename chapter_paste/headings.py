"""Filename stem and manuscript heading detection with frontmatter and fence guards."""

from dataclasses import dataclass
import re
from typing import List, Optional, Sequence, Tuple

from .constants import MAX_HEADING_LENGTH
from .numerals import (
    CJK_NUMERAL_CHARS, normalize_title_for_match, parse_cjk_numeral, parse_roman_numeral,
)

CJK_UNIT_CHARS = "章节回話话節卷幕集篇部"
_CJK_NUM_PAT = rf"(?:\d+(?:\.\d+)?|[{CJK_NUMERAL_CHARS}]+)"

_DATE_RE = re.compile(r"^(?:\d{4}[-_.]\d{1,2}[-_.]\d{1,2}\b|\d{8}\b)")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+")
_DECIMAL_PREFIX_RE = re.compile(r"^\d+\.\d+")
_DECIMAL_FILE_RE = re.compile(r"^(\d+)\.(\d+)(?:$|\s*[-_\s:：·—–]+\s*(.*))$")
_INT_FILE_RE = re.compile(r"^(\d+)(?:$|\s*[-_.\s:：·—–]+\s*(.*))$")

_CJK_FILE_RE = re.compile(
    rf"^第\s*({_CJK_NUM_PAT})\s*([{CJK_UNIT_CHARS}])\s*(?:[-_:：·—–、.\s\u3000]+\s*)?(.*)$"
)
_CJK_HEADING_RE = re.compile(
    rf"^(?:#{{1,6}}\s*)?第\s*({_CJK_NUM_PAT})\s*([{CJK_UNIT_CHARS}])(?:$|(?:[-_:：·—–、.\s\u3000]+)\s*(.*))$"
)
_EN_ARABIC_FILE_RE = re.compile(
    r"^(chapter|ch|episode|ep|part|section|sec)\.?\s*(\d+(?:\.\d+)?)(?:$|\s*[-_:：·—–]+\s*(.*)|\s+(.*))$",
    re.IGNORECASE,
)
_EN_ROMAN_FILE_RE = re.compile(
    r"^(chapter|ch|episode|ep|part|section|sec)\.?\s+([IVXLCDM]+)(?:$|\s*[-_:：·—–]+\s*(.*)|\s+(.*))$",
    re.IGNORECASE,
)
_EN_ARABIC_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(chapter|ch|episode|ep|part|section|sec)\.?\s*(\d+(?:\.\d+)?)"
    r"(?:$|\s*([-_:：·—–])\s*(.*)|\s+(.*))$",
    re.IGNORECASE,
)
_EN_ROMAN_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(chapter|ch|episode|ep|part|section|sec)\.?\s+([IVXLCDM]+)"
    r"(?:$|\s*([-_:：·—–])\s*(.*)|\s+(.*))$",
    re.IGNORECASE,
)
_SPECIAL_FILE_RE = re.compile(
    r"^(prologue|epilogue|interlude|序章|楔子|尾声|终章|番外)(?:$|\s*[-_:：·—–\s\u3000]+\s*(.*))$",
    re.IGNORECASE,
)
_SPECIAL_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(prologue|epilogue|interlude|序章|楔子|尾声|终章|番外)"
    r"(?:$|\s*([-_:：·—–])\s*(.*)|[\s\u3000]+(.*))$",
    re.IGNORECASE,
)
_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")

_CANONICAL_UNITS = {
    "chapter": "Chapter", "ch": "Ch.", "episode": "Episode", "ep": "Ep.",
    "part": "Part", "section": "Section", "sec": "Sec.",
    "prologue": "Prologue", "epilogue": "Epilogue", "interlude": "Interlude",
}
_SPECIAL_KINDS = {
    "prologue": "prologue", "序章": "prologue", "楔子": "prologue",
    "epilogue": "epilogue", "尾声": "epilogue", "终章": "epilogue",
    "interlude": "extra", "番外": "extra",
}
_BODY_START_WORDS = {
    "of", "is", "was", "were", "are", "am", "will", "would", "can", "could", "may",
    "might", "has", "had", "have", "states", "shows", "explains", "describes",
    "begins", "ends", "opens", "closes", "takes", "makes", "tells", "follows",
    "continues", "think", "know", "see", "saw", "said", "felt", "went", "did",
    "do", "does", "don't", "didn't", "won't", "can't",
    "in", "on", "at", "to", "for", "with", "from", "that", "which", "and", "or", "but",
}


@dataclass(frozen=True)
class ParsedHeading:
    number: Optional[int]
    title: str
    unit_label: str = ""
    sub_number: Optional[str] = None
    section_kind: str = ""


def _canonical_unit(raw: str) -> str:
    return _CANONICAL_UNITS.get(raw.casefold(), raw)


def _split_decimal_num(token: str) -> Tuple[int, Optional[str]]:
    if "." in token:
        whole, frac = token.split(".", 1)
        return int(whole), frac
    return int(token), None


def _parse_cjk_number_token(token: str) -> Optional[Tuple[int, Optional[str]]]:
    if token[0].isascii() and token[0].isdigit():
        return _split_decimal_num(token)
    parsed = parse_cjk_numeral(token)
    return (parsed, None) if parsed is not None else None


def parse_filename_meta(stem: str) -> Optional[ParsedHeading]:
    """Parse structured chapter metadata from a filename stem."""
    if _DATE_RE.match(stem) or _SEMVER_RE.match(stem):
        return None
    match = _SPECIAL_FILE_RE.match(stem)
    if match:
        unit = _canonical_unit(match.group(1))
        kind = _SPECIAL_KINDS[match.group(1).casefold()]
        num = 0 if kind == "prologue" else None
        return ParsedHeading(num, (match.group(2) or "").strip(), unit, None, kind)
    match = _CJK_FILE_RE.match(stem)
    if match:
        parsed_num = _parse_cjk_number_token(match.group(1))
        if parsed_num is not None:
            return ParsedHeading(parsed_num[0], (match.group(3) or "").strip(), match.group(2), parsed_num[1])
    match = _EN_ARABIC_FILE_RE.match(stem)
    if match:
        num, sub = _split_decimal_num(match.group(2))
        title = (match.group(3) or match.group(4) or "").strip()
        return ParsedHeading(num, title, _canonical_unit(match.group(1)), sub)
    match = _EN_ROMAN_FILE_RE.match(stem)
    if match:
        num = parse_roman_numeral(match.group(2))
        if num is not None:
            title = (match.group(3) or match.group(4) or "").strip()
            return ParsedHeading(num, title, _canonical_unit(match.group(1)))
    if _DECIMAL_PREFIX_RE.match(stem):
        match = _DECIMAL_FILE_RE.match(stem)
        if match:
            return ParsedHeading(int(match.group(1)), (match.group(3) or "").strip(), "", match.group(2))
        return None
    match = _INT_FILE_RE.match(stem)
    if match:
        return ParsedHeading(int(match.group(1)), (match.group(2) or "").strip())
    return None


def _has_prose_ending(line: str, title: str) -> bool:
    if line.endswith(("。", "；", "，", ";", ",")):
        return True
    if line.endswith(".") and not line.endswith("..."):
        return True
    return "。" in title or "；" in title or ". " in title or "; " in title


def _is_english_prose(title: str, has_punct_sep: bool, require_title_case: bool = False) -> bool:
    if not title or has_punct_sep:
        return False
    first_token = title.split(None, 1)[0]
    first_word = first_token.strip(".,;:!?()[]{}\"'").casefold()
    if first_word in _BODY_START_WORDS:
        return True
    return require_title_case and bool(first_token) and first_token[0].islower()


def parse_heading_meta(line: str) -> Optional[ParsedHeading]:
    """Parse a standalone chapter heading line, rejecting prose false positives."""
    if len(line) > MAX_HEADING_LENGTH:
        return None
    is_md = line.lstrip().startswith("#")

    match = _SPECIAL_HEADING_RE.match(line)
    if match:
        raw_kw = match.group(1)
        has_punct = match.group(2) is not None
        title = (match.group(3) or match.group(4) or "").strip()
        if not is_md:
            if _has_prose_ending(line, title):
                return None
            if raw_kw.isascii():
                if _is_english_prose(title, has_punct, require_title_case=True):
                    return None
            elif title and not has_punct and (len(title) > 30 or "，" in title or "," in title):
                return None
        kind = _SPECIAL_KINDS[raw_kw.casefold()]
        num = 0 if kind == "prologue" else None
        return ParsedHeading(num, title, _canonical_unit(raw_kw), None, kind)

    match = _CJK_HEADING_RE.match(line)
    if match:
        title = (match.group(3) or "").strip()
        if not is_md and _has_prose_ending(line, title):
            return None
        parsed_num = _parse_cjk_number_token(match.group(1))
        if parsed_num is not None:
            return ParsedHeading(parsed_num[0], title, match.group(2), parsed_num[1])

    match = _EN_ARABIC_HEADING_RE.match(line)
    if match:
        has_punct = match.group(3) is not None
        title = (match.group(4) or match.group(5) or "").strip()
        if not is_md and (_has_prose_ending(line, title) or _is_english_prose(title, has_punct)):
            return None
        num, sub = _split_decimal_num(match.group(2))
        return ParsedHeading(num, title, _canonical_unit(match.group(1)), sub)

    match = _EN_ROMAN_HEADING_RE.match(line)
    if match:
        num = parse_roman_numeral(match.group(2))
        if num is None:
            return None
        has_punct = match.group(3) is not None
        title = (match.group(4) or match.group(5) or "").strip()
        single_i = match.group(2).upper() == "I"
        if not is_md and (_has_prose_ending(line, title) or _is_english_prose(title, has_punct, single_i)):
            return None
        return ParsedHeading(num, title, _canonical_unit(match.group(1)))

    return None


def _frontmatter_end_index(lines: Sequence[str]) -> int:
    if not lines or lines[0].strip() != "---":
        return 0
    for idx in range(1, len(lines)):
        stripped = lines[idx].strip()
        if stripped in ("---", "..."):
            return idx + 1
        if stripped and not stripped.startswith(("#", "-")) and ":" not in stripped and not lines[idx][0].isspace():
            return 0
    return 0


def find_heading_markers(lines: Sequence[str]) -> List[Tuple[int, ParsedHeading]]:
    """Locate chapter headings while skipping YAML frontmatter and fenced code blocks."""
    markers: List[Tuple[int, ParsedHeading]] = []
    start_index = _frontmatter_end_index(lines)
    fence_char = ""
    fence_len = 0
    for index in range(start_index, len(lines)):
        raw_line = lines[index]
        if fence_char:
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", raw_line):
                fence_char, fence_len = "", 0
            continue
        open_match = _FENCE_OPEN_RE.match(raw_line)
        if open_match:
            marker, info = open_match.group(1), open_match.group(2)
            if not (marker[0] == "`" and "`" in info):
                fence_char, fence_len = marker[0], len(marker)
                continue
        stripped = raw_line.strip()
        if not stripped or len(stripped) > MAX_HEADING_LENGTH:
            continue
        parsed = parse_heading_meta(stripped)
        if parsed is not None:
            markers.append((index, parsed))
    return markers


def titles_loosely_match(file_title: str, heading_title: str) -> bool:
    """Compare filename title and line-1 heading ignoring Windows-illegal punctuation."""
    if not file_title or not heading_title or file_title == heading_title:
        return True
    return normalize_title_for_match(file_title) == normalize_title_for_match(heading_title)
