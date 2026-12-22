# Changelog

All notable changes to **ChapterPaste** are documented in this file.

## [1.0.0] - 2026-12-22

### Initial Public Release
- **Sketchbook Floating Product UI**: Pure Python stdlib `tkinter` interface with Light Sketch Paper (`#FAF6EE`) & Dark Chalkboard (`#1A1D26`) themes, ink-bordered cards, visual queue progress bar, and live clipboard preview.
- **English-First Bilingual i18n**: Launches in English by default with a one-click **EN / 中文** toggle and theme switcher persisted locally.
- **International Manuscript & Chapter Parser**: Supports both chapter directories and merged `.txt`/`.md` books (`Chapter 1`, `Ch. 01`, `Episode 2`, `Part 3`, `Prologue`, `第1章`, `序章`, numeric prefixes) with automatic UTF-8 / BOM / GB18030 / GBK detection.
- **Auto-Advance Clipboard Engine**: Automatically loads the next queue item 140 ms after `Ctrl+V` release (with 0.45 s debounce), global `F7` / `F8` / `F9` controls, 3 publishing modes, and per-book progress resume.
- **Licensing & Governance**: Released under **GNU AGPL-3.0-only + Commercial Dual-Licensing**, with `ASSETS_LICENSE.md`, `SECURITY.md`, `CONTRIBUTING.md`, and structured Issue templates.
