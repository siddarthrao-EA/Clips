"""Draw one figure from page.json as a silent clip in the house look (decision record section 16; reference
docs/look/sludge_fig72_scene.py). Every word comes from the page; colours come from the page's own colour groups
(page.json "groups", set by run.py for the whole project). Manim loads this file; the figure comes from the environment
(set by render.py). The master is drawn on a transparent ground; the solid file gets the dark ground from render.py."""
import json, os, re, sys, textwrap, unicodedata
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from manim import (BOLD, DOWN, LEFT, NORMAL, UP, RIGHT, AnimationGroup, Arrow, Circle, Create, DashedLine, DashedVMobject,
                   Ellipse, FadeIn, FadeOut, GrowArrow, GrowFromEdge, LaggedStart, Line, Mobject, Rectangle, RoundedRectangle, Scene, Succession,
                   Text, ValueTracker, VGroup, VMobject, always_redraw, config, rate_functions)
from svgelements import Path as SvgPath
from clips import edits as edit_words, htmlparts, look

PAGE = json.load(open(os.environ["CLIPS_PAGE"], encoding="utf-8"))
FIG = next(f for f in PAGE["figures"] if f["id"] == os.environ["CLIPS_FIGURE"])
GROUPS = PAGE.get("groups", {})
PROJECT = look.project_title(PAGE.get("project", ""))
NOTES_FILE = os.environ.get("CLIPS_NOTES", "")
EDITS = json.loads(os.environ.get("CLIPS_EDITS") or "{}")        # what a redo.txt line asked for (clips/edits.py)
EXPLICIT = set(EDITS.get("explicit", []))                       # the keys this clip's own redo line asked for (the others are defaults)
HIDE = set(EDITS.get("hide", []))                               # title block parts left out: kicker, subline, source
MOTION = {"title_s": 1.3, "part_s": 1.18, "lag": 0.35, "arrow_s": 0.9, "hold_s": 3.0}   # approved 2026-10-06
LINE_CHART_S = 2.0      # a line chart draws itself in this time (chosen 2026-10-08, to be confirmed on a clip)
SIM = {"intro_s": 1.0, "light_s": 0.5, "pulse_s": 0.2, "pulse": 1.07, "desc_s": 0.6, "dot_s": 0.1, "bar_s": 0.9, "done_s": 0.2,
       "line_s": 0.3, "line_gap_s": 0.1, "hold_s": 1.5, "clear_s": 0.8}      # the simulation clip as Siddarth approved it on 2026-10-09 ("make the design match that exactly")
INTRO = {"title_s": 1.3, "grow_s": 0.5, "expansion_s": 0.8, "meta_s": 0.5, "meta_lag": 1.0, "hold_s": 1.2, "move_s": 1.0, "scale": 0.75, "top_to": 90,
         "panel_s": 0.6, "stat_s": 1.0, "stat_stagger_s": 0.4}      # the project intro clip: first version, to be confirmed on a real clip (record section 36)
FOCUS = {"wait_s": 1.2, "dim_s": 0.8, "hold_s": 2.4, "lift_s": 0.8, "dim": 0.82}   # house look, first version
EVEN, SOFT = rate_functions.ease_in_out_sine, rate_functions.ease_out_cubic
U = config.frame_width / 1920                  # Manim units per screen pixel of the 1920 x 1080 picture
MIN_FIT = 0.65                                 # text may shrink to this share of its size before it wraps
ROOM = {"x0": 96, "y0": 300, "x1": 1824, "y1": 960}      # where the figure goes; the title block is above it
_EM = {}
NOTES = []


def note(message):
    if message not in NOTES:
        NOTES.append(message)


KIND = FIG.get("kind", "drawing")
if EDITS.get("fill"):
    if KIND == "cards":
        if "fill" in EXPLICIT:
            note(f'{FIG["id"]}: fill has no effect on card grids.')
    elif KIND == "drawing":
        ROOM["x0"], ROOM["x1"] = 48, 1872                         # side margins 96 px -> 48 px: a wide drawing becomes about 5.6% bigger
if KIND == "table" and ("scale" in EDITS or "text" in EDITS):
    FIG, table_notes = htmlparts.restyle_table(FIG, EDITS.get("scale", 1.0), EDITS.get("text", 0),
                                                dict(ROOM, x0=48, x1=1872) if EDITS.get("fill") else ROOM)
    for n in table_notes:
        note(n)
elif ("scale" in EDITS or "text" in EDITS) and ("scale" in EXPLICIT or "text" in EXPLICIT):
    note(f'{FIG["id"]}: scale and text apply to tables only; this clip is not a table.')
if EDITS.get("size") and KIND != "drawing" and "size" in EXPLICIT:
    note(f'{FIG["id"]}: size applies to drawings only (for a table use text); nothing was changed.')
SIZED = set()                                                    # texts that a size edit found


def bump(text, px, label=False):
    """px, plus what a size edit asks for this text (label=True: a loose label of a drawing)."""
    delta = edit_words.size_delta(EDITS, text, label) if KIND == "drawing" else 0
    if delta:
        SIZED.add(" ".join(text.split()).lower())
    return px + delta


def at_px(x, y):
    return np.array([(x - 960) * U, (540 - y) * U, 0])


def stroke(px):
    return max(px / 1.35, 1.0)


def em():
    if not _EM:
        try:
            a, b = (Text("0" * n, font=look.MONO, font_size=48).width for n in (10, 30))
            _EM["v"] = (b - a) / 20 / 0.6 / 48
        except Exception:
            _EM["v"] = 0.0133
    return _EM["v"]


_DRAWABLE = {}


def drawable(ch, font):
    """True if Manim can draw this one character in this font (an emoji or a symbol the font lacks cannot be drawn: Manim then stops with
    a "rendered fewer glyphs" error, which costs the whole clip)."""
    key = (ch, font)
    if key not in _DRAWABLE:
        try:
            Text(ch, font=font, font_size=20, disable_ligatures=True)
            _DRAWABLE[key] = True
        except Exception:
            _DRAWABLE[key] = False
    return _DRAWABLE[key]


