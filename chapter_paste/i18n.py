"""Bilingual interface text and matching light and dark themes."""

import sys
from typing import Dict

LANG_EN = "en"
LANG_ZH = "zh"
DEFAULT_LANG = LANG_EN
THEME_LIGHT = "light"
THEME_DARK = "dark"
DEFAULT_THEME = THEME_LIGHT

THEMES: Dict[str, Dict[str, str]] = {
    THEME_LIGHT: {
        "bg": "#FAF6EE", "toolbar": "#F3EDE1", "surface": "#FFFDF8", "ink": "#24292F",
        "border": "#24292F", "subtle_border": "#D6CFC2", "btn": "#FFFDF8", "btn_fg": "#24292F",
        "btn_hover": "#F0E8DA", "accent": "#E66424", "accent_hover": "#CF5519", "accent_fg": "#FFFFFF",
        "text": "#24292F", "muted": "#5F6B7A", "gold": "#B45309", "green": "#15803D", "red": "#DC2626",
        "badge_num": "#2563EB", "badge_title": "#D97706", "badge_body": "#059669", "badge_idle": "#64748B",
        "bar_track": "#E7DFD1", "bar_fill": "#E66424", "font": "Segoe UI",
    },
    THEME_DARK: {
        "bg": "#1A1D26", "toolbar": "#222634", "surface": "#242836", "ink": "#E8ECF5",
        "border": "#475569", "subtle_border": "#334155", "btn": "#2E3446", "btn_fg": "#E8ECF5",
        "btn_hover": "#3C445C", "accent": "#E66424", "accent_hover": "#F27435", "accent_fg": "#FFFFFF",
        "text": "#E8ECF5", "muted": "#95A0B8", "gold": "#F6C967", "green": "#7FD495", "red": "#F87171",
        "badge_num": "#3B82F6", "badge_title": "#D97706", "badge_body": "#10B981", "badge_idle": "#475569",
        "bar_track": "#2E3446", "bar_fill": "#E66424", "font": "Segoe UI",
    },
}

_COMMON = {
    "status_save_failed": "Could not save progress or preferences",
    "window_title": "ChapterPaste v{version} - Batch Chapter Assistant",
    "btn_pick_dir": "Chapter Folder", "btn_pick_file": "Book TXT/MD", "btn_lang_toggle": "中文",
    "btn_theme_light": "Light", "btn_theme_dark": "Dark", "source_none": "No manuscript loaded",
    "source_loaded": "{name} ({count} chapters)", "mode_3step": "3-Step: Number -> Title -> Body",
    "mode_2step": "2-Step: Title -> Body", "mode_2step_full": "2-Step: Full Heading -> Body",
    "chk_topmost": "Pin", "progress_idle": "Select a chapter folder or single TXT/MD file",
    "progress_fmt": "Ch. {ch} / {last} ({idx}/{total})", "progress_prologue_fmt": "Prologue / Ch. {last}  ({idx}/{total})",
    "step_idle": "IDLE", "step_num": "Chapter number", "step_title": "Title", "step_full": "Heading", "step_body": "Body",
    "title_hint": "Supports Chapter 1 - Title.md, 001_Title.txt, Prologue, or merged books",
    "title_fmt_num": "Chapter {ch}: {title}", "title_fmt": "Title: {title} | {count} chars",
    "preview_idle": "Choose a source above to start. The current item is copied to the clipboard for Ctrl+V.",
    "preview_header": "[Ready in clipboard - press Ctrl+V to paste]\n{preview}",
    "preview_done": "All queue items have been pasted.",
    "chk_auto_win": "Auto-advance after Ctrl+V release (F9 pauses)",
    "chk_auto_nonwin": "Use Prev and Next buttons to advance", "btn_prev": "Prev (F7)", "btn_next": "Next (F8)",
    "btn_recopy": "Re-copy", "jump_prefix": "Jump to chapter", "jump_suffix": "", "btn_jump": "Go",
    "status_ready": "Ready", "status_copied": "Copied to clipboard", "status_busy": "Clipboard busy - click Re-copy",
    "status_done": "All chapters done!", "status_auto_on": "Auto-advance: ON", "status_auto_off": "Auto-advance: PAUSED",
    "status_invalid_jump": "Enter a valid chapter number", "err_load_title": "Load Failed", "err_range_title": "Range Error",
    "info_done_title": "Completed", "info_done_body": "Finished pasting chapters {first} to {last}!",
    "warn_not_found_title": "Not Found", "warn_not_found_body": "Chapter {target} is not in the current queue.",
    "dialog_dir_title": "Select folder containing chapter TXT/MD files", "dialog_file_title": "Select merged TXT/MD manuscript",
    "dialog_filetype_text": "Text / Markdown files", "dialog_filetype_all": "All files",
    "err_dir_not_found": "Directory not found: {path}", "err_file_not_found": "File not found: {path}",
    "err_path_not_found": "Path not found: {path}", "err_no_chapter_files": "No chapter files found in {path}",
    "err_no_headings": "No chapter headings found in {path}", "err_empty_bodies": "All chapter headings have empty bodies in {path}",
    "err_no_range_match": "No chapters match the selected range", "err_unsupported_mode": "Unsupported paste mode: {mode}",
}

