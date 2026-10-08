"""Preview clip of the SLUDGE Fig 7.2 component diagram (the Design artboard), drawn with Manim.
Same motion standard as the Clips tool (title 1.3 s, parts 1.18 s with 35% lag, arrows 0.9 s, hold 3.0 s) plus a focus
effect at the end. Positions are the artboard's own pixels (1920 x 1080)."""
import numpy as np
from manim import (BOLD, DOWN, LEFT, NORMAL, Arrow, AnimationGroup, Circle, Create, DashedLine, FadeIn, GrowArrow, FadeOut,
                   GrowFromEdge, LaggedStart, Line, RIGHT, Rectangle, RoundedRectangle, Scene, Text, VGroup, config, rate_functions)

BG, INK, SUB, MINT, CYAN, VERM, VERM_DARK, PINK = "#0f1714", "#f1eee6", "#a8bcb0", "#8fd1a3", "#3bb8d9", "#e0482b", "#bc3419", "#f3a3ba"
SOFT_LINE, CARD, PANEL, DIM_TEXT = "#cfd8d1", "#14201c", "#1b2b26", "#7f948a"
DISPLAY, MONO = "Unbounded", "IBM Plex Mono"
MOTION = {"title_s": 1.3, "part_s": 1.18, "lag": 0.35, "arrow_s": 0.9, "hold_s": 3.0}
EVEN, SOFT = rate_functions.ease_in_out_sine, rate_functions.ease_out_cubic
U = config.frame_width / 1920                  # Manim units per artboard pixel
PX = config.pixel_height / config.frame_height
_EM = {}


def at(x, y):
    return np.array([(x - 960) * U, (540 - y) * U, 0])


def stroke(px):
    return max(px * 1.0 / 1.35, 1.0)


def em():
    if not _EM:
        a, b = (Text("0" * n, font=MONO, font_size=48).width for n in (10, 30))
        _EM["v"] = (b - a) / 20 / 0.6 / 48
    return _EM["v"]


def txt(s, px, color, font=MONO, bold=False):
    t = Text(s, font=font, font_size=px * U / em(), color=color, weight=BOLD if bold else NORMAL, disable_ligatures=True)
    return t


def card(x, y, w, h, fill, edge, edge_px, name, sub, name_color=INK, sub_color=SUB, left_lines=None):
    shape = RoundedRectangle(corner_radius=14 * U, width=w * U, height=h * U).move_to(at(x + w / 2, y + h / 2))
    body = shape.copy().set_stroke(width=0).set_fill(fill, opacity=1)
    outline = shape.copy().set_fill(opacity=0).set_stroke(edge, width=stroke(edge_px))
    frame = VGroup(body, outline)
    if left_lines:                                   # the lenses card: heading plus left-aligned lines
        head = txt(name, 17, name_color, DISPLAY, True)
        lines = VGroup(*[txt(s, 14, sub_color) for s in left_lines]).arrange(DOWN, aligned_edge=LEFT, buff=12 * U)
        block = VGroup(head, lines).arrange(DOWN, aligned_edge=LEFT, buff=14 * U)
        block.move_to(at(x + 24 + block.width / U / 2, y + h / 2))
        parts = [frame, head, lines]
    else:
        n, s = txt(name, 17, name_color, DISPLAY, True), txt(sub, 13 if len(sub) > 40 else 14, sub_color)
        block = VGroup(n, s).arrange(DOWN, buff=9 * U).move_to(at(x + w / 2, y + h / 2))
        parts = [frame, n, s]
    return frame, parts, VGroup(*parts)


def dot(x, y, color):
    return Circle(radius=5 * U).move_to(at(x, y)).set_fill(color, opacity=1).set_stroke(width=0)


