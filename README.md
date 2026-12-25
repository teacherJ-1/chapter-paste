<div align="center">

![ChapterPaste Hand-Drawn Banner](assets/banner-sketch.jpg)

# ChapterPaste

**A zero third-party dependency clipboard assistant for publishing manuscript chapters.**

[![CI](https://github.com/teacherJ-1/chapter-paste/actions/workflows/ci.yml/badge.svg)](https://github.com/teacherJ-1/chapter-paste/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/teacherJ-1/chapter-paste?color=2563eb)](https://github.com/teacherJ-1/chapter-paste/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)]()
[![Dependencies](https://img.shields.io/badge/runtime%20dependencies-none-green)]()
[![AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-orange)](LICENSE)

**English** | [简体中文](README_zh.md)

</div>

ChapterPaste loads a folder of chapter files or splits a merged `.txt` or `.md` manuscript. It stages the next chapter number, title, heading, or body on the clipboard so you can paste it into a publishing editor. On Windows, global F7, F8, and F9 hotkeys navigate the queue and control automatic advance after `Ctrl+V` (while respecting external clipboard changes, `Ctrl+Shift+V`, and an optional target-window lock).

The application uses only the Python standard library and tkinter. It supports Python 3.8 or later on Windows, macOS, and Linux. Windows clipboard and hotkey integration uses the built-in `ctypes` module.

## Workflow

![ChapterPaste Workflow](assets/workflow-sketch.jpg)

1. Open a folder of chapter files or a single merged `.txt` / `.md` manuscript, and optionally set a start/end chapter range or paste delay directly in the UI.
2. Pick your queue mode (`3step`, `2step`, or `2step_full`) and click **Copy** to stage the current segment (startup auto-load restores position without overwriting your clipboard).
3. Paste into the publishing editor with `Ctrl+V` (`Cmd+V` on macOS). On Windows, auto-advance queues the next segment on key release, skips Windows Clipboard History (`Win+V`) / Cloud Clipboard pollution, and pauses automatically if another app changes the clipboard.

## Features

- Parse English and Chinese chapters (Arabic, Chinese numerals like `第一百零三章`, Roman numerals like `Chapter IV`, decimal chapters like `001.5_番外.txt`, prologues, epilogues, interludes, and merged Markdown with YAML frontmatter and fenced code blocks).
- Preserve original unit labels (`卷`, `回`, `Episode`, `Part`) in full headings and strip duplicate first-line headings even when filenames omit punctuation.
- Read UTF-32 BOM, UTF-16 BOM, UTF-8 / UTF-8 BOM, Windows-1252, and GB18030 files cleanly.
- Exclude staged items from Windows Clipboard History, Cloud Clipboard, and clipboard monitors, guard auto-advance with `GetClipboardSequenceNumber`, and optionally lock auto-advance to a single target window.
- Save per-source progress, completion state, language, and theme preferences atomically.
- Inspect parsed chapters from the terminal with `--list` / `--dry-run` without opening Tkinter.

## Run

```console
python chapter_paste.py
python chapter_paste.py examples/sample_chapters --start 1 --end 3 --mode 3step
python -m chapter_paste --list examples/sample_book.txt
python -m chapter_paste --help
```

When installed as a package, `chapter-paste` launches the GUI entrypoint (without a console window on Windows) and `chapter-paste-cli` provides console output for `--list` and `--version`.

Use the Windows launcher with an optional source path:

```console
start_windows.bat examples/sample_chapters
```

Run the standard library test suite with `python -B -m unittest discover -s tests -v`.

## Project structure

```text
chapter-paste/
├── chapter_paste/
│   ├── app.py          Tkinter interface and queue lifecycle
│   ├── cli.py          Command line parsing, --list, and lazy GUI startup
│   ├── clipboard.py    Clipboard history exclusion, sequence, and Win32 queries
│   ├── constants.py    Shared delays, display limits, and virtual keys
│   ├── guards.py       Clipboard ownership, window lock, and jump helpers
│   ├── headings.py     Filename/heading detection, frontmatter, and fence guards
│   ├── hotkeys.py      Automatic advance state machine
│   ├── i18n.py         English and Chinese text and themes
│   ├── numerals.py     Chinese/Roman numeral parsing and encoding detection
│   ├── parser.py       Chapter models, directory/file loaders, and queue builder
│   ├── state.py        Atomic local progress persistence
│   └── ui.py           Tkinter layout and rendering helpers
├── tests/              Standard library unit tests
├── examples/           Sample chapter files and manuscript
├── assets/             Project artwork and screenshots
├── .github/workflows/  CI and Windows release workflows
├── chapter_paste.py    Compatibility script entry point
├── start_windows.bat   Windows launcher
├── pyproject.toml      Package metadata and GUI/CLI scripts
└── LICENSE             AGPL-3.0-only source license
```

## License and commercial licensing

- **Source code**: Licensed under [AGPL-3.0-only](LICENSE).
- **Original artwork (`assets/`)**: All Rights Reserved — see [ASSETS_LICENSE.md](ASSETS_LICENSE.md).
- **Commercial licensing**: Author `teacherJ-1`. For proprietary distribution or commercial licensing inquiries, contact `cj698221@gmail.com`.
