"""Tkinter widget construction, window setup, and rendering helpers."""

import ctypes
import os
import tkinter as tk

from . import __version__
from .clipboard import IS_WINDOWS, get_root_window_handle
from .constants import (
    PREVIEW_MAX_CHARS, PREVIEW_SLICE_LIMIT, SOURCE_MAX_DISPLAY,
    STATUS_FLASH_MS, TITLE_MAX_DISPLAY,
)
from .i18n import PASTE_SHORTCUT, THEME_LIGHT, tr, ui_font_family


def create_root_window(on_close) -> tk.Tk:
    """Enable per-monitor DPI awareness on Windows and configure the Tk root."""
    if IS_WINDOWS:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
    root = tk.Tk()
    root.attributes("-topmost", True)
    root.resizable(True, True)
    root.minsize(460, 380)
    root.protocol("WM_DELETE_WINDOW", on_close)
    return root


def finalize_window(app) -> None:
    """Position the floating window and bind non-Windows local shortcuts."""
    app.root.update_idletasks()
    app.window_lock.own_hwnd = get_root_window_handle(app.root)
    width = max(app.root.winfo_reqwidth() + 16, 488)
    height = max(app.root.winfo_reqheight() + 16, 430)
    app.root.geometry(f"{width}x{height}+{max(20, app.root.winfo_screenwidth() - width - 28)}+44")
    app.progress_canvas.bind("<Configure>", lambda _event: app._draw_progress_bar())
    if not app.is_windows:
        app.root.bind("<F7>", lambda e: None if isinstance(e.widget, tk.Entry) else app.prev_item())
        app.root.bind("<F8>", lambda e: None if isinstance(e.widget, tk.Entry) else app.next_item())
        app.root.bind("<Left>", lambda e: None if isinstance(e.widget, tk.Entry) else app.prev_item())
        app.root.bind("<Right>", lambda e: None if isinstance(e.widget, tk.Entry) else app.next_item())
        app.root.bind("<space>", lambda e: None if isinstance(e.widget, (tk.Entry, tk.Button, tk.Checkbutton)) else app.next_item())