def make_text(s, **kw):
    """Text(s, ...). The text is put in the composed form first (an e and an accent become one letter: the same text). If Manim still cannot
    draw it, the characters it cannot draw are left out and a Note says which, so one odd character never costs the clip."""
    s = unicodedata.normalize("NFC", s)
    try:
        return Text(s, **kw)
    except Exception:
        kept = "".join(c for c in s if c.isspace() or drawable(c, kw.get("font")))
        gone = sorted({c for c in s if not (c.isspace() or drawable(c, kw.get("font")))})
        if not gone:
            raise
        note(f'{FIG["id"]}: the character{"s" if len(gone) > 1 else ""} {" ".join(chr(34) + c + chr(34) for c in gone)} cannot be drawn and {"were" if len(gone) > 1 else "was"} '
             f'left out of the text "{s[:50]}".')
        return Text(kept if kept.strip() else " ", **kw)


def txt(s, px, color, font=look.MONO, bold=False):
    return make_text(s, font=font, font_size=px * U / em(), color=color, weight=BOLD if bold else NORMAL, disable_ligatures=True)


def base_text(s, px, color, font=look.MONO, bold=False):
    """Text with its left edge at x = 0 and its baseline at y = 0 (so words line up and anchors work)."""
    raw = make_text("H" + s, font=font, font_size=px * U / em(), color=color, weight=BOLD if bold else NORMAL, disable_ligatures=True)
    base = raw[0].get_bottom()[1]
    glyphs = VGroup(*raw[1:])
    return glyphs.shift(np.array([-glyphs.get_left()[0], -base, 0]))


def style_for(*colours):
    return look.style_of(GROUPS, look.key_of(*colours))


def fit(s, px, color, font, bold, avail, what):
    """The text, shrunk to fit `avail` screen pixels (down to MIN_FIT), else wrapped onto two lines, else reported."""
    t = txt(s, px, color, font, bold)
    width = t.width / U
    if width <= avail:
        return t
    f = avail / width
    if f >= MIN_FIT:
        return txt(s, px * f, color, font, bold)
    words = s.split(" ")
    if len(words) > 1:
        cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        a, b = " ".join(words[:cut]), " ".join(words[cut:])
        wa, wb = txt(a, px, color, font, bold).width / U, txt(b, px, color, font, bold).width / U
        f2 = min(1.0, avail / max(wa, wb))
        if f2 >= MIN_FIT:
            return VGroup(txt(a, px * f2, color, font, bold), txt(b, px * f2, color, font, bold)).arrange(DOWN, buff=px * 0.3 * U)
    note(f'{FIG["id"]}: the text "{s[:40]}" does not fit its {what}; drawn at {int(MIN_FIT * 100)}% size.')
    return txt(s, px * MIN_FIT, color, font, bold)


def wrap(s, px, max_w, max_lines):
    """Lines of mono text of px size that fit max_w; None if they need more than max_lines."""
    lines = textwrap.wrap(s, max(int(max_w / (0.6 * px)), 8))
    return lines if len(lines) <= max_lines else None


