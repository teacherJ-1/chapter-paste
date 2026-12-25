"""Bilingual interface text and matching light and dark themes."""

import sys
from typing import Dict

LANG_EN = "en"
LANG_ZH = "zh"
DEFAULT_LANG = LANG_EN
THEME_LIGHT = "light"
THEME_DARK = "dark"
DEFAULT_THEME = THEME_LIGHT
IS_MACOS = sys.platform == "darwin"
PASTE_SHORTCUT = "Cmd+V" if IS_MACOS else "Ctrl+V"

THEMES: Dict[str, Dict[str, str]] = {
    THEME_LIGHT: {
        "bg": "#FAF6EE", "toolbar": "#F3EDE1", "surface": "#FFFDF8",
        "border": "#24292F", "subtle_border": "#D6CFC2", "btn": "#FFFDF8", "btn_fg": "#24292F",
        "btn_hover": "#F0E8DA", "accent": "#E66424", "accent_hover": "#CF5519", "accent_fg": "#FFFFFF",
        "text": "#24292F", "muted": "#5F6B7A", "gold": "#B45309", "green": "#15803D", "red": "#DC2626",
        "badge_num": "#2563EB", "badge_title": "#D97706", "badge_body": "#059669", "badge_idle": "#64748B",
        "bar_track": "#E7DFD1", "bar_fill": "#E66424",
    },
    THEME_DARK: {
        "bg": "#1A1D26", "toolbar": "#222634", "surface": "#242836",
        "border": "#475569", "subtle_border": "#334155", "btn": "#2E3446", "btn_fg": "#E8ECF5",
        "btn_hover": "#3C445C", "accent": "#E66424", "accent_hover": "#F27435", "accent_fg": "#FFFFFF",
        "text": "#E8ECF5", "muted": "#95A0B8", "gold": "#F6C967", "green": "#7FD495", "red": "#F87171",
        "badge_num": "#3B82F6", "badge_title": "#D97706", "badge_body": "#10B981", "badge_idle": "#475569",
        "bar_track": "#2E3446", "bar_fill": "#E66424",
    },
}

_COMMON = {
    "status_save_failed": "Could not save progress or preferences",
    "window_title": "ChapterPaste v{version} - Batch Chapter Assistant",
    "btn_pick_dir": "Folder", "btn_pick_file": "Book TXT/MD", "btn_reload": "Reload",
    "btn_lang_toggle": "中文", "btn_theme_light": "Light", "btn_theme_dark": "Dark",
    "source_none": "No manuscript loaded", "source_loaded": "{name} ({count} chapters)",
    "mode_3step": "3-Step: Number -> Title -> Body", "mode_2step": "2-Step: Title -> Body",
    "mode_2step_full": "2-Step: Full Heading -> Body", "chk_topmost": "Pin",
    "lbl_range": "Range:", "btn_apply_range": "Apply", "lbl_delay": "Delay:", "lbl_delay_unit": "ms",
    "progress_idle": "Select a chapter folder or single TXT/MD file",
    "progress_fmt": "Ch. {ch} / {last} ({idx}/{total})",
    "progress_prologue_fmt": "Prologue / Ch. {last} ({idx}/{total})",
    "step_idle": "IDLE", "step_num": "Chapter number", "step_title": "Title",
    "step_full": "Heading", "step_body": "Body",
    "title_hint": "Supports Chapter 1 - Title.md, 001_Title.txt, Prologue, or merged books",
    "title_fmt_num": "Chapter {ch}: {title}", "title_fmt": "Title: {title} | {count} chars",
    "preview_idle": "Choose a source above to start. Stage an item, then paste with {paste}.",
    "preview_header": "[Ready in clipboard - press {paste} to paste]\n{preview}",
    "preview_unstaged": "[Not in clipboard yet - click Copy to stage]\n{preview}",
    "preview_done": "All queue items have been pasted.",
    "chk_auto_win": "Auto-advance after Ctrl+V release (F9 pauses)",
    "chk_auto_nonwin": "Use buttons or Left/Right/Space keys when focused",
    "btn_lock_off": "Lock Window", "btn_lock_armed": "Lock: Next Paste", "btn_lock_on": "Locked: {title}",
    "btn_prev_win": "Prev (F7)", "btn_next_win": "Next (F8)",
    "btn_prev": "Prev", "btn_next": "Next",
    "btn_stage": "Copy", "btn_recopy": "Re-copy",
    "jump_prefix": "Jump to ch.", "jump_suffix": "", "btn_jump": "Go",
    "status_ready": "Ready", "status_copied": "Copied to clipboard",
    "status_staged_pending": "Loaded - click Copy to stage",
    "status_clipboard_external": "Clipboard changed externally - paused advance",
    "status_window_locked": "Locked to: {title}",
    "status_window_lock_armed": "Will lock to next paste window",
    "status_window_lock_off": "Window lock: OFF",
    "status_window_ignored": "Ignored Ctrl+V (other window)",
    "status_reloaded": "Reloaded manuscript",
    "status_range_invalid": "Enter valid start/end chapters",
    "status_delay_invalid": "Delay must be {min}-{max} ms",
    "status_delay_updated": "Delay: {ms} ms",
    "status_busy": "Clipboard busy - click Re-copy",
    "status_done": "All chapters done!",
    "status_auto_on": "Auto-advance: ON", "status_auto_off": "Auto-advance: PAUSED",
    "status_invalid_jump": "Enter a valid chapter number",
    "err_load_title": "Load Failed", "err_range_title": "Range Error",
    "warn_not_found_title": "Not Found", "warn_not_found_body": "Chapter {target} is not in the current queue.",
    "dialog_dir_title": "Select folder containing chapter TXT/MD files",
    "dialog_file_title": "Select merged TXT/MD manuscript",
    "dialog_filetype_text": "Text / Markdown files", "dialog_filetype_all": "All files",
    "err_dir_not_found": "Directory not found: {path}", "err_file_not_found": "File not found: {path}",
    "err_path_not_found": "Path not found: {path}", "err_no_chapter_files": "No chapter files found in {path}",
    "err_no_headings": "No chapter headings found in {path}",
    "err_empty_bodies": "All chapter headings have empty bodies in {path}",
    "err_no_range_match": "No chapters match the selected range",
    "err_unsupported_mode": "Unsupported paste mode: {mode}",
}

