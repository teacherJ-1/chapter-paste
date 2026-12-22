"""Atomic, per-source persistence for queue progress and UI preferences."""

import hashlib
import json
import os
import tempfile
from typing import Any, Dict, Optional, Sequence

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


class ProgressStore:
    """Read and write preferences with atomic replacement and merge-on-save."""

    def __init__(self, state_file: Optional[str] = None):
        self.state_file = state_file or default_state_file()
        self._data: Dict[str, Any] = self._load_all()

    def _defaults(self) -> Dict[str, Any]:
        return {"last_source": "", "last_mode": "3step", "last_lang": DEFAULT_LANG, "last_theme": DEFAULT_THEME, "books": {}}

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
            os.replace(temp_path, self.state_file)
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

    def save_preferences(self, lang: Optional[str] = None, theme: Optional[str] = None) -> None:
        changes = {}
        if lang in (LANG_EN, LANG_ZH):
            changes["last_lang"] = lang
        if theme in (THEME_LIGHT, THEME_DARK):
            changes["last_theme"] = theme
        self._flush(**changes)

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
        if queue is None or type(chapter) is not int or type(step) is not int:
            return index if valid else 0
        if valid and (queue[index].chapter, queue[index].step_index) == (chapter, step):
            return index
        first = None
        for candidate in range(limit):
            item = queue[candidate]
            if item.chapter == chapter:
                if item.step_index == step:
                    return candidate
                if first is None and item.step_index == 1:
                    first = candidate
        return first or 0

    def save(
        self, source_path: str, mode: str, idx: int, chapter: int, start_ch: Optional[int] = None,
        end_ch: Optional[int] = None, step_index: int = 1,
    ) -> None:
        key = _source_key(source_path, mode, start_ch, end_ch)
        entry = {"idx": idx, "chapter": chapter, "mode": mode, "step_index": step_index}
        self._flush({key: entry}, last_source=os.path.abspath(source_path), last_mode=mode)