class Figure(Scene):
    def intro_scene(self):
        """The project intro (record section 36): the title, its byline, then the title moves up and the strip of big numbers builds below."""
        name, expansion, byline, stats = FIG["name"].upper(), FIG["expansion"].upper(), FIG["byline"], FIG["stats"]
        W_ = 1728
        top0 = 250
        # the name in the orange block (decision 1a: the name is highlighted, the expansion stays white)
        npx = 150
        nm = base_text(name, npx, look.INK, look.DISPLAY, True)
        if nm.width / U > W_ - 64:
            npx = npx * (W_ - 64) / (nm.width / U)
            nm = base_text(name, npx, look.INK, look.DISPLAY, True)
        base_n = top0 + npx
        name_txt = nm.shift(at_px(96, base_n))
        block = Rectangle(width=(nm.width / U + 32) * U, height=npx * 1.25 * U).set_fill(look.VERM_DARK, opacity=1).set_stroke(width=0)
        block.move_to(at_px(96 + nm.width / U / 2, base_n - npx * 0.35))
        hero = VGroup(block, name_txt)
        last_base = base_n
        exp_mobs = VGroup()
        if expansion:
            epx = 44
            words = expansion.split()
            wd = lambda t: base_text(t, epx, look.INK, look.DISPLAY, True).width / U
            lines = [" ".join(words)]
            if wd(lines[0]) > W_:                                   # two lines, split where the longer one is shortest
                cut = min(range(1, len(words)), key=lambda i: max(wd(" ".join(words[:i])), wd(" ".join(words[i:]))))
                lines = [" ".join(words[:cut]), " ".join(words[cut:])]
            for n, ln in enumerate(lines):
                last_base = base_n + 78 + n * epx * 1.3
                exp_mobs.add(base_text(ln, epx, look.INK, look.DISPLAY, True).shift(at_px(96, last_base)))
            hero.add(exp_mobs)
        # the byline: label small above, value below, side by side
        meta = []
        mx = 96
        meta_base = last_base + 78
        for item in byline:
            parts = VGroup()
            if item["label"]:
                parts.add(base_text(item["label"].upper(), 15, look.DIM).shift(at_px(mx, meta_base)))
            val = base_text(item["value"], 24, look.INK).shift(at_px(mx, meta_base + 32))
            parts.add(val)
            meta.append(parts)
            mx += max(parts.width / U, 120) + 64
        hero_bottom = meta_base + 40
        if meta:
            hero.add(*meta)
        # the strip of numbers (positions are final: they are drawn after the hero has moved up)
        scale, top_to = INTRO["scale"], INTRO["top_to"]
        dy = top0 - top_to
        final_bottom = top_to + (hero_bottom - top0) * scale
        panel_top = final_bottom + 100
        n_stats = max(len(stats), 1)
        cw_ = W_ / n_stats
        panel_h = 300
        if panel_top + panel_h > 1040:
            note(f'{FIG["id"]}: the intro does not fit the frame height; the number strip reaches {panel_top + panel_h:.0f} px.')
        # one size for every number: the biggest that fits the widest
        spx = 96
        if stats:
            widest = max(base_text(st["value"], spx, look.INK, look.DISPLAY, True).width / U for st in stats)
            spx = min(spx, spx * (cw_ - 64) / widest)
        panel = RoundedRectangle(corner_radius=16 * U, width=W_ * U, height=panel_h * U).move_to(at_px(96 + W_ / 2, panel_top + panel_h / 2))
        panel.set_fill("#0a0f0d", opacity=1).set_stroke("#26352f", width=stroke(1))
        dividers = VGroup(*[Line(at_px(96 + cw_ * k, panel_top + 24), at_px(96 + cw_ * k, panel_top + panel_h - 24)).set_stroke("#26352f", width=stroke(1)) for k in range(1, n_stats)])

        def stat_colour(st):
            key = look.key_of(st["color"])
            return look.style_of(GROUPS, key)["edge"] if key != look.NEUTRAL_KEY else look.INK

        def value_text(st, frac):
            c = st["count"]
            if frac >= 1 or not c:
                text = st["value"]
            else:
                cur = c["target"] * frac
                body = f'{cur:,.{c["decimals"]}f}' if c["commas"] else f'{cur:.{c["decimals"]}f}'
                text = c["prefix"] + body + c["suffix"]
            return text

        cells = []
        for k, st in enumerate(stats):
            x = 96 + cw_ * k + 32
            tracker = ValueTracker(0)
            colour = stat_colour(st)
            base_v = panel_top + 36 + spx
            if st["count"]:
                value = always_redraw(lambda st=st, tracker=tracker, x=x, base_v=base_v, colour=colour:
                                      base_text(value_text(st, tracker.get_value()), spx, colour, look.DISPLAY, True).shift(at_px(x, base_v)))
            else:
                value = base_text(st["value"], spx, colour, look.DISPLAY, True).shift(at_px(x, base_v))
            per = max(int((cw_ - 64) / (20 * 0.6)), 8)
            label_lines = textwrap.wrap(st["label"].upper(), per)[:3]
            label = VGroup(*[base_text(ln, 20, look.SUB).shift(at_px(x, base_v + 54 + r * 30)) for r, ln in enumerate(label_lines)])
            cells.append((tracker, value, label, st))
        # 1. the name, then its orange block (the house title motion)
        self.play(FadeIn(name_txt, shift=DOWN * 0.12), run_time=INTRO["title_s"], rate_func=SOFT)
        self.play(GrowFromEdge(block, LEFT), run_time=INTRO["grow_s"], rate_func=EVEN)
        self.bring_to_front(name_txt)
        # 2. the expansion, 3. the byline, one item after another
        if len(exp_mobs):
            self.play(FadeIn(exp_mobs, rate_func=EVEN), run_time=INTRO["expansion_s"])
        if meta:
            self.play(LaggedStart(*[FadeIn(m, shift=UP * 0.1) for m in meta], lag_ratio=INTRO["meta_lag"]),
                      run_time=INTRO["meta_s"] * len(meta), rate_func=rate_functions.linear)
        self.wait(INTRO["hold_s"])
        # 4. the title moves up
        self.play(hero.animate.scale(scale, about_point=at_px(96, top0)).shift(UP * dy * U), run_time=INTRO["move_s"], rate_func=EVEN)
        # 5. the strip of numbers: the panel, then each number counts up
        if stats:
            self.play(FadeIn(panel), FadeIn(dividers), run_time=INTRO["panel_s"], rate_func=EVEN)
            anims = []
            for tracker, value, label, st in cells:
                if st["count"]:
                    self.add(value)
                    anims.append(AnimationGroup(FadeIn(label), tracker.animate(rate_func=rate_functions.ease_out_cubic).set_value(1)))
                else:
                    anims.append(AnimationGroup(FadeIn(label), FadeIn(value)))
            run = INTRO["stat_s"] + INTRO["stat_stagger_s"] * (len(cells) - 1)
            self.play(LaggedStart(*anims, lag_ratio=INTRO["stat_stagger_s"] / INTRO["stat_s"]), run_time=run, rate_func=rate_functions.linear)
        self.wait(MOTION["hold_s"])

    def construct(self):
        if FIG.get("kind") == "intro":
            self.intro_scene()
            if NOTES_FILE and NOTES:
                with open(NOTES_FILE, "a", encoding="utf-8") as f:
                    f.write("\n".join(NOTES) + "\n")
            return
        x0, y0, w, h = FIG["viewbox"]
        room_w, room_h = ROOM["x1"] - ROOM["x0"], ROOM["y1"] - ROOM["y0"]
        k = min(room_w / w, room_h / h)                         # screen pixels per figure unit
        ox, oy = ROOM["x0"] + (room_w - w * k) / 2 - x0 * k, ROOM["y0"] + (room_h - h * k) / 2 - y0 * k

        def P(x, y):
            return ox + x * k, oy + y * k

        def at(x, y):
            return at_px(*P(x, y))

        def parts_in(parts):
            run = MOTION["part_s"] * (1 + MOTION["lag"] * (len(parts) - 1))
            self.play(LaggedStart(*[FadeIn(p, rate_func=EVEN) for p in parts], lag_ratio=MOTION["lag"]),
                      run_time=run, rate_func=rate_functions.linear)

        def dashes(mob, length_px):
            return DashedVMobject(mob, num_dashes=max(int(length_px / 12), 2), dashed_ratio=0.5)

        # ------------------------------------------------------------------ title block
        label, caption = FIG.get("label", ""), FIG.get("title", "")
        html_part = FIG.get("kind") in ("cards", "table", "simulation")
        if html_part:                                           # card grid or table: heading is the title, the section label the kicker, the lead the subline
            title_text, sub_text = caption or label, FIG.get("caption", "")
            code = label.upper()[:44] if caption and label else ""
        else:
            head = label or caption
            prefix = re.match(r"(?i)^\s*(fig(?:ure)?\.?|table|tbl\.?)\s*([\d.]+)", head)
            title_text = re.sub(r"(?i)^\s*(fig(?:ure)?\.?|table|tbl\.?)\s*[\d.]+\s*[—–:.\-]*\s*", "", head) if prefix else head
            code = (("FIG. " if prefix.group(1).lower().startswith("fig") else "TABLE ") + prefix.group(2).rstrip(".")) if prefix else ""
            sub_text = caption if label else ""
        if FIG.get("part"):
            code = (code + " · " if code else "") + f'PART {FIG["part"]} OF {FIG["parts"]}'
        kicker = VGroup(txt("/", 18, look.VERM), txt(" · ".join(p for p in (PROJECT, code) if p), 18, look.SUB)).arrange(buff=12 * U)
        kicker.move_to(at_px(96, 76), aligned_edge=LEFT)
        words = title_text.upper().split()
        norm = lambda s: re.sub(r"\W", "", s).lower()
        wanted = {norm(e) for e in FIG.get("emphasis", [])}
        marked = [i for i, wd in enumerate(words) if norm(wd) in wanted] or ([len(words) - 1] if words else [])
        if EDITS.get("highlight"):
            found = edit_words.find_phrase(words, EDITS["highlight"])
            if found:
                marked = found
            else:
                note(f'{FIG["id"]}: the words "{EDITS["highlight"]}" are not in the headline "{title_text}"; the highlight stays as it was.')
        title_words, blocks, subline, rects = VGroup(), [], None, []
        sub_y = 222
        if words:
            room = 1728                                          # the title keeps its own width, whatever fill does to the drawing
            layout = None
            for px, max_lines in ((64, 1), (56, 1), (48, 1), (56, 2), (48, 2), (42, 2), (38, 2)):
                widths = [base_text(wd, px, look.INK, look.DISPLAY, True).width / U for wd in words]
                gap, lines, cur, cur_w = px * 0.34, [], [], 0
                for i, wd_w in enumerate(widths):
                    if cur and cur_w + gap + wd_w > room:
                        lines.append(cur)
                        cur, cur_w = [], 0
                    cur_w += (gap if cur else 0) + wd_w
                    cur.append(i)
                lines.append(cur)
                if len(lines) <= max_lines:
                    layout = (px, widths, gap, lines)
                    break
            if layout is None:
                note(f'{FIG["id"]}: the title is too long for the title block; drawn at 30% smaller than the smallest size.')
                px, widths, gap, lines = 30, [base_text(wd, 30, look.INK, look.DISPLAY, True).width / U for wd in words], 10, [list(range(len(words)))]
                scale_all = room / max(sum(widths) + gap * (len(words) - 1), 1)
                px, gap, widths = px * min(1, scale_all), gap * min(1, scale_all), [wd * min(1, scale_all) for wd in widths]
            else:
                px, widths, gap, lines = layout
            line_h = px * 1.25
            first_base = 168 if len(lines) == 1 else 150
            for n, line in enumerate(lines):
                x, base = 96, first_base + n * line_h
                run = []
                for i in line:
                    word = base_text(words[i], px, look.INK, look.DISPLAY, True)
                    word.shift(at_px(x, base))
                    title_words.add(word)
                    if i in marked:
                        run.append((x, x + widths[i]))
                    else:
                        if run:
                            blocks.append((run[0][0], run[-1][1], base, px))
                            run = []
                    x += widths[i] + gap
                if run:
                    blocks.append((run[0][0], run[-1][1], base, px))
            sub_y = first_base + (len(lines) - 1) * line_h + 54
        if words and sub_text:
            size = 20
            lines = wrap(sub_text, size, 1728, 2) or (wrap(sub_text, 16, 1728, 3) and wrap(sub_text, 16, 1728, 3))
            if not lines:
                note(f'{FIG["id"]}: the caption is too long for the title block; shown in full at a small size.')
                size, lines = 14, textwrap.wrap(sub_text, int(1728 / (0.6 * 14)))
            else:
                size = 20 if wrap(sub_text, 20, 1728, 2) else 16
            subline = VGroup(*[txt(l, size, look.SUB) for l in lines]).arrange(DOWN, aligned_edge=LEFT, buff=size * 0.45 * U)
            subline.move_to(at_px(96, sub_y), aligned_edge=UP + LEFT)
        if "subline" in HIDE:
            if subline is None and "hide" in EXPLICIT:
                note(f'{FIG["id"]}: this clip has no subline, so "hide subline" changed nothing.')
            subline = None
        title_in = ([] if "kicker" in HIDE else [kicker]) + ([title_words] if len(title_words) else [])
        if title_in:
            self.play(*[FadeIn(m, shift=DOWN * 0.12) for m in title_in], run_time=MOTION["title_s"], rate_func=SOFT)
        if blocks:
            for left, right, base, px in blocks:
                r = Rectangle(width=(right - left + 32) * U, height=px * 1.25 * U).set_fill(look.VERM_DARK, opacity=1).set_stroke(width=0)
                r.move_to(at_px((left + right) / 2, base - px * 0.35))
                rects.append(r)
            self.play(*[GrowFromEdge(r, LEFT) for r in rects], run_time=0.5, rate_func=EVEN)
            self.bring_to_front(title_words)
        if subline is not None:
            self.play(FadeIn(subline, rate_func=EVEN), run_time=0.8)

        # ------------------------------------------------------------------ the figure
        built, box_mobs = [], []
        BOXES = [st["rect"] for st in FIG["steps"] if st["kind"] == "box"]

        def loose(t):
            colour = look.style_of(GROUPS, look.key_of(t["fill"]))["edge"] if look.is_colourful(t["fill"]) else look.SUB
            px = bump(t["text"], max(12, min(20, t["size"] * k)), label=True)
            x_px, y_px = P(t["x"], t["y"])
            lines = [t["text"]]
            m = base_text(t["text"], px, colour)
            width = m.width / U
            left = x_px - {"middle": width / 2, "end": width}.get(t["anchor"], 0)
            for r in BOXES:                                       # a box that starts to the right of the label's left edge and covers part of it
                bx0, by0 = P(r["x"], r["y"])
                bx1, by1 = P(r["x"] + r["w"], r["y"] + r["h"])
                inside = left >= bx0 - 1 and left + width <= bx1 + 1
                if inside or not (by0 < y_px + px * 0.3 and by1 > y_px - px * 0.8) or not (left < bx0 < left + width):
                    continue
                avail = bx0 - 12 - left
                words = t["text"].split(" ")
                best = None
                for cut in range(1, len(words)):                  # two lines: the split that makes the longer line shortest
                    a, b = " ".join(words[:cut]), " ".join(words[cut:])
                    w = max(base_text(a, px, colour).width, base_text(b, px, colour).width) / U
                    if best is None or w < best[0]:
                        best = (w, a, b)
                if best and best[0] <= avail:
                    lines = [best[1], best[2]]
                else:                                             # no split fits: the smallest size that still reads, and a Note
                    note(f'{FIG["id"]}: the label "{t["text"]}" is covered by a bar and does not fit beside it even on two lines; drawn smaller.')
                    f = max(MIN_FIT, min(1.0, avail / max(width, 1)))
                    px *= f
                    m = base_text(t["text"], px, colour)
                    width = m.width / U
                break
            if len(lines) == 2:
                note(f'{FIG["id"]}: the label "{t["text"]}" was put on two lines because a bar covered the end of it.')
                lead = px * 1.3
                parts = []
                for n, text_line in enumerate(lines):
                    part = base_text(text_line, px, colour)
                    shift = {"middle": part.width / 2, "end": part.width}.get(t["anchor"], 0)
                    parts.append(part.shift(at_px(x_px, y_px + (n - 0.5) * lead) - np.array([shift, 0, 0])))
                return VGroup(*parts)
            shift = {"middle": m.width / 2, "end": m.width}.get(t["anchor"], 0)
            return m.shift(at_px(x_px, y_px) - np.array([shift, 0, 0]))

        def card(r, texts):
            style = style_for(r["stroke"], r["fill"])
            neutral = style is look.NEUTRAL
            wpx, hpx = r["w"] * k, r["h"] * k
            cx, cy = P(r["x"] + r["w"] / 2, r["y"] + r["h"] / 2)
            shape = RoundedRectangle(corner_radius=min(14, wpx / 2, hpx / 2) * U, width=wpx * U, height=hpx * U).move_to(at_px(cx, cy))
            fill = shape.copy().set_stroke(width=0).set_fill(style["fill"], opacity=1)
            edge = shape.copy().set_fill(opacity=0).set_stroke(style["edge"], width=stroke(1 if neutral else 2))
            if r["dash"]:
                edge = dashes(edge, 2 * (wpx + hpx))
            frame = VGroup(fill, edge)
            if not texts:
                return frame, [frame]
            avail = wpx - 24
            name = fit(texts[0]["text"].upper(), bump(texts[0]["text"], 17), style["name"], look.DISPLAY, True, avail, "box")
            subs = [fit(t["text"], bump(t["text"], 14), style["sub"], look.MONO, False, avail, "box") for t in texts[1:]]
            sub_group = VGroup(*subs) if subs else None
            if len(texts) >= 3:
                sub_group.arrange(DOWN, aligned_edge=LEFT, buff=10 * U)
                block = VGroup(name, sub_group).arrange(DOWN, aligned_edge=LEFT, buff=12 * U)
            else:
                block = VGroup(name, *subs).arrange(DOWN, buff=8 * U)
            if block.height / U > hpx - 16:
                f = (hpx - 16) / (block.height / U)
                if f < MIN_FIT:
                    note(f'{FIG["id"]}: the texts of the box "{texts[0]["text"][:30]}" do not fit its height; drawn at {int(MIN_FIT * 100)}% size.')
                    f = MIN_FIT
                block.scale(f)
            if len(texts) >= 3:
                block.move_to(at_px(cx - wpx / 2 + 20, cy), aligned_edge=LEFT)
            else:
                block.move_to(at_px(cx, cy))
            return frame, [frame, name] + ([sub_group] if sub_group is not None else [])

        def line_style(s):
            if s["dash"]:
                return look.VERM
            return look.SOFT_LINE if not look.is_colourful(s["stroke"]) else style_for(s["stroke"])["edge"]

        def straight(s):
            a, b = at(s["x1"], s["y1"]), at(s["x2"], s["y2"])
            colour = line_style(s)
            if s["dash"] or not s["head"]:
                line = DashedLine(a, b, dash_length=6 * U, dashed_ratio=0.5) if s["dash"] else Line(a, b)
                line.set_stroke(colour, width=stroke(2))
                if s["head"]:
                    line.add_tip(tip_length=12 * U, tip_width=10 * U)
                return line, Create
            arrow = Arrow(a, b, buff=0, color=colour, stroke_width=stroke(2), tip_length=12 * U,
                          max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000)
            return arrow, GrowArrow

        def tail_dot(s):
            x, y = P(*(s["route"][0] if s.get("route") else (s["x1"], s["y1"])))
            return Circle(radius=5 * U).move_to(at_px(x, y)).set_fill(line_style(s), opacity=1).set_stroke(width=0)

        # ------------------------------------------------------------------ card grids and tables (record section 20)
        def line_group(lines, style, avail, cx_left, cy, height):
            """The text of one card: the name in capitals, then the short lines; left edge at cx_left, centred on cy."""
            name_mob = [fit(l["text"].upper(), 17, style["name"], look.DISPLAY, True, avail, "card") for l in lines if l["role"] == "name"]
            subs = [fit(l["text"], 14, style["sub"], look.MONO, False, avail, "card") for l in lines if l["role"] != "name"]
            order = []                                                  # lines keep the order of the page
            n_i = s_i = 0
            for l in lines:
                if l["role"] == "name":
                    order.append(name_mob[n_i]); n_i += 1
                else:
                    order.append(subs[s_i]); s_i += 1
            block = VGroup(*order).arrange(DOWN, aligned_edge=LEFT, buff=9 * U)
            if block.height / U > height - 16:
                f = (height - 16) / (block.height / U)
                if f < MIN_FIT:
                    note(f'{FIG["id"]}: the texts of the card "{lines[0]["text"][:30]}" do not fit its height; drawn at {int(MIN_FIT * 100)}% size.')
                    f = MIN_FIT
                block.scale(f)
            block.move_to(at_px(cx_left, cy), aligned_edge=LEFT)
            return block

        if FIG.get("kind") == "cards":
            made = []
            for c in FIG["cards"]:
                style = look.style_of(GROUPS, c["key"])
                shape = RoundedRectangle(corner_radius=min(14, c["h"] / 2) * U, width=c["w"] * U, height=c["h"] * U).move_to(at_px(c["x"] + c["w"] / 2, c["y"] + c["h"] / 2))
                fill = shape.copy().set_stroke(width=0).set_fill(style["fill"], opacity=1)
                edge = shape.copy().set_fill(opacity=0).set_stroke(style["edge"], width=stroke(1 if style is look.NEUTRAL else 2))
                text = line_group(c["lines"], style, c["w"] - 40, c["x"] + 20, c["y"] + c["h"] / 2, c["h"])
                made.append(VGroup(fill, edge, text))
            each = 0.8
            run = each + 0.15 * (len(made) - 1)
            self.play(LaggedStart(*[FadeIn(m, rate_func=EVEN) for m in made], lag_ratio=0.15 / each), run_time=run, rate_func=rate_functions.linear)
            built_html = VGroup(*made)
        elif FIG.get("kind") == "table":
            frame = RoundedRectangle(corner_radius=10 * U, width=FIG["w"] * U, height=FIG["h"] * U).move_to(at_px(FIG["x"] + FIG["w"] / 2, FIG["y"] + FIG["h"] / 2))
            frame.set_fill(look.NEUTRAL["fill"], opacity=1).set_stroke(look.NEUTRAL["edge"], width=stroke(1))
            self.play(Create(frame), run_time=0.8, rate_func=EVEN)
            xs = [FIG["x"]]
            for wd in FIG["widths"]:
                xs.append(xs[-1] + wd)
            row_groups = []
            for r in FIG["rows"]:
                cells, size = [], FIG["head_size"] if r["head"] else FIG["size"]
                for ci, lines in enumerate(r["cells"]):
                    if not any(lines):
                        continue
                    colour = look.VERM if r["head"] else look.INK
                    mobs = [txt(l.upper() if r["head"] else l, size, colour, look.DISPLAY if r["head"] else look.MONO, r["head"]) for l in lines]
                    block = VGroup(*mobs).arrange(DOWN, aligned_edge=LEFT, buff=size * 0.45 * U)
                    cells.append(block.move_to(at_px(xs[ci] + 12, r["y"] + r.get("pad", 12)), aligned_edge=UP + LEFT))
                rule = Line(at_px(FIG["x"], r["y"] + r["h"]), at_px(FIG["x"] + FIG["w"], r["y"] + r["h"])).set_stroke(look.NEUTRAL["edge"], width=stroke(1))
                row_groups.append((r["head"], cells, rule))
            header = [g for g in row_groups if g[0]]
            if header:
                head_cells = [c for g in header for c in g[1]]
                self.play(LaggedStart(*[FadeIn(c, rate_func=EVEN) for c in head_cells], lag_ratio=0.1 / 0.5), run_time=0.5 + 0.1 * (len(head_cells) - 1), rate_func=rate_functions.linear)
                self.play(*[Create(g[2]) for g in header], run_time=0.3)
            body = [g for g in row_groups if not g[0]]
            if body:
                rows_in = [AnimationGroup(*[FadeIn(c, rate_func=EVEN) for c in cells], Create(rule)) for _, cells, rule in body]
                self.play(LaggedStart(*rows_in, lag_ratio=0.3 / 0.6), run_time=0.6 + 0.3 * (len(body) - 1), rate_func=rate_functions.linear)
            built_html = VGroup(frame, *[m for _, cells, rule in row_groups for m in (*cells, rule)])

        # ------------------------------------------------------------------ a scripted simulation (record section 33)
        if FIG.get("kind") == "simulation":
            MINT, AMBER, CYAN = look.SLOTS[0]["edge"], look.SLOTS[5]["edge"], look.SLOTS[3]["edge"]
            TRACK, PANEL = look.NEUTRAL["edge"], "#0a0f0d"
            DIMEDGE = "#26352f"
            X0, W = 96, 1728
            scen, stages = FIG["scenarios"], FIG["stages"]
            CW = 0.6                                                  # width of one character of the mono font, in em

            def centre(m, x, y):
                return m.move_to(at_px(x, y))

            # the row of persona buttons (all four stay on screen, the chosen one is lit)
            ppx, gap, pad = 20, 14, 22
            pw = [len(sc["button"]) * ppx * CW + 2 * pad for sc in scen]
            rows, cur, run = [[]], 0, 0
            for i, w in enumerate(pw):
                if rows[-1] and run + gap + w > W:
                    rows.append([]); run = 0
                run += (gap if rows[-1] else 0) + w
                rows[-1].append(i)
            pill_y0, pill_h = 250, 44
            pills = [None] * len(scen)
            for r, members in enumerate(rows):
                x = X0
                for i in members:
                    rect = RoundedRectangle(corner_radius=pill_h / 2 * U, width=pw[i] * U, height=pill_h * U).move_to(at_px(x + pw[i] / 2, pill_y0 + r * (pill_h + 12) + pill_h / 2))
                    rect.set_fill(opacity=0).set_stroke(TRACK, width=stroke(1.5))
                    label = txt(scen[i]["button"], ppx, look.SUB).move_to(rect.get_center())
                    pills[i] = (rect, label)
                    x += pw[i] + gap
            pills_bottom = pill_y0 + len(rows) * (pill_h + 12) - 12
            desc_top = pills_bottom + 24
            tr_top = desc_top + 60 + 26
            # the six stages
            colw = W / len(stages)
            stage_mobs = []
            for i, st in enumerate(stages):
                cx = X0 + (i + 0.5) * colw
                dot = Circle(radius=9 * U).move_to(at_px(cx, tr_top + 10)).set_fill(opacity=0).set_stroke(TRACK, width=stroke(2))
                name = centre(fit(st["name"].upper(), 17, look.INK, look.DISPLAY, True, colw - 30, "stage name"), cx, tr_top + 44)
                owner = centre(fit(st["owner"], 14, look.SUB, look.MONO, False, colw - 30, "stage owner"), cx, tr_top + 70)
                bx0, bx1, by = cx - (colw - 40) / 2, cx + (colw - 40) / 2, tr_top + 98
                track = Line(at_px(bx0, by), at_px(bx1, by)).set_stroke(DIMEDGE, width=stroke(3))
                stage_mobs.append({"cx": cx, "dot": dot, "name": name, "owner": owner, "track": track, "bx0": bx0, "bx1": bx1, "by": by})
            # the output block
            term_top = tr_top + 140 + 24
            term_h = 1000 - term_top
            most = max(len(sc["lines"]) for sc in scen)
            lpx = 18
            longest = max(sum(len(t) for _, t in line) for sc in scen for line in sc["lines"])
            if longest * lpx * CW > W - 48:                           # the longest line must fit the block: the whole block gets a smaller text
                lpx = max(12, (W - 48) / (longest * CW))
                note(f'{FIG["id"]}: the output lines are drawn at {lpx:.0f} px so that the longest one fits.')
            lead = min(lpx * 1.45, (term_h - 36) / most)
            term_h = min(term_h, most * lead + 36)
            panel = RoundedRectangle(corner_radius=12 * U, width=W * U, height=term_h * U).move_to(at_px(X0 + W / 2, term_top + term_h / 2))
            panel.set_fill(PANEL, opacity=1).set_stroke(DIMEDGE, width=stroke(1))
            statics = VGroup(*[m for p_ in pills for m in p_], panel, *[stage_mobs[i][k] for i in range(len(stages)) for k in ("dot", "name", "owner", "track")])
            title_in_sim = []
            self.play(FadeIn(statics, rate_func=EVEN), run_time=SIM["intro_s"])

            def colour_of(cls):
                return {"comment": look.DIM, "key": CYAN, "val": look.INK, "warn": AMBER}.get(cls, look.INK)

            def run_lines(line):
                """One output line: its parts side by side, placed by character count (the font is monospaced)."""
                parts, col = VGroup(), 0
                for cls, text in line:
                    if text.strip():
                        seg = base_text(text.strip() if col == 0 else text.lstrip(), lpx, colour_of(cls))
                        lead_sp = len(text) - len(text.lstrip()) if col else 0
                        seg.shift(at_px(X0 + 24 + (col + lead_sp) * lpx * CW, 0))
                        parts.add(seg)
                    col += len(text)
                return parts

            def wrapped(segs, per):
                words = [(w, b) for text, b in segs for w in text.split()]
                lines_ = [[]]
                used = 0
                for w, b in words:
                    add = len(w) + (1 if lines_[-1] else 0)
                    if lines_[-1] and used + add > per:
                        lines_.append([]); used = 0; add = len(w)
                    lines_[-1].append((w, b)); used += add
                return lines_

            for n, sc in enumerate(scen):
                # 1. the chosen persona lights up, the others dim, and the lit one pulses
                lights = []
                for i, (rect, label) in enumerate(pills):
                    if i == n:
                        lights += [rect.animate.set_fill("#14201c", opacity=1).set_stroke(MINT, width=stroke(2.5)), label.animate.set_color(look.INK)]
                    else:
                        lights += [rect.animate.set_fill(opacity=0).set_stroke(DIMEDGE, width=stroke(1.5)), label.animate.set_color(look.DIM)]
                self.play(*lights, run_time=SIM["light_s"], rate_func=EVEN)
                lit = VGroup(*pills[n])
                self.play(lit.animate.scale(SIM["pulse"]), run_time=SIM["pulse_s"], rate_func=EVEN)
                self.play(lit.animate.scale(1 / SIM["pulse"]), run_time=SIM["pulse_s"], rate_func=EVEN)
                # 2. its description
                per = int(W / (20 * CW))
                dlines = wrapped([(sc["who"], True), (sc["desc"], False)], per)[:2]
                desc = VGroup()
                for r, words in enumerate(dlines):
                    runs, col = [], 0
                    for w, b in words:
                        runs.append((w, b, col)); col += len(w) + 1
                    for w, b, c0 in runs:
                        seg = base_text(w, 20, look.INK if b else look.SUB, bold=b)
                        desc.add(seg.shift(at_px(X0 + c0 * 20 * CW, desc_top + 18 + r * 30)))
                self.play(FadeIn(desc, rate_func=EVEN), run_time=SIM["desc_s"])
                # 3. the six stages, one after another, with the page's own times
                timing_mobs, fills = VGroup(), VGroup()
                for i, sm in enumerate(stage_mobs):
                    blocked = sc["blocked_from"] is not None and i >= sc["blocked_from"]
                    end_colour = look.VERM if blocked else MINT
                    self.play(sm["dot"].animate.set_fill(AMBER, opacity=1).set_stroke(AMBER), run_time=SIM["dot_s"])
                    bar = Line(at_px(sm["bx0"], sm["by"]), at_px(sm["bx1"], sm["by"])).set_stroke(end_colour, width=stroke(3))
                    fills.add(bar)
                    self.play(Create(bar), run_time=SIM["bar_s"], rate_func=rate_functions.linear)
                    tm = centre(txt(sc["timings"][i], 15, end_colour), sm["cx"], sm["by"] + 26)
                    timing_mobs.add(tm)
                    self.play(sm["dot"].animate.set_fill(end_colour, opacity=1).set_stroke(end_colour), FadeIn(tm), run_time=SIM["done_s"])
                # 4. the output, line by line
                shown_lines = VGroup()
                for r, line in enumerate(sc["lines"]):
                    row = run_lines(line).shift(at_px(0, term_top + 18 + lpx + r * lead) - at_px(0, 0))
                    shown_lines.add(row)
                    self.play(FadeIn(row, shift=RIGHT * 0.05), run_time=SIM["line_s"], rate_func=EVEN)
                    self.wait(SIM["line_gap_s"])
                self.wait(SIM["hold_s"])
                # 5. clear for the next scenario
                if n < len(scen) - 1:
                    clear = [FadeOut(shown_lines), FadeOut(desc), FadeOut(timing_mobs), FadeOut(fills)]
                    clear += [sm["dot"].animate.set_fill(opacity=0).set_stroke(TRACK) for sm in stage_mobs]
                    self.play(*clear, run_time=SIM["clear_s"], rate_func=EVEN)

        steps, i = FIG["steps"], 0
        while i < len(steps):
            s, i = steps[i], i + 1
            kind = s["kind"]
            if kind == "box":
                frame, parts = card(s["rect"], s["texts"])
                parts_in(parts)
                built.append((s, VGroup(*parts)))
                box_mobs.append((s["rect"], VGroup(*parts)))
            elif kind == "labels":
                mobs = [loose(t) for t in s["texts"]]
                parts_in(mobs)
                built.append((s, VGroup(*mobs)))
            elif kind == "dot":
                style = style_for(s["stroke"], s["fill"])
                colour = style["edge"] if style is not look.NEUTRAL else look.SOFT_LINE
                shape = Ellipse(width=2 * s["rx"] * k * U, height=2 * s["ry"] * k * U).move_to(at(s["cx"], s["cy"]))
                fill = shape.copy().set_stroke(width=0).set_fill(colour, opacity=1 if s["fill"] != "none" else 0)
                edge = shape.copy().set_fill(opacity=0).set_stroke(colour, width=stroke(2) if s["stroke"] != "none" else 0)
                if s["dash"] and s["stroke"] != "none":
                    edge = dashes(edge, 3.1416 * (s["rx"] + s["ry"]) * k)
                mobs = [VGroup(fill, edge)] + [loose(t) for t in s["texts"]]
                parts_in(mobs)
                built.append((s, VGroup(*mobs)))
            elif kind == "guide":                      # a marker on a chart fades in together with the labels after it
                line, _ = straight(s)
                if not s["dash"]:
                    line.set_stroke(look.VERM, width=stroke(2))
                parts = [line]
                while i < len(steps) and steps[i]["kind"] == "labels":
                    parts += [loose(t) for t in steps[i]["texts"]]
                    i += 1
                parts_in(parts)
                built.append((s, VGroup(*parts)))
            elif kind == "polyline":
                colour = style_for(s["stroke"])["edge"] if look.is_colourful(s["stroke"]) else look.SLOTS[0]["edge"]
                line = VMobject().set_points_as_corners([at(x, y) for x, y in s["points"]])
                line.set_stroke(colour, width=stroke(3))
                if s["dash"]:
                    length = sum(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 for (x1, y1), (x2, y2) in zip(s["points"], s["points"][1:])) * k
                    line = dashes(line, length)
                self.play(Create(line), run_time=LINE_CHART_S, rate_func=EVEN)
                built.append((s, line))
            elif kind == "arrow" and s.get("route") and len(s["route"]) >= 2:      # a right-angle route: its segments grow one after another
                colour = line_style(s)
                pts = [at(x, y) for x, y in s["route"]]
                lens = [float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:])]
                total = sum(lens) or 1.0
                segs, anims = [], []
                for n, (a, b) in enumerate(zip(pts, pts[1:])):
                    last, run = n == len(pts) - 2, max(lens[n] / total, 0.02)
                    if s["dash"]:
                        seg = DashedLine(a, b, dash_length=6 * U, dashed_ratio=0.5).set_stroke(colour, width=stroke(2))
                        if last and s["head"]:
                            seg.add_tip(tip_length=12 * U, tip_width=10 * U)
                        anims.append(Create(seg, run_time=run, rate_func=rate_functions.linear))
                    elif last and s["head"]:
                        seg = Arrow(a, b, buff=0, color=colour, stroke_width=stroke(2), tip_length=12 * U,
                                    max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000)
                        anims.append(GrowArrow(seg, run_time=run, rate_func=rate_functions.linear))
                    else:
                        seg = Line(a, b).set_stroke(colour, width=stroke(2))
                        anims.append(Create(seg, run_time=run, rate_func=rate_functions.linear))
                    segs.append(seg)
                made = list(segs)
                group = [Succession(*anims)]
                if s["head"]:
                    d = tail_dot(s)
                    made.append(d)
                    group.append(FadeIn(d, scale=0.2, run_time=sum(max(l / total, 0.02) for l in lens)))
                self.play(AnimationGroup(*group), run_time=MOTION["arrow_s"], rate_func=EVEN)
                built.append((s, VGroup(*made)))
            elif kind == "arrow":
                line, grow = straight(s)
                anims, made = [grow(line)], [line]
                if s["head"]:
                    d = tail_dot(s)
                    anims.append(FadeIn(d, scale=0.2))
                    made.append(d)
                self.play(AnimationGroup(*anims), run_time=MOTION["arrow_s"], rate_func=EVEN)
                built.append((s, VGroup(*made)))
            elif kind == "path":
                path = SvgPath(s["d"])
                points = [path.point(j / 40) for j in range(41)]
                curve = VMobject().set_points_smoothly([at(p.x, p.y) for p in points])
                colour = look.VERM if s["dash"] else (style_for(s["stroke"])["edge"] if look.is_colourful(s["stroke"]) else look.SOFT_LINE)
                curve.set_stroke(colour, width=stroke(2))
                if s["dash"]:
                    curve = dashes(curve, path.length() * k)
                self.play(Create(curve), run_time=MOTION["arrow_s"], rate_func=EVEN)
                built.append((s, curve))

        # ------------------------------------------------------------------ source line
        source_text = "SOURCE · " + PROJECT + (" · " + FIG["section"].upper() if FIG.get("section") else "")
        source = txt(source_text, 14, look.DIM)
        if source.width / U > 1728:
            source = txt(source_text, 14 * 1728 / (source.width / U), look.DIM)
        source.move_to(at_px(1840, 994), aligned_edge=RIGHT)
        if "source" not in HIDE:
            self.play(FadeIn(source, rate_func=EVEN), run_time=0.8)

        # ------------------------------------------------------------------ focus: only when the page marks something
        marked_arrows = [(n, s, m) for n, (s, m) in enumerate(built) if s["kind"] in ("arrow", "guide") and s["dash"]]
        if marked_arrows:
            keep = []
            for n, s, m in marked_arrows:
                keep.append(m)
                if n + 1 < len(built) and built[n + 1][0]["kind"] == "labels":     # a label riding on the arrow
                    keep.append(built[n + 1][1])
                for r, mob in box_mobs:
                    for px_, py_ in ((s["x1"], s["y1"]), (s["x2"], s["y2"])):
                        dx = max(r["x"] - px_, 0, px_ - (r["x"] + r["w"]))
                        dy = max(r["y"] - py_, 0, py_ - (r["y"] + r["h"]))
                        if (dx * dx + dy * dy) ** 0.5 <= 12:
                            keep.append(mob)
            kept = {id(m) for g in keep for m in g.get_family()}
            everything = [kicker, title_words, source, *rects] + ([subline] if subline is not None else []) + [m for _, m in built]
            base = []
            for g in everything:
                for m in g.get_family():
                    if id(m) not in kept and m.has_points():
                        base.append((m, m.get_fill_opacity(), m.get_stroke_opacity()))
            amount = ValueTracker(0)

            def apply(_):
                f = 1 - FOCUS["dim"] * amount.get_value()
                for m, fo, so in base:
                    m.set_fill(opacity=fo * f)
                    m.set_stroke(opacity=so * f)

            driver = Mobject()
            driver.add_updater(apply)
            self.add(driver)
            self.wait(FOCUS["wait_s"])
            self.play(amount.animate.set_value(1), run_time=FOCUS["dim_s"], rate_func=EVEN)
            self.wait(FOCUS["hold_s"])
            self.play(amount.animate.set_value(0), run_time=FOCUS["lift_s"], rate_func=EVEN)
        self.wait(MOTION["hold_s"])
        for item in EDITS.get("size", []) if KIND == "drawing" and "size" in EXPLICIT else []:
            for w in item["words"]:
                if " ".join(w.split()).lower() not in SIZED:
                    note(f'{FIG["id"]}: the text "{w}" for size was not found in this clip.')
        if NOTES_FILE and NOTES:
            with open(NOTES_FILE, "a", encoding="utf-8") as f:
                f.write("\n".join(NOTES) + "\n")
