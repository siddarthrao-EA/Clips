"""Tests for clips/htmlparts.py, approval.py and the part names in pages.py. Run:  python3 -m unittest tests.test_htmlparts"""
import unittest
from clips import approval, htmlparts, look, pages


def block(text, size=14):
    return {"text": text, "size": size}


def card(x, y, *texts, top="rgb(24, 95, 165)"):
    return {"rect": {"x": x, "y": y}, "blocks": [block(t, 17 if i == 0 else 14) for i, t in enumerate(texts)],
            "borderTop": [top, 3], "borderLeft": ["rgb(0, 0, 0)", 0], "bg": "rgb(255, 255, 255)"}


class CardLines(unittest.TestCase):
    def test_leading_short_lines_up_to_three(self):
        lines, hidden = htmlparts.card_lines([block("01"), block("Router", 18), block("Gemini"), block("Stateless"), block("More")])
        self.assertEqual([l["text"] for l in lines], ["01", "Router", "Gemini"])
        self.assertEqual(hidden, 2)
        self.assertEqual([l["role"] for l in lines], ["sub", "name", "sub"])

    def test_a_paragraph_stops_the_lines(self):
        lines, hidden = htmlparts.card_lines([block("Title", 18), block("x " * 60)])
        self.assertEqual(len(lines), 1)
        self.assertEqual(hidden, 1)

    def test_first_block_long_still_shown(self):
        lines, _ = htmlparts.card_lines([block("y " * 60, 18), block("short")])
        self.assertEqual(len(lines), 2)                          # a long first block is kept, and so is a short one after it
        self.assertEqual(lines[0]["role"], "name")

    def test_show_all(self):
        lines, hidden = htmlparts.card_lines([block("a"), block("b"), block("c"), block("d")], show_all=True)
        self.assertEqual((len(lines), hidden), (4, 0))


