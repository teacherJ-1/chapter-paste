"""Tkinter floating interface and application lifecycle."""

import os
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Dict, List, Optional

from . import cli
from .clipboard import IS_WINDOWS, get_foreground_window, set_clipboard_text
from .constants import (
    ASYNC_CLIPBOARD_RETRIES, ASYNC_CLIPBOARD_RETRY_MS, DEFAULT_DELAY_MS,
    MAX_DELAY_MS, MIN_DELAY_MS, POLL_INTERVAL_MS,
)
from .guards import (
    ClipboardOwnershipGuard, WindowLockGuard, find_jump_target,
    parse_delay_input, parse_range_inputs,
)
from .hotkeys import AutoAdvanceController
from .i18n import LANG_EN, LANG_ZH, THEME_DARK, THEME_LIGHT, THEMES, tr
from .parser import Chapter, QueueItem, build_queue, load_chapters
from .state import ProgressStore
from .ui import WindowView, build_ui, create_root_window, finalize_window

ALL_MODES = cli.ALL_MODES


class ChapterPasteApp(WindowView):
    """Manage window state, source selection, queue navigation, and clipboard."""

    ALL_MODES = ALL_MODES

    def __init__(
        self, source_path: Optional[str] = None, start_ch: Optional[int] = None,
        end_ch: Optional[int] = None, mode: Optional[str] = None,
        delay_ms: int = DEFAULT_DELAY_MS, state_file: Optional[str] = None,
        lang: Optional[str] = None, theme: Optional[str] = None,
    ):
        self.store = ProgressStore(state_file)
        self.lang = lang if lang in (LANG_EN, LANG_ZH) else self.store.last_lang
        self.is_windows = IS_WINDOWS
        self.theme_name = theme if theme in (THEME_LIGHT, THEME_DARK) else self.store.last_theme
        self.source_path = ""
        self._done = False
        self.clipboard_guard = ClipboardOwnershipGuard()
        self.window_lock = WindowLockGuard()
        self.start_ch, self.end_ch = start_ch, end_ch
        self.mode = mode if mode in ALL_MODES else self.store.last_mode
        if self.mode not in ALL_MODES:
            self.mode = "3step"
        self.delay_ms = max(MIN_DELAY_MS, min(MAX_DELAY_MS, int(delay_ms)))
        self.chapters: List[Chapter] = []
        self.queue: List[QueueItem] = []
        self.idx = 0
        self._last_status_key, self._last_status_color_key = "status_ready", "green"
        self._last_status_params: Dict[str, object] = {}
        self._poll_after_id = self._advance_after_id = None
        self._clipboard_retry_id = self._flash_after_id = None
        self._closing = self._modal_open = False

        self.root = create_root_window(self._on_close)
        self.auto_paste_var = tk.BooleanVar(value=True)
        self.topmost_var = tk.BooleanVar(value=True)
        self.mode_var = tk.StringVar(value=self._mode_label(self.mode))
        self.hotkeys = AutoAdvanceController()
        self.hotkeys.set_delay_ms(self.delay_ms)
        build_ui(self)
        self._sync_filter_entries()
        self._apply_theme()
        self._refresh_texts()
        finalize_window(self)

        # Startup auto-load never overwrites the existing system clipboard.
        if source_path is not None:
            self.load_source(source_path, silent_error=False, copy_to_clipboard=False)
        elif self.store.last_source:
            self.load_source(self.store.last_source, silent_error=True, copy_to_clipboard=False)
        if IS_WINDOWS:
            self._poll_after_id = self.root.after(POLL_INTERVAL_MS, self._poll_keys)

    @property
    def palette(self):
        return THEMES[self.theme_name]

    def _mode_label(self, mode: str) -> str:
        keys = {"3step": "mode_3step", "2step": "mode_2step", "2step_full": "mode_2step_full"}
        return tr(self.lang, keys[mode])

    def _label_to_mode(self, label: str) -> str:
        return next((mode for mode in ALL_MODES if self._mode_label(mode) == label), self.mode)

    def _cancel_after(self, attr: str) -> None:
        callback_id = getattr(self, attr)
        if callback_id is not None:
            try:
                self.root.after_cancel(callback_id)
            except tk.TclError:
                pass
            setattr(self, attr, None)

    def _save_preferences(self, **values) -> None:
        try:
            self.store.save_preferences(**values)
        except OSError:
            self._set_status("status_save_failed", "red")

    def _toggle_lang(self) -> None:
        self.lang = LANG_ZH if self.lang == LANG_EN else LANG_EN
        self._save_preferences(lang=self.lang)
        self._apply_theme()
        self._refresh_texts()

    def _toggle_theme(self) -> None:
        self.theme_name = THEME_DARK if self.theme_name == THEME_LIGHT else THEME_LIGHT
        self._save_preferences(theme=self.theme_name)
        self._clear_status_flash()
        self._apply_theme()
        self._refresh_texts()

    def _toggle_topmost(self) -> None:
        self.root.attributes("-topmost", bool(self.topmost_var.get()))

    def _toggle_window_lock(self) -> None:
        if not self.is_windows:
            return
        state, title = self.window_lock.toggle()
        self._update_lock_button()
        if state == "off":
            self._set_status("status_window_lock_off", "muted")
        elif state == "locked":
            self._set_status("status_window_locked", "green", title=title)
        else:
            self._set_status("status_window_lock_armed", "gold")

    def _cancel_pending_advance(self) -> None:
        self._cancel_after("_clipboard_retry_id")
        self._cancel_after("_advance_after_id")
        self.hotkeys.reset()
        self.hotkeys.poll(False, False)

    def _on_mode_menu_open(self) -> None:
        self._cancel_pending_advance()
        self._modal_open = True

    def _on_mode_menu_close(self) -> None:
        self._modal_open = False
        if not self._closing:
            self._cancel_pending_advance()

    def _on_auto_toggle(self) -> None:
        self._cancel_pending_advance()
        enabled = bool(self.auto_paste_var.get())
        self._set_status("status_auto_on" if enabled else "status_auto_off", "green" if enabled else "gold")

    def _show_done_state(self, flash: bool = False) -> None:
        self.clipboard_guard.mark_unstaged()
        self._render_current_item_view()
        self._set_status("status_done", "gold")
        if flash:
            self._flash_status()

    def _on_mode_changed(self, selected_label: str) -> None:
        self._modal_open = False
        new_mode = self._label_to_mode(selected_label)
        if new_mode == self.mode:
            return
        self._cancel_pending_advance()
        if self.chapters:
            try:
                queue = build_queue(self.chapters, self.start_ch, self.end_ch, new_mode)
            except ValueError as exc:
                self.mode_var.set(self._mode_label(self.mode))
                self._show_error("err_range_title", self._error_text(exc))
                return
            if self.store.has_entry(self.source_path, new_mode, self.start_ch, self.end_ch):
                new_idx = self.store.get_index(self.source_path, new_mode, len(queue), self.start_ch, self.end_ch, queue)
                done = self.store.is_done(self.source_path, new_mode, self.start_ch, self.end_ch) and new_idx == len(queue) - 1
            else:
                ordinal = self.idx // self.queue[self.idx].step_total if self.queue and 0 <= self.idx < len(self.queue) else 0
                new_idx, done = min(ordinal * queue[0].step_total, len(queue) - 1), False
            self.queue, self.idx, self._done = queue, new_idx, done
        self.mode = new_mode
        self.mode_var.set(self._mode_label(new_mode))
        self._save_preferences(mode=new_mode)
        if self.queue:
            if self._done:
                self._show_done_state()
            else:
                self._stage_current_item(save_progress=False)

    def pick_directory(self) -> None:
        initial = self.source_path if os.path.isdir(self.source_path) else None
        chosen = self._dialog(filedialog.askdirectory, title=tr(self.lang, "dialog_dir_title"), initialdir=initial)
        if chosen:
            self._load(chosen, None, None, False, copy_to_clipboard=True)

    def pick_file(self) -> None:
        chosen = self._dialog(
            filedialog.askopenfilename, title=tr(self.lang, "dialog_file_title"),
            filetypes=[(tr(self.lang, "dialog_filetype_text"), "*.txt *.md"), (tr(self.lang, "dialog_filetype_all"), "*.*")],
        )
        if chosen:
            self._load(chosen, None, None, False, copy_to_clipboard=True)

    def load_source(self, path: str, silent_error: bool = False, copy_to_clipboard: bool = True) -> None:
        self._load(path, self.start_ch, self.end_ch, silent_error, copy_to_clipboard=copy_to_clipboard)

    def reload_source(self) -> None:
        if self.source_path:
            self._load(self.source_path, self.start_ch, self.end_ch, False, copy_to_clipboard=True, reloaded=True)

    def apply_range(self) -> None:
        start, end, valid = parse_range_inputs(self.ent_start.get(), self.ent_end.get())
        if not valid:
            self._set_status("status_range_invalid", "red")
            return
        self.root.focus_set()
        if not self.chapters:
            self.start_ch, self.end_ch = start, end
            return
        self._cancel_pending_advance()
        try:
            queue = build_queue(self.chapters, start, end, self.mode)
        except ValueError as exc:
            self._show_error("err_range_title", self._error_text(exc))
            return
        self.start_ch, self.end_ch, self.queue = start, end, queue
        self.idx = self.store.get_index(self.source_path, self.mode, len(queue), start, end, queue)
        self._done = self.store.is_done(self.source_path, self.mode, start, end) and self.idx == len(queue) - 1
        if self._done:
            self._show_done_state()
        else:
            self.apply_current_item()

    def apply_delay(self, silent: bool = False) -> None:
        value = parse_delay_input(self.ent_delay.get())
        if value is None:
            if not silent:
                self._set_status("status_delay_invalid", "red", min=MIN_DELAY_MS, max=MAX_DELAY_MS)
            self._sync_filter_entries()
            return
        self.delay_ms = value
        self.hotkeys.set_delay_ms(self.delay_ms)
        if not silent:
            self.root.focus_set()
            self._set_status("status_delay_updated", "green", ms=self.delay_ms)

    def _error_text(self, exc) -> str:
        return tr(self.lang, exc.code, **exc.params) if hasattr(exc, "code") and hasattr(exc, "params") else str(exc)

    def _load(self, path, start, end, silent_error, copy_to_clipboard: bool = True, reloaded: bool = False) -> None:
        self._cancel_pending_advance()
        try:
            chapters = load_chapters(path)
            queue = build_queue(chapters, start, end, self.mode)
            source = os.path.abspath(path)
            idx = self.store.get_index(source, self.mode, len(queue), start, end, queue)
            done = self.store.is_done(source, self.mode, start, end) and idx == len(queue) - 1
        except (ValueError, OSError) as exc:
            if not silent_error:
                self._show_error("err_load_title", self._error_text(exc))
            return
        self.start_ch, self.end_ch = start, end
        self.chapters, self.queue = chapters, queue
        self.source_path, self.idx, self._done = source, idx, done
        self._sync_filter_entries()
        self._update_source_label()
        if self._done:
            self._show_done_state()
        elif copy_to_clipboard:
            self._stage_current_item(save_progress=True, status_key="status_reloaded" if reloaded else "status_copied")
        else:
            self.clipboard_guard.mark_unstaged()
            self._render_current_item_view()
            self._set_status("status_staged_pending", "muted")

    def _save_progress(self) -> None:
        if not self.queue or not self.source_path:
            return
        item = self.queue[self.idx]
        try:
            self.store.save(
                self.source_path, self.mode, self.idx, item.chapter,
                self.start_ch, self.end_ch, item.step_index, done=self._done, title=item.title,
            )
        except OSError:
            self._set_status("status_save_failed", "red")

    def _stage_current_item(self, save_progress: bool = True, status_key: str = "status_copied", flash: bool = False) -> None:
        if not self.queue:
            return
        self._cancel_after("_clipboard_retry_id")
        item = self.queue[self.idx]
        self._done = False
        if set_clipboard_text(item.value, self.root, retries=2):
            self.clipboard_guard.mark_staged()
            self._render_current_item_view()
            self._set_status(status_key, "green")
            if flash:
                self._flash_status()
        else:
            self.clipboard_guard.mark_unstaged()
            self._render_current_item_view()
            self._set_status("status_busy", "red")
            expected_idx = self.idx
            self._clipboard_retry_id = self.root.after(
                ASYNC_CLIPBOARD_RETRY_MS, lambda: self._retry_stage(expected_idx, 1, status_key, flash),
            )
        if save_progress:
            self._save_progress()

    def _retry_stage(self, expected_idx: int, attempt: int, status_key: str, flash: bool) -> None:
        self._clipboard_retry_id = None
        if self._closing or not self.queue or self.idx != expected_idx or self._done:
            return
        if set_clipboard_text(self.queue[self.idx].value, self.root, retries=1):
            self.clipboard_guard.mark_staged()
            self._render_current_item_view()
            self._set_status(status_key, "green")
            if flash:
                self._flash_status()
        elif attempt < ASYNC_CLIPBOARD_RETRIES:
            self._clipboard_retry_id = self.root.after(
                ASYNC_CLIPBOARD_RETRY_MS, lambda: self._retry_stage(expected_idx, attempt + 1, status_key, flash),
            )

    def apply_current_item(self) -> None:
        self._stage_current_item(save_progress=True)

    def next_item(self) -> None:
        self._cancel_pending_advance()
        self._advance(from_auto=False)

    def _advance(self, from_auto: bool = False) -> None:
        if not self.queue:
            return
        if self.idx + 1 < len(self.queue):
            self.idx += 1
            self._stage_current_item(save_progress=True, flash=from_auto)
        else:
            self._done = True
            self._show_done_state(flash=from_auto)
            self._save_progress()

    def prev_item(self) -> None:
        self._cancel_pending_advance()
        if self.queue and self.idx > 0:
            self.idx -= 1
            self.apply_current_item()

    def jump_to_ch(self) -> None:
        if not self.queue:
            return
        self._cancel_pending_advance()
        raw = self.ent_jump.get().strip()
        self.root.focus_set()
        chosen, err = find_jump_target(self.queue, self.idx, raw)
        if err == "invalid":
            self._set_status("status_invalid_jump", "red")
        elif err == "not_found":
            self._show_warning("warn_not_found_title", tr(self.lang, "warn_not_found_body", target=raw))
        elif chosen is not None:
            self.idx = chosen
            self.apply_current_item()

    def _dialog(self, show, **kwargs):
        self._cancel_pending_advance()
        self._modal_open = True
        try:
            return show(parent=self.root, **kwargs)
        finally:
            self._modal_open = False
            if not self._closing:
                self._cancel_pending_advance()

    def _show_error(self, title_key: str, body: str) -> None:
        self._dialog(messagebox.showerror, title=tr(self.lang, title_key), message=body)

    def _show_warning(self, title_key: str, body: str) -> None:
        self._dialog(messagebox.showwarning, title=tr(self.lang, title_key), message=body)

    def _check_clipboard_ownership(self) -> bool:
        verdict = self.clipboard_guard.check_before_advance()
        if verdict == "external":
            self._render_current_item_view()
            self._set_status("status_clipboard_external", "gold")
        return verdict == "ok"

    def _is_entry_actively_focused(self, fg_hwnd: Optional[int]) -> bool:
        if not isinstance(self.root.focus_get(), tk.Entry):
            return False
        if self.is_windows and self.window_lock.own_hwnd is not None and fg_hwnd is not None:
            return fg_hwnd == self.window_lock.own_hwnd
        return True

    def _poll_keys(self) -> None:
        if self._closing:
            return
        if not self._modal_open:
            fg = get_foreground_window()
            self.window_lock.observe_foreground(fg)
            events = self.hotkeys.poll(
                bool(self.queue), bool(self.auto_paste_var.get()),
                suppress_ctrl_v=self._is_entry_actively_focused(fg),
            )
            for event in events:
                if event == "prev":
                    self.prev_item()
                elif event == "next":
                    self.next_item()
                elif event == "toggle_auto":
                    self.auto_paste_var.set(not self.auto_paste_var.get())
                    self._on_auto_toggle()
                elif event == "advance_after_paste" and self._advance_after_id is None:
                    allowed, lock_status, title = self.window_lock.allow_paste(fg)
                    if lock_status == "locked":
                        self._update_lock_button()
                        self._set_status("status_window_locked", "green", title=title)
                    elif lock_status == "ignored":
                        self._set_status("status_window_ignored", "muted")
                    if allowed and self._check_clipboard_ownership():
                        self._advance_after_id = self.root.after(self.delay_ms, self._scheduled_advance)
        self._poll_after_id = self.root.after(POLL_INTERVAL_MS, self._poll_keys)

    def _scheduled_advance(self) -> None:
        self._advance_after_id = None
        if not self._closing and not self._modal_open and self.queue and self.auto_paste_var.get():
            if self._check_clipboard_ownership():
                self._advance(from_auto=True)

    def _on_close(self) -> None:
        self._closing = True
        for attr in ("_poll_after_id", "_advance_after_id", "_clipboard_retry_id", "_flash_after_id"):
            self._cancel_after(attr)
        self.hotkeys.reset()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


parse_args = cli.parse_args
main = cli.main
