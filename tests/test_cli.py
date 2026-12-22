from chapter_paste import __version__
import contextlib
import io
import unittest

from chapter_paste.cli import main, parse_args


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


if __name__ == "__main__":
    unittest.main()
