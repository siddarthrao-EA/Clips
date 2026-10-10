"""Tests for clips/htmlparts.py, approval.py and the part names in pages.py. Run:  python3 -m unittest tests.test_htmlparts"""
import unittest
from clips import approval, edits, htmlparts, icons, look, pages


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
    def test_every_edit_on_a_line(self):
        text = ('# a | b\npage01_fig02_x | hide kicker, subline, source | highlight \u201cRelationship Map\u201d | fill | '
                'size +1 "Governance", "Risk & Cost" | size -2 "Other"\npage01_table01_y | hide kicker, source | scale 120% | text +2\npage01_fig03_z\n'
                '# page01_fig04_w | hide source\n')
        got, problems = edits.parse(text)
        self.assertEqual(problems, [])
        self.assertEqual(got["page01_fig02_x"]["hide"], ["kicker", "source", "subline"])
        self.assertEqual(got["page01_fig02_x"]["highlight"], "Relationship Map")        # curly quotes from a text editor work
        self.assertTrue(got["page01_fig02_x"]["fill"])
        self.assertEqual(got["page01_fig02_x"]["size"], [{"delta": 1.0, "words": ["Governance", "Risk & Cost"], "labels": False}, {"delta": -2.0, "words": ["Other"], "labels": False}])
        self.assertEqual((got["page01_table01_y"]["scale"], got["page01_table01_y"]["text"]), (1.2, 2.0))
        self.assertEqual(got["page01_fig03_z"], {})
        self.assertNotIn("page01_fig04_w", got)

    def test_kind_and_summary_fields_are_ignored(self):
        got, _ = edits.parse("p1 | cards | 6 cards, 3 per row | hide Source\n")
        self.assertEqual(got, {"p1": {"hide": ["source"]}})

    def test_mistakes_are_problems_and_name_the_line(self):
        got, problems = edits.parse('p1 | hide kicker, titel | scale 20% | size x "a" | text +99 | highlight\n')
        self.assertEqual(got["p1"]["hide"], ["kicker"])
        self.assertEqual(len(problems), 5)
        self.assertTrue(all(p.startswith("p1:") for p in problems))

    def test_phrase_in_the_headline(self):
        words = "RUNNING COST VS. COST OF INACTION".split()
        self.assertEqual(edits.find_phrase(words, "Cost of Inaction"), [3, 4, 5])      # not the first COST
        self.assertEqual(edits.find_phrase(words, "cost"), [1, 3])
        self.assertEqual(edits.find_phrase(words, "nothing here"), [])

    def test_size_delta_matches_whole_text_ignoring_case(self):
        e = {"size": [{"delta": 1, "words": ["Risk & Cost"]}, {"delta": 2, "words": ["risk & cost"]}]}
        self.assertEqual(edits.size_delta(e, "RISK  & COST"), 3)
        self.assertEqual(edits.size_delta(e, "Risk"), 0)


def sim_page():
    return {"heading": "08 Simulation", "lead": "Scripted and animated.", "buttons": ["Eve · life", "Percy · money"],
            "stages": [{"name": "Ingest", "owner": "Paisawala"}, {"name": "Detection", "owner": "Vetter"}],
            "scenarios": [
                {"desc": "<strong>Eve, 34 \u2014 life.</strong> Partner died &amp; more.", "timings": [180, 0],
                 "output": [["comment", "# start"], ["key", "driver: ", "val", "life"], ["warn", "# careful"]]},
                {"desc": "<strong>Percy, 71.</strong> Missed debits.", "timings": [1500, 90],
                 "output": [["comment", "# state: ungrounded \u2192 failed-grounding"], ["key", "action: ", "val", "\"flag\""]]}]}


