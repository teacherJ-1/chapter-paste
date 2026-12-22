"""Chapter filename and manuscript parsing with stable public APIs."""

from dataclasses import dataclass
import os
import re
from typing import Dict, List, Optional, Sequence, Tuple

from .constants import MAX_HEADING_LENGTH

SUPPORTED_EXTS = {".txt", ".md"}
MODE_3STEP = "3step"
MODE_2STEP = "2step"
MODE_2STEP_FULLTITLE = "2step_full"
_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_PREFIX_RE = re.compile(
    r"^(chapter|ch|episode|ep|part|section|sec)\.?\s*(\d+)\s*(?:[-_:：·—–]+\s*|\s+)?(.*)$",
    re.IGNORECASE,
)
_NUMERIC_RE = re.compile(r"^(\d+)\s*[-_.\s:：·—–]+\s*(.*)$")
_CJK_FILE_RE = re.compile(r"^第\s*(\d+)\s*[章节回話话節卷]\s*(?:[-_:：·—–]+\s*)?(.*)$")
_DATE_RE = re.compile(r"^(?:\d{4}[-_.]\d{1,2}[-_.]\d{1,2}\b|\d{8}\b)")
_PROLOGUE_RE = re.compile(r"^(?:prologue|序章|楔子)(?:$|[-_：:·—–\s])", re.IGNORECASE)
_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(?:prologue|序章|楔子)(?:[-_:：·—–\s]+(.*))?$", re.IGNORECASE
)
_CJK_HEADING_RE = re.compile(r"^(?:#{1,6}\s*)?第\s*(\d+)\s*[章节回話话節卷](?:\s*[-_:：·—–]?\s*(.*))?$")
_EN_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(chapter|ch|episode|ep|part|section|sec)\.?\s*(\d+)"
    r"(?:\s*[-_:：·—–]\s*(.*)|\s+(.*))?$", re.IGNORECASE
)
_BODY_START_WORDS = {
    "of", "is", "was", "were", "are", "will", "would", "can", "could", "may",
    "might", "has", "had", "have", "states", "shows", "explains", "describes",
    "in", "on", "at", "to", "for", "with", "from", "that", "which", "and", "or", "but",
}


class ChapterParseError(ValueError):
    """A localized-ready parser error that remains a ValueError."""

    def __init__(self, code: str, params: Optional[Dict[str, object]] = None, message: str = ""):
        self.code = code
        self.params = params or {}
        self.message = message or code
        super().__init__(self.message)


class ChapterPathNotFoundError(FileNotFoundError):
    """A localized-ready missing path error that remains a FileNotFoundError."""

    def __init__(self, code: str, params: Optional[Dict[str, object]] = None, message: str = ""):
        self.code = code
        self.params = params or {}
        self.message = message or code
        super().__init__(self.message)


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    body: str
    source_name: str = ""

    @property
    def full_title(self) -> str:
        chinese = _is_cjk_chapter(self.title, self.source_name)
        if self.number == 0:
            default = "序章" if chinese else "Prologue"
            if not self.title or self.title.casefold() in {"序章", "楔子", "prologue"}:
                return default
            return f"{default} {self.title}" if chinese else f"{default}: {self.title}"
        default = f"第{self.number}章" if chinese else f"Chapter {self.number}"
        if not self.title or self.title == default or self.title.casefold() == f"chapter {self.number}".casefold():
            return default
        return f"{default} {self.title}" if chinese else f"{default}: {self.title}"


@dataclass(frozen=True)
class QueueItem:
    chapter: int
    title: str
    step_label: str
    step_index: int
    step_total: int
    value: str
    step_key: str = ""
    char_count: int = 0


def _is_cjk_chapter(title: str, source_name: str) -> bool:
    return bool(_CJK_RE.search((title or "") + (source_name or "")))