def build_ui(app):
    app.bar = tk.Frame(app.root, padx=12, pady=8)
    app.bar.pack(fill="x")
    app.btn_dir = app._make_button(app.bar, "", app.pick_directory, padx=9, pady=3, font_size=8)
    app.btn_dir.pack(side="left")
    app.btn_file = app._make_button(app.bar, "", app.pick_file, padx=9, pady=3, font_size=8)
    app.btn_file.pack(side="left", padx=(6, 0))
    app.btn_reload = app._make_button(app.bar, "", app.reload_source, padx=8, pady=3, font_size=8)
    app.btn_reload.pack(side="left", padx=(6, 0))
    app.btn_lang = app._make_button(app.bar, "", app._toggle_lang, padx=8, pady=3, font_size=8)
    app.btn_lang.pack(side="right")
    app.btn_theme = app._make_button(app.bar, "", app._toggle_theme, padx=8, pady=3, font_size=8)
    app.btn_theme.pack(side="right", padx=6)

    app.card = tk.Frame(app.root, padx=12, pady=10, highlightthickness=1)
    app.card.pack(fill="both", expand=True, padx=12, pady=(8, 8))

    app.source_row = tk.Frame(app.card)
    app.source_row.pack(fill="x", pady=(0, 6))
    app.lbl_source = tk.Label(app.source_row, anchor="w")
    app.lbl_source.pack(side="left", fill="x", expand=True)
    app.chk_topmost = tk.Checkbutton(app.source_row, variable=app.topmost_var, command=app._toggle_topmost, relief="flat")
    app.chk_topmost.pack(side="right")

    app.mode_row = tk.Frame(app.card)
    app.mode_row.pack(fill="x", pady=(0, 6))
    app.opt_mode = tk.OptionMenu(
        app.mode_row, app.mode_var, *[app._mode_label(mode) for mode in app.__class__.ALL_MODES],
        command=app._on_mode_changed,
    )
    app.opt_mode.pack(fill="x")
    app.opt_mode["menu"].configure(postcommand=app._on_mode_menu_open)
    app.opt_mode["menu"].bind("<Unmap>", lambda _event: app._on_mode_menu_close())

    app.filter_row = tk.Frame(app.card)
    app.filter_row.pack(fill="x", pady=(0, 6))
    app.lbl_range = tk.Label(app.filter_row)
    app.lbl_range.pack(side="left")
    app.ent_start = tk.Entry(app.filter_row, width=4, relief="flat", highlightthickness=1, justify="center")
    app.ent_start.pack(side="left", padx=(4, 2))
    app.ent_start.bind("<Return>", lambda _event: app.apply_range())
    app.lbl_range_dash = tk.Label(app.filter_row, text="-")
    app.lbl_range_dash.pack(side="left")
    app.ent_end = tk.Entry(app.filter_row, width=4, relief="flat", highlightthickness=1, justify="center")
    app.ent_end.pack(side="left", padx=(2, 4))
    app.ent_end.bind("<Return>", lambda _event: app.apply_range())
    app.btn_apply_range = app._make_button(app.filter_row, "", app.apply_range, padx=7, pady=1, font_size=8)
    app.btn_apply_range.pack(side="left")

    app.lbl_delay_unit = tk.Label(app.filter_row)
    app.lbl_delay_unit.pack(side="right")
    app.ent_delay = tk.Entry(app.filter_row, width=5, relief="flat", highlightthickness=1, justify="center")
    app.ent_delay.pack(side="right", padx=(4, 2))
    app.ent_delay.bind("<Return>", lambda _event: app.apply_delay())
    app.ent_delay.bind("<FocusOut>", lambda _event: app.apply_delay(silent=True))
    app.lbl_delay = tk.Label(app.filter_row)
    app.lbl_delay.pack(side="right")

    app.top_row = tk.Frame(app.card)
    app.top_row.pack(fill="x", pady=(2, 4))
    app.lbl_progress = tk.Label(app.top_row, anchor="w")
    app.lbl_progress.pack(side="left")
    app.lbl_step = tk.Label(app.top_row, padx=10, pady=2)
    app.lbl_step.pack(side="right")

    app.progress_canvas = tk.Canvas(app.card, height=8, highlightthickness=0, bd=0)
    app.progress_canvas.pack(fill="x", pady=(2, 6))
    app.lbl_title = tk.Label(app.card, anchor="w")
    app.lbl_title.pack(fill="x", pady=(0, 5))
    app.txt_preview = tk.Text(app.card, height=4, width=48, relief="flat", highlightthickness=1, wrap="word", padx=10, pady=7)
    app.txt_preview.pack(fill="both", expand=True, pady=(0, 6))

    app.auto_row = tk.Frame(app.card)
    app.auto_row.pack(fill="x", pady=(0, 6))
    app.chk_auto = tk.Checkbutton(
        app.auto_row, variable=app.auto_paste_var, command=app._on_auto_toggle,
        state="normal" if app.is_windows else "disabled", relief="flat",
    )
    app.chk_auto.pack(side="left")
    app.btn_lock_win = app._make_button(app.auto_row, "", app._toggle_window_lock, padx=7, pady=2, font_size=8)
    if app.is_windows:
        app.btn_lock_win.pack(side="right")

    app.btns_row = tk.Frame(app.card)
    app.btns_row.pack(fill="x", pady=(2, 6))
    app.btn_prev = app._make_button(app.btns_row, "", app.prev_item, padx=11, pady=5)
    app.btn_prev.pack(side="left")
    app.btn_next = app._make_button(app.btns_row, "", app.next_item, primary=True, padx=14, pady=5)
    app.btn_next.pack(side="left", padx=8)
    app.btn_recopy = app._make_button(app.btns_row, "", app.apply_current_item, padx=10, pady=5)
    app.btn_recopy.pack(side="right")

    app.jump_row = tk.Frame(app.card)
    app.jump_row.pack(fill="x", pady=(4, 0))
    app.lbl_jump_pre = tk.Label(app.jump_row)
    app.lbl_jump_pre.pack(side="left")
    app.ent_jump = tk.Entry(app.jump_row, width=6, relief="flat", highlightthickness=1, justify="center")
    app.ent_jump.pack(side="left", padx=5)
    app.ent_jump.bind("<Return>", lambda _event: app.jump_to_ch())
    app.lbl_jump_suf = tk.Label(app.jump_row)
    app.lbl_jump_suf.pack(side="left")
    app.btn_jump = app._make_button(app.jump_row, "", app.jump_to_ch, padx=9, pady=2, font_size=8)
    app.btn_jump.pack(side="left", padx=6)
    app.lbl_status = tk.Label(app.jump_row, padx=4, pady=1)
    app.lbl_status.pack(side="right")