class Simulation(unittest.TestCase):
    def test_read_from_the_pages_own_data(self):
        fig = htmlparts.build_simulation(sim_page(), 1, "SLUDGE", [])
        self.assertEqual((fig["kind"], fig["id"], fig["title"]), ("simulation", "sim-01", "Simulation"))
        eve, percy = fig["scenarios"]
        self.assertEqual((eve["who"], eve["desc"]), ("Eve, 34 \u2014 life.", "Partner died & more."))
        self.assertEqual(eve["button"], "Eve \u00b7 life")
        self.assertEqual(eve["timings"], ["180ms", "300ms"])               # the page's rule: 0 counts as 300 ms
        self.assertEqual(percy["timings"], ["1.5s", "90ms"])
        self.assertEqual(eve["lines"][1], [("key", "driver: "), ("val", "life")])     # the space after a key stays
        self.assertIsNone(eve["blocked_from"])
        self.assertEqual(percy["blocked_from"], 3)                           # a failed grounding check blocks from the 4th stage on
        self.assertEqual(fig["summary"], "2 scenarios, 2 stages, 2 to 3 output lines each")

    def test_without_the_pages_data_it_is_listed_not_drawn(self):
        sim = dict(sim_page(), scenarios=None)
        self.assertIsNone(htmlparts.build_simulation(sim, 1, "P", []))
        figs, listed = htmlparts.build({"title": "P", "simulations": [sim]}, [])
        self.assertEqual(figs, [])
        self.assertEqual(listed[0]["kind"], "simulation")

    def test_name_and_kind_in_the_list(self):
        fig = htmlparts.build_simulation(sim_page(), 1, "SLUDGE", [])
        self.assertEqual(pages.file_name(1, fig), "page01_sim01_08-simulation")


class Intro(unittest.TestCase):
    def hero(self):
        return {"title": "SLUDGE \u2014 System for Locating Unseen Disclosures", "name": "SLUDGE", "expansion": "System for Locating Unseen Disclosures",
                "stats": [{"value": "2%", "label": "Interactions", "color": "rgb(176, 112, 16)"}, {"value": "340,000", "label": "Members", "color": "rgb(10, 107, 82)"},
                          {"value": "\u00a33.1k\u20138.2k", "label": "Running cost", "color": "rgb(176, 56, 32)"}]}

    def test_title_byline_and_numbers(self):
        fig = htmlparts.build_intro(self.hero(), "SLUDGE", [])
        self.assertEqual((fig["kind"], fig["id"], fig["name"]), ("intro", "intro-01", "SLUDGE"))
        self.assertEqual(fig["stats"][0]["count"], {"prefix": "", "suffix": "%", "target": 2.0, "decimals": 0, "commas": False})
        self.assertEqual(fig["stats"][1]["count"], {"prefix": "", "suffix": "", "target": 340000.0, "decimals": 0, "commas": True})
        self.assertIsNone(fig["stats"][2]["count"])                          # a range does not count up, it appears
        self.assertEqual(fig["stats"][0]["color"], "#b07010")
        self.assertEqual(pages.file_name(1, fig), "page01_intro01_sludge")
        self.assertEqual(fig["summary"], 'title "SLUDGE", 3 numbers')

    def test_no_name_no_intro(self):
        self.assertIsNone(htmlparts.build_intro(dict(self.hero(), name=""), "P", []))

    def test_fewer_than_two_numbers_no_intro(self):
        self.assertIsNone(htmlparts.build_intro(dict(self.hero(), stats=self.hero()["stats"][:1]), "P", []))

    def test_colour_groups_of_the_numbers(self):
        fig = htmlparts.build_intro(self.hero(), "SLUDGE", [])
        keys = list(look.group_keys(fig))
        self.assertEqual(keys, ["#b07010", "#0a6b52", "#b03820"])


def person_card(name, role, fields, colour="rgb(10, 107, 82)"):
    return {"rect": {"x": 0, "y": 0}, "blocks": [], "bg": "rgb(255,255,255)", "borderTop": ["rgb(0,0,0)", 0], "borderLeft": ["rgb(0,0,0)", 0],
            "profile": {"name": name, "role": role, "roleColor": colour, "roleBg": "rgb(255, 255, 255)", "fields": [{"label": l, "text": t} for l, t in fields]}}


