"""Draw one figure from page.json as a silent clip that assembles step by step, in the figure's own order.
Manim loads this file; the figure and the motion settings come from the environment (set by render.py)."""
import json, os
import numpy as np
from manim import (BOLD, DOWN, NORMAL, UP, Arrow, Create, DashedLine, DashedVMobject, Ellipse, FadeIn, GrowArrow, LaggedStart,
                   Line, Rectangle, RoundedRectangle, Scene, Text, VGroup, VMobject, config, rate_functions)
from svgelements import Path as SvgPath

PAGE = json.load(open(os.environ["CLIPS_PAGE"], encoding="utf-8"))
FIG = next(f for f in PAGE["figures"] if f["id"] == os.environ["CLIPS_FIGURE"])
THEME = PAGE["theme"]
MOTION = {"title_s": 1.3, "part_s": 1.18, "lag": 0.35, "arrow_s": 0.9, "hold_s": 3.0}   # approved 2026-10-06
LINE_CHART_S = 2.0      # a line chart draws itself in this time (chosen 2026-10-08, to be confirmed on a clip)
EVEN, SOFT = rate_functions.ease_in_out_sine, rate_functions.ease_out_cubic
MARGIN_X, TITLE_BAND, MARGIN_BOTTOM = 0.55, 1.45, 0.45
PX = config.pixel_height / config.frame_height               # screen pixels in one Manim unit
_EM = {}


def em_per_size(font):
    """Width of one em, in Manim units, for font_size 1. Measured once with a fixed-width sample."""
    if font not in _EM:
        try:
            a, b = (Text("0" * n, font="IBM Plex Mono", font_size=48).width for n in (10, 30))
            _EM[font] = (b - a) / 20 / 0.6 / 48
        except Exception:
            _EM[font] = 0.0133
    return _EM[font]


