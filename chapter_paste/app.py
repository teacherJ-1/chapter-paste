"""Tkinter floating interface and application lifecycle."""

import ctypes
import os
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import List, Optional

from . import cli
from .clipboard import IS_WINDOWS, set_clipboard_text
from .constants import (
    DEFAULT_DELAY_MS, MIN_DELAY_MS, POLL_INTERVAL_MS, SOURCE_MAX_DISPLAY,
)
from .hotkeys import AutoAdvanceController
from .i18n import LANG_EN, LANG_ZH, THEME_DARK, THEME_LIGHT, THEMES, tr
from .parser import Chapter, QueueItem, build_queue, load_chapters
from .state import ProgressStore
from .ui import WindowView, build_ui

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
        self.start_ch, self.end_ch = start_ch, end_ch
        self.mode = mode if mode in ALL_MODES else self.store.last_mode
        if self.mode not in ALL_MODES:
            self.mode = "3step"
        self.delay_ms = max(MIN_DELAY_MS, int(delay_ms))
        self.chapters: List[Chapter] = []
        self.queue: List[QueueItem] = []
        self.idx = 0
        self._last_status_key, self._last_status_color_key = "status_ready", "green"
        self._poll_after_id = self._advance_after_id = None
        self._closing = self._modal_open = False
        if IS_WINDOWS:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except Exception:
                try:
                    ctypes.windll.user32.SetProcessDPIAware()
                except Exception:
                    pass
        self.root = tk.Tk()
        self.root.attributes("-topmost", True)
        self.root.resizable(True, True)
        self.root.minsize(440, 360)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.auto_paste_var = tk.BooleanVar(value=True)
        self.topmost_var = tk.BooleanVar(value=True)
        self.mode_var = tk.StringVar(value=self._mode_label(self.mode))
        self.hotkeys = AutoAdvanceController()
        self.hotkeys.set_delay_ms(self.delay_ms)
        self._build_ui()
        self._apply_theme()
        self._refresh_texts()
        self.root.update_idletasks()
        width = max(self.root.winfo_reqwidth() + 16, 468)
        height = max(self.root.winfo_reqheight() + 16, 400)
        screen_width = self.root.winfo_screenwidth()
        self.root.geometry(f"{width}x{height}+{max(20, screen_width - width - 28)}+44")
        self.progress_canvas.bind("<Configure>", lambda _event: self._draw_progress_bar())
        if source_path is not None:
            self.load_source(source_path, silent_error=False)
        elif self.store.last_source:
            self.load_source(self.store.last_source, silent_error=True)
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

    def _build_ui(self) -> None:
        build_ui(self)

    def _save_preferences(self, **values):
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
        self._apply_theme()
        self._refresh_texts()

    def _set_status(self, key: str, color_key: str) -> None:
        self._last_status_key, self._last_status_color_key = key, color_key
        self.lbl_status.configure(text=tr(self.lang, key), fg=self.palette[color_key])

    def _set_preview(self, value: str) -> None:
        self.txt_preview.configure(state="normal")
        self.txt_preview.delete("1.0", "end")
        self.txt_preview.insert("1.0", value)
        self.txt_preview.configure(state="disabled")

    def _toggle_topmost(self) -> None:
        self.root.attributes("-topmost", bool(self.topmost_var.get()))

    def _cancel_pending_advance(self) -> None:
        if self._advance_after_id is not None:
            try:
                self.root.after_cancel(self._advance_after_id)
            except tk.TclError:
                pass
            self._advance_after_id = None
        self.hotkeys.reset()
        # Sample held keys without dispatching another rising edge.
        self.hotkeys.poll(False, False)

    def _on_auto_toggle(self) -> None:
        self._cancel_pending_advance()
        enabled = bool(self.auto_paste_var.get())
        self._set_status("status_auto_on" if enabled else "status_auto_off", "green" if enabled else "gold")

    def _on_mode_changed(self, selected_label: str) -> None:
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
            ordinal = (
                self.idx // self.queue[self.idx].step_total
                if self.queue and 0 <= self.idx < len(self.queue) else 0
            )
            new_idx = min(ordinal * queue[0].step_total, len(queue) - 1)
            self.queue, self.idx = queue, new_idx
        self.mode = new_mode
        self.mode_var.set(self._mode_label(new_mode))
        self.apply_current_item()

    def _update_source_label(self) -> None:
        name = os.path.basename(self.source_path.rstrip("\\/")) or self.source_path
        if len(name) > SOURCE_MAX_DISPLAY:
            name = name[:SOURCE_MAX_DISPLAY - 3] + "..."
        self.lbl_source.configure(text=tr(self.lang, "source_loaded", name=name, count=len(self.chapters)))

    def pick_directory(self) -> None:
        initial = self.source_path if os.path.isdir(self.source_path) else None
        chosen = self._dialog(filedialog.askdirectory, title=tr(self.lang, "dialog_dir_title"), initialdir=initial)
        if chosen:
            self._select_source(chosen)

    def pick_file(self) -> None:
        chosen = self._dialog(filedialog.askopenfilename, title=tr(self.lang, "dialog_file_title"), filetypes=[(tr(self.lang, "dialog_filetype_text"), "*.txt *.md"), (tr(self.lang, "dialog_filetype_all"), "*.*")])
        if chosen:
            self._select_source(chosen)

    def _select_source(self, path: str) -> None:
        self._load(path, None, None, False)

    def load_source(self, path: str, silent_error: bool = False) -> None:
        self._load(path, self.start_ch, self.end_ch, silent_error)

    def _error_text(self, exc):
        if hasattr(exc, "code") and hasattr(exc, "params"):
            return tr(self.lang, exc.code, **exc.params)
        return str(exc)

    def _load(self, path, start, end, silent_error):
        self._cancel_pending_advance()
        try:
            chapters = load_chapters(path)
            queue = build_queue(chapters, start, end, self.mode)
            source = os.path.abspath(path)
            idx = self.store.get_index(source, self.mode, len(queue), start, end, queue)
        except (ValueError, OSError) as exc:
            if not silent_error:
                self._show_error("err_load_title", self._error_text(exc))
            return
        self.start_ch, self.end_ch = start, end
        self.chapters, self.queue = chapters, queue
        self.source_path, self.idx = source, idx
        self._update_source_label()
        self.apply_current_item()

    def _save_progress(self):
        item = self.queue[self.idx]
        try:
            self.store.save(self.source_path, self.mode, self.idx, item.chapter,
                            self.start_ch, self.end_ch, item.step_index)
        except OSError:
            self._set_status("status_save_failed", "red")

    def apply_current_item(self) -> None:
        if not self.queue:
            return
        item = self.queue[self.idx]
        copied = set_clipboard_text(item.value, self.root)
        self._done = False
        self._render_current_item_view()
        self._set_status("status_copied" if copied else "status_busy", "green" if copied else "red")

        self._save_progress()

    def next_item(self) -> None:
        self._cancel_pending_advance()
        self._advance()

    def _advance(self):
        if not self.queue:
            return
        if self.idx + 1 < len(self.queue):
            self.idx += 1
            self.apply_current_item()
        else:
            self._done = True
            self._set_status("status_done", "gold")
            self._set_preview(tr(self.lang, "preview_done"))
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
        try:
            target = int(raw) if raw.isdecimal() else -1
        except ValueError:
            target = -1
        if target < 0:
            self._set_status("status_invalid_jump", "red")
            return
        for index, item in enumerate(self.queue):
            if item.chapter == target and item.step_index == 1:
                self.idx = index
                self.apply_current_item()
                return
        self._show_warning("warn_not_found_title", tr(self.lang, "warn_not_found_body", target=target))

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

    def _poll_keys(self) -> None:
        if self._closing:
            return
        if not self._modal_open:
            events = self.hotkeys.poll(bool(self.queue), bool(self.auto_paste_var.get()), suppress_ctrl_v=self.root.focus_get() is self.ent_jump)
            for event in events:
                if event == "prev":
                    self.prev_item()
                elif event == "next":
                    self.next_item()
                elif event == "toggle_auto":
                    self.auto_paste_var.set(not self.auto_paste_var.get())
                    self._on_auto_toggle()
                elif event == "advance_after_paste" and self._advance_after_id is None:
                    self._advance_after_id = self.root.after(self.delay_ms, self._scheduled_advance)
        self._poll_after_id = self.root.after(POLL_INTERVAL_MS, self._poll_keys)

    def _scheduled_advance(self) -> None:
        self._advance_after_id = None
        if not self._closing and not self._modal_open and self.queue and self.auto_paste_var.get():
            self._advance()

    def _on_close(self) -> None:
        self._closing = True
        for callback_id in (self._poll_after_id, self._advance_after_id):
            if callback_id is not None:
                try:
                    self.root.after_cancel(callback_id)
                except tk.TclError:
                    pass
        self._poll_after_id = self._advance_after_id = None
        self.hotkeys.reset()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


parse_args = cli.parse_args
main = cli.main