class Profiles(unittest.TestCase):
    def group(self):
        return {"heading": "Internal Stakeholders", "label": "Eleven people", "lead": "", "emphasis": [],
                "cards": [person_card("Lord Overdraft", "Chairman", [("Goal", "Sign it."), ("Success", "Signs.")]),
                          person_card("Miranda Vetter", "Compliance", [("Goal", "Evidence."), ("Resistance", "Control.")]),
                          person_card("Zed Q", "Zoologist", [("Goal", "Animals."), ("Success", "More.")])]}

    def test_people_icons_and_initials(self):
        fig = htmlparts.build_profiles(self.group(), 1, "SLUDGE", [])
        self.assertEqual((fig["kind"], fig["id"], fig["title"]), ("profiles", "profiles-01", "Internal Stakeholders"))
        self.assertEqual([p["icon"] for p in fig["people"]], ["bank", "shield-check", None])      # no icon for a role we have none for: initials
        self.assertEqual([p["initials"] for p in fig["people"]], ["O", "MV", "ZQ"])
        self.assertEqual(pages.file_name(1, dict(fig, label="A tagline")), "page01_profiles01_internal-stakeholders")
        self.assertEqual(fig["summary"], "3 people, 2 to 2 fields each")

    def test_a_group_of_profiles_is_not_read_as_plain_cards(self):
        figs, _ = htmlparts.build({"title": "P", "cards": [self.group()]}, [])
        self.assertEqual([f["kind"] for f in figs], ["profiles"])

    def test_colour_comes_from_the_box_with_the_persons_name(self):
        fig = htmlparts.build_profiles(self.group(), 1, "SLUDGE", [])
        drawing = {"steps": [{"kind": "box", "rect": {"stroke": "#e8c870", "fill": "#ffffff"}, "texts": [{"text": "Overdraft"}]},
                             {"kind": "box", "rect": {"stroke": "#80c8b0", "fill": "#ffffff"}, "texts": [{"text": "Vetter"}]}]}
        htmlparts.link_profile_colours([fig], [drawing])
        self.assertEqual([p["key"] for p in fig["people"]][:2], ["#e8c870", "#80c8b0"])
        self.assertEqual(list(look.group_keys(fig))[:2], ["#e8c870", "#80c8b0"])

    def test_icon_words(self):
        self.assertEqual(icons.icon_name("NED, Risk Chair"), "scales")
        self.assertEqual(icons.icon_name("Resilience \u2014 hidden"), "eye")
        self.assertIsNone(icons.icon_name("Needs analyst"))                  # whole words only
        self.assertTrue(icons.icon_path("bank", "fill") and icons.icon_path("bank", "regular"))


class Defaults(unittest.TestCase):
    def test_the_defaults_file_is_read(self):
        d, problems = edits.load_defaults()
        self.assertEqual(problems, [])
        self.assertEqual(d["hide"], ["kicker", "source", "subline"])
        self.assertTrue(d["fill"])
        self.assertEqual((d["scale"], d["text"]), (1.2, 2.0))
        self.assertEqual(d["size"], [{"delta": 1.0, "words": [], "labels": True}])

    def test_labels_selector(self):
        got, problems = edits.parse("* | size +1 labels | size +2 \"Risk\"\n")
        self.assertEqual(problems, [])
        self.assertEqual(edits.size_delta(got["*"], "Anything", label=True), 1)
        self.assertEqual(edits.size_delta(got["*"], "Anything", label=False), 0)
        self.assertEqual(edits.size_delta(got["*"], "risk", label=True), 3)

    def test_merge_adds_hide_and_size_and_the_clips_own_value_wins(self):
        d = {"hide": ["kicker"], "size": [{"delta": 1, "words": [], "labels": True}], "scale": 1.2, "text": 2}
        m = edits.merge(d, {"hide": ["source"], "scale": 1.5, "highlight": "A B"})
        self.assertEqual(m["hide"], ["kicker", "source"])
        self.assertEqual((m["scale"], m["text"], m["highlight"]), (1.5, 2, "A B"))
        self.assertEqual(m["explicit"], ["hide", "highlight", "scale"])
        self.assertEqual(edits.merge(d, None)["explicit"], [])
        self.assertEqual(d["hide"], ["kicker"])                 # the defaults themselves are not changed


