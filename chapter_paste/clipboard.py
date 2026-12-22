"""Clipboard access and injectable keyboard edge tracking."""

import ctypes
import sys
import time
from typing import Callable, Optional

from .constants import CLIPBOARD_RETRIES, CLIPBOARD_RETRY_DELAY_SEC

IS_WINDOWS = sys.platform == "win32"

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

if IS_WINDOWS:
    from ctypes import wintypes

    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32
    _user32.OpenClipboard.argtypes = [wintypes.HWND]
    _user32.OpenClipboard.restype = wintypes.BOOL
    _user32.EmptyClipboard.argtypes = []
    _user32.EmptyClipboard.restype = wintypes.BOOL
    _user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    _user32.SetClipboardData.restype = wintypes.HANDLE
    _user32.CloseClipboard.argtypes = []
    _user32.CloseClipboard.restype = wintypes.BOOL
    _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    _user32.GetAsyncKeyState.restype = ctypes.c_short
    _kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    _kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    _kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalLock.restype = wintypes.LPVOID
    _kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalUnlock.restype = wintypes.BOOL
    _kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalFree.restype = wintypes.HGLOBAL


def set_clipboard_text(text: str, tk_root: Optional[object] = None, retries: int = CLIPBOARD_RETRIES) -> bool:
    """Copy normalized Unicode text with retries when the clipboard is busy."""
    normalized = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    if IS_WINDOWS:
        hwnd = None
        if tk_root is not None:
            try:
                hwnd = int(tk_root.winfo_id()) or None
            except Exception:
                hwnd = None
        data = (normalized.replace("\n", "\r\n") + "\x00").encode("utf-16-le")
        for attempt in range(max(1, retries)):
            opened = False
            handle = None
            owned_by_clipboard = False
            try:
                if not _user32.OpenClipboard(hwnd):
                    continue
                opened = True
                if not _user32.EmptyClipboard():
                    continue
                handle = _kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
                if not handle:
                    continue
                pointer = _kernel32.GlobalLock(handle)
                if not pointer:
                    continue
                try:
                    ctypes.memmove(pointer, data, len(data))
                finally:
                    _kernel32.GlobalUnlock(handle)
                if not _user32.SetClipboardData(CF_UNICODETEXT, handle):
                    continue
                owned_by_clipboard = True
                return True
            finally:
                if opened:
                    _user32.CloseClipboard()
                if handle and not owned_by_clipboard:
                    _kernel32.GlobalFree(handle)
                if not owned_by_clipboard and attempt + 1 < max(1, retries):
                    time.sleep(CLIPBOARD_RETRY_DELAY_SEC)
        return False
    if tk_root is None:
        return False
    try:
        tk_root.clipboard_clear()
        tk_root.clipboard_append(normalized)
        tk_root.update_idletasks()
        return True
    except Exception:
        return False


def is_key_down(vk_code: int) -> bool:
    """Return whether a virtual key is currently held on Windows."""
    return IS_WINDOWS and (_user32.GetAsyncKeyState(vk_code) & 0x8000) != 0


class KeyEdgeTracker:
    """Track rising key edges using a replaceable key-state function."""

    def __init__(self, key_checker: Callable[[int], bool] = is_key_down):
        self.key_checker = key_checker
        self._prev = {}

    def reset(self) -> None:
        self._prev.clear()

    def just_pressed(self, vk_code: int) -> bool:
        down = bool(self.key_checker(vk_code))
        previous = self._prev.get(vk_code, False)
        self._prev[vk_code] = down
        return down and not previous