class Figure(Scene):
    def construct(self):
        if not config.transparent:
            self.camera.background_color = THEME["background"]
        x0, y0, w, h = FIG["viewbox"]
        room_w, room_h = config.frame_width - 2 * MARGIN_X, config.frame_height - TITLE_BAND - MARGIN_BOTTOM
        k = min(room_w / w, room_h / h)                        # Manim units per figure unit
        centre = np.array([0, (config.frame_height / 2 - TITLE_BAND) - room_h / 2, 0])

        def at(x, y):
            return centre + np.array([(x - x0 - w / 2) * k, -(y - y0 - h / 2) * k, 0])

        def stroke(width):
            return max(width * k * PX / 1.35, 1.0)

        def text(t):
            font = t["font"] or "IBM Plex Mono"
            size = t["size"] * k / em_per_size(font)
            raw = Text("H" + t["text"], font=font, font_size=size, color=t["fill"], weight=BOLD if t["bold"] else NORMAL,
                       disable_ligatures=True)
            baseline = raw[0].get_bottom()[1]
            glyphs = VGroup(*raw[1:])
            if t["spacing"]:
                for i, glyph in enumerate(glyphs):              # Manim keeps one piece per character, spaces included
                    glyph.shift(np.array([i * t["spacing"] * k, 0, 0]))
            target = at(t["x"], t["y"])
            anchor_x = {"middle": glyphs.get_center()[0], "end": glyphs.get_right()[0]}.get(t["anchor"], glyphs.get_left()[0])
            glyphs.shift(np.array([target[0] - anchor_x, target[1] - baseline, 0]))
            return glyphs.set_opacity(t["opacity"])

        def dashes(mob, dash, length):
            on, off = ([float(v) for v in dash.replace(",", " ").split()] + [3, 3])[:2]
            return DashedVMobject(mob, num_dashes=max(int(length / (on + off)), 2), dashed_ratio=on / (on + off))

        def styled(shape, r, perimeter):
            """A closed shape with the fill and the outline the page gives it."""
            fill = shape.copy().set_stroke(width=0)
            fill.set_fill(r["fill"], opacity=r["opacity"] * r.get("fill_opacity", 1.0)) if r["fill"] != "none" else fill.set_fill(opacity=0)
            if r["stroke"] == "none":
                return fill
            edge = shape.set_fill(opacity=0).set_stroke(r["stroke"], width=stroke(r["stroke_width"]),
                                                       opacity=r["opacity"] * r.get("stroke_opacity", 1.0))
            if r["dash"]:
                edge = dashes(edge, r["dash"], perimeter)
            return VGroup(fill, edge)

        def rect(r):
            make = (lambda **kw: RoundedRectangle(corner_radius=min(r["rx"], r["w"] / 2, r["h"] / 2) * k, **kw)) if r["rx"] else Rectangle
            shape = make(width=r["w"] * k, height=r["h"] * k).move_to(at(r["x"] + r["w"] / 2, r["y"] + r["h"] / 2))
            return styled(shape, r, 2 * (r["w"] + r["h"]))

        def dot(d):
            shape = Ellipse(width=2 * d["rx"] * k, height=2 * d["ry"] * k).move_to(at(d["cx"], d["cy"]))
            return styled(shape, d, 3.1416 * (d["rx"] + d["ry"]))

        def straight(s):
            """A line between two points, dashed if the page says so, with its arrow head if it has one."""
            a, b = at(s["x1"], s["y1"]), at(s["x2"], s["y2"])
            on, off = ([float(v) for v in s["dash"].replace(",", " ").split()] + [3, 3])[:2] if s["dash"] else (1, 0)
            line = DashedLine(a, b, dash_length=on * k, dashed_ratio=on / (on + off)) if s["dash"] else Line(a, b)
            line.set_stroke(s["stroke"], width=stroke(s["stroke_width"]))
            if s["head"]:
                tip = 6.5 * s["stroke_width"] * k
                line.add_tip(tip_length=tip, tip_width=tip * 0.8)
            return line.set_opacity(s["opacity"])

        def parts_in(parts):
            run = MOTION["part_s"] * (1 + MOTION["lag"] * (len(parts) - 1))
            self.play(LaggedStart(*[FadeIn(p, rate_func=EVEN) for p in parts], lag_ratio=MOTION["lag"]),
                      run_time=run, rate_func=rate_functions.linear)

        if FIG["title"]:
            title = Text(FIG["title"], font=THEME["heading_font"] or "serif", color=THEME["text"], font_size=34)
            if title.width > room_w:
                title.scale_to_fit_width(room_w)
            title.move_to(np.array([0, config.frame_height / 2 - TITLE_BAND / 2, 0]))
            self.play(FadeIn(title, shift=DOWN * 0.12), run_time=MOTION["title_s"], rate_func=SOFT)

        steps, i = FIG["steps"], 0
        while i < len(steps):
            s, i = steps[i], i + 1
            if s["kind"] == "box":
                parts_in([rect(s["rect"])] + [text(t) for t in s["texts"]])
            elif s["kind"] == "labels":
                parts_in([text(t) for t in s["texts"]])
            elif s["kind"] == "dot":
                parts_in([dot(s)] + [text(t) for t in s["texts"]])
            elif s["kind"] == "guide":                      # a marker on a chart fades in together with the labels after it
                parts = [straight(s)]
                while i < len(steps) and steps[i]["kind"] == "labels":
                    parts += [text(t) for t in steps[i]["texts"]]
                    i += 1
                parts_in(parts)
            elif s["kind"] == "polyline":
                line = VMobject().set_points_as_corners([at(x, y) for x, y in s["points"]])
                line.set_stroke(s["stroke"] if s["stroke"] != "none" else THEME["text"], width=stroke(s["stroke_width"]))
                if s["dash"]:
                    length = sum(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 for (x1, y1), (x2, y2) in zip(s["points"], s["points"][1:]))
                    line = dashes(line, s["dash"], length)
                self.play(Create(line.set_opacity(s["opacity"])), run_time=LINE_CHART_S, rate_func=EVEN)
            elif s["kind"] == "arrow":
                a, b = at(s["x1"], s["y1"]), at(s["x2"], s["y2"])
                width, tip = stroke(s["stroke_width"]), 6.5 * s["stroke_width"] * k
                if s["dash"] or not s["head"]:
                    self.play(Create(straight(s)), run_time=MOTION["arrow_s"], rate_func=EVEN)
                else:
                    arrow = Arrow(a, b, buff=0, color=s["stroke"], stroke_width=width, tip_length=tip,
                                  max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000)
                    self.play(GrowArrow(arrow.set_opacity(s["opacity"])), run_time=MOTION["arrow_s"], rate_func=EVEN)
            elif s["kind"] == "path":
                path = SvgPath(s["d"])
                points = [path.point(i / 40) for i in range(41)]
                curve = VMobject().set_points_smoothly([at(p.x, p.y) for p in points])
                curve.set_stroke(s["stroke"] if s["stroke"] != "none" else THEME["text"], width=stroke(s["stroke_width"]))
                if s["dash"]:
                    curve = dashes(curve, s["dash"], path.length())
                self.play(Create(curve.set_opacity(s["opacity"])), run_time=MOTION["arrow_s"], rate_func=EVEN)
        self.wait(MOTION["hold_s"])