def section_flow():
    c = lambda label, body, plain=False: {"type": "callout", "plain": plain, "label": label, "body": body, "color": "rgb(176, 56, 32)"}
    return {"heading": "03 Problem Statement", "kicker": 'Not "no compliance function." A function that can\'t see 98%.', "flow": [
        {"type": "para", "text": "x", "strong": "unmeasured", "before": "the rest is", "after": "."},
        c("Failure 1 \u2014 Disclosure evaporates", "Dr. Grace Underwood tells one agent something once."),
        c("Failure 2 \u2014 Nothing is disclosed", "Percy Vere will never say he is struggling."),
        {"type": "para", "text": "A fourth thread runs above all three: the trust chain ends in nobody knowing. Lord Overdraft trusts Vetter's summary.",
         "strong": "the trust chain ends in nobody knowing.", "before": "A fourth thread runs above all three:", "after": "Lord Overdraft trusts Vetter's summary."},
        c("Precise problem statement", "The firm has no way to evidence fair treatment because QA structurally cannot scale past a fraction.", plain=True)]}


class Callouts(unittest.TestCase):
    def people_fig(self):
        return {"kind": "profiles", "people": [
            {"name": "Dr. Grace Underwood, 44", "role": "Health", "icon": "first-aid-kit", "initials": "GU", "key": "#e8a090"},
            {"name": "Percy Vere, 71", "role": "Resilience", "icon": "eye", "initials": "PV", "key": "#e8c870"},
            {"name": "Lord Overdraft", "role": "Chairman", "icon": "bank", "initials": "O", "key": "#e8c870"},
            {"name": "Miranda Vetter", "role": "Compliance", "icon": "shield-check", "initials": "MV", "key": "#80c8b0"}]}

    def test_beats_a_closing_paragraph_and_a_statement(self):
        fig, statements = htmlparts.build_callouts(section_flow(), 1, "SLUDGE", [])
        self.assertEqual((fig["kind"], fig["id"], len(fig["beats"])), ("callouts", "callouts-01", 2))
        self.assertEqual(fig["highlight"], "can't see")                                 # the problem part of the opening line
        self.assertEqual(fig["thread"]["label"], "A fourth thread runs above all three")
        self.assertEqual(fig["thread"]["headline"], "the trust chain ends in nobody knowing.")
        self.assertEqual(len(statements), 1)
        self.assertEqual((statements[0]["kind"], statements[0]["highlight"]), ("statement", "structurally cannot scale"))
        self.assertEqual(pages.file_name(1, dict(fig, file=None)), "page01_callouts01_03-problem-statement")
        self.assertEqual(pages.file_name(1, statements[0]), "page01_statement01_precise-problem-statement")

    def test_people_are_found_by_name(self):
        fig, _ = htmlparts.build_callouts(section_flow(), 1, "SLUDGE", [])
        htmlparts.link_callout_people([self.people_fig(), fig])
        self.assertEqual([b["person"]["name"] for b in fig["beats"]], ["Dr. Grace Underwood, 44", "Percy Vere, 71"])
        self.assertEqual([p["name"] for p in fig["thread"]["people"]], ["Lord Overdraft", "Miranda Vetter"])      # in the order the paragraph names them
        self.assertEqual(list(look.group_keys(fig))[:2], ["#e8a090", "#e8c870"])

    def test_one_call_out_alone_is_a_statement(self):
        sec = {"heading": "13 Roadmap", "kicker": "k", "flow": [{"type": "callout", "plain": False, "label": "Delivery note", "body": "The QA tool never goes offline.", "color": "rgb(0,0,0)"}]}
        fig, statements = htmlparts.build_callouts(sec, 6, "P", [])
        self.assertIsNone(fig)
        self.assertEqual([s["kind"] for s in statements], ["statement"])
        self.assertIsNone(statements[0]["highlight"])                                   # not a problem statement: nothing is highlighted


