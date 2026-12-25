"""Atomic, per-source persistence for queue progress and UI preferences."""

import hashlib
import json
import os
import tempfile
import time
from typing import Any, Dict, Optional, Sequence

from .constants import STATE_REPLACE_RETRIES, STATE_REPLACE_RETRY_DELAY_SEC
from .i18n import DEFAULT_LANG, DEFAULT_THEME, LANG_EN, LANG_ZH, THEME_DARK, THEME_LIGHT


def default_state_file() -> str:
    """Return a user-local state path for the current operating system."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ChapterPaste", "state.json")
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "chapter-paste", "state.json")


def _source_key(source_path: str, mode: str, start_ch: Optional[int] = None, end_ch: Optional[int] = None) -> str:
    norm = os.path.normcase(os.path.abspath(source_path))
    value = f"{norm}|{mode}" if start_ch is None and end_ch is None else f"{norm}|{mode}|{start_ch}|{end_ch}"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def _replace_with_retry(src: str, dst: str) -> None:
    """Replace dst atomically, retrying transient Windows sharing/AV locks."""
    for attempt in range(STATE_REPLACE_RETRIES):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt + 1 >= STATE_REPLACE_RETRIES:
                raise
            time.sleep(STATE_REPLACE_RETRY_DELAY_SEC * (attempt + 1))


class ProgressStore:
    """Read and write preferences with atomic replacement and merge-on-save."""

    def __init__(self, state_file: Optional[str] = None):
        self.state_file = state_file or default_state_file()
        self._data: Dict[str, Any] = self._load_all()

    def _defaults(self) -> Dict[str, Any]:
        return {
            "last_source": "", "last_mode": "3step",
            "last_lang": DEFAULT_LANG, "last_theme": DEFAULT_THEME, "books": {},
        }

    def _load_all(self) -> Dict[str, Any]:
        data = self._defaults()
        try:
            with open(self.state_file, "r", encoding="utf-8") as stream:
                loaded = json.load(stream)
        except (OSError, ValueError, TypeError):
            return data
        if not isinstance(loaded, dict):
            return data
        if isinstance(loaded.get("last_source"), str):
            data["last_source"] = loaded["last_source"]
        if loaded.get("last_mode") in ("3step", "2step", "2step_full"):
            data["last_mode"] = loaded["last_mode"]
        if loaded.get("last_lang") in (LANG_EN, LANG_ZH):
            data["last_lang"] = loaded["last_lang"]
        if loaded.get("last_theme") in (THEME_LIGHT, THEME_DARK):
            data["last_theme"] = loaded["last_theme"]
        books = loaded.get("books")
        if isinstance(books, dict):
            data["books"] = {key: value for key, value in books.items() if isinstance(key, str) and isinstance(value, dict)}
        return data

    def _flush(self, book=None, **preferences) -> None:
        parent = os.path.dirname(os.path.abspath(self.state_file))
        os.makedirs(parent, exist_ok=True)
        existing = self._load_all()
        existing.update(preferences)
        if book:
            existing["books"].update(book)
        temp_path = ""
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=parent, prefix=".state_", suffix=".tmp", delete=False) as stream:
                temp_path = stream.name
                json.dump(existing, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            _replace_with_retry(temp_path, self.state_file)
            self._data = existing
        except Exception:
            if temp_path:
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
            raise

    @property
    def last_source(self) -> str:
        return self._data["last_source"]

    @property
    def last_mode(self) -> str:
        return self._data["last_mode"]

    @property
    def last_lang(self) -> str:
        return self._data["last_lang"]

    @property
    def last_theme(self) -> str:
        return self._data["last_theme"]

    def save_preferences(self, lang: Optional[str] = None, theme: Optional[str] = None, mode: Optional[str] = None) -> None:
        changes: Dict[str, Any] = {}
        if lang in (LANG_EN, LANG_ZH):
            changes["last_lang"] = lang
        if theme in (THEME_LIGHT, THEME_DARK):
            changes["last_theme"] = theme
        if mode in ("3step", "2step", "2step_full"):
            changes["last_mode"] = mode
        if changes:
            self._flush(**changes)

    def has_entry(self, source_path: str, mode: str, start_ch: Optional[int] = None, end_ch: Optional[int] = None) -> bool:
        entry = self._data["books"].get(_source_key(source_path, mode, start_ch, end_ch))
        return isinstance(entry, dict) and type(entry.get("idx")) is int

    def is_done(self, source_path: str, mode: str, start_ch: Optional[int] = None, end_ch: Optional[int] = None) -> bool:
        entry = self._data["books"].get(_source_key(source_path, mode, start_ch, end_ch))
        return isinstance(entry, dict) and entry.get("done") is True

    def get_index(
        self, source_path: str, mode: str, queue_len: int, start_ch: Optional[int] = None,
        end_ch: Optional[int] = None, queue: Optional[Sequence[Any]] = None,
    ) -> int:
        entry = self._data["books"].get(_source_key(source_path, mode, start_ch, end_ch))
        if not isinstance(entry, dict):
            return 0
        index = entry.get("idx")
        if type(index) is not int:
            return 0
        limit = queue_len if queue is None else min(queue_len, len(queue))
        valid = 0 <= index < limit
        chapter, step = entry.get("chapter"), entry.get("step_index")
        saved_title = entry.get("title") if isinstance(entry.get("title"), str) else None
        if queue is None or type(chapter) is not int or type(step) is not int:
            return index if valid else 0
        if valid and (queue[index].chapter, queue[index].step_index) == (chapter, step):
            if saved_title is None or queue[index].title == saved_title:
                return index

        # Prefer exact (chapter, step, title) match so multi-volume duplicate chapter
        # numbers align to the same volume after earlier chapters are inserted/removed.
        exact_title_step: Optional[int] = None
        exact_title_first: Optional[int] = None
        ch_step: Optional[int] = None
        ch_first: Optional[int] = None
        best_dist = float("inf")
        for candidate in range(limit):
            item = queue[candidate]
            if item.chapter != chapter:
                continue
            dist = abs(candidate - index)
            if saved_title is not None and item.title == saved_title:
                if item.step_index == step:
                    if exact_title_step is None or dist < abs(exact_title_step - index):
                        exact_title_step = candidate
                elif item.step_index == 1 and exact_title_first is None:
                    exact_title_first = candidate
            if item.step_index == step and dist < best_dist:
                best_dist = dist
                ch_step = candidate
            if ch_first is None and item.step_index == 1:
                ch_first = candidate

        for resolved in (exact_title_step, exact_title_first, ch_step, ch_first):
            if resolved is not None:
                return resolved
        return 0

    def save(
        self, source_path: str, mode: str, idx: int, chapter: int, start_ch: Optional[int] = None,
        end_ch: Optional[int] = None, step_index: int = 1, done: bool = False, title: Optional[str] = None,
    ) -> None:
        key = _source_key(source_path, mode, start_ch, end_ch)
        entry: Dict[str, Any] = {
            "idx": idx, "chapter": chapter, "mode": mode, "step_index": step_index, "done": bool(done),
        }
        if title is not None:
            entry["title"] = title
        self._flush({key: entry}, last_source=os.path.abspath(source_path), last_mode=mode)
