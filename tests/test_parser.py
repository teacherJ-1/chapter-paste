import os
import tempfile
import unittest

from chapter_paste.numerals import parse_cjk_numeral, parse_roman_numeral
from chapter_paste.parser import (
    MODE_2STEP, MODE_2STEP_FULLTITLE, MODE_3STEP, Chapter, ChapterParseError,
    build_queue, count_non_whitespace, load_chapters_from_dir, load_chapters_from_file,
    parse_chapter_filename, read_text_auto,
)


class TestParser(unittest.TestCase):
    def test_cjk_and_roman_numerals(self):
        cjk_cases = {
            "〇": 0, "零": 0, "一": 1, "十": 10, "十二": 12, "二十": 20,
            "一百零三": 103, "一零三": 103, "二百五": 250, "两百零一": 201,
            "一千零五": 1005, "一千二百三十四": 1234, "一万二": 12000,
            "百": None, "十百": None, "abc": None, "": None,
        }
        for token, expected in cjk_cases.items():
            with self.subTest(cjk=token):
                self.assertEqual(parse_cjk_numeral(token), expected)

        roman_cases = {"I": 1, "IV": 4, "IX": 9, "XII": 12, "XLII": 42, "MCM": 1900, "IIV": None, "IC": None, "": None}
        for token, expected in roman_cases.items():
            with self.subTest(roman=token):
                self.assertEqual(parse_roman_numeral(token), expected)

    def test_filename_formats_and_date_exclusion(self):
        cases = {
            "第1章雨夜.txt": (1, "雨夜"), "第12章-风起.md": (12, "风起"),
            "第十二章_归途.txt": (12, "归途"), "第一百零三章 黎明.md": (103, "黎明"),
            "Chapter 4 - Dawn.txt": (4, "Dawn"), "Chapter IV - Dawn.md": (4, "Dawn"),
            "Chapter XII.txt": (12, ""), "ch08_finale.md": (8, "finale"),
            "001.5_番外.txt": (1, "番外"), "009.txt": (9, ""),
            "Prologue - Spark.md": (0, "Spark"), "楔子_旧梦.txt": (0, "旧梦"),
            "尾声_告别.txt": (0, "告别"), "Epilogue - Home.md": (0, "Home"),
            "prologues.txt": None, "prologue2.txt": None, "participle.md": None,
            "2026-01-01-outline.md": None, "1.2.3_release.txt": None,
            "notes.pdf": None, "README.txt": None,
        }
        for filename, expected in cases.items():
            with self.subTest(filename=filename):
                self.assertEqual(parse_chapter_filename(filename), expected)

    def test_decimal_chapter_sorts_after_ch1_and_before_ch2(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        files = (
            ("Prologue.md", "Preface"),
            ("序章.txt", "序文"),
            ("002_继续.txt", "Chapter two"),
            ("001.5_番外.txt", "Side story"),
            ("001_开篇.txt", "Opening"),
            ("尾声_告别.txt", "Closing"),
        )
        for name, body in files:
            with open(os.path.join(root, name), "w", encoding="utf-8", newline="") as stream:
                stream.write(body)
        chapters = load_chapters_from_dir(root)
        self.assertEqual(
            [item.source_name for item in chapters],
            ["Prologue.md", "序章.txt", "001_开篇.txt", "001.5_番外.txt", "002_继续.txt", "尾声_告别.txt"],
        )
        side = chapters[3]
        self.assertEqual((side.number, side.sub_number, side.title), (1, "5", "番外"))
        self.assertEqual(side.display_number, "1.5")
        self.assertEqual(side.full_title, "第1.5章 番外")
        self.assertEqual(chapters[-1].full_title, "尾声 告别")

    def test_duplicate_heading_stripping_with_windows_illegal_punctuation(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        with open(os.path.join(root, "第1章_谁在门外.txt"), "w", encoding="utf-8", newline="") as stream:
            stream.write("第1章 谁在门外？\n夜色沉沉。")
        with open(os.path.join(root, "Chapter 2 - What Happened.md"), "w", encoding="utf-8", newline="") as stream:
            stream.write("# Chapter 2: What Happened?\nRain fell.")
        chapters = load_chapters_from_dir(root)
        self.assertEqual(chapters[0].title, "谁在门外？")
        self.assertEqual(chapters[0].body, "夜色沉沉。")
        self.assertEqual(chapters[1].title, "What Happened?")
        self.assertEqual(chapters[1].body, "Rain fell.")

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

    def test_file_headings_questions_exclamations_and_false_positive_guards(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "book.md")
        manuscript = "\n".join([
            "---",
            "title: Chapter 99 Fake Frontmatter",
            "---",
            "序章 雾起",
            "Prologue was written in a hurry.",
            "序章 写到这里他忽然停了下来，望着窗外的雨。",
            "",
            "第1章 谁在门外？",
            "第1句话他没说出口。",
            "第1话他没说出口。",
            "第1章的伏笔还没回收。",
            "```markdown",
            "## Chapter 88 Inside Code Block",
            "第99章 代码块里的假标题",
            "```",
            "Part 2 of his plan failed.",
            "Chapter 2 is it really over?",
            "",
            "Chapter 3 What Happened?",
            "Body of chapter three.",
            "",
            "Chapter IV - Run!",
            "Body of chapter four.",
            "",
            "第一百零三章 终局！",
            "正文。",
            "",
            "尾声 告别",
            "天亮了。",
        ])
        with open(path, "w", encoding="utf-8", newline="") as stream:
            stream.write(manuscript)
        chapters = load_chapters_from_file(path)
        self.assertEqual([c.number for c in chapters], [0, 1, 3, 4, 103, 104])
        self.assertEqual([c.title for c in chapters], ["雾起", "谁在门外？", "What Happened?", "Run!", "终局！", "告别"])
        self.assertIn("Prologue was written in a hurry.", chapters[0].body)
        self.assertIn("第1章的伏笔还没回收。", chapters[1].body)
        self.assertIn("## Chapter 88 Inside Code Block", chapters[1].body)
        self.assertIn("Chapter 2 is it really over?", chapters[1].body)
        self.assertEqual(chapters[-1].full_title, "尾声 告别")

    def test_full_title_preserves_original_unit_labels(self):
        self.assertEqual(Chapter(1, "Chapter 1", "body").full_title, "Chapter 1")
        self.assertEqual(Chapter(1, "第1章", "body", "第1章Start.txt").full_title, "第1章")
        self.assertEqual(Chapter(1, "雨夜", "body", "第1章雨夜.txt").full_title, "第1章 雨夜")
        self.assertEqual(Chapter(0, "序章", "body").full_title, "序章")

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "units.md")
        with open(path, "w", encoding="utf-8", newline="") as stream:
            stream.write(
                "第1卷 初入江湖\n卷正文\n\n第三回 桃园结义\n回正文\n\n"
                "Episode 4 - The Signal\nEp body\n\nPart II: Awakening\nPart body\n"
            )
        chapters = load_chapters_from_file(path)
        self.assertEqual(
            [c.full_title for c in chapters],
            ["第1卷 初入江湖", "第3回 桃园结义", "Episode 4: The Signal", "Part 2: Awakening"],
        )

    def test_encodings_utf32_utf16_utf8_cp1252_and_gb18030(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        cp1252_sample = "Chapter 1\n\u201cDon\u2019t go,\u201d she said \u2014 caf\u00e9.".encode("cp1252")
        cases = (
            ("utf32le.txt", "你好".encode("utf-32"), "你好"),
            ("utf32be.txt", b"\x00\x00\xfe\xff" + "世界".encode("utf-32-be"), "世界"),
            ("utf16.txt", "你好".encode("utf-16"), "你好"),
            ("bom.txt", b"\xef\xbb\xbfhello\x00", "hello"),
            ("gb.txt", "中文测试".encode("gb18030"), "中文测试"),
            ("cp1252.txt", cp1252_sample, "Chapter 1\n\u201cDon\u2019t go,\u201d she said \u2014 caf\u00e9."),
        )
        for name, data, expected in cases:
            with self.subTest(name=name):
                path = os.path.join(root, name)
                with open(path, "wb") as stream:
                    stream.write(data)
                result = read_text_auto(path)
                self.assertEqual(result, expected)
                self.assertNotIn("\x00", result)

    def test_errors_are_structured(self):
        with self.assertRaises(ChapterParseError) as caught:
            build_queue([Chapter(1, "one", "body")], mode="bad")
        self.assertEqual(caught.exception.code, "err_unsupported_mode")
        self.assertEqual(caught.exception.params["mode"], "bad")

    def test_queue_modes_cache_counts_and_decimal_step_num(self):
        chapter = Chapter(1, "First", "body text", sub_number="5")
        queue = build_queue([chapter], mode=MODE_3STEP)
        self.assertEqual(queue[0].value, "1.5")
        self.assertEqual([item.char_count for item in queue], [3, 5, 8])
        self.assertEqual(len(build_queue([chapter], mode=MODE_2STEP)), 2)
        self.assertEqual(build_queue([chapter], mode=MODE_2STEP_FULLTITLE)[0].value, "Chapter 1.5: First")
        self.assertEqual(count_non_whitespace("a b\n中"), 3)


if __name__ == "__main__":
    unittest.main()