_ZH = {
    "status_save_failed": "无法保存进度或偏好设置",
    "window_title": "ChapterPaste v{version} - 分章复制助手",
    "btn_pick_dir": "章节目录", "btn_pick_file": "整本 TXT/MD", "btn_reload": "重载",
    "btn_lang_toggle": "EN", "btn_theme_light": "浅色", "btn_theme_dark": "深色",
    "source_none": "尚未加载稿件", "source_loaded": "{name}（{count} 章）",
    "mode_3step": "三步：章号 -> 标题 -> 正文", "mode_2step": "两步：标题 -> 正文",
    "mode_2step_full": "两步：完整章名 -> 正文", "chk_topmost": "置顶",
    "lbl_range": "范围：", "btn_apply_range": "应用", "lbl_delay": "延迟：", "lbl_delay_unit": "ms",
    "progress_idle": "请选择章节目录或 TXT/MD 整稿",
    "progress_fmt": "第 {ch} 章 / 共至第 {last} 章（{idx}/{total}）",
    "progress_prologue_fmt": "序章 / 共至第 {last} 章（{idx}/{total}）",
    "step_idle": "待加载", "step_num": "章号", "step_title": "标题",
    "step_full": "完整章名", "step_body": "正文",
    "title_hint": "支持 Chapter 1、001_Title、第一章、序章和整本稿件",
    "title_fmt_num": "第 {ch} 章：《{title}》", "title_fmt": "章名：{title} | {count} 字",
    "preview_idle": "选择上方来源开始。复制当前条目后即可按 {paste} 粘贴。",
    "preview_header": "【已写入剪贴板，按 {paste} 粘贴】\n{preview}",
    "preview_unstaged": "【尚未写入剪贴板，点击「复制」载入】\n{preview}",
    "preview_done": "所有队列内容均已粘贴完成。",
    "chk_auto_win": "松开 Ctrl+V 后自动切换（F9 暂停）",
    "chk_auto_nonwin": "窗口激活时可用按钮或方向键/空格切换",
    "btn_lock_off": "锁定窗口", "btn_lock_armed": "等待粘贴锁定", "btn_lock_on": "已锁：{title}",
    "btn_prev_win": "上一条 (F7)", "btn_next_win": "下一条 (F8)",
    "btn_prev": "上一条", "btn_next": "下一条",
    "btn_stage": "复制", "btn_recopy": "重新复制",
    "jump_prefix": "跳转到第", "jump_suffix": "章", "btn_jump": "跳转",
    "status_ready": "就绪", "status_copied": "已写入剪贴板",
    "status_staged_pending": "已载入，点击「复制」开始",
    "status_clipboard_external": "剪贴板已被外部修改，已暂停切换",
    "status_window_locked": "已锁定窗口：{title}",
    "status_window_lock_armed": "将在下次粘贴时锁定目标窗口",
    "status_window_lock_off": "窗口锁定：已关闭",
    "status_window_ignored": "已忽略非锁定窗口的 Ctrl+V",
    "status_reloaded": "已重新加载稿件",
    "status_range_invalid": "请输入有效的起止章号",
    "status_delay_invalid": "延迟需在 {min}-{max} ms 之间",
    "status_delay_updated": "延迟：{ms} ms",
    "status_busy": "剪贴板忙，请重新复制",
    "status_done": "所有章节已完成！",
    "status_auto_on": "自动切换：已开启", "status_auto_off": "自动切换：已暂停",
    "status_invalid_jump": "请输入有效章号",
    "err_load_title": "加载失败", "err_range_title": "范围错误",
    "warn_not_found_title": "未找到", "warn_not_found_body": "当前队列中没有第 {target} 章。",
    "dialog_dir_title": "选择包含章节 TXT/MD 文件的目录",
    "dialog_file_title": "选择要按章节标题拆分的 TXT/MD 整稿",
    "dialog_filetype_text": "文本 / Markdown 文件", "dialog_filetype_all": "所有文件",
    "err_dir_not_found": "目录不存在：{path}", "err_file_not_found": "文件不存在：{path}",
    "err_path_not_found": "路径不存在：{path}", "err_no_chapter_files": "目录中没有章节文件：{path}",
    "err_no_headings": "没有找到章节标题：{path}",
    "err_empty_bodies": "所有章节正文均为空：{path}",
    "err_no_range_match": "所选范围内没有章节",
    "err_unsupported_mode": "不支持的粘贴模式：{mode}",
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