_ZH = {
    "status_save_failed": "无法保存进度或偏好设置",
    "window_title": "ChapterPaste v{version} - 分章复制助手", "btn_pick_dir": "选择章节目录",
    "btn_pick_file": "选择整本 TXT/MD", "btn_lang_toggle": "EN", "btn_theme_light": "浅色", "btn_theme_dark": "深色",
    "source_none": "尚未加载稿件", "source_loaded": "{name}（{count} 章）", "mode_3step": "三步：章号 -> 标题 -> 正文",
    "mode_2step": "两步：标题 -> 正文", "mode_2step_full": "两步：完整章名 -> 正文", "chk_topmost": "窗口置顶",
    "progress_idle": "请选择章节目录或 TXT/MD 整稿", "progress_fmt": "第 {ch} 章 / 共至第 {last} 章（{idx}/{total}）",
    "progress_prologue_fmt": "序章 / 共至第 {last} 章（{idx}/{total}）", "step_idle": "待加载", "step_num": "章号",
    "step_title": "标题", "step_full": "完整章名", "step_body": "正文", "title_hint": "支持 Chapter 1、001_Title、序章和整本稿件",
    "title_fmt_num": "第 {ch} 章：《{title}》", "title_fmt": "章名：{title} | {count} 字",
    "preview_idle": "选择上方的来源开始。当前条目会写入剪贴板，可直接按 Ctrl+V。",
    "preview_header": "【已写入剪贴板，按 Ctrl+V 粘贴】\n{preview}", "preview_done": "所有队列内容均已粘贴完成。",
    "chk_auto_win": "松开 Ctrl+V 后自动切换（F9 暂停）", "chk_auto_nonwin": "请使用上一条和下一条按钮切换",
    "btn_prev": "上一条 (F7)", "btn_next": "下一条 (F8)", "btn_recopy": "重新复制", "jump_prefix": "跳转到第",
    "jump_suffix": "章", "btn_jump": "跳转", "status_ready": "就绪", "status_copied": "已写入剪贴板",
    "status_busy": "剪贴板忙，请重新复制", "status_done": "所有章节已完成！", "status_auto_on": "自动切换：已开启",
    "status_auto_off": "自动切换：已暂停", "status_invalid_jump": "请输入有效章号", "err_load_title": "加载失败",
    "err_range_title": "范围错误", "info_done_title": "已完成", "info_done_body": "第 {first} 至 {last} 章已粘贴完成！",
    "warn_not_found_title": "未找到", "warn_not_found_body": "当前队列中没有第 {target} 章。",
    "dialog_dir_title": "选择包含章节 TXT/MD 文件的目录", "dialog_file_title": "选择要按章节标题拆分的 TXT/MD 整稿",
    "dialog_filetype_text": "文本 / Markdown 文件", "dialog_filetype_all": "所有文件",
    "err_dir_not_found": "目录不存在：{path}", "err_file_not_found": "文件不存在：{path}",
    "err_path_not_found": "路径不存在：{path}", "err_no_chapter_files": "目录中没有章节文件：{path}",
    "err_no_headings": "没有找到章节标题：{path}", "err_empty_bodies": "所有章节正文均为空：{path}",
    "err_no_range_match": "所选范围内没有章节", "err_unsupported_mode": "不支持的粘贴模式：{mode}",
}
STRINGS: Dict[str, Dict[str, str]] = {LANG_EN: dict(_COMMON), LANG_ZH: _ZH}


def ui_font_family(lang: str) -> str:
    """Choose a readable built-in font for the host platform and language."""
    if sys.platform == "darwin":
        return "PingFang SC" if lang == LANG_ZH else "Helvetica Neue"
    if sys.platform.startswith("linux"):
        return "TkDefaultFont"
    return "Microsoft YaHei UI" if lang == LANG_ZH else "Segoe UI"


def tr(lang: str, key: str, **kwargs: object) -> str:
    """Translate a key, falling back to English for unknown languages."""
    table = STRINGS.get(lang, STRINGS[DEFAULT_LANG])
    template = table.get(key, STRINGS[DEFAULT_LANG][key])
    return template.format(**kwargs) if kwargs else template
