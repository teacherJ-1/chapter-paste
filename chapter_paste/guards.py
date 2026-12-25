"""Pure Python safety guards for clipboard ownership, window locking, and input parsing."""

from typing import Callable, List, Optional, Sequence, Tuple

from .clipboard import get_clipboard_sequence_number, get_window_title, is_window_valid
from .constants import MAX_DELAY_MS, MIN_DELAY_MS, WINDOW_TITLE_MAX_DISPLAY
from .parser import QueueItem


class ClipboardOwnershipGuard:
    """Verify the system clipboard still holds what ChapterPaste last staged."""

    def __init__(self, seq_fn: Callable[[], Optional[int]] = get_clipboard_sequence_number):
        self.seq_fn = seq_fn
        self.staged = False
        self.owned_seq: Optional[int] = None

    def mark_staged(self) -> None:
        self.staged = True
        self.owned_seq = self.seq_fn()

    def mark_unstaged(self) -> None:
        self.staged = False
        self.owned_seq = None

    def check_before_advance(self) -> str:
        """Return 'ok', 'unstaged', or 'external' (clearing ownership on external copy)."""
        if not self.staged:
            return "unstaged"
        current_seq = self.seq_fn()
        if self.owned_seq is not None and current_seq is not None and current_seq != self.owned_seq:
            self.mark_unstaged()
            return "external"
        return "ok"


class WindowLockGuard:
    """Optionally restrict auto-advance to a single target Windows HWND."""

    def __init__(
        self,
        valid_fn: Callable[[Optional[int]], bool] = is_window_valid,
        title_fn: Callable[[int], str] = get_window_title,
    ):
        self.valid_fn = valid_fn
        self.title_fn = title_fn
        self.enabled = False
        self.own_hwnd: Optional[int] = None
        self.last_target_hwnd: Optional[int] = None
        self.locked_hwnd: Optional[int] = None

    def format_name(self, hwnd: int) -> str:
        title = self.title_fn(hwnd) or f"0x{hwnd:X}"
        if len(title) > WINDOW_TITLE_MAX_DISPLAY:
            return title[:WINDOW_TITLE_MAX_DISPLAY - 3] + "..."
        return title

    def observe_foreground(self, fg_hwnd: Optional[int]) -> None:
        if fg_hwnd is not None and fg_hwnd != self.own_hwnd:
            self.last_target_hwnd = fg_hwnd

    def toggle(self) -> Tuple[str, Optional[str]]:
        if self.enabled:
            self.enabled = False
            self.locked_hwnd = None
            return "off", None
        self.enabled = True
        if self.last_target_hwnd and self.valid_fn(self.last_target_hwnd):
            self.locked_hwnd = self.last_target_hwnd
            return "locked", self.format_name(self.locked_hwnd)
        self.locked_hwnd = None
        return "armed", None

    def allow_paste(self, fg_hwnd: Optional[int]) -> Tuple[bool, Optional[str], Optional[str]]:
        if not self.enabled:
            return True, None, None
        if self.locked_hwnd is not None and not self.valid_fn(self.locked_hwnd):
            self.locked_hwnd = None
        if self.locked_hwnd is None:
            if fg_hwnd is not None and fg_hwnd != self.own_hwnd:
                self.locked_hwnd = fg_hwnd
                return True, "locked", self.format_name(fg_hwnd)
            return False, None, None
        if fg_hwnd != self.locked_hwnd:
            return False, "ignored", None
        return True, None, None


def find_jump_target(queue: Sequence[QueueItem], current_idx: int, raw_text: str) -> Tuple[Optional[int], Optional[str]]:
    """Resolve a chapter jump string (integer or decimal) and cycle through duplicates."""
    raw = raw_text.strip()
    if not raw:
        return None, "invalid"
    matches: List[int] = []
    if "." in raw:
        parts = raw.split(".", 1)
        if not (parts[0].isdecimal() and parts[1].isdecimal()):
            return None, "invalid"
        normalized = f"{int(parts[0])}.{parts[1]}"
        matches = [i for i, item in enumerate(queue) if item.display_number == normalized and item.step_index == 1]
    elif raw.isdecimal():
        target = int(raw)
        matches = [i for i, item in enumerate(queue) if item.chapter == target and item.step_index == 1]
    else:
        return None, "invalid"
    if not matches:
        return None, "not_found"
    chosen = next((i for i in matches if i > current_idx), matches[0])
    return chosen, None


def parse_range_inputs(raw_start: str, raw_end: str) -> Tuple[Optional[int], Optional[int], bool]:
    """Parse optional start/end chapter inputs; returns (start, end, valid)."""
    s_text, e_text = raw_start.strip(), raw_end.strip()
    try:
        start = None if not s_text else int(s_text)
        end = None if not e_text else int(e_text)
    except ValueError:
        return None, None, False
    if (start is not None and start < 0) or (end is not None and end < 0):
        return None, None, False
    if start is not None and end is not None and start > end:
        return None, None, False
    return start, end, True


def parse_delay_input(raw_delay: str) -> Optional[int]:
    """Parse and bounds-check delay in milliseconds."""
    try:
        value = int(raw_delay.strip())
    except ValueError:
        return None
    return value if MIN_DELAY_MS <= value <= MAX_DELAY_MS else None