class Grids(unittest.TestCase):
    def group(self, n, per_row):
        return {"heading": "Five agents", "label": "01 - X", "lead": "", "emphasis": [],
                "cards": [card(100 + (i % per_row) * 300, 400 + (i // per_row) * 150, f"Name {i}", "sub") for i in range(n)]}

    def test_grid_inside_the_room(self):
        notes = []
        fig = htmlparts.build_cards(self.group(6, 3), 1, "Page", notes)
        self.assertEqual((fig["columns"], fig["rows"]), (3, 2))
        for c in fig["cards"]:
            self.assertGreaterEqual(c["x"], htmlparts.ROOM["x0"] - 1)
            self.assertLessEqual(c["x"] + c["w"], htmlparts.ROOM["x1"] + 1)
            self.assertGreaterEqual(c["y"], htmlparts.ROOM["y0"] - 1)
            self.assertLessEqual(c["y"] + c["h"], htmlparts.ROOM["y1"] + 1)
        self.assertEqual(notes, [])

    def test_reading_order_row_by_row(self):
        fig = htmlparts.build_cards(self.group(6, 3), 1, "Page", [])
        order = [(c["y"], c["x"]) for c in fig["cards"]]
        self.assertEqual(order, sorted(order))

    def test_tall_list_gets_more_columns_with_a_note(self):
        notes = []
        fig = htmlparts.build_cards(self.group(10, 1), 1, "Page", notes)
        self.assertGreater(fig["columns"], 1)
        self.assertTrue(any("columns" in n for n in notes))

    def test_one_card_is_not_a_grid(self):
        self.assertIsNone(htmlparts.build_cards(self.group(1, 1), 1, "Page", []))

    def test_card_key_uses_a_wide_coloured_border(self):
        self.assertEqual(htmlparts._card_key(card(0, 0, "a", "b")), "#185fa5")
        plain = card(0, 0, "a", "b", top="rgb(0, 0, 0)")
        self.assertEqual(htmlparts._card_key(plain), look.NEUTRAL_KEY)


def table(rows, cols=3, head=True):
    out = []
    for i in range(rows):
        out.append({"head": head and i == 0, "cells": [f"cell {i}-{j}" for j in range(cols)], "widths": [100] * cols})
    return {"heading": "Who can do what", "label": "", "lead": "", "emphasis": [], "rows": out}


class Tables(unittest.TestCase):
    def test_small_table_is_one_part(self):
        notes = []
        figs = htmlparts.build_table(table(6), 1, "P", notes)
        self.assertEqual(len(figs), 1)
        self.assertEqual(figs[0]["part"], 0)
        self.assertTrue(figs[0]["rows"][0]["head"])
        self.assertEqual(notes, [])

    def test_tall_table_splits_and_repeats_the_header(self):
        notes = []
        figs = htmlparts.build_table(table(60), 1, "P", notes)
        self.assertGreater(len(figs), 1)
        for n, f in enumerate(figs, 1):
            self.assertEqual((f["part"], f["parts"]), (n, len(figs)))
            self.assertTrue(f["rows"][0]["head"])
            self.assertLessEqual(f["y"] + f["h"], htmlparts.ROOM["y1"] + 1)
        body = sum(len(f["rows"]) - 1 for f in figs)
        self.assertEqual(body, 59)                               # no row is lost
        self.assertTrue(any("split" in n for n in notes))

    def test_one_row_is_not_a_table(self):
        self.assertEqual(htmlparts.build_table(table(1), 1, "P", []), [])

    def test_columns_fill_the_width_they_are_given(self):
        figs = htmlparts.build_table(table(4, cols=5), 1, "P", [])
        self.assertAlmostEqual(sum(figs[0]["widths"]), figs[0]["w"])
        self.assertLessEqual(figs[0]["w"], htmlparts.ROOM["x1"] - htmlparts.ROOM["x0"] + 1)


class Names(unittest.TestCase):
    def test_card_and_table_names(self):
        c = {"id": "cards-02", "kind": "cards", "label": "02 — Leave Agent State", "title": "Every state."}
        self.assertEqual(pages.file_name(7, c), "page07_cards02_02-leave-agent-state")
        t = {"id": "table-01-part2", "kind": "table", "part": 2, "label": "", "title": "Who can do what. Nothing more."}
        self.assertEqual(pages.file_name(9, t), "page09_table01_who-can-do-what_part2")

    def test_svg_names_unchanged(self):
        self.assertEqual(pages.file_name(3, {"id": "figure-08", "label": "Fig. 8 — System Context", "title": ""}), "page03_fig08_system-context")


class Approval(unittest.TestCase):
    def test_listing_and_approving(self):
        figs = [("page07_cards01_a", {"kind": "cards", "summary": "6 cards", "title": "A"}),
                ("page09_table01_b", {"kind": "table", "summary": "9 rows", "title": "B"})]
        text = approval.listing(figs, [(9, {"kind": "diagram", "title": "Arch"})])
        self.assertEqual(approval.approved(text), {"page07_cards01_a", "page09_table01_b"})
        self.assertIn("not built yet", text)
        edited = "\n".join(l for l in text.splitlines() if "table01" not in l)
        self.assertEqual(approval.approved(edited), {"page07_cards01_a"})

    def test_comments_do_not_count(self):
        self.assertEqual(approval.approved("# a | b\n\n  x | y \n"), {"x"})


class RedoLines(unittest.TestCase):
    def test_hide_words_on_a_line(self):
        hide, problems = approval.parse_redo("# a | b\npage01_fig01_x | hide kicker, subline, source\npage01_fig02_y\n# page01_fig03_z | hide source\n")
        self.assertEqual(hide, {"page01_fig01_x": {"kicker", "subline", "source"}, "page01_fig02_y": set()})
        self.assertEqual(problems, [])

    def test_kind_and_summary_fields_are_ignored(self):
        hide, _ = approval.parse_redo("p1 | cards | 6 cards, 3 per row | hide Source\n")
        self.assertEqual(hide, {"p1": {"source"}})

    def test_unknown_word_is_a_problem(self):
        hide, problems = approval.parse_redo("p1 | hide kicker, title\n")
        self.assertEqual(hide, {"p1": {"kicker"}})
        self.assertEqual(len(problems), 1)
        self.assertIn("title", problems[0])


class Colours(unittest.TestCase):
    def test_near_black_is_neutral(self):
        self.assertFalse(look.is_colourful("#1a1612"))
        self.assertTrue(look.is_colourful("#185fa5"))


if __name__ == "__main__":
    unittest.main()