class WindowView:
    def _sync_filter_entries(self) -> None:
        for entry, value in (
            (self.ent_start, "" if self.start_ch is None else str(self.start_ch)),
            (self.ent_end, "" if self.end_ch is None else str(self.end_ch)),
            (self.ent_delay, str(self.delay_ms)),
        ):
            entry.delete(0, "end")
            entry.insert(0, value)

    def _set_status(self, key: str, color_key: str, **params: object) -> None:
        self._last_status_key, self._last_status_color_key = key, color_key
        self._last_status_params = dict(params)
        self.lbl_status.configure(text=tr(self.lang, key, **params), fg=self.palette[color_key])

    def _flash_status(self) -> None:
        self._clear_status_flash()
        self.lbl_status.configure(bg=self.palette["accent"], fg=self.palette["accent_fg"])
        self._flash_after_id = self.root.after(STATUS_FLASH_MS, self._clear_status_flash)

    def _clear_status_flash(self) -> None:
        if self._flash_after_id is not None:
            try:
                self.root.after_cancel(self._flash_after_id)
            except tk.TclError:
                pass
            self._flash_after_id = None
        if not self._closing:
            self.lbl_status.configure(bg=self.palette["surface"], fg=self.palette[self._last_status_color_key])

    def _set_preview(self, value: str) -> None:
        self.txt_preview.configure(state="normal")
        self.txt_preview.delete("1.0", "end")
        self.txt_preview.insert("1.0", value)
        self.txt_preview.configure(state="disabled")

    def _update_source_label(self) -> None:
        name = os.path.basename(self.source_path.rstrip("\\/")) or self.source_path
        if len(name) > SOURCE_MAX_DISPLAY:
            name = name[:SOURCE_MAX_DISPLAY - 3] + "..."
        self.lbl_source.configure(text=tr(self.lang, "source_loaded", name=name, count=len(self.chapters)))

    def _update_lock_button(self) -> None:
        if not self.is_windows:
            return
        if not self.window_lock.enabled:
            self.btn_lock_win.configure(text=tr(self.lang, "btn_lock_off"))
        elif self.window_lock.locked_hwnd is not None:
            self.btn_lock_win.configure(text=tr(self.lang, "btn_lock_on", title=self.window_lock.format_name(self.window_lock.locked_hwnd)))
        else:
            self.btn_lock_win.configure(text=tr(self.lang, "btn_lock_armed"))

    def _apply_theme(self) -> None:
        palette, font = self.palette, ui_font_family(self.lang)
        self.root.configure(bg=palette["bg"])
        self.bar.configure(bg=palette["toolbar"])
        self.card.configure(bg=palette["surface"], highlightbackground=palette["border"], highlightcolor=palette["border"])
        for frame in (self.source_row, self.mode_row, self.filter_row, self.top_row, self.auto_row, self.btns_row, self.jump_row):
            frame.configure(bg=palette["surface"])
        for label in (
            self.lbl_source, self.lbl_range, self.lbl_range_dash, self.lbl_delay, self.lbl_delay_unit,
            self.lbl_progress, self.lbl_title, self.lbl_jump_pre, self.lbl_jump_suf, self.lbl_status,
        ):
            label.configure(bg=palette["surface"], fg=palette["text"], font=(font, 9))
        self.lbl_source.configure(fg=palette["muted"])
        self.lbl_progress.configure(font=(font, 10, "bold"))
        self.lbl_step.configure(font=(font, 8, "bold"))
        self.progress_canvas.configure(bg=palette["surface"])
        self.txt_preview.configure(
            bg=palette["bg"], fg=palette["text"], highlightbackground=palette["subtle_border"],
            highlightcolor=palette["accent"], font=(font, 9),
        )
        for entry in (self.ent_start, self.ent_end, self.ent_delay, self.ent_jump):
            entry.configure(
                bg=palette["bg"], fg=palette["text"], insertbackground=palette["text"],
                highlightbackground=palette["subtle_border"], highlightcolor=palette["accent"], font=(font, 9),
            )
        self.opt_mode.configure(
            bg=palette["toolbar"], fg=palette["text"], activebackground=palette["btn_hover"],
            highlightthickness=1, highlightbackground=palette["subtle_border"], bd=0, font=(font, 9),
        )
        self.opt_mode["menu"].configure(bg=palette["surface"], fg=palette["text"], font=(font, 9))
        for check in (self.chk_topmost, self.chk_auto):
            check.configure(
                fg=palette["text"], bg=palette["surface"], selectcolor=palette["toolbar"],
                activebackground=palette["surface"], font=(font, 9),
            )
        for button in (
            self.btn_dir, self.btn_file, self.btn_reload, self.btn_lang, self.btn_theme,
            self.btn_apply_range, self.btn_lock_win, self.btn_prev, self.btn_recopy, self.btn_jump,
        ):
            button.configure(
                font=(font, 9), bg=palette["btn"], fg=palette["btn_fg"],
                activebackground=palette["btn_hover"], activeforeground=palette["btn_fg"],
                highlightthickness=1, highlightbackground=palette["border"],
            )
        self.btn_next.configure(
            font=(font, 9, "bold"), bg=palette["accent"], fg=palette["accent_fg"],
            activebackground=palette["accent_hover"], activeforeground=palette["accent_fg"],
            highlightthickness=1, highlightbackground=palette["border"],
        )
        self._draw_progress_bar()

    def _draw_progress_bar(self) -> None:
        self.progress_canvas.delete("all")
        width = max(self.progress_canvas.winfo_width(), 1)
        self.progress_canvas.create_rectangle(0, 1, width, 7, fill=self.palette["bar_track"], outline="")
        if self.queue:
            completed = len(self.queue) if self._done else self.idx
            if completed > 0:
                fill_width = max(2, int(width * completed / len(self.queue)))
                self.progress_canvas.create_rectangle(0, 1, fill_width, 7, fill=self.palette["bar_fill"], outline="")

    def _refresh_texts(self) -> None:
        self.root.title(tr(self.lang, "window_title", version=__version__))
        prev_key = "btn_prev_win" if self.is_windows else "btn_prev"
        next_key = "btn_next_win" if self.is_windows else "btn_next"
        copy_key = "btn_recopy" if self.clipboard_guard.staged else "btn_stage"
        labels = (
            (self.btn_dir, "btn_pick_dir"), (self.btn_file, "btn_pick_file"),
            (self.btn_reload, "btn_reload"), (self.btn_lang, "btn_lang_toggle"),
            (self.lbl_range, "lbl_range"), (self.btn_apply_range, "btn_apply_range"),
            (self.lbl_delay, "lbl_delay"), (self.lbl_delay_unit, "lbl_delay_unit"),
            (self.btn_prev, prev_key), (self.btn_next, next_key),
            (self.btn_recopy, copy_key), (self.btn_jump, "btn_jump"),
            (self.lbl_jump_pre, "jump_prefix"), (self.lbl_jump_suf, "jump_suffix"),
        )
        for widget, key in labels:
            widget.configure(text=tr(self.lang, key))
        self.btn_theme.configure(text=tr(self.lang, "btn_theme_dark" if self.theme_name == THEME_LIGHT else "btn_theme_light"))
        self.chk_topmost.configure(text=tr(self.lang, "chk_topmost"))
        self.chk_auto.configure(text=tr(self.lang, "chk_auto_win" if IS_WINDOWS else "chk_auto_nonwin"))
        self._update_lock_button()
        menu = self.opt_mode["menu"]
        menu.delete(0, "end")
        for mode in self.ALL_MODES:
            label = self._mode_label(mode)
            menu.add_command(label=label, command=lambda value=label: self._on_mode_changed(value))
        self.mode_var.set(self._mode_label(self.mode))
        self._set_status(self._last_status_key, self._last_status_color_key, **self._last_status_params)
        if self.chapters and self.queue:
            self._update_source_label()
            self._render_current_item_view()
        else:
            self.lbl_source.configure(text=tr(self.lang, "source_none"))
            self.lbl_progress.configure(text=tr(self.lang, "progress_idle"))
            self.lbl_step.configure(text=tr(self.lang, "step_idle"), bg=self.palette["badge_idle"], fg="#FFFFFF")
            self.lbl_title.configure(text=tr(self.lang, "title_hint"))
            self._set_preview(tr(self.lang, "preview_idle", paste=PASTE_SHORTCUT))
        if self._done:
            self._set_preview(tr(self.lang, "preview_done"))
        # Reset minsize before measuring natural widget size to avoid ratcheting on language toggle.
        self.root.minsize(1, 1)
        self.root.update_idletasks()
        self.root.minsize(max(460, self.root.winfo_reqwidth()), max(380, self.root.winfo_reqheight()))

    def _render_current_item_view(self) -> None:
        if not self.queue:
            return
        item = self.queue[self.idx]
        num_display = item.display_number or str(item.chapter)
        key = "progress_prologue_fmt" if item.chapter == 0 else "progress_fmt"
        last_display = self.queue[-1].display_number or str(self.queue[-1].chapter)
        self.lbl_progress.configure(
            text=tr(self.lang, key, ch=num_display, last=last_display, idx=self.idx + 1, total=len(self.queue))
        )
        badge_key = "badge_body" if item.step_key == "step_body" else "badge_num" if item.step_key == "step_num" else "badge_title"
        self.lbl_step.configure(
            text=f"{item.step_index}/{item.step_total} - {tr(self.lang, item.step_key)}",
            bg=self.palette[badge_key], fg="#FFFFFF",
        )
        title = item.title if len(item.title) <= TITLE_MAX_DISPLAY else item.title[:TITLE_MAX_DISPLAY - 3] + "..."
        key = "title_fmt_num" if item.step_key == "step_num" else "title_fmt"
        values = {"title": title, "count": item.char_count}
        if key == "title_fmt_num":
            values["ch"] = num_display
        self.lbl_title.configure(text=tr(self.lang, key, **values))
        self.btn_recopy.configure(text=tr(self.lang, "btn_recopy" if self.clipboard_guard.staged else "btn_stage"))
        if self._done:
            self._set_preview(tr(self.lang, "preview_done"))
        else:
            compact = item.value[:PREVIEW_SLICE_LIMIT].replace("\r\n", "\n").replace("\n", " ")
            preview = compact if len(compact) <= PREVIEW_MAX_CHARS else compact[:PREVIEW_MAX_CHARS] + "..."
            header_key = "preview_header" if self.clipboard_guard.staged else "preview_unstaged"
            self._set_preview(tr(self.lang, header_key, preview=preview, paste=PASTE_SHORTCUT))
        self._draw_progress_bar()

    def _make_button(self, parent, text: str, command, primary: bool = False, padx: int = 10, pady: int = 5, font_size: int = 9) -> tk.Button:
        font = ui_font_family(self.lang)
        return tk.Button(
            parent, text=text, command=command, relief="flat", bd=0, highlightthickness=1,
            cursor="hand2", padx=padx, pady=pady, font=(font, font_size, "bold" if primary else "normal"),
        )