class ProblemPhrase(unittest.TestCase):
    def test_the_precise_problem_statement_of_sludge(self):
        text = ("Old Street Mutual has no way to evidence fair treatment across the full customer base, because its only detection mechanism \u2014 "
                "human QA sampling \u2014 structurally cannot scale past a small fraction of interactions, and structurally cannot connect a signal.")
        self.assertEqual(edits.problem_phrase(text), "structurally cannot scale")      # the first "cannot", not "no way to" which comes earlier

    def test_other_forms(self):
        self.assertEqual(edits.problem_phrase("A compliance function that can't see 98% of what it owns"), "can't see")
        self.assertEqual(edits.problem_phrase("A compliance function that can\u2019t see 98%"), "can\u2019t see")
        self.assertEqual(edits.problem_phrase("The firm is unable to prove it."), "unable to prove")
        self.assertEqual(edits.problem_phrase("A family cannot decide."), "cannot decide")        # "family" is not an adverb
        self.assertIsNone(edits.problem_phrase("Everything works well."))
        self.assertIsNone(edits.problem_phrase("The QA Sampling Tool never goes offline."))     # "never" is not a problem here

    def test_the_phrase_is_found_in_the_headline_words(self):
        words = "A COMPLIANCE FUNCTION THAT CAN'T SEE 98% OF WHAT IT'S ACCOUNTABLE FOR.".split()
        self.assertEqual(edits.find_phrase(words, edits.problem_phrase(" ".join(words))), [4, 5])


class RestyleTable(unittest.TestCase):
    def table(self, rows):
        return htmlparts.build_table(table(rows, cols=4), 1, "P", [])[0]

    def test_scale_and_text(self):
        fig = self.table(6)
        new, notes = htmlparts.restyle_table(fig, 1.2, 2)
        self.assertEqual(notes, [])
        self.assertAlmostEqual(new["w"] / fig["w"], 1.2, places=2)
        self.assertAlmostEqual(new["h"] / fig["h"], 1.2, places=2)
        self.assertEqual((new["size"], new["head_size"]), (fig["size"] + 2, fig["head_size"] + 2))
        self.assertTrue(new["rows"][0]["head"])
        self.assertEqual([c for r in new["rows"] for c in r["cells"]][0], htmlparts._wrap(" ".join(fig["rows"][0]["cells"][0]), new["head_size"], htmlparts.CAPS_EM, new["widths"][0] - 24))

    def test_never_leaves_the_frame_and_says_so(self):
        fig = self.table(14)                                      # already tall
        new, notes = htmlparts.restyle_table(fig, 1.2, 2)
        self.assertLessEqual(new["y"] + new["h"], htmlparts.ROOM["y1"] + 1)
        self.assertLessEqual(new["x"] + new["w"], htmlparts.ROOM["x1"] + 1)
        self.assertTrue(notes)

    def test_no_words_lost(self):
        fig = self.table(5)
        new, _ = htmlparts.restyle_table(fig, 1.2, 2)
        before = [" ".join(" ".join(c) for c in r["cells"]).split() for r in fig["rows"]]
        after = [" ".join(" ".join(c) for c in r["cells"]).split() for r in new["rows"]]
        self.assertEqual(before, after)


class Colours(unittest.TestCase):
    def test_near_black_is_neutral(self):
        self.assertFalse(look.is_colourful("#1a1612"))
        self.assertTrue(look.is_colourful("#185fa5"))


if __name__ == "__main__":
    unittest.main()


class StatementSupport(unittest.TestCase):
    def sec(self, figure):
        return {"heading": "3. Problem", "kicker": "", "flow": [{"type": "callout", "plain": True, "label": "Precise problem statement", "body": "It cannot scale.", "color": "rgb(0, 0, 0)", "figure": figure}]}

    def test_statement_names_the_figure_that_follows_it(self):
        _, sts = htmlparts.build_callouts(self.sec("Fig. 3.1 — The Coverage Gap"), 2, "SLUDGE", [])
        drawing = {"id": "figure-03", "label": "Fig. 3.1 — The Coverage Gap", "steps": []}
        other = {"id": "figure-04", "label": "Fig. 4.1 — Container Diagram", "steps": []}
        htmlparts.link_statement_support(sts, [other, drawing])
        self.assertEqual(sts[0]["support"], "figure-03")
        self.assertNotIn("support_label", sts[0])

    def test_no_figure_after_it_means_no_support(self):
        _, sts = htmlparts.build_callouts(self.sec(""), 2, "SLUDGE", [])
        htmlparts.link_statement_support(sts, [{"id": "figure-03", "label": "Fig. 3.1", "steps": []}])
        self.assertNotIn("support", sts[0])


