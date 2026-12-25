"""Command line parsing kept independent from tkinter startup."""

import argparse
import sys
from typing import List, Optional

from . import __version__
from .constants import DEFAULT_DELAY_MS
from .i18n import LANG_EN, LANG_ZH, THEME_DARK, THEME_LIGHT
from .parser import (
    MODE_2STEP, MODE_2STEP_FULLTITLE, MODE_3STEP,
    build_queue, count_non_whitespace, load_chapters,
)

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
    parser.add_argument(
        "--list", "--dry-run", dest="list_only", action="store_true",
        help="Parse and list detected chapters in the terminal without opening the GUI.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    if args.source and args.source_pos:
        parser.error("provide the source either positionally or with --dir, not both")
    args.source = args.source or args.source_pos
    if args.delay <= 0:
        parser.error("--delay must be positive")
    if args.list_only and not args.source:
        parser.error("--list/--dry-run requires a source path")
    return args


def _safe_write(stream, text: str) -> None:
    if stream is None:
        return
    try:
        stream.write(text)
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "utf-8"
        stream.write(text.encode(encoding, errors="replace").decode(encoding, errors="replace"))


def _run_list(args: argparse.Namespace) -> int:
    mode = args.mode or MODE_3STEP
    try:
        chapters = load_chapters(args.source)
        queue = build_queue(chapters, start_ch=args.start, end_ch=args.end, mode=mode)
    except (ValueError, OSError) as exc:
        _safe_write(sys.stderr, f"Error: {exc}\n")
        return 1
    filtered = [
        ch for ch in chapters
        if (args.start is None or ch.number >= args.start) and (args.end is None or ch.number <= args.end)
    ]
    _safe_write(
        sys.stdout,
        f"Source: {args.source} ({len(filtered)} chapters, mode={mode}, {len(queue)} queue items)\n",
    )
    for idx, ch in enumerate(filtered, 1):
        chars = count_non_whitespace(ch.body)
        _safe_write(sys.stdout, f"  {idx:>3}. [Ch. {ch.display_number}] {ch.full_title} ({chars} chars)\n")
    return 0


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
    if args.list_only:
        raise SystemExit(_run_list(args))
    from .app import ChapterPasteApp

    ChapterPasteApp(
        source_path=args.source, start_ch=args.start, end_ch=args.end, mode=args.mode,
        delay_ms=args.delay, lang=args.lang, theme=args.theme,
    ).run()


if __name__ == "__main__":
    main()