class Diagram(Scene):
    def construct(self):
        self.camera.background_color = BG

        def parts_in(parts):
            run = MOTION["part_s"] * (1 + MOTION["lag"] * (len(parts) - 1))
            self.play(LaggedStart(*[FadeIn(p, rate_func=EVEN) for p in parts], lag_ratio=MOTION["lag"]),
                      run_time=run, rate_func=rate_functions.linear)

        def arrow(p1, p2, color, tail_dot=None, dash=False, extra=()):
            a, b = at(*p1), at(*p2)
            if dash:
                line = DashedLine(a, b, dash_length=6 * U, dashed_ratio=0.5).set_stroke(color, width=stroke(2))
                line.add_tip(tip_length=12 * U, tip_width=10 * U)
                grow = Create(line)
            else:
                line = Arrow(a, b, buff=0, color=color, stroke_width=stroke(2), tip_length=12 * U,
                             max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000)
                grow = GrowArrow(line)
            made = [line]
            anims = [grow]
            if tail_dot:
                d = dot(*p1, color)
                made.append(d)
                anims.append(FadeIn(d, scale=0.2))
            for e in extra:
                made.append(e)
                anims.append(FadeIn(e, rate_func=EVEN))
            self.play(AnimationGroup(*anims), run_time=MOTION["arrow_s"], rate_func=EVEN)
            return VGroup(*made)

        # ---- title
        kicker = VGroup(txt("/", 18, VERM), txt("SLUDGE · FIG. 7.2 · C4 LEVEL 3", 18, SUB)).arrange(buff=12 * U)
        kicker.move_to(at(96, 76), aligned_edge=LEFT)
        word1, word2 = txt("COMPONENT", 64, INK, DISPLAY, True), txt("DIAGRAM", 64, INK, DISPLAY, True)
        word1.move_to(at(96, 144), aligned_edge=LEFT)
        word2.next_to(word1, buff=34 * U + 0)
        box = Rectangle(width=word2.width + 32 * U, height=80 * U).set_fill(VERM_DARK, opacity=1).set_stroke(width=0)
        box.move_to(word2.get_center())
        sub = txt("§4's four boxes, now connected. Dashed line = fallback path.", 20, SUB)
        sub.move_to(at(96, 222), aligned_edge=LEFT)
        self.play(FadeIn(kicker, shift=DOWN * 0.12), FadeIn(word1, shift=DOWN * 0.12), FadeIn(word2, shift=DOWN * 0.12),
                  run_time=MOTION["title_s"], rate_func=SOFT)
        self.play(GrowFromEdge(box, LEFT), run_time=0.5, rate_func=EVEN)
        self.bring_to_front(word2)                         # the word stays above its block
        self.play(FadeIn(sub, rate_func=EVEN), run_time=0.8)

        # ---- the diagram, in the order the approved assembly rule gives (each arrow just before the box it leads to)
        agent = dict(fill=CARD, edge=MINT, edge_px=2)
        member_f, member_p, member = card(96, 640, 280, 112, CARD, CYAN, 2, "MEMBER APP", "/ CRM / Core")
        ingest_f, ingest_p, ingest = card(96, 360, 280, 112, **agent, name="INGEST AGENT", sub="Paisawala")
        detect_f, detect_p, detect = card(520, 360, 320, 112, **agent, name="DETECTION AGENT", sub="Vetter · Gemini")
        manager_f, manager_p, manager = card(480, 600, 400, 112, VERM_DARK, VERM, 2, "MANAGER AGENT",
                                             "runtime authority · state machine", sub_color="#f7d9d2")
        escal_f, escal_p, escal = card(1000, 360, 320, 112, **agent, name="ESCALATION AGENT", sub="Escalade")
        gov_f, gov_p, gov = card(1480, 360, 320, 112, **agent, name="GOVERNANCE AGENT", sub="tier translation · parallel")
        hrq_f, hrq_p, hrq = card(480, 808, 400, 128, PINK, PINK, 2, "HUMAN REVIEW QUEUE",
                                 "timeout / low-confidence / failed-grounding", name_color="#1a1210", sub_color="#4a2c34")
        lens_f, lens_p, lens = card(1440, 600, 400, 240, PANEL, "#3d5a4f", 1, "7 ROLE LENSES", "", left_lines=[
            "Overdraft · systemic", "Vetter · case+aggregate", "Redact · access-trail", "Ledger · methodology",
            "Trustwell · behavioural", "Escalade, Paisawala · ops"])

        parts_in(member_p)
        a1 = arrow((236, 640), (236, 473), SOFT_LINE, tail_dot=True)
        parts_in(ingest_p)
        a2 = arrow((376, 416), (519, 416), SOFT_LINE, tail_dot=True)
        parts_in(detect_p)
        a3 = arrow((627, 472), (627, 599), CYAN, tail_dot=True)
        parts_in(manager_p)
        a4 = arrow((733, 600), (733, 473), CYAN, tail_dot=True)
        # Manager to Escalation: a line out of the Manager, then up into the Escalation Agent, with its label
        label_g = txt("grounded", 13, MINT).move_to(at(1020, 636))
        d5 = dot(880, 656, CYAN)
        seg = Line(at(880, 656), at(1160, 656)).set_stroke(CYAN, width=stroke(2))
        self.play(Create(seg), FadeIn(d5, scale=0.2), FadeIn(label_g), run_time=MOTION["arrow_s"] / 2, rate_func=EVEN)
        up = Arrow(at(1160, 656), at(1160, 473), buff=0, color=CYAN, stroke_width=stroke(2), tip_length=12 * U,
                   max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000)
        self.play(GrowArrow(up), run_time=MOTION["arrow_s"] / 2, rate_func=EVEN)
        a5 = VGroup(seg, d5, label_g, up)
        parts_in(escal_p)
        label_f = txt("failed grounding", 13, "#ef8a73").move_to(at(756, 760))
        a8 = arrow((680, 712), (680, 807), VERM, tail_dot=True, dash=True, extra=[label_f])
        parts_in(hrq_p)
        a6 = arrow((1320, 416), (1479, 416), SOFT_LINE, tail_dot=True)
        parts_in(gov_p)
        a7 = arrow((1640, 472), (1640, 599), SOFT_LINE, tail_dot=True)
        parts_in(lens_p)

        # ---- key and source
        key = VGroup(txt("/", 14, VERM), txt("KEY", 14, SUB)).arrange(buff=10 * U).move_to(at(96, 810), aligned_edge=LEFT)
        rows, y = [], 839
        for kind, label in (("agent", "Agent"), ("auth", "Runtime authority"), ("human", "Human"), ("ext", "External system"),
                            ("fall", "Fallback path")):
            if kind == "fall":
                swatch = DashedLine(at(96, y), at(124, y), dash_length=4 * U, dashed_ratio=0.5).set_stroke(VERM, width=stroke(2))
            else:
                swatch = RoundedRectangle(corner_radius=4 * U, width=28 * U, height=14 * U).move_to(at(110, y))
                swatch.set_fill({"auth": VERM_DARK, "human": PINK}.get(kind, BG), opacity=1 if kind in ("auth", "human") else 0)
                swatch.set_stroke({"agent": MINT, "ext": CYAN}.get(kind, BG), width=stroke(2) if kind in ("agent", "ext") else 0)
            text = txt(label, 14, SUB).move_to(at(140, y), aligned_edge=LEFT)
            rows.append(VGroup(swatch, text))
            y += 28
        source = txt("SOURCE · SLUDGE DESIGN DOCUMENT · §7 PROPOSED DESIGN", 14, DIM_TEXT)
        source.move_to(at(1840, 994), aligned_edge=RIGHT)
        self.play(FadeIn(key), LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.2), FadeIn(source), run_time=1.6,
                  rate_func=EVEN)
        self.wait(1.2)

        # ---- focus: a veil dims everything except the fallback path, then a callout (the effect from the reference style)
        veil = Rectangle(width=config.frame_width + 1, height=config.frame_height + 1).set_fill(BG, opacity=0).set_stroke(width=0)
        self.add(veil)
        self.bring_to_front(hrq, a8)
        callout_box = RoundedRectangle(corner_radius=35 * U, width=400 * U, height=70 * U).move_to(at(1160, 872))
        callout_box.set_fill(VERM, opacity=1).set_stroke(width=0)
        callout_text = txt("FAILURES GO TO A HUMAN", 18, INK, DISPLAY, True).move_to(callout_box.get_center())
        link = Line(at(960, 872), at(881, 872)).set_stroke(INK, width=stroke(2))
        ring_a = Circle(radius=9 * U).move_to(at(960, 872)).set_fill(BG, opacity=1).set_stroke(INK, width=stroke(2))
        ring_b = Circle(radius=9 * U).move_to(at(881, 872)).set_fill(VERM, opacity=1).set_stroke(INK, width=stroke(2))
        self.play(veil.animate.set_fill(BG, opacity=0.84), run_time=0.8, rate_func=EVEN)
        self.play(GrowFromEdge(callout_box, LEFT), Create(link), FadeIn(ring_a, scale=0.2), FadeIn(ring_b, scale=0.2),
                  run_time=0.9, rate_func=EVEN)
        self.play(FadeIn(callout_text), run_time=0.5)
        self.wait(2.4)
        self.play(veil.animate.set_fill(BG, opacity=0), FadeOut(VGroup(callout_box, callout_text, link, ring_a, ring_b)),
                  run_time=0.8, rate_func=EVEN)
        self.wait(MOTION["hold_s"])
