"""Tkinter widget construction helpers."""

import tkinter as tk

from . import __version__
from .clipboard import IS_WINDOWS
from .constants import PREVIEW_MAX_CHARS, PREVIEW_SLICE_LIMIT, TITLE_MAX_DISPLAY
from .i18n import THEME_LIGHT, tr, ui_font_family


def build_ui(app):
    app.bar = tk.Frame(app.root, padx=12, pady=8)
    app.bar.pack(fill="x")
    app.btn_dir = app._make_button(app.bar, "", app.pick_directory, padx=9, pady=3, font_size=8)
    app.btn_dir.pack(side="left")
    app.btn_file = app._make_button(app.bar, "", app.pick_file, padx=9, pady=3, font_size=8)
    app.btn_file.pack(side="left", padx=(6, 0))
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
    app.mode_row.pack(fill="x", pady=(0, 8))
    app.opt_mode = tk.OptionMenu(app.mode_row, app.mode_var, *[app._mode_label(mode) for mode in app.__class__.ALL_MODES], command=app._on_mode_changed)
    app.opt_mode.pack(fill="x")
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
    app.chk_auto = tk.Checkbutton(app.card, variable=app.auto_paste_var, command=app._on_auto_toggle, state="normal" if app.is_windows else "disabled", relief="flat")
    app.chk_auto.pack(anchor="w", pady=(0, 6))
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
    app.lbl_status = tk.Label(app.jump_row)
    app.lbl_status.pack(side="right")


