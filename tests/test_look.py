"""Tests for clips/look.py. Run from the repo folder:  python3 -m unittest tests.test_look"""
import unittest
from clips import look


def box(stroke, fill, texts=()):
    return {"kind": "box", "rect": {"stroke": stroke, "fill": fill}, "texts": [{"fill": t} for t in texts]}


class Look(unittest.TestCase):
    def test_neutral_colours(self):
        for colour in ("none", "#ffffff", "#c8c5be", "#000000", "#f1f0ea", "", "bad"):
            self.assertFalse(look.is_colourful(colour), colour)
        for colour in ("#90b8e8", "#e8c870", "#b03820"):
            self.assertTrue(look.is_colourful(colour), colour)

    def test_key_prefers_outline_then_fill(self):
        self.assertEqual(look.key_of("#90B8E8", "#eaf2fe"), "#90b8e8")
        self.assertEqual(look.key_of("#c8c5be", "#eaf2fe"), look.NEUTRAL_KEY)          # a pale fill is not a group
        self.assertEqual(look.key_of("none", "#e8a090"), "#e8a090")

    def test_groups_by_first_appearance_across_pages(self):
        one = {"figures": [{"steps": [box("#90b8e8", "#eaf2fe"), box("#c8c5be", "#fff"), box("#80c8b0", "#e8f5f0")]}]}
        two = {"figures": [{"steps": [box("#80c8b0", "x"), box("#e8c870", "x")]}]}
        self.assertEqual(look.assign_groups([one, two]), {"#90b8e8": 0, "#80c8b0": 1, "#e8c870": 2})

    def test_dashed_lines_are_not_a_group(self):
        fig = {"steps": [{"kind": "arrow", "stroke": "#b03820", "dash": "4 3"}, {"kind": "arrow", "stroke": "#4a40b0", "dash": ""}]}
        self.assertEqual(look.assign_groups([{"figures": [fig]}]), {"#4a40b0": 0})

    def test_style_of(self):
        groups = {"#aaaaff": 0, "#ffaaaa": 7}
        self.assertEqual(look.style_of(groups, "#aaaaff"), look.SLOTS[0])
        self.assertEqual(look.style_of(groups, "#ffaaaa"), look.SLOTS[1])             # more groups than slots: colours repeat
        self.assertIs(look.style_of(groups, look.NEUTRAL_KEY), look.NEUTRAL)

    def test_project_title(self):
        self.assertEqual(look.project_title("the-autonomous-hr"), "THE AUTONOMOUS HR")


if __name__ == "__main__":
    unittest.main()