def _trim_chapter_body(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    start = next((index for index, line in enumerate(lines) if line.strip()), len(lines))
    end = next((index for index in range(len(lines) - 1, start - 1, -1) if lines[index].strip()), start - 1)
    return "\n".join(lines[start:end + 1]) if start <= end else ""


def _default_chapter_title(number: int, source_hint: str) -> str:
    if number == 0:
        return "序章" if _CJK_RE.search(source_hint) else "Prologue"
    return f"第{number}章" if _CJK_RE.search(source_hint) else f"Chapter {number}"


def read_text_auto(path: str) -> str:
    """Read UTF-16 BOM, UTF-8, or GB18030 text and remove NUL bytes."""
    with open(path, "rb") as stream:
        prefix = stream.read(4)
        raw = prefix + stream.read()
    if prefix.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    else:
        for encoding in ("utf-8-sig", "gb18030"):
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            text = raw.decode("utf-8", errors="replace")
    return text.replace("\x00", "")


def _parse_filename_stem(stem: str) -> Optional[Tuple[int, str]]:
    if _DATE_RE.match(stem):
        return None
    if _PROLOGUE_RE.match(stem):
        match = re.match(r"^(?:prologue|序章|楔子)(?:\s*[-_：:·—–]\s*|\s+)?(.*)$", stem, re.IGNORECASE)
        return 0, (match.group(1) or "").strip()
    match = _CJK_FILE_RE.match(stem)
    if match:
        return int(match.group(1)), (match.group(2) or "").strip()
    match = _PREFIX_RE.match(stem)
    if match:
        return int(match.group(2)), (match.group(3) or "").strip()
    match = _NUMERIC_RE.match(stem)
    if match and not _DATE_RE.match(stem):
        return int(match.group(1)), (match.group(2) or "").strip()
    if stem.isdecimal():
        return int(stem), ""
    return None


def parse_chapter_filename(filename: str) -> Optional[Tuple[int, str]]:
    """Parse `(chapter_number, title)` from supported chapter filenames."""
    stem, ext = os.path.splitext(os.path.basename(filename))
    if ext.lower() not in SUPPORTED_EXTS:
        return None
    return _parse_filename_stem(stem.strip())


def _parse_heading(line: str) -> Optional[Tuple[int, str]]:
    if len(line) > MAX_HEADING_LENGTH:
        return None
    match = _HEADING_RE.match(line)
    if match:
        return 0, (match.group(1) or "").strip()
    match = _CJK_HEADING_RE.match(line)
    if match and line.endswith(("。", "！", "？", ".", "!", "?")) and not line.startswith("#"):
        return None
    if match:
        return int(match.group(1)), (match.group(2) or "").strip()
    match = _EN_HEADING_RE.match(line)
    if not match:
        return None
    title = (match.group(3) or match.group(4) or "").strip()
    if not line.lstrip().startswith("#") and match.group(3) is None and match.group(4):
        first = match.group(4).split(None, 1)[0].strip(".,;:!?()[]{}\"'").casefold()
        if first in _BODY_START_WORDS or line.rstrip().endswith((".", "?", "!")):
            return None
    return int(match.group(2)), title


def _heading_markers(lines: Sequence[str]) -> List[Tuple[int, int, str]]:
    markers: List[Tuple[int, int, str]] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or len(stripped) > MAX_HEADING_LENGTH:
            continue
        parsed = _parse_heading(stripped)
        if parsed is not None:
            markers.append((index, parsed[0], parsed[1]))
    return markers


def load_chapters_from_dir(directory: str) -> List[Chapter]:
    """Load every chapter file, preserving files that share a chapter number."""
    if not os.path.isdir(directory):
        raise ChapterPathNotFoundError("err_dir_not_found", {"path": directory}, f"Directory not found: {directory}")
    chapters: List[Chapter] = []
    for entry in os.listdir(directory):
        full_path = os.path.join(directory, entry)
        if not os.path.isfile(full_path):
            continue
        parsed = parse_chapter_filename(entry)
        if parsed is None:
            continue
        number, title = parsed
        body = _trim_chapter_body(read_text_auto(full_path))
        first, _, rest = body.partition("\n")
        heading = _parse_heading(first.strip())
        if heading and heading[0] == number and (not title or heading[1] in ("", title)):
            title = title or heading[1]
            body = _trim_chapter_body(rest)
        if not body.strip():
            continue
        title = title or _default_chapter_title(number, entry + body[:40])
        chapters.append(Chapter(number, title, body, entry))
    chapters.sort(key=lambda chapter: (chapter.number, chapter.source_name.casefold()))
    if not chapters:
        raise ChapterParseError("err_no_chapter_files", {"path": directory}, "No chapter files found in directory.")
    return chapters


def load_chapters_from_file(filepath: str) -> List[Chapter]:
    """Split a merged manuscript at standalone chapter headings."""
    if not os.path.isfile(filepath):
        raise ChapterPathNotFoundError("err_file_not_found", {"path": filepath}, f"File not found: {filepath}")
    content = read_text_auto(filepath).replace("\r\n", "\n").replace("\r", "\n")
    lines = content.split("\n")
    markers = _heading_markers(lines)
    if not markers:
        raise ChapterParseError("err_no_headings", {"path": filepath}, "No chapter headings detected.")
    chapters: List[Chapter] = []
    base = os.path.basename(filepath)
    for marker_index, (line_index, number, title) in enumerate(markers):
        end = markers[marker_index + 1][0] if marker_index + 1 < len(markers) else len(lines)
        body = _trim_chapter_body("\n".join(lines[line_index + 1:end]))
        if not body.strip():
            continue
        chapters.append(Chapter(number, title or _default_chapter_title(number, lines[line_index]), body, base))
    if not chapters:
        raise ChapterParseError("err_empty_bodies", {"path": filepath}, "Chapter headings were detected, but all bodies are empty.")
    return chapters


def load_chapters(source_path: str) -> List[Chapter]:
    """Load chapters from a directory or merged manuscript file."""
    if os.path.isdir(source_path):
        return load_chapters_from_dir(source_path)
    if os.path.isfile(source_path):
        return load_chapters_from_file(source_path)
    raise ChapterPathNotFoundError("err_path_not_found", {"path": source_path}, f"Path not found: {source_path}")


def build_queue(
    chapters: List[Chapter], start_ch: Optional[int] = None, end_ch: Optional[int] = None,
    mode: str = MODE_3STEP,
) -> List[QueueItem]:
    """Build a paste queue for the selected range and mode."""
    if mode not in (MODE_3STEP, MODE_2STEP, MODE_2STEP_FULLTITLE):
        raise ChapterParseError("err_unsupported_mode", {"mode": mode}, f"Unsupported paste mode: {mode}")
    filtered = [chapter for chapter in chapters if (start_ch is None or chapter.number >= start_ch) and (end_ch is None or chapter.number <= end_ch)]
    if not filtered:
        raise ChapterParseError("err_no_range_match", {"start": start_ch, "end": end_ch}, "No chapters match the selected chapter range.")
    queue: List[QueueItem] = []
    for chapter in filtered:
        if mode == MODE_3STEP:
            values = (("step_num", str(chapter.number)), ("step_title", chapter.title), ("step_body", chapter.body))
        elif mode == MODE_2STEP:
            values = (("step_title", chapter.title), ("step_body", chapter.body))
        else:
            values = (("step_full", chapter.full_title), ("step_body", chapter.body))
        total = len(values)
        labels = {"step_num": "章号", "step_title": "标题", "step_full": "完整章名", "step_body": "正文"}
        for step_index, (key, value) in enumerate(values, 1):
            queue.append(QueueItem(chapter.number, chapter.title, labels[key], step_index, total, value, key, count_non_whitespace(value)))
    return queue


def count_non_whitespace(text: str) -> int:
    """Count Unicode characters other than whitespace."""
    return len(re.sub(r"\s+", "", text))
