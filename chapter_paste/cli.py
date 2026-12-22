"""Command line parsing kept independent from tkinter startup."""

import argparse
import sys
from typing import List, Optional

from . import __version__
from .constants import DEFAULT_DELAY_MS
from .i18n import LANG_EN, LANG_ZH, THEME_DARK, THEME_LIGHT
from .parser import MODE_2STEP, MODE_2STEP_FULLTITLE, MODE_3STEP

ALL_MODES = [MODE_3STEP, MODE_2STEP, MODE_2STEP_FULLTITLE]


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="chapter-paste", description="Floating manuscript chapter clipboard helper.")
    parser.add_argument("source_pos", nargs="?", help="Chapter folder or merged TXT/MD manuscript.")
    parser.add_argument("--dir", "-d", dest="source", help="Chapter folder or merged TXT/MD manuscript.")
    parser.add_argument("--start", type=int, default=None, help="First chapter number, inclusive.")
    parser.add_argument("--end", type=int, default=None, help="Last chapter number, inclusive.")
    parser.add_argument("--mode", choices=ALL_MODES, default=None)
    parser.add_argument("--lang", choices=[LANG_EN, LANG_ZH], default=None)
    parser.add_argument("--theme", choices=[THEME_LIGHT, THEME_DARK], default=None)
    parser.add_argument("--delay", type=int, default=DEFAULT_DELAY_MS, help="Delay after Ctrl+V is released, in milliseconds.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    if args.source and args.source_pos:
        parser.error("provide the source either positionally or with --dir, not both")
    args.source = args.source or args.source_pos
    if args.delay <= 0:
        parser.error("--delay must be positive")
    return args


def main(argv: Optional[List[str]] = None) -> None:
    if sys.stdout is None or sys.stderr is None:
        import io
        from contextlib import redirect_stderr, redirect_stdout

        stdout = io.StringIO() if sys.stdout is None else sys.stdout
        stderr = io.StringIO() if sys.stderr is None else sys.stderr
        with redirect_stdout(stdout), redirect_stderr(stderr):
            args = parse_args(argv)
    else:
        args = parse_args(argv)
    from .app import ChapterPasteApp

    ChapterPasteApp(
        source_path=args.source, start_ch=args.start, end_ch=args.end, mode=args.mode,
        delay_ms=args.delay, lang=args.lang, theme=args.theme,
    ).run()


if __name__ == "__main__":
    main()
