import ast
import glob
import os
import re
import unittest

from chapter_paste import __version__
from chapter_paste.i18n import (
    DEFAULT_LANG, LANG_EN, LANG_ZH, STRINGS, THEME_DARK, THEME_LIGHT, THEMES, tr,
)

PACKAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chapter_paste")


class TestI18n(unittest.TestCase):
    def test_keys_and_placeholders_match(self):
        self.assertEqual(set(STRINGS[LANG_EN]), set(STRINGS[LANG_ZH]))
        for key in STRINGS[LANG_EN]:
            en = set(re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", STRINGS[LANG_EN][key]))
            zh = set(re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", STRINGS[LANG_ZH][key]))
            self.assertEqual(en, zh, key)
        self.assertEqual(set(THEMES[THEME_LIGHT]), set(THEMES[THEME_DARK]))

    def test_static_translation_and_theme_references_exist_with_no_dead_keys(self):
        i18n_keys = set(STRINGS[LANG_EN])
        theme_keys = set(THEMES[THEME_LIGHT])
        referenced_strings = set()

        for filename in glob.glob(os.path.join(PACKAGE_DIR, "*.py")):
            if os.path.basename(filename) == "i18n.py":
                continue
            with open(filename, encoding="utf-8") as stream:
                tree = ast.parse(stream.read(), filename)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    referenced_strings.add(node.value)
                if isinstance(node, ast.Call):
                    func_name = (
                        node.func.id if isinstance(node.func, ast.Name)
                        else node.func.attr if isinstance(node.func, ast.Attribute)
                        else ""
                    )
                    if func_name == "tr" and len(node.args) > 1:
                        arg = node.args[1]
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            self.assertIn(arg.value, i18n_keys, f"{filename}:{node.lineno}")
                    elif func_name in ("_set_status", "_show_error", "_show_warning", "ChapterParseError", "ChapterPathNotFoundError") and node.args:
                        arg = node.args[0]
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            self.assertIn(arg.value, i18n_keys, f"{filename}:{node.lineno}")

        unused_i18n = i18n_keys - referenced_strings
        unused_theme = theme_keys - referenced_strings
        self.assertEqual(unused_i18n, set(), f"Unused i18n keys: {sorted(unused_i18n)}")
        self.assertEqual(unused_theme, set(), f"Unused theme keys: {sorted(unused_theme)}")

    def test_translation_and_defaults(self):
        self.assertEqual(DEFAULT_LANG, LANG_EN)
        self.assertIn(__version__, tr(LANG_EN, "window_title", version=__version__))
        self.assertEqual(tr(LANG_ZH, "status_invalid_jump"), "请输入有效章号")

    def test_english_strings_contain_no_cjk(self):
        from chapter_paste.parser import Chapter, build_queue

        cjk = re.compile(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")
        for key, value in STRINGS[LANG_EN].items():
            if key == "btn_lang_toggle":
                continue
            self.assertIsNone(cjk.search(value), f"Unexpected CJK in EN key {key!r}: {value!r}")

        sample = [Chapter(1, "Opening", "Body text", "Chapter 1 - Opening")]
        for mode in ("3step", "2step", "2step_full"):
            for item in build_queue(sample, mode=mode):
                label = tr(LANG_EN, item.step_key)
                self.assertIsNone(cjk.search(label), f"Unexpected CJK step label in mode {mode}: {label!r}")


if __name__ == "__main__":
    unittest.main()
