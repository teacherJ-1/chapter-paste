import struct
import unittest
from unittest.mock import patch

from chapter_paste import clipboard
from chapter_paste.clipboard import get_clipboard_sequence_number, set_clipboard_text


class FakeRoot:
    def __init__(self):
        self.value = None
        self.idle_updates = 0

    def clipboard_clear(self):
        self.value = ""

    def clipboard_append(self, value):
        self.value += value

    def update_idletasks(self):
        self.idle_updates += 1

    def update(self):
        raise AssertionError("full event loop update must not be used")


class _FakeUser32:
    def __init__(self):
        self.formats = {}
        self.written = []
        self.seq = 42
        self._next_fmt = 0xC001

    def OpenClipboard(self, _hwnd):
        return 1

    def EmptyClipboard(self):
        return 1

    def CloseClipboard(self):
        return 1

    def RegisterClipboardFormatW(self, name):
        if name not in self.formats:
            self.formats[name] = self._next_fmt
            self._next_fmt += 1
        return self.formats[name]

    def SetClipboardData(self, fmt, handle):
        self.written.append((fmt, handle))
        return handle

    def GetClipboardSequenceNumber(self):
        return self.seq


class _FakeKernel32:
    def __init__(self):
        self.buffers = {}
        self._next = 100

    def GlobalAlloc(self, _flags, size):
        handle = self._next
        self._next += 1
        self.buffers[handle] = bytearray(size)
        return handle

    def GlobalLock(self, handle):
        return handle

    def GlobalUnlock(self, _handle):
        return 1

    def GlobalFree(self, handle):
        self.buffers.pop(handle, None)
        return 0


class TestClipboard(unittest.TestCase):
    def test_non_windows_normalizes_and_strips_nul(self):
        root = FakeRoot()
        with patch.object(clipboard, "IS_WINDOWS", False):
            self.assertTrue(set_clipboard_text("a\x00\r\nb\rc", root))
            self.assertIsNone(get_clipboard_sequence_number())
        self.assertEqual(root.value, "a\nb\nc")
        self.assertEqual(root.idle_updates, 1)

    def test_windows_writes_history_exclusion_formats_and_reads_sequence(self):
        fake_user32 = _FakeUser32()
        fake_kernel32 = _FakeKernel32()
        copied_bytes = {}

        def fake_memmove(handle, data, _size):
            copied_bytes[handle] = bytes(data)

        with (
            patch.object(clipboard, "IS_WINDOWS", True),
            patch.object(clipboard, "_user32", fake_user32, create=True),
            patch.object(clipboard, "_kernel32", fake_kernel32, create=True),
            patch.object(clipboard, "_exclusion_formats", None),
            patch.object(clipboard.ctypes, "memmove", fake_memmove),
        ):
            self.assertTrue(set_clipboard_text("hello\nworld", retries=1))
            self.assertEqual(get_clipboard_sequence_number(), 42)

        written_by_fmt = {fmt: copied_bytes[handle] for fmt, handle in fake_user32.written}
        self.assertEqual(written_by_fmt[clipboard.CF_UNICODETEXT], "hello\r\nworld\x00".encode("utf-16-le"))
        self.assertEqual(written_by_fmt[fake_user32.formats["CanIncludeInClipboardHistory"]], struct.pack("<I", 0))
        self.assertEqual(written_by_fmt[fake_user32.formats["CanUploadToCloudClipboard"]], struct.pack("<I", 0))
        self.assertEqual(
            written_by_fmt[fake_user32.formats["ExcludeClipboardContentFromMonitorProcessing"]],
            struct.pack("<I", 1),
        )


if __name__ == "__main__":
    unittest.main()
