"""Tests for clips/layout.py. Run from the repo folder:  python3 -m unittest tests.test_layout"""
import unittest
from clips import layout


def box(x, y, w, h, name):
    return {"kind": "box", "rect": {"x": x, "y": y, "w": w, "h": h}, "texts": [{"text": name, "x": x + w / 2, "y": y + h / 2}]}


def arrow(x1, y1, x2, y2):
    return {"kind": "arrow", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "head": True, "dash": "", "stroke": "#000"}


def fig(*steps):
    return {"id": "figure-01", "viewbox": [0, 0, 400, 300], "steps": list(steps)}


def right_angles(route):
    return all(abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6 for a, b in zip(route, route[1:]))


class Layout(unittest.TestCase):
    def test_side_by_side_straight(self):
        f = fig(box(20, 20, 100, 50, "A"), box(200, 30, 100, 40, "B"), arrow(120, 45, 200, 50))
        layout.tidy(f)
        route = f["steps"][2]["route"]
        self.assertEqual(len(route), 2)
        self.assertEqual(route[0][1], route[1][1])
        self.assertEqual((route[0][0], route[1][0]), (120, 200))

    def test_one_above_other_straight(self):
        f = fig(box(20, 20, 100, 50, "A"), box(40, 150, 100, 50, "B"), arrow(70, 70, 80, 150))
        layout.tidy(f)
        route = f["steps"][2]["route"]
        self.assertEqual(len(route), 2)
        self.assertEqual(route[0][0], route[1][0])

    def test_diagonal_is_one_bend(self):
        f = fig(box(20, 20, 100, 50, "A"), box(200, 150, 100, 50, "B"), arrow(120, 45, 250, 150))
        layout.tidy(f)
        route = f["steps"][2]["route"]
        self.assertEqual(len(route), 3)
        self.assertTrue(right_angles(route))
        self.assertEqual(route[-1], [250.0, 150])           # into the top edge of B

    def test_there_and_back_share_the_facing_side(self):
        f = fig(box(100, 20, 150, 50, "A"), box(60, 150, 220, 50, "B"), arrow(150, 70, 140, 150), arrow(200, 150, 200, 70))
        layout.tidy(f)
        r1, r2 = f["steps"][2]["route"], f["steps"][3]["route"]
        self.assertTrue(right_angles(r1) and right_angles(r2))
        self.assertEqual(len(r1), 2)
        self.assertEqual(len(r2), 2)
        self.assertNotEqual(r1[0][0], r2[0][0])

    def test_small_offset_is_a_z(self):
        f = fig(box(20, 20, 100, 50, "A"), box(200, 64, 100, 50, "B"), arrow(120, 45, 200, 90))
        layout.tidy(f)
        route = f["steps"][2]["route"]
        self.assertEqual(len(route), 4)
        self.assertTrue(right_angles(route))

    def test_overlap_is_nudged_and_noted(self):
        a, b = box(20, 230, 170, 55, "Member App"), box(150, 230, 200, 55, "Human Review Queue")
        f = fig(a, b)
        notes = layout.tidy(f)
        ra, rb = a["rect"], b["rect"]
        self.assertLessEqual(layout._right(ra), rb["x"])
        self.assertTrue(any("Member App" in n and "moved" in n for n in notes))
        self.assertTrue(any("Human Review Queue" in n and "moved" in n for n in notes))
        self.assertEqual(a["texts"][0]["x"], ra["x"] + ra["w"] / 2)             # texts move with their box

    def test_container_is_not_an_overlap(self):
        outer = box(0, 0, 300, 200, "Group")
        inner = box(20, 40, 100, 50, "Inner")
        f = fig(outer, inner)
        self.assertEqual(layout.tidy(f), [])
        self.assertEqual(inner["rect"]["x"], 20)

    def test_move_beyond_the_limit_is_refused_and_noted(self):
        a, b = box(0, 0, 100, 50, "A"), box(10, 5, 100, 50, "B")
        notes = layout.tidy(fig(a, b))
        self.assertTrue(any("could not be moved apart" in n for n in notes))
        self.assertEqual(b["rect"]["x"], 10)

    def test_route_through_a_third_box_is_noted(self):
        f = fig(box(0, 100, 60, 50, "A"), box(300, 100, 60, 50, "B"), box(150, 90, 60, 70, "In the way"), arrow(60, 125, 300, 125))
        notes = layout.tidy(f)
        self.assertTrue(any("runs through another box" in n for n in notes))

    def test_free_arrows_and_labels_stay(self):
        f = fig(box(0, 0, 60, 50, "A"), box(300, 100, 60, 50, "B"), arrow(500, 500, 600, 600))
        layout.tidy(f)
        self.assertNotIn("route", f["steps"][2])

    def test_riding_label_follows_its_arrow(self):
        label = {"kind": "labels", "rider": True, "texts": [{"text": "yes", "x": 0, "y": 0, "anchor": "start"}]}
        f = fig(box(20, 20, 100, 50, "A"), box(200, 20, 100, 50, "B"), arrow(120, 45, 200, 45), label)
        layout.tidy(f)
        self.assertEqual(label["texts"][0]["x"], 160)
        self.assertLess(label["texts"][0]["y"], 45)

    def test_arrows_into_one_side_enter_at_different_points(self):
        f = fig(box(20, 20, 100, 50, "A"), box(280, 20, 100, 50, "B"), box(150, 160, 100, 50, "C"),
                arrow(120, 45, 190, 160), arrow(280, 45, 210, 160))
        layout.tidy(f)
        r1, r2 = f["steps"][3]["route"], f["steps"][4]["route"]
        self.assertNotEqual(r1[-1][0], r2[-1][0])
        self.assertTrue(right_angles(r1) and right_angles(r2))

    def test_blocked_bend_goes_between_the_columns(self):
        # from the bottom-left box to the centre box; the first two bends would run through the boxes next to them
        f = fig(box(0, 0, 80, 40, "Top left"), box(0, 100, 80, 40, "Mid left"), box(0, 200, 80, 40, "Bottom left"),
                box(150, 100, 100, 40, "Centre"), box(150, 200, 100, 40, "Bottom centre"), arrow(80, 220, 200, 140))
        layout.tidy(f)
        route = f["steps"][5]["route"]
        self.assertEqual(len(route), 4)                     # out of the side, up in the gap, into the side of the centre box
        self.assertTrue(right_angles(route))
        self.assertGreater(route[1][0], 80)
        self.assertLess(route[1][0], 150)

    def test_frame_grows_to_hold_moves(self):
        f = fig(box(0, 230, 170, 55, "A"), box(150, 230, 200, 55, "B"))
        layout.tidy(f)
        self.assertLess(f["viewbox"][0], 0)


if __name__ == "__main__":
    unittest.main()
