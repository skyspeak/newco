"""The generated pages must not let a firm name become markup or a script."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from htmlsafe import finish_page, script_json  # noqa: E402


class ScriptJson(unittest.TestCase):
    def test_breaks_out_of_script_are_escaped(self):
        raw = script_json({"n": "</script><script>alert(1)</script>", "u": "javascript:alert(1)"})
        self.assertNotIn("<", raw)
        self.assertNotIn(">", raw)
        self.assertIn("\\u003c/script\\u003e", raw)
        self.assertEqual(json.loads(raw)["n"], "</script><script>alert(1)</script>")

    def test_ampersand_and_line_separator(self):
        raw = script_json({"n": "A & B\u2028"})
        self.assertNotIn("&", raw)
        self.assertNotIn("\u2028", raw)
        self.assertEqual(json.loads(raw)["n"], "A & B\u2028")

    def test_csp_hash_matches_the_script_the_browser_will_see(self):
        tpl = (
            "<style>body{color:red}</style>"
            '<meta http-equiv="Content-Security-Policy" content="script-src \'__SCRIPT_HASH__\'; style-src-elem \'__STYLE_HASH__\'">'
            "<script>const D = /*__DATA__*/;</script>"
        )
        html = finish_page(tpl, {"name": "</script>"})
        self.assertNotIn("</script><", html)
        self.assertNotIn("__SCRIPT_HASH__", html)
        self.assertIn("sha256-", html)


class BuiltPage(unittest.TestCase):
    def test_orgmap_has_no_inline_handlers_or_raw_breakout(self):
        page = ROOT / "out" / "orgmap.html"
        if not page.exists():
            self.skipTest("orgmap.html not built")
        html = page.read_text(encoding="utf-8")
        self.assertNotIn('onclick="', html)
        self.assertNotIn('href="javascript:', html.lower())
        self.assertNotIn("fonts.googleapis.com", html)
        self.assertIn("script-src 'sha256-", html)
        script = html.split("<script>", 1)[1].split("</script>", 1)[0]
        self.assertNotIn("</script", script.lower())
        self.assertNotIn("<script", script.lower())


if __name__ == "__main__":
    unittest.main()
