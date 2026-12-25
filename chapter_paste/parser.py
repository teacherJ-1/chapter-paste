"""Chapter models, directory/file loading, and paste queue construction."""

from dataclasses import dataclass
import os
import re
from typing import Dict, List, Optional, Tuple

from .headings import (
    CJK_UNIT_CHARS, ParsedHeading, find_heading_markers,
    parse_filename_meta, parse_heading_meta, titles_loosely_match,
)
from .numerals import read_text_auto

SUPPORTED_EXTS = {".txt", ".md"}
MODE_3STEP = "3step"
MODE_2STEP = "2step"
MODE_2STEP_FULLTITLE = "2step_full"
_CJK_RE = re.compile(r"[\u3400-\u9fff]")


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
    unit_label: str = ""
    sub_number: Optional[str] = None
    is_special: bool = False

    @property
    def display_number(self) -> str:
        return f"{self.number}.{self.sub_number}" if self.sub_number is not None else str(self.number)

    @property
    def full_title(self) -> str:
        chinese = _is_cjk_chapter(self.unit_label + self.title, self.source_name)
        if self.is_special:
            label = self.unit_label or ("序章" if chinese else "Prologue")
            if not self.title or self.title.casefold() == label.casefold():
                return label
            return f"{label} {self.title}" if chinese else f"{label}: {self.title}"
        if self.number == 0:
            default = self.unit_label or ("序章" if chinese else "Prologue")
            if not self.title or self.title.casefold() in {"序章", "楔子", "prologue"}:
                return default
            return f"{default} {self.title}" if chinese else f"{default}: {self.title}"
        num_str = self.display_number
        if self.unit_label:
            default = f"第{num_str}{self.unit_label}" if self.unit_label in CJK_UNIT_CHARS else f"{self.unit_label} {num_str}"
        else:
            default = f"第{num_str}章" if chinese else f"Chapter {num_str}"
        if not self.title or self.title.casefold() == default.casefold():
            return default
        if not self.unit_label and self.title.casefold() == f"chapter {num_str}".casefold():
            return default
        return f"{default} {self.title}" if chinese else f"{default}: {self.title}"


@dataclass(frozen=True)
class QueueItem:
    chapter: int
    title: str
    step_index: int
    step_total: int
    value: str
    step_key: str = ""
    char_count: int = 0
    display_number: str = ""


def _is_cjk_chapter(title: str, source_name: str) -> bool:
    return bool(_CJK_RE.search((title or "") + (source_name or "")))


def _sub_sort_key(sub_number: Optional[str]) -> Tuple[int, float, str]:
    if sub_number is None:
        return (0, 0.0, "")
    return (1, float(f"0.{sub_number}"), sub_number)