class TableIconsAndSequence(unittest.TestCase):
    def table(self, names):
        rows = [{"cells": ["System", "Function"], "head": True, "widths": [200, 300]}]
        rows += [{"cells": [n, "does a thing"], "head": False, "widths": [200, 300]} for n in names]
        return {"rows": rows, "heading": "04 As-Is Architecture", "label": "", "lead": "", "emphasis": [], "caption": ""}

    def test_first_column_gets_icons_when_every_row_has_one(self):
        figs = htmlparts.build_table(self.table(["Member App", "Contact Centre CRM", "Core Banking Platform", "QA Sampling Tool"]), 3, "SLUDGE", [])
        icons_ = [r["icon"] for r in figs[0]["rows"] if not r["head"]]
        self.assertEqual(icons_, ["device-mobile", "headset", "bank", "magnifying-glass"])
        self.assertGreater(figs[0]["indent"], 0)

    def test_no_icons_when_one_row_has_none(self):
        figs = htmlparts.build_table(self.table(["Member App", "Zzz Thing"]), 3, "SLUDGE", [])
        self.assertEqual(figs[0]["indent"], 0)

    def test_table_statement_and_figure_become_one_sequence(self):
        table = htmlparts.build_table(self.table(["Member App", "Core Banking"]), 3, "SLUDGE", [])
        sec = {"heading": "04 As-Is Architecture", "kicker": "", "flow": [
            {"type": "table"}, {"type": "callout", "plain": False, "label": "The finding", "body": "Nothing reads anything.", "color": "rgb(176, 56, 32)", "figure": "Fig. 4.1"}]}
        _, sts = htmlparts.build_callouts(sec, 3, "SLUDGE", [])
        htmlparts.link_statement_support(sts, [{"id": "figure-04", "label": "Fig. 4.1", "steps": []}])
        out = htmlparts.link_sequences(table + sts)
        self.assertEqual([f["kind"] for f in out], ["sequence"])
        self.assertEqual([s["kind"] for s in out[0]["stages"]], ["table", "statement"])
        self.assertEqual(out[0]["title"], "As-Is Architecture")


class MarkedStatements(unittest.TestCase):
    def callout(self, label, body, mark="", color="rgb(1, 2, 3)", figure="", bold=()):
        return {"type": "callout", "plain": False, "label": label, "body": body, "color": color, "figure": figure, "mark": mark, "bold": list(bold)}

    def test_marked_callouts_are_statements_and_the_others_are_left_out(self):
        sec = {"heading": "05 Cost", "kicker": "", "flow": [{"type": "table"}, self.callout("A", "Alpha text.", "statement"), self.callout("B", "Beta text."),
                                                            self.callout("C", "Gamma is ~2m total.", "statement", figure="Fig. 5.1", bold=["~2m total."])]}
        notes = []
        fig, sts = htmlparts.build_callouts(sec, 4, "SLUDGE", notes)
        self.assertIsNone(fig)
        self.assertEqual([s["label"] for s in sts], ["A", "C"])
        self.assertIsNone(sts[1]["highlight"])
        self.assertTrue(any('"B"' in n for n in notes))
        htmlparts.link_statement_support(sts, [{"id": "figure-05", "label": "Fig. 5.1", "steps": []}])
        table = htmlparts.build_table({"rows": [{"cells": ["Firm", "Fine"], "head": True, "widths": [100, 100]}, {"cells": ["X", "1"], "head": False, "widths": [100, 100]}],
                                       "heading": "05 Cost", "label": "", "lead": "", "emphasis": [], "caption": ""}, 4, "SLUDGE", [])
        out = htmlparts.link_sequences(table + sts)
        self.assertEqual([f["kind"] for f in out], ["sequence"])
        self.assertEqual([s["kind"] for s in out[0]["stages"]], ["table", "statement", "statement"])