class WindowView:
    def _apply_theme(self) -> None:
        palette, font = self.palette, ui_font_family(self.lang)
        self.root.configure(bg=palette["bg"])
        self.bar.configure(bg=palette["toolbar"])
        self.card.configure(bg=palette["surface"], highlightbackground=palette["border"], highlightcolor=palette["border"])
        for frame in (self.source_row, self.mode_row, self.top_row, self.btns_row, self.jump_row):
            frame.configure(bg=palette["surface"])
        for label in (self.lbl_source, self.lbl_progress, self.lbl_title, self.lbl_jump_pre, self.lbl_jump_suf, self.lbl_status):
            label.configure(bg=palette["surface"], fg=palette["text"], font=(font, 9))
        self.lbl_source.configure(fg=palette["muted"])
        self.lbl_progress.configure(font=(font, 10, "bold"))
        self.lbl_step.configure(font=(font, 8, "bold"))
        self.progress_canvas.configure(bg=palette["surface"])
        self.txt_preview.configure(bg=palette["bg"], fg=palette["text"], highlightbackground=palette["subtle_border"], highlightcolor=palette["accent"], font=(font, 9))
        self.ent_jump.configure(bg=palette["bg"], fg=palette["text"], insertbackground=palette["text"], highlightbackground=palette["subtle_border"], highlightcolor=palette["accent"], font=(font, 9))
        self.opt_mode.configure(bg=palette["toolbar"], fg=palette["text"], activebackground=palette["btn_hover"], highlightthickness=1, highlightbackground=palette["subtle_border"], bd=0, font=(font, 9))
        self.opt_mode["menu"].configure(bg=palette["surface"], fg=palette["text"], font=(font, 9))
        for check in (self.chk_topmost, self.chk_auto):
            check.configure(fg=palette["text"], bg=palette["surface"], selectcolor=palette["toolbar"], activebackground=palette["surface"], font=(font, 9))
        for button in (self.btn_dir, self.btn_file, self.btn_lang, self.btn_theme, self.btn_prev, self.btn_recopy, self.btn_jump):
            button.configure(font=(font, 9), bg=palette["btn"], fg=palette["btn_fg"], activebackground=palette["btn_hover"], activeforeground=palette["btn_fg"], highlightthickness=1, highlightbackground=palette["border"])
        self.btn_next.configure(font=(font, 9, "bold"), bg=palette["accent"], fg=palette["accent_fg"], activebackground=palette["accent_hover"], activeforeground=palette["accent_fg"], highlightthickness=1, highlightbackground=palette["border"])
        self._draw_progress_bar()

    def _draw_progress_bar(self) -> None:
        self.progress_canvas.delete("all")
        width = max(self.progress_canvas.winfo_width(), 1)
        self.progress_canvas.create_rectangle(0, 1, width, 7, fill=self.palette["bar_track"], outline="")
        if self.queue:
            fill_width = max(1, int(width * (self.idx + 1) / len(self.queue)))
            self.progress_canvas.create_rectangle(0, 1, fill_width, 7, fill=self.palette["bar_fill"], outline="")

    def _refresh_texts(self) -> None:
        self.root.title(tr(self.lang, "window_title", version=__version__))
        labels = ((self.btn_dir, "btn_pick_dir"), (self.btn_file, "btn_pick_file"), (self.btn_lang, "btn_lang_toggle"), (self.btn_prev, "btn_prev"), (self.btn_next, "btn_next"), (self.btn_recopy, "btn_recopy"), (self.btn_jump, "btn_jump"), (self.lbl_jump_pre, "jump_prefix"), (self.lbl_jump_suf, "jump_suffix"))
        for widget, key in labels:
            widget.configure(text=tr(self.lang, key))
        self.btn_theme.configure(text=tr(self.lang, "btn_theme_dark" if self.theme_name == THEME_LIGHT else "btn_theme_light"))
        self.chk_topmost.configure(text=tr(self.lang, "chk_topmost"))
        self.chk_auto.configure(text=tr(self.lang, "chk_auto_win" if IS_WINDOWS else "chk_auto_nonwin"))
        menu = self.opt_mode["menu"]
        menu.delete(0, "end")
        for mode in self.ALL_MODES:
            label = self._mode_label(mode)
            menu.add_command(label=label, command=lambda value=label: self._on_mode_changed(value))
        self.mode_var.set(self._mode_label(self.mode))
        self._set_status(self._last_status_key, self._last_status_color_key)
        if self.chapters and self.queue:
            self._update_source_label()
            self._render_current_item_view()
        else:
            self.lbl_source.configure(text=tr(self.lang, "source_none"))
            self.lbl_progress.configure(text=tr(self.lang, "progress_idle"))
            self.lbl_step.configure(text=tr(self.lang, "step_idle"), bg=self.palette["badge_idle"])
            self.lbl_title.configure(text=tr(self.lang, "title_hint"))
            self._set_preview(tr(self.lang, "preview_idle"))
        if self._done:
            self._set_preview(tr(self.lang, "preview_done"))
        self.root.update_idletasks()
        self.root.minsize(max(440, self.root.winfo_reqwidth()), max(360, self.root.winfo_reqheight()))

    def _render_current_item_view(self) -> None:
        if not self.queue:
            return
        item = self.queue[self.idx]
        key = "progress_prologue_fmt" if item.chapter == 0 else "progress_fmt"
        self.lbl_progress.configure(text=tr(self.lang, key, ch=item.chapter, last=self.queue[-1].chapter, idx=self.idx + 1, total=len(self.queue)))
        badge_key = "badge_body" if item.step_key == "step_body" else "badge_num" if item.step_key == "step_num" else "badge_title"
        self.lbl_step.configure(text=f"{item.step_index}/{item.step_total} - {tr(self.lang, item.step_key)}", bg=self.palette[badge_key], fg="#FFFFFF")
        title = item.title if len(item.title) <= TITLE_MAX_DISPLAY else item.title[:TITLE_MAX_DISPLAY - 3] + "..."
        key = "title_fmt_num" if item.step_key == "step_num" else "title_fmt"
        values = {"title": title, "count": item.char_count}
        if key == "title_fmt_num":
            values["ch"] = item.chapter
        self.lbl_title.configure(text=tr(self.lang, key, **values))
        compact = item.value[:PREVIEW_SLICE_LIMIT].replace("\r\n", "\n").replace("\n", " ")
        preview = compact if len(compact) <= PREVIEW_MAX_CHARS else compact[:PREVIEW_MAX_CHARS] + "..."
        self._set_preview(tr(self.lang, "preview_header", preview=preview))
        self._draw_progress_bar()

    def _make_button(self, parent, text: str, command, primary: bool = False, padx: int = 10, pady: int = 5, font_size: int = 9) -> tk.Button:
        font = ui_font_family(self.lang)
        return tk.Button(parent, text=text, command=command, relief="flat", bd=0, highlightthickness=1, cursor="hand2", padx=padx, pady=pady, font=(font, font_size, "bold" if primary else "normal"))

