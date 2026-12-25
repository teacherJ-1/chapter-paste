import contextlib
import io
import os
import unittest

from chapter_paste import __version__
from chapter_paste.cli import main, parse_args

SAMPLE_BOOK = os.path.join(os.path.dirname(os.path.dirname(__file__)), "examples", "sample_book.txt")


class TestCli(unittest.TestCase):
    def test_positional_source_and_options(self):
        args = parse_args(["book.md", "--start", "1", "--end", "5", "--mode", "2step", "--delay", "500", "--lang", "zh", "--theme", "dark"])
        self.assertEqual((args.source, args.start, args.end, args.mode, args.delay, args.lang, args.theme), ("book.md", 1, 5, "2step", 500, "zh", "dark"))
        self.assertEqual(parse_args(["--dir", "chapters"]).source, "chapters")

    def test_windowed_cli_without_standard_streams(self):
        for flag, code in (("--version", 0), ("--invalid", 2)):
            with self.subTest(flag=flag):
                with contextlib.redirect_stdout(None), contextlib.redirect_stderr(None):
                    with self.assertRaises(SystemExit) as caught:
                        main([flag])
                self.assertEqual(caught.exception.code, code)

    def test_version_and_invalid_delay(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as caught:
            parse_args(["--version"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn(__version__, output.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            parse_args(["--delay", "0"])
        self.assertEqual(caught.exception.code, 2)

    def test_list_and_dry_run_without_gui(self):
        for flag in ("--list", "--dry-run"):
            with self.subTest(flag=flag):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as caught:
                    main([flag, SAMPLE_BOOK, "--start", "1", "--end", "2", "--mode", "2step"])
                self.assertEqual(caught.exception.code, 0)
                text = out.getvalue()
                self.assertIn("2 chapters", text)
                self.assertIn("4 queue items", text)
                self.assertIn("第1章 雨夜旧书铺", text)
                self.assertNotIn("雾锁南浦渡", text)

        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            parse_args(["--list"])
        self.assertEqual(caught.exception.code, 2)

        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            main(["--list", os.path.join(os.path.dirname(SAMPLE_BOOK), "does_not_exist.txt")])
        self.assertEqual(caught.exception.code, 1)
        self.assertIn("Error:", err.getvalue())

    def test_pyproject_version_matches_package_version(self):
        pyproject = os.path.join(os.path.dirname(os.path.dirname(__file__)), "pyproject.toml")
        with open(pyproject, encoding="utf-8") as fh:
            for line in fh:
                if line.strip().startswith("version ="):
                    self.assertEqual(line.split("=", 1)[1].strip().strip('"'), __version__)
                    return
        self.fail("version field not found in pyproject.toml")


if __name__ == "__main__":
    unittest.main()
