# Contributing to ChapterPaste

Thank you for your interest in contributing to **ChapterPaste**!

## Engineering Guardrails
1. **Zero External Dependencies**: Keep runtime code strictly on Python standard library (`tkinter`, `ctypes`, `re`, `json`).
2. **Core vs. UI Separation**: Keep parsing (`parser.py`), persistence (`state.py`), and i18n (`i18n.py`) completely free of `tkinter` imports so unit tests run headlessly on any OS.
3. **English-First Bilingual UI**: Add every user-facing string to both `en` and `zh` tables in `chapter_paste/i18n.py` (enforced by `tests/test_i18n.py`).

## Local Verification Gate
```bash
python -m unittest discover -s tests -v
```

## Dual-Licensing Contributor Grant

**ChapterPaste** is dual-licensed under **GNU AGPL-3.0-only** and commercial licenses (see [LICENSE](LICENSE) and [ASSETS_LICENSE.md](ASSETS_LICENSE.md)). By submitting a pull request to this repository, you confirm that you have the right to contribute the code and grant the maintainer (`teacherJ-1`) a perpetual, worldwide, non-exclusive, royalty-free right to distribute and sublicense your contribution under both **AGPL-3.0-only** and commercial licensing terms.
