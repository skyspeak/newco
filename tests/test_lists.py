"""The lists only re-read the map. They must never add a name the map did not place."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import gen_lists  # noqa: E402

MAP = ROOT / "out" / "map.json"


@unittest.skipUnless(MAP.exists(), "map.json not built")
class ListsComeFromTheMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = json.loads(MAP.read_text(encoding="utf-8"))
        cls.placed = {c["company"] for c in cls.m["companies"]}
        cls.newcos = {n["company"] for n in cls.m.get("newcos") or []}

    def test_under_two_is_the_newco_cohort(self):
        names = {r["n"] for r in gen_lists.under_two(self.m)}
        self.assertEqual(names, self.newcos)

    def test_refiled_names_are_placed_and_have_a_gap(self):
        rows = gen_lists.refiled(self.m)
        self.assertTrue(rows)
        for r in rows:
            self.assertIn(r["n"], self.placed)
            self.assertNotEqual(r["is"], "unclassified")
            self.assertFalse(r["gap"].lower().startswith("none"))

    def test_hidden_software_excludes_tech_labels(self):
        rows = gen_lists.hidden_software(self.m)
        self.assertTrue(rows)
        for r in rows:
            self.assertIn(r["n"], self.placed)
            self.assertGreaterEqual(r["sh"], 0.2)
            self.assertFalse(gen_lists.is_tech_label(r["lab"]), r)

    def test_switch_pairs_cross_an_industry_label(self):
        for r in gen_lists.switch_list(self.m):
            self.assertIn(r["a"], self.placed)
            self.assertIn(r["b"], self.placed)
            self.assertNotEqual(r["al"], r["bl"])

    def test_gap_sentence_keeps_going_until_it_says_something(self):
        out = gen_lists.first_sentence("Labeled X. It is really Y, a much larger business than the label suggests. More detail.", floor=40)
        self.assertTrue(out.endswith("suggests."), out)
        self.assertTrue(gen_lists.concedes_label("The label is accurate. It sells things."))
        self.assertFalse(gen_lists.concedes_label("The label is accurate but hides a logistics arm."))

    def test_tech_label_regex(self):
        self.assertTrue(gen_lists.is_tech_label("Software Development"))
        self.assertTrue(gen_lists.is_tech_label("IT Services and IT Consulting"))
        self.assertFalse(gen_lists.is_tech_label("Financial Services"))
        self.assertFalse(gen_lists.is_tech_label("Motor Vehicle Manufacturing"))

    def test_fill_refuses_a_leftover_placeholder(self):
        with self.assertRaises(SystemExit):
            gen_lists.fill("{missing} firms", {"other": 1})


class BuiltListsPage(unittest.TestCase):
    def test_page_is_safe_and_carries_the_rule(self):
        page = ROOT / "out" / "lists.html"
        if not page.exists():
            self.skipTest("lists.html not built")
        html = page.read_text(encoding="utf-8")
        self.assertNotIn('onclick="', html)
        self.assertNotIn('href="javascript:', html.lower())
        self.assertIn("script-src 'sha256-", html)
        self.assertIn("Placement is not for sale", html)
        script = html.split("<script>", 1)[1].split("</script>", 1)[0]
        self.assertNotIn("</script", script.lower())


if __name__ == "__main__":
    unittest.main()
