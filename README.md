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

ChapterPaste loads a folder of chapter files or splits a merged `.txt` or `.md` manuscript. It copies the next chapter number, title, heading, or body to the clipboard so you can paste it into a publishing editor. On Windows, global F7, F8, and F9 hotkeys navigate the queue and control automatic advance after Ctrl+V.

The application uses the Python standard library and tkinter. It supports Python 3.8 or later on Windows, macOS, and Linux. Windows clipboard integration uses the built-in `ctypes` module.

## Workflow

![ChapterPaste Workflow](assets/workflow-sketch.jpg)

1. Open a folder of chapter files or a single merged `.txt` / `.md` manuscript and select the chapter range.
2. Pick your queue mode (`3step`, `title+body`, or `heading+body`) so each segment is staged in order.
3. Paste into the publishing editor with `Ctrl+V` — on Windows, auto-advance queues the next segment on key release while `F7`, `F8`, and `F9` navigate or pause at any time.

## Features

- Parse English and Chinese chapter names, numbered files, prologues, and merged manuscripts.
- Read UTF-8, UTF-8 with BOM, UTF-16 BOM, and GB18030 files.
- Choose a three step queue, title and body queue, or full heading and body queue.
- Save progress, language, and theme preferences locally.
- Use light and dark themes with English and Simplified Chinese interface text.

## Run

```console
python chapter_paste.py
python chapter_paste.py examples/sample_chapters --start 1 --end 3 --mode 3step
python -m chapter_paste --help
```

Use the Windows launcher with an optional source path.

```console
start_windows.bat examples/sample_chapters
```

Run the standard library test suite with `python -B -m unittest discover -s tests -v`.

## Project structure

```text
chapter-paste/
├── chapter_paste/
│   ├── app.py          Tkinter interface and queue lifecycle
│   ├── cli.py          Command line parsing and lazy GUI startup
│   ├── clipboard.py    Clipboard and key state access
│   ├── constants.py    Shared delays, display limits, and virtual keys
│   ├── hotkeys.py      Automatic advance state machine
│   ├── i18n.py         English and Chinese text and themes
│   ├── parser.py       Chapter parsing and queue construction
│   └── state.py        Atomic local progress persistence
├── tests/              Standard library unit tests
├── examples/           Sample chapter files and manuscript
├── assets/             Project artwork and screenshots
├── .github/workflows/  CI and Windows release workflows
├── chapter_paste.py    Compatibility script entry point
├── start_windows.bat   Windows launcher
├── pyproject.toml      Package metadata and console script
└── LICENSE             AGPL-3.0-only source license
```

## License and commercial licensing

- **Source code**: Licensed under [AGPL-3.0-only](LICENSE).
- **Original artwork (`assets/`)**: All Rights Reserved — see [ASSETS_LICENSE.md](ASSETS_LICENSE.md).
- **Commercial licensing**: Author `teacherJ-1`. For proprietary distribution or commercial licensing inquiries, contact `cj698221@gmail.com`.