def _trim_chapter_body(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    start = next((index for index, line in enumerate(lines) if line.strip()), len(lines))
    end = next((index for index in range(len(lines) - 1, start - 1, -1) if lines[index].strip()), start - 1)
    return "\n".join(lines[start:end + 1]) if start <= end else ""


def _default_chapter_title(
    number: int, source_hint: str, unit_label: str = "",
    sub_number: Optional[str] = None, is_special: bool = False,
) -> str:
    if is_special and unit_label:
        return unit_label
    if number == 0:
        return unit_label or ("序章" if _CJK_RE.search(source_hint) else "Prologue")
    num_str = f"{number}.{sub_number}" if sub_number is not None else str(number)
    if unit_label:
        return f"第{num_str}{unit_label}" if unit_label in CJK_UNIT_CHARS else f"{unit_label} {num_str}"
    return f"第{num_str}章" if _CJK_RE.search(source_hint) else f"Chapter {num_str}"


def parse_chapter_filename(filename: str) -> Optional[Tuple[int, str]]:
    """Parse `(chapter_number, title)` from supported chapter filenames."""
    stem, ext = os.path.splitext(os.path.basename(filename))
    if ext.lower() not in SUPPORTED_EXTS:
        return None
    meta = parse_filename_meta(stem.strip())
    if meta is None:
        return None
    return (meta.number if meta.number is not None else 0), meta.title


def load_chapters_from_dir(directory: str) -> List[Chapter]:
    """Load every chapter file, preserving files that share a chapter number."""
    if not os.path.isdir(directory):
        raise ChapterPathNotFoundError("err_dir_not_found", {"path": directory}, f"Directory not found: {directory}")
    pending: List[Tuple[ParsedHeading, str, str]] = []
    for entry in os.listdir(directory):
        full_path = os.path.join(directory, entry)
        if not os.path.isfile(full_path):
            continue
        stem, ext = os.path.splitext(entry)
        if ext.lower() not in SUPPORTED_EXTS:
            continue
        meta = parse_filename_meta(stem.strip())
        if meta is None:
            continue
        body = _trim_chapter_body(read_text_auto(full_path))
        first, _, rest = body.partition("\n")
        heading = parse_heading_meta(first.strip())
        title, unit_label = meta.title, meta.unit_label
        if heading is not None:
            same_identity = (
                (meta.section_kind and heading.section_kind == meta.section_kind)
                or (meta.number is not None and heading.number == meta.number and heading.sub_number == meta.sub_number)
            )
            if same_identity and titles_loosely_match(title, heading.title):
                if heading.title:
                    title = heading.title
                if not unit_label and heading.unit_label:
                    unit_label = heading.unit_label
                body = _trim_chapter_body(rest)
        if not body.strip():
            continue
        pending.append((ParsedHeading(meta.number, title, unit_label, meta.sub_number, meta.section_kind), body, entry))

    if not pending:
        raise ChapterParseError("err_no_chapter_files", {"path": directory}, "No chapter files found in directory.")

    max_num = max((meta.number for meta, _, _ in pending if meta.number is not None and meta.number > 0), default=0)

    def _dir_sort_key(item: Tuple[ParsedHeading, str, str]) -> Tuple[int, int, Tuple[int, float, str], str]:
        meta, _, entry = item
        if meta.section_kind == "prologue":
            return (0, 0, (0, 0.0, ""), entry.casefold())
        if meta.section_kind == "epilogue":
            return (2, 0, (0, 0.0, ""), entry.casefold())
        if meta.section_kind == "extra":
            return (3, 0, (0, 0.0, ""), entry.casefold())
        return (1, meta.number or 0, _sub_sort_key(meta.sub_number), entry.casefold())

    pending.sort(key=_dir_sort_key)
    chapters: List[Chapter] = []
    trailing_num = max_num
    for meta, body, entry in pending:
        is_special = bool(meta.section_kind)
        if meta.number is not None:
            number = meta.number
        else:
            trailing_num += 1
            number = trailing_num
        title = meta.title or _default_chapter_title(number, entry + body[:40], meta.unit_label, meta.sub_number, is_special)
        chapters.append(Chapter(number, title, body, entry, meta.unit_label, meta.sub_number, is_special))
    return chapters


def load_chapters_from_file(filepath: str) -> List[Chapter]:
    """Split a merged manuscript at standalone chapter headings."""
    if not os.path.isfile(filepath):
        raise ChapterPathNotFoundError("err_file_not_found", {"path": filepath}, f"File not found: {filepath}")
    content = read_text_auto(filepath).replace("\r\n", "\n").replace("\r", "\n")
    lines = content.split("\n")
    markers = find_heading_markers(lines)
    if not markers:
        raise ChapterParseError("err_no_headings", {"path": filepath}, "No chapter headings detected.")
    chapters: List[Chapter] = []
    base = os.path.basename(filepath)
    last_number = 0
    for marker_index, (line_index, meta) in enumerate(markers):
        end = markers[marker_index + 1][0] if marker_index + 1 < len(markers) else len(lines)
        body = _trim_chapter_body("\n".join(lines[line_index + 1:end]))
        if not body.strip():
            continue
        is_special = bool(meta.section_kind)
        if meta.number is not None:
            number = meta.number
            if number > 0:
                last_number = number
        elif meta.section_kind == "extra" and marker_index + 1 < len(markers):
            number = last_number
        else:
            last_number += 1
            number = last_number
        title = meta.title or _default_chapter_title(number, lines[line_index], meta.unit_label, meta.sub_number, is_special)
        chapters.append(Chapter(number, title, body, base, meta.unit_label, meta.sub_number, is_special))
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
    filtered = [
        chapter for chapter in chapters
        if (start_ch is None or chapter.number >= start_ch) and (end_ch is None or chapter.number <= end_ch)
    ]
    if not filtered:
        raise ChapterParseError("err_no_range_match", {"start": start_ch, "end": end_ch}, "No chapters match the selected chapter range.")
    queue: List[QueueItem] = []
    for chapter in filtered:
        if mode == MODE_3STEP:
            values = (("step_num", chapter.display_number), ("step_title", chapter.title), ("step_body", chapter.body))
        elif mode == MODE_2STEP:
            values = (("step_title", chapter.title), ("step_body", chapter.body))
        else:
            values = (("step_full", chapter.full_title), ("step_body", chapter.body))
        total = len(values)
        for step_index, (key, value) in enumerate(values, 1):
            queue.append(
                QueueItem(
                    chapter.number, chapter.title, step_index, total, value,
                    key, count_non_whitespace(value), chapter.display_number,
                )
            )
    return queue


def count_non_whitespace(text: str) -> int:
    """Count Unicode characters other than whitespace."""
    return len(re.sub(r"\s+", "", text))
