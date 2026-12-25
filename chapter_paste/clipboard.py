"""Clipboard access, history exclusion, sequence tracking, and Win32 window queries."""

import ctypes
import struct
import sys
import time
from typing import List, Optional, Tuple

from .constants import CLIPBOARD_RETRIES, CLIPBOARD_RETRY_DELAY_SEC

IS_WINDOWS = sys.platform == "win32"

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
GA_ROOT = 2

# Standard Windows clipboard privacy/exclusion formats (MSDN Clipboard Formats).
_EXCLUSION_SPECS: Tuple[Tuple[str, bytes], ...] = (
    ("CanIncludeInClipboardHistory", struct.pack("<I", 0)),
    ("CanUploadToCloudClipboard", struct.pack("<I", 0)),
    ("ExcludeClipboardContentFromMonitorProcessing", struct.pack("<I", 1)),
)
_exclusion_formats: Optional[List[Tuple[int, bytes]]] = None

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
    _user32.GetClipboardSequenceNumber.argtypes = []
    _user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
    _user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    _user32.RegisterClipboardFormatW.restype = wintypes.UINT
    _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    _user32.GetAsyncKeyState.restype = ctypes.c_short
    _user32.GetForegroundWindow.argtypes = []
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _user32.GetWindowTextLengthW.restype = ctypes.c_int
    _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetWindowTextW.restype = ctypes.c_int
    _user32.IsWindow.argtypes = [wintypes.HWND]
    _user32.IsWindow.restype = wintypes.BOOL
    _user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    _user32.GetAncestor.restype = wintypes.HWND
    _kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    _kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    _kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalLock.restype = wintypes.LPVOID
    _kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalUnlock.restype = wintypes.BOOL
    _kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalFree.restype = wintypes.HGLOBAL


def _get_exclusion_formats() -> List[Tuple[int, bytes]]:
    global _exclusion_formats
    if not IS_WINDOWS:
        return []
    if _exclusion_formats is None:
        resolved: List[Tuple[int, bytes]] = []
        for name, payload in _EXCLUSION_SPECS:
            fmt = int(_user32.RegisterClipboardFormatW(name))
            if fmt:
                resolved.append((fmt, payload))
        _exclusion_formats = resolved
    return _exclusion_formats


def _write_clipboard_format(fmt: int, payload: bytes) -> bool:
    handle = _kernel32.GlobalAlloc(GMEM_MOVEABLE, len(payload))
    if not handle:
        return False
    owned = False
    try:
        pointer = _kernel32.GlobalLock(handle)
        if not pointer:
            return False
        try:
            ctypes.memmove(pointer, payload, len(payload))
        finally:
            _kernel32.GlobalUnlock(handle)
        if not _user32.SetClipboardData(fmt, handle):
            return False
        owned = True
        return True
    finally:
        if not owned:
            _kernel32.GlobalFree(handle)


def set_clipboard_text(text: str, tk_root: Optional[object] = None, retries: int = CLIPBOARD_RETRIES) -> bool:
    """Copy normalized Unicode text and mark it excluded from clipboard history."""
    normalized = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    if IS_WINDOWS:
        hwnd = None
        if tk_root is not None:
            try:
                hwnd = int(tk_root.winfo_id()) or None
            except Exception:
                hwnd = None
        data = (normalized.replace("\n", "\r\n") + "\x00").encode("utf-16-le")
        attempts = max(1, retries)
        for attempt in range(attempts):
            opened = False
            wrote_text = False
            try:
                if not _user32.OpenClipboard(hwnd):
                    continue
                opened = True
                if not _user32.EmptyClipboard():
                    continue
                if not _write_clipboard_format(CF_UNICODETEXT, data):
                    continue
                wrote_text = True
                for fmt, payload in _get_exclusion_formats():
                    _write_clipboard_format(fmt, payload)
                return True
            finally:
                if opened:
                    _user32.CloseClipboard()
                if not wrote_text and attempt + 1 < attempts:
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


def get_clipboard_sequence_number() -> Optional[int]:
    """Return the Windows clipboard sequence counter, or None on other platforms."""
    if not IS_WINDOWS:
        return None
    return int(_user32.GetClipboardSequenceNumber())


def get_async_key_state(vk_code: int) -> int:
    """Return raw 16-bit GetAsyncKeyState bitmask on Windows, or 0 elsewhere."""
    if not IS_WINDOWS:
        return 0
    return int(_user32.GetAsyncKeyState(vk_code)) & 0xFFFF


def is_key_down(vk_code: int) -> bool:
    """Return whether a virtual key is currently held on Windows."""
    return (get_async_key_state(vk_code) & 0x8000) != 0


def get_foreground_window() -> Optional[int]:
    """Return the active foreground window HWND on Windows, or None."""
    if not IS_WINDOWS:
        return None
    hwnd = _user32.GetForegroundWindow()
    return int(hwnd) if hwnd else None


def is_window_valid(hwnd: Optional[int]) -> bool:
    """Return whether an HWND still refers to an existing Windows window."""
    if not IS_WINDOWS or not hwnd:
        return False
    return bool(_user32.IsWindow(hwnd))


def get_window_title(hwnd: int) -> str:
    """Return the title text for a Windows HWND, or empty string."""
    if not IS_WINDOWS or not hwnd:
        return ""
    length = int(_user32.GetWindowTextLengthW(hwnd))
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value.strip()


def get_root_window_handle(tk_root: Optional[object]) -> Optional[int]:
    """Resolve a Tkinter root's top-level Win32 HWND for foreground comparison."""
    if not IS_WINDOWS or tk_root is None:
        return None
    try:
        hwnd = int(tk_root.winfo_id())
    except Exception:
        return None
    if not hwnd:
        return None
    top = _user32.GetAncestor(hwnd, GA_ROOT)
    return int(top) if top else hwnd
