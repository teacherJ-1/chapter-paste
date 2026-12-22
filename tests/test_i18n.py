from chapter_paste import __version__
import ast
import glob
import re
import unittest

from chapter_paste.i18n import (
    DEFAULT_LANG, LANG_EN, LANG_ZH, STRINGS, THEME_DARK, THEME_LIGHT, THEMES, tr,
)


class TestI18n(unittest.TestCase):
    def test_keys_and_placeholders_match(self):
        self.assertEqual(set(STRINGS[LANG_EN]), set(STRINGS[LANG_ZH]))
        for key in STRINGS[LANG_EN]:
            en = set(re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", STRINGS[LANG_EN][key]))
            zh = set(re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", STRINGS[LANG_ZH][key]))
            self.assertEqual(en, zh, key)
        self.assertEqual(set(THEMES[THEME_LIGHT]), set(THEMES[THEME_DARK]))

    def test_static_translation_references_exist(self):
        keys = set(STRINGS[LANG_EN])
        for filename in glob.glob("chapter_paste/*.py"):
            with open(filename, encoding="utf-8") as stream:
                tree = ast.parse(stream.read(), filename)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr" and len(node.args) > 1:
                    if isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                        self.assertIn(node.args[1].value, keys, f"{filename}:{node.lineno}")

    def test_translation_and_defaults(self):
        self.assertEqual(DEFAULT_LANG, LANG_EN)
        self.assertIn(__version__, tr(LANG_EN, "window_title", version=__version__))
        self.assertEqual(tr(LANG_ZH, "status_invalid_jump"), "请输入有效章号")


if __name__ == "__main__":
    unittest.main()
