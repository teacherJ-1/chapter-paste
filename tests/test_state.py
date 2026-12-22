import json
import tempfile
import os
import unittest

from chapter_paste.parser import Chapter, build_queue
from chapter_paste.state import ProgressStore, _source_key

class TestProgressStore(unittest.TestCase):
    def test_atomic_save_schema_recovery_and_temp_cleanup(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        store = ProgressStore(path)
        store.save("book", "3step", 2, 1, step_index=3)
        self.assertFalse(any(name.endswith(".tmp") for name in os.listdir(root)))
        with open(path, encoding="utf-8", newline="") as stream:
            self.assertEqual(json.load(stream)["books"][_source_key("book", "3step")]["idx"], 2)
        for data in ({"books": None}, {"books": {_source_key("book", "3step"): {"idx": "bad"}}}, []):
            with open(path, "w", encoding="utf-8", newline="") as stream:
                json.dump(data, stream)
            recovered = ProgressStore(path)
            self.assertEqual(recovered.get_index("book", "3step", 10), 0)

    def test_ranges_and_queue_alignment(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        full = build_queue([Chapter(1, "one", "body"), Chapter(2, "two", "body")])
        store = ProgressStore(path)
        store.save("book", "3step", 5, 2, step_index=3, start_ch=1, end_ch=2)
        shifted = build_queue([Chapter(0, "prologue", "body"), Chapter(1, "one", "body"), Chapter(2, "two", "body")])
        self.assertEqual(store.get_index("book", "3step", len(shifted), start_ch=1, end_ch=2, queue=shifted), 8)
        self.assertEqual(store.get_index("book", "3step", len(full), start_ch=1, end_ch=2, queue=full), 5)
        store.save("book", "3step", 1, 1, start_ch=1, end_ch=2)
        self.assertEqual(store.get_index("book", "3step", 6, start_ch=1, end_ch=2), 1)

    def test_instances_merge_independent_book_updates(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        first, second = ProgressStore(path), ProgressStore(path)
        first.save("a", "3step", 1, 1)
        second.save("b", "3step", 2, 1)
        result = ProgressStore(path)
        self.assertEqual(result.get_index("a", "3step", 10), 1)
        self.assertEqual(result.get_index("b", "3step", 10), 2)

    def test_invalid_preferences_fall_back(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        with open(path, "w", encoding="utf-8", newline="") as stream:
            json.dump({"last_lang": [], "last_theme": "other"}, stream)
        store = ProgressStore(path)
        self.assertEqual((store.last_lang, store.last_theme), ("en", "light"))


if __name__ == "__main__":
    unittest.main()