class ChainHighlights(unittest.TestCase):
    def test_pipeline_drops_adr_references_and_the_last_drawing_names_the_agents(self):
        group = {"heading": "07 Proposed Design", "cards": [
            {"blocks": [{"text": "01"}, {"text": "Ingest Agent"}, {"text": "Paisawala · ADR-01, 07"}]},
            {"blocks": [{"text": "02"}, {"text": "Detection Agent"}, {"text": "Vetter · ADR-02, 09"}]},
            {"blocks": [{"text": "03"}, {"text": "Manager Agent"}, {"text": "Trustwell · ADR-08"}]}]}
        boxes = htmlparts.pipeline_boxes(group)
        self.assertEqual([b["owner"] for b in boxes], ["Paisawala", "Vetter", "Trustwell"])
        pf = htmlparts.build_pipeline(group, boxes, 8, "SLUDGE")
        drawings = [{"id": "figure-06", "section": "07 Proposed Design", "label": "Fig. 7.1"}, {"id": "figure-07", "section": "07 Proposed Design", "label": "Fig. 7.2"}]
        out = htmlparts.link_chains([pf], drawings)
        stages = out[0]["stages"]
        self.assertEqual([s["id"] for s in stages], ["pipeline-08", "figure-06", "figure-07"])
        self.assertNotIn("highlight_names", stages[1])
        self.assertEqual(stages[2]["highlight_names"], ["Ingest Agent", "Detection Agent", "Manager Agent"])


class Dashboards(unittest.TestCase):
    def test_tables_graphs_and_text_become_one_clip(self):
        mk = lambda title: htmlparts.build_table({"rows": [{"cells": ["A", "B"], "head": True, "widths": [100, 100]}, {"cells": ["x", "1"], "head": False, "widths": [100, 100]}],
                                                  "heading": title, "label": "", "lead": "", "emphasis": [], "caption": ""}, 5, "SLUDGE", [])
        tables = mk("Coverage") + mk("Tiers")
        for i, t in enumerate(tables):
            t["id"] = f"table-0{5 + i}"
        drawings = [{"id": "figure-08", "section": "09 Success Metrics", "title": "Vetter", "label": ""}, {"id": "figure-09", "section": "09 Success Metrics", "title": "Overdraft", "label": ""}]
        sections = [{"heading": "09 Success Metrics", "items": [{"type": "table", "title": "Coverage"}, {"type": "table", "title": "Tiers"},
                                                                 {"type": "text", "heading": "Human Oversight", "text": "Override is a coaching signal."},
                                                                 {"type": "figure", "label": "Fig. 9.1", "panels": ["Vetter", "Overdraft"]}]}]
        out = htmlparts.link_dashboards(tables, drawings, sections)
        self.assertEqual([f["kind"] for f in out], ["sequence"])
        stages = out[0]["stages"]
        self.assertEqual([s["kind"] for s in stages], ["table", "table", "panels"])
        self.assertEqual(stages[0]["tag"], "Coverage")
        self.assertEqual(stages[2]["text"]["heading"], "Human Oversight")
        self.assertEqual(out[0]["title"], "Success Metrics")


class StatsGrid(unittest.TestCase):
    def group(self, cards):
        return {"heading": "12 Cost", "rect": {"x": 0, "y": 500, "w": 800, "h": 100}, "cards": [{"blocks": [{"text": v, "size": 28, "color": "rgb(0, 128, 96)"}, {"text": l, "size": 12}]} for v, l in cards]}

    def test_big_number_over_a_label_is_a_stat(self):
        stats = htmlparts.stat_cards(self.group([("£3.1k", "running cost"), ("£2.0m", "inaction")]))
        self.assertEqual([s["value"] for s in stats], ["£3.1k", "£2.0m"])

    def test_text_cards_are_not_stats(self):
        g = self.group([("Router", "Gemini"), ("Detector", "Gemini")])
        self.assertIsNone(htmlparts.stat_cards(g))


class DeckSlides(unittest.TestCase):
    def test_slides_with_a_bracketed_headline_have_no_headline(self):
        deck = {"heading": "14 Stakeholder Deck", "buttons": ["1 · The Gap", "2 · Proof"],
                "panels": [{"headline": "The Gap", "sub": "s", "body": "b", "note": "n"}, {"headline": "(no headline, live)", "sub": "", "body": "Run it", "note": "n2"}]}
        fig = htmlparts.build_deck(deck, 1, "SLUDGE", [])
        self.assertEqual(fig["kind"], "deck")
        self.assertEqual([s["headline"] for s in fig["slides"]], ["The Gap", ""])
        self.assertEqual(fig["title"], "Stakeholder Deck")
