import tempfile
import os
import unittest

from chapter_paste.parser import (
    MODE_2STEP, MODE_2STEP_FULLTITLE, MODE_3STEP, Chapter, ChapterParseError,
    build_queue, count_non_whitespace, load_chapters_from_dir, load_chapters_from_file,
    parse_chapter_filename, read_text_auto,
)

class TestParser(unittest.TestCase):
    def test_filename_formats_and_date_exclusion(self):
        cases = {
            "第1章雨夜.txt": (1, "雨夜"), "第12章-风起.md": (12, "风起"),
            "Chapter 4 - Dawn.txt": (4, "Dawn"), "ch08_finale.md": (8, "finale"),
            "009.txt": (9, ""), "Prologue - Spark.md": (0, "Spark"),
            "prologues.txt": None, "prologue2.txt": None, "2026-01-01-outline.md": None,
            "notes.pdf": None, "README.txt": None,
        }
        for filename, expected in cases.items():
            with self.subTest(filename=filename):
                self.assertEqual(parse_chapter_filename(filename), expected)

    def test_duplicate_numbers_are_preserved_and_sorted(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        for name, body in (("Prologue.md", "Preface"), ("序章.txt", "序文"), ("001.5_番外.txt", "Side story"), ("001_开篇.txt", "Opening")):
            with open(os.path.join(root, name), "w", encoding="utf-8", newline="") as stream:
                stream.write(body)
        chapters = load_chapters_from_dir(root)
        self.assertEqual(len(chapters), 4)
        self.assertEqual([item.source_name for item in chapters], ["Prologue.md", "序章.txt", "001.5_番外.txt", "001_开篇.txt"])

    def test_directory_skips_empty_body_and_preserves_fullwidth_indent(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        with open(os.path.join(root, "001.txt"), "w", encoding="utf-8", newline="") as stream:
            stream.write("\n\n　　第一段\r\n\r\n第二段\r\n\n")
        with open(os.path.join(root, "002.txt"), "w", encoding="utf-8", newline="") as stream:
            stream.write("第2章\n \n")
        chapters = load_chapters_from_dir(root)
        self.assertEqual(len(chapters), 1)
        self.assertEqual(chapters[0].body, "　　第一段\n\n第二段")

    def test_file_heading_and_body_false_positive(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "book.md")
        with open(path, "w", encoding="utf-8", newline="") as stream:
            stream.write("前言\n\n第1章雨夜\n正文\nPart 2 of his plan failed.\n## Chapter 2 - Dawn\nNext")
        chapters = load_chapters_from_file(path)
        self.assertEqual([item.number for item in chapters], [1, 2])
        self.assertIn("Part 2 of his plan failed.", chapters[0].body)
        self.assertEqual(chapters[0].title, "雨夜")

    def test_full_title_defaults_and_cjk_source(self):
        self.assertEqual(Chapter(1, "Chapter 1", "body").full_title, "Chapter 1")
        self.assertEqual(Chapter(1, "第1章", "body", "第1章Start.txt").full_title, "第1章")
        self.assertEqual(Chapter(1, "雨夜", "body", "第1章雨夜.txt").full_title, "第1章 雨夜")
        self.assertEqual(Chapter(0, "序章", "body").full_title, "序章")

    def test_encodings_and_nul_removal(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        cases = (("utf16.txt", "你好".encode("utf-16")), ("bom.txt", b"\xef\xbb\xbfhello\x00"), ("gb.txt", "中文".encode("gb18030")))
        for name, data in cases:
            path = os.path.join(root, name)
            with open(path, "wb") as stream:
                stream.write(data)
            result = read_text_auto(path)
            self.assertTrue(result.startswith("你好" if name == "utf16.txt" else "hello" if name == "bom.txt" else "中文"))
            self.assertNotIn("\x00", result)

    def test_errors_are_structured(self):
        with self.assertRaises(ChapterParseError) as caught:
            build_queue([Chapter(1, "one", "body")], mode="bad")
        self.assertEqual(caught.exception.code, "err_unsupported_mode")
        self.assertEqual(caught.exception.params["mode"], "bad")

    def test_queue_modes_cache_counts(self):
        chapter = Chapter(1, "First", "body text")
        queue = build_queue([chapter], mode=MODE_3STEP)
        self.assertEqual([item.char_count for item in queue], [1, 5, 8])
        self.assertEqual(len(build_queue([chapter], mode=MODE_2STEP)), 2)
        self.assertEqual(build_queue([chapter], mode=MODE_2STEP_FULLTITLE)[0].value, "Chapter 1: First")
        self.assertEqual(count_non_whitespace("a b\n中"), 3)


if __name__ == "__main__":
    unittest.main()
