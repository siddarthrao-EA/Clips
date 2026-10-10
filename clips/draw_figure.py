"""Draw one figure from page.json as a silent clip in the house look (decision record section 16; reference
docs/look/sludge_fig72_scene.py). Every word comes from the page; colours come from the page's own colour groups
(page.json "groups", set by run.py for the whole project). Manim loads this file; the figure comes from the environment
(set by render.py). The master is drawn on a transparent ground; the solid file gets the dark ground from render.py."""
import json, os, re, sys, textwrap, unicodedata
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from manim import (BOLD, DOWN, LEFT, NORMAL, UP, RIGHT, AnimationGroup, Arrow, Circle, Create, DashedLine, DashedVMobject,
                   Ellipse, FadeIn, FadeOut, GrowArrow, GrowFromEdge, LaggedStart, Line, Mobject, Rectangle, RoundedRectangle, Scene, Succession,
                   Text, ValueTracker, VGroup, VMobject, always_redraw, config, rate_functions, SVGMobject, ReplacementTransform, GrowFromCenter)
from svgelements import Path as SvgPath
from clips import edits as edit_words, htmlparts, icons, look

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
INTRO = {"title_s": 1.3, "grow_s": 0.5, "expansion_s": 0.8, "hold_s": 1.2, "move_s": 1.0, "scale": 0.75, "top_to": 90,
         "panel_s": 0.6, "stat_s": 1.0, "stat_stagger_s": 0.4}      # the project intro clip as Siddarth approved it on 2026-10-10, without the byline (record section 36)
PROFILES = {"title_s": 1.3, "grow_s": 0.5, "icon_s": 0.5, "head_s": 0.4, "row_s": 0.5, "flag_s": 0.4, "hold_s": 1.2, "mini_s": 0.5,
            "board_s": 0.9, "board_lag": 0.12}      # profile clips as Siddarth approved them on 2026-10-10 (record sections 38 and 39)
CALLOUTS = {"badge_s": 0.5, "head_s": 0.4, "label_s": 0.4, "line_s": 0.5, "hold_base_s": 1.5, "hold_per_char_s": 0.01, "out_s": 0.5, "arrow_s": 0.6}
STATEMENT = {"line_s": 0.7, "mark_s": 0.4, "rule_s": 0.35, "hold_s": 1.2, "move_s": 1.0, "scale": 0.7, "top_to": 240}      # call-out and statement clips: first version, to be confirmed on a real clip (record section 40)
SEQUENCE = {"out_s": 0.8, "drift": 0.25}      # a section clip that chains table, statement and figure: the table leaves upward before the statement (record section 42, to be confirmed)
STORIES = {"hold_s": 0.8, "title_s": 1.3, "grow_s": 0.9, "dim": 0.18, "dim_s": 0.35, "line_s": 0.5, "read_base_s": 1.0, "read_per_char_s": 0.015, "back_s": 0.9, "chip_s": 0.4,
           "ac_s": 0.6, "fade_s": 0.8, "col_s": 0.6, "fly_s": 0.9, "fly_lag": 0.12, "icon_s": 0.4, "end_s": 0.5}      # the user-story clip: first version, to be confirmed on a real clip (record section 46)
CHAIN = {"title_s": 1.3, "hold_s": 0.8, "morph_s": 1.1, "text_s": 0.5, "hl_s": 0.4, "hl_hold_s": 1.0, "agent_hold_s": 1.0, "agent_hl_s": 0.35, "agent_each_s": 0.8}      # a section clip that starts from the story map and goes through the pipeline of agents (record section 47, to be confirmed)
DECK = {"head_s": 0.6, "sub_s": 0.4, "body_s": 0.6, "note_s": 0.5, "out_s": 0.4, "read_base_s": 1.0, "read_per_char_s": 0.012}      # the slide deck in the style of the simulation (record section 52, to be confirmed)
FOCUS = {"wait_s": 1.2, "dim_s": 0.8, "hold_s": 2.4, "lift_s": 0.8, "dim": 0.82}   # house look, first version
EVEN, SOFT = rate_functions.ease_in_out_sine, rate_functions.ease_out_cubic
U = config.frame_width / 1920                  # Manim units per screen pixel of the 1920 x 1080 picture
MIN_FIT = 0.65                                 # text may shrink to this share of its size before it wraps
ROOM = {"x0": 96, "y0": 300, "x1": 1824, "y1": 960}      # where the figure goes; the title block is above it
ROOM_DEFAULT = dict(ROOM)
_EM = {}
NOTES = []
EMBED = False        # true while a statement clip draws its supporting figure inside its own scene (record section 41)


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


def edge_of(person):
    st = look.style_of(GROUPS, person["key"])
    return st["edge"] if st is not look.NEUTRAL else look.INK

def left_text(s_, px, colour, font, bold, avail):
    m = base_text(s_, px, colour, font, bold)
    if m.width / U > avail:
        f = max(avail / (m.width / U), MIN_FIT)
        if f == MIN_FIT:
            note(f'{FIG["id"]}: the text "{s_[:40]}" does not fit; drawn at {int(MIN_FIT * 100)}% size.')
        m = base_text(s_, px * f, colour, font, bold)
    return m

def icon_mob(person, d, colour):
    path = icons.icon_path(person.get("icon"))
    if path:
        m = SVGMobject(path).set_fill(colour, opacity=1).set_stroke(width=0)
        return m.scale_to_fit_height(d * 0.56 * U)
    return txt(person["initials"], d * 0.34, colour, look.DISPLAY, True)           # a role with no icon: a circle with the initials

def make_card(person, cx, cy, w, h, d, name_px, role_px, head_dy=0, text_dy=None, reserve=0):
    """The same five parts at any size (rect, circle, icon, name, role), so a small card can grow into a big one. head_dy: the icon and the text sit this far
    from the middle of the card; text_dy: the name's baseline relative to the middle (None: next to the icon); reserve: width kept free at the right."""
    edge = edge_of(person)
    left = cx - w / 2
    rect = RoundedRectangle(corner_radius=min(14, h / 4) * U, width=w * U, height=h * U).move_to(at_px(cx, cy))
    rect.set_fill("#101a16", opacity=1).set_stroke(edge, width=stroke(2))
    circ = Circle(radius=d / 2 * U).move_to(at_px(left + 18 + d / 2, cy + head_dy)).set_fill("#14201c", opacity=1).set_stroke(edge, width=stroke(2))
    ic = icon_mob(person, d, edge).move_to(circ.get_center())
    tx = left + 18 + d + 18
    avail = w - (tx - left) - 18 - reserve
    nm = left_text(person["name"].upper(), name_px, look.INK, look.DISPLAY, True, avail).shift(at_px(tx, cy + (head_dy - 2 if text_dy is None else text_dy)))
    rl = left_text(person["role"], role_px, look.SUB, look.MONO, False, avail).shift(at_px(tx, cy + (head_dy if text_dy is None else text_dy + 28) + (role_px * 1.5 if text_dy is None else 0)))
    return VGroup(rect, circ, ic, nm, rl)



def chip_mob(text, edge, cx, cy, w=96, h=30, px=16):
    box = RoundedRectangle(corner_radius=h / 2 * U, width=w * U, height=h * U).move_to(at_px(cx, cy)).set_fill("#14201c", opacity=1).set_stroke(edge, width=stroke(1.5))
    label = txt(text, px, edge, look.MONO, True).move_to(box.get_center())
    return VGroup(box, label)


def layout_story_map(stages):
    """The story map (the figure at the end of a stories clip): (stage boxes, arrows, owners, where each number goes {id: (x, y, icon x)}). A stage box is
    VGroup(body, rule under the head, name, rule above the owners)."""
    GAP, TOP = 48, 330
    colw = (1728 - (len(stages) - 1) * GAP) / len(stages)
    colh = 80 + max(len(sg["ids"]) for sg in stages) * 76 + 90
    col_x = lambda j: 96 + j * (colw + GAP)
    cols, arrows, owners, targets = VGroup(), VGroup(), VGroup(), {}
    for j, sg in enumerate(stages):
        x0 = col_x(j)
        body_box = RoundedRectangle(corner_radius=14 * U, width=colw * U, height=colh * U).move_to(at_px(x0 + colw / 2, TOP + colh / 2)).set_fill("#101a16", opacity=1).set_stroke(look.NEUTRAL["edge"], width=stroke(1))
        rule_h = Line(at_px(x0, TOP + 80), at_px(x0 + colw, TOP + 80)).set_stroke(look.NEUTRAL["edge"], width=stroke(1))
        name = base_text(sg["name"].upper(), 26, look.INK, look.DISPLAY, True).shift(at_px(x0 + 24, TOP + 50))
        rule_f = Line(at_px(x0, TOP + colh - 70), at_px(x0 + colw, TOP + colh - 70)).set_stroke(look.NEUTRAL["edge"], width=stroke(1))
        cols.add(VGroup(body_box, rule_h, name, rule_f))
        if sg["owner"]:
            owners.add(left_text(sg["owner"], 20, look.SUB, look.MONO, False, colw - 48).shift(at_px(x0 + 24, TOP + colh - 26)))
        for r, sid in enumerate(sg["ids"]):
            targets[sid] = (x0 + 24 + 48 + 16 + 52, TOP + 80 + 44 + r * 76, x0 + 24 + 24)
        if j:
            arrows.add(Arrow(at_px(col_x(j) - GAP + 4, TOP + 40), at_px(col_x(j) - 4, TOP + 40), buff=0, color=look.SOFT_LINE, stroke_width=stroke(2), tip_length=12 * U,
                             max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000))
    return cols, arrows, owners, targets


def story_map_icon(person, cx, cy):
    edge = edge_of(person)
    circ = Circle(radius=24 * U).move_to(at_px(cx, cy)).set_fill("#14201c", opacity=1).set_stroke(edge, width=stroke(2))
    return VGroup(circ, icon_mob(person, 48, edge).move_to(circ.get_center()))


def house_title(text):
    words = text.upper().split()
    tpx = 64
    widths = [base_text(w_, tpx, look.INK, look.DISPLAY, True).width / U for w_ in words]
    if sum(widths) + tpx * 0.34 * (len(words) - 1) > 1728:
        tpx = 48
        widths = [base_text(w_, tpx, look.INK, look.DISPLAY, True).width / U for w_ in words]
    x_, group, rect = 96, VGroup(), None
    for i_, w_ in enumerate(words):
        group.add(base_text(w_, tpx, look.INK, look.DISPLAY, True).shift(at_px(x_, 168)))
        if i_ == len(words) - 1:
            rect = Rectangle(width=(widths[i_] + 32) * U, height=tpx * 1.25 * U).set_fill(look.VERM_DARK, opacity=1).set_stroke(width=0)
            rect.move_to(at_px(x_ + widths[i_] / 2, 168 - tpx * 0.35))
        x_ += widths[i_] + tpx * 0.34
    return group, rect


def board_geometry(n):
    """The board of n cards at the end of a profiles clip (and the start of a stories clip): (card width, card height, position of card i)."""
    cols = 2 if n <= 4 else 3
    rows_n = -(-n // cols)
    bw_ = (1728 - (cols - 1) * 24) / cols
    bh_ = 190 if n > 4 else 200
    grid_top = 250 + (700 - (rows_n * bh_ + (rows_n - 1) * 24)) / 2

    def big_pos(i):
        r, c = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        off = (cols - in_row) * (bw_ + 24) / 2
        return 96 + off + c * (bw_ + 24) + bw_ / 2, grid_top + r * (bh_ + 24) + bh_ / 2
    return bw_, bh_, big_pos


class Figure(Scene):
    def intro_scene(self):
        """The project intro (record section 36): the title, then it moves up and the strip of big numbers builds below."""
        name, expansion, stats = FIG["name"].upper(), FIG["expansion"].upper(), FIG["stats"]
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
        hero_bottom = last_base + 12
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
        # 2. the expansion
        if len(exp_mobs):
            self.play(FadeIn(exp_mobs, rate_func=EVEN), run_time=INTRO["expansion_s"])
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

    def profiles_scene(self):
        """A group of profile cards (record section 38): one beat per person (icon, name, role, the labelled fields), each ending as a small card on a
        board at the right; at the end the board cards grow into a full board."""
        people = FIG["people"]
        n = len(people)
        X0 = 96

        # the title, as every house title
        words = (FIG["title"] or FIG["label"]).upper().split()
        tpx = 64
        widths = [base_text(w_, tpx, look.INK, look.DISPLAY, True).width / U for w_ in words]
        if sum(widths) + tpx * 0.34 * (len(words) - 1) > 1728:
            tpx = 48
            widths = [base_text(w_, tpx, look.INK, look.DISPLAY, True).width / U for w_ in words]
        tx_, title_words, title_rect = X0, VGroup(), None
        for i_, w_ in enumerate(words):
            title_words.add(base_text(w_, tpx, look.INK, look.DISPLAY, True).shift(at_px(tx_, 168)))
            if i_ == len(words) - 1:
                title_rect = Rectangle(width=(widths[i_] + 32) * U, height=tpx * 1.25 * U).set_fill(look.VERM_DARK, opacity=1).set_stroke(width=0)
                title_rect.move_to(at_px(tx_ + widths[i_] / 2, 168 - tpx * 0.35))
            tx_ += widths[i_] + tpx * 0.34
        # one text size for all the fields of the clip: the largest (28 down to 22) at which every person fits
        TXT_W, ROWS_TOP, ROWS_H = 1160, 470, 440
        lead_of = lambda px: px * 1.35

        def rows_height(person, px):
            per = max(int(TXT_W / (px * 0.6)), 20)
            return sum(26 + len(textwrap.wrap(f["text"], per)) * lead_of(px) + 20 for f in person["fields"])

        fpx = 28
        while fpx > 22 and max(rows_height(p_, fpx) for p_ in people) > ROWS_H:
            fpx -= 1
        if max(rows_height(p_, fpx) for p_ in people) > ROWS_H:
            note(f'{FIG["id"]}: the longest profile does not fit the frame at {fpx} px; it runs {max(rows_height(p_, fpx) for p_ in people) - ROWS_H:.0f} px too low.')
        if fpx < 28:
            note(f'{FIG["id"]}: the field text is drawn at {fpx} px (not 28) so that the longest profile fits.')
        per = max(int(TXT_W / (fpx * 0.6)), 20)

        def detail(person):
            edge = edge_of(person)
            d = 170
            circ = Circle(radius=d / 2 * U).move_to(at_px(X0 + d / 2, 340)).set_fill("#14201c", opacity=1).set_stroke(edge, width=stroke(3))
            ic = icon_mob(person, d, edge).move_to(circ.get_center())
            nx = X0 + d + 40
            nm = left_text(person["name"].upper(), 40, look.INK, look.DISPLAY, True, 1740 - nx - 500).shift(at_px(nx, 322))
            chip_t = txt(person["role"].upper(), 20, edge, look.MONO, True)
            chip_t.move_to(at_px(nx + chip_t.width / U / 2 + 14, 372))
            chip = RoundedRectangle(corner_radius=14 * U, width=(chip_t.width / U + 28) * U, height=34 * U).move_to(chip_t.get_center()).set_fill(opacity=0).set_stroke(edge, width=stroke(1.5))
            rows, flags, y = [], [], ROWS_TOP
            for f in person["fields"]:
                lines = textwrap.wrap(f["text"], per)
                flag = f["label"].strip().lower() == "resistance"
                label = base_text(f["label"].upper(), 18, look.VERM if flag else look.DIM).shift(at_px(X0 + 14, y + 20))
                body = [base_text(ln, fpx, look.INK).shift(at_px(X0 + 14, y + 26 + 32 + i * lead_of(fpx))) for i, ln in enumerate(lines)]
                height = 26 + len(lines) * lead_of(fpx) + 20
                row = VGroup(label, *body)
                if flag:
                    bg = Rectangle(width=(TXT_W + 40) * U, height=(height - 6) * U).set_fill(look.VERM_DARK, opacity=0.28).set_stroke(width=0)
                    bg.move_to(at_px(X0 - 6 + (TXT_W + 40) / 2, y + (height - 6) / 2 + 2))
                    flags.append(bg)
                rows.append(row)
                y += height
            return VGroup(circ, ic), VGroup(nm, chip_t, chip), rows, flags

        # the board column on the right: where each finished beat leaves a small card
        BX, BW = 1340, 484
        mh = min(76, (600 - (n - 1) * 12) / n)
        slot = lambda i: (BX + BW / 2, 300 + mh / 2 + i * (mh + 12))
        # the full board at the end
        bw_, bh_, big_pos = board_geometry(n)

        self.play(FadeIn(title_words, shift=DOWN * 0.12), run_time=PROFILES["title_s"], rate_func=SOFT)
        self.play(GrowFromEdge(title_rect, LEFT), run_time=PROFILES["grow_s"], rate_func=EVEN)
        self.bring_to_front(title_words)
        minis = []
        for i, person in enumerate(people):
            badge, head, rows, flags = detail(person)
            self.play(GrowFromCenter(badge), run_time=PROFILES["icon_s"], rate_func=EVEN)
            self.play(FadeIn(head, shift=RIGHT * 0.08), run_time=PROFILES["head_s"], rate_func=EVEN)
            for row in rows:
                self.play(FadeIn(row, shift=RIGHT * 0.05), run_time=PROFILES["row_s"], rate_func=EVEN)
            if flags:
                self.play(*[FadeIn(f_) for f_ in flags], run_time=PROFILES["flag_s"], rate_func=EVEN)
                for f_ in flags:
                    self.bring_to_back(f_)
            self.wait(PROFILES["hold_s"])
            mini = make_card(person, *slot(i), BW, mh, mh - 20, 18, 14)
            minis.append(mini)
            self.play(FadeOut(VGroup(badge, head, *rows, *flags)), FadeIn(mini, shift=LEFT * 0.1), run_time=PROFILES["mini_s"], rate_func=EVEN)
        bigs = [make_card(p_, *big_pos(i), bw_, bh_, 110, 26, 20) for i, p_ in enumerate(people)]
        self.play(LaggedStart(*[ReplacementTransform(m_, b_) for m_, b_ in zip(minis, bigs)], lag_ratio=PROFILES["board_lag"]),
                  run_time=PROFILES["board_s"] + PROFILES["board_lag"] * (n - 1), rate_func=rate_functions.linear)
        self.wait(MOTION["hold_s"])

    def embed(self, fig, room=None, kind="drawing"):
        """Draw another figure inside this scene (the title block, the source line and the final hold are left to the clip that holds it)."""
        global FIG, ROOM, EMBED, KIND
        saved = (FIG, ROOM, KIND, EMBED)
        room = room or dict(ROOM_DEFAULT)
        if kind == "table" and ("scale" in EDITS or "text" in EDITS):
            fig, table_notes = htmlparts.restyle_table(fig, EDITS.get("scale", 1.0), EDITS.get("text", 0), dict(room, x0=48, x1=1872) if EDITS.get("fill") else room)
            for n_ in table_notes:
                note(n_)
        FIG, ROOM, KIND, EMBED = fig, room, kind, True
        try:
            self.construct()
        finally:
            FIG, ROOM, KIND, EMBED = saved

    def stories_scene(self):
        """User stories (record section 46): starts on the board that ends the profiles clip; each person's card grows to tell the story and goes back with the
        story's number and acceptance criteria written on it; at the end the numbers stay while everything else fades, and they assemble into the story map."""
        people, stories, stages = FIG["people"], FIG["stories"], FIG["stages"]
        n = len(people)
        bw_, bh_, big_pos = board_geometry(n)

        def with_ac(person, i, ac):
            """The card as it ends: name and role up, the acceptance criteria below (the number goes at the top right)."""
            cx, cy = big_pos(i)
            card = make_card(person, cx, cy, bw_, bh_, 110, 26, 20, text_dy=-50, reserve=130)
            tx = cx - bw_ / 2 + 18 + 110 + 18
            per = max(int((bw_ - 146 - 18) / (15 * 0.6)), 20)
            all_lines = textwrap.wrap(ac, per)
            if len(all_lines) > 4:
                note(f'{FIG["id"]}: the acceptance criteria of {person["name"]} are long; only the first four lines fit the card.')
            ac_mob = VGroup(*[base_text(ln, 15, look.SUB).shift(at_px(tx, cy + 12 + k * 21)) for k, ln in enumerate(all_lines[:4])])
            return card, ac_mob

        old_title, old_rect = house_title(FIG["board_title"] or FIG["title"])
        cards = [make_card(p_, *big_pos(i), bw_, bh_, 110, 26, 20) for i, p_ in enumerate(people)]
        self.add(old_rect, old_title, *cards)                 # the first frame is the last frame of the profiles clip
        self.wait(STORIES["hold_s"])
        new_title, new_rect = house_title(FIG["title"])
        self.play(FadeOut(old_title), FadeOut(old_rect), run_time=0.5, rate_func=EVEN)
        self.play(FadeIn(new_title, shift=DOWN * 0.12), run_time=STORIES["title_s"], rate_func=SOFT)
        self.play(GrowFromEdge(new_rect, LEFT), run_time=0.5, rate_func=EVEN)
        self.bring_to_front(new_title)
        chips, card_of = {}, {}
        PCX, PCY, PW, PH = 960, 610, 1560, 440
        for st in stories:
            i = st.get("person")
            if i is None:
                continue
            person, edge = people[i], edge_of(people[i])
            others = VGroup(*[c for j, c in enumerate(cards) if j != i])
            self.bring_to_front(cards[i])
            big = make_card(person, PCX, PCY, PW, PH, 150, 36, 24, head_dy=-(PH / 2 - 110), text_dy=-(PH / 2 - 110) - 8)
            per = int((PW - 80) / (34 * 0.6))
            lines = textwrap.wrap(st["text"], per)
            body = VGroup(*[base_text(ln, 34, look.INK).shift(at_px(PCX - PW / 2 + 40, PCY - PH / 2 + 250 + k * 50)) for k, ln in enumerate(lines)])
            self.play(others.animate.set_opacity(STORIES["dim"]), run_time=STORIES["dim_s"], rate_func=EVEN)
            self.bring_to_front(cards[i])                       # the dimming put the other cards on top again
            self.play(ReplacementTransform(cards[i], big), run_time=STORIES["grow_s"], rate_func=EVEN)
            self.bring_to_front(big)
            self.play(LaggedStart(*[FadeIn(l_, shift=UP * 0.05) for l_ in body], lag_ratio=0.5), run_time=STORIES["line_s"] * len(body), rate_func=rate_functions.linear)
            self.wait(STORIES["read_base_s"] + STORIES["read_per_char_s"] * len(st["text"]))
            small, ac_mob = with_ac(person, i, st["ac"])
            cx, cy = big_pos(i)
            chip = chip_mob(st["id"], edge, cx + bw_ / 2 - 18 - 48, cy - bh_ / 2 + 28)
            self.play(FadeOut(body), ReplacementTransform(big, small), run_time=STORIES["back_s"], rate_func=EVEN)
            self.play(others.animate.set_opacity(1), run_time=STORIES["dim_s"], rate_func=EVEN)
            self.play(GrowFromCenter(chip), FadeIn(ac_mob, shift=UP * 0.04), run_time=STORIES["ac_s"], rate_func=EVEN)
            grp = VGroup(small, ac_mob, chip)                   # one object per card, so the next dimming treats the whole card alike
            self.remove(small, ac_mob, chip)
            self.add(grp)
            cards[i] = grp
            chips[st["id"]] = (chip, i)
            card_of[st["id"]] = grp
        self.wait(STORIES["hold_s"])
        if not stages:
            self.wait(MOTION["hold_s"])
            return
        # the board gives way to the story map: the numbers stay, everything else fades, the numbers assemble into their stages
        cols, arrows, owners, targets = layout_story_map(stages)
        keep = {id(m_) for g in [new_title, new_rect] for m_ in g.get_family()} | {id(m_) for c_, _ in chips.values() for m_ in c_.get_family()}
        gone = [m_ for m_ in self.mobjects if id(m_) not in keep]
        self.play(*[FadeOut(m_) for m_ in gone], FadeIn(cols), run_time=STORIES["fade_s"], rate_func=EVEN)
        for c_, _ in chips.values():
            self.bring_to_front(c_)
        flights = [chip.animate.move_to(at_px(targets[sid][0], targets[sid][1])) for sid, (chip, i) in chips.items() if sid in targets]
        if flights:
            self.play(LaggedStart(*flights, lag_ratio=STORIES["fly_lag"]), run_time=STORIES["fly_s"] + STORIES["fly_lag"] * (len(flights) - 1), rate_func=EVEN)
        lone = [(sid, chip) for sid, (chip, i) in chips.items() if sid not in targets]
        if lone:
            note(f'{FIG["id"]}: the stories {", ".join(sid for sid, _ in lone)} are not in the story map of the page; their numbers fade out.')
            self.play(*[FadeOut(c_) for _, c_ in lone], run_time=0.4)
        icons_in = VGroup()
        for sid, (chip, i) in chips.items():
            if sid in targets:
                icons_in.add(story_map_icon(people[i], targets[sid][2], targets[sid][1]))
        self.play(LaggedStart(*[GrowFromCenter(g_) for g_ in icons_in], lag_ratio=0.15), run_time=STORIES["icon_s"] + 0.15 * (len(icons_in) - 1), rate_func=EVEN)
        self.play(FadeIn(owners), *[Create(a_) for a_ in arrows], run_time=0.6, rate_func=EVEN)
        self.wait(MOTION["hold_s"])

    def pipeline_scene(self, fig, old=None, hold_title_ids=None):
        """A numbered pipeline (record section 47): one box per step with its number, its name and its owner, boxes joined by arrows; then each box in
        the red/orange, one at a time. old: the story map of the stories clip, which the boxes grow out of (the old boxes become the new ones)."""
        boxes = fig["boxes"]
        n = len(boxes)
        GAP, TOP, H = 44, 340, 250
        bw = (1728 - (n - 1) * GAP) / n
        made, rects = [], []
        for j, b in enumerate(boxes):
            x0 = 96 + j * (bw + GAP)
            rect = RoundedRectangle(corner_radius=14 * U, width=bw * U, height=H * U).move_to(at_px(x0 + bw / 2, TOP + H / 2)).set_fill("#101a16", opacity=1).set_stroke(look.NEUTRAL["edge"], width=stroke(1))
            num = txt(b["num"], 22, look.VERM, look.MONO, True).move_to(at_px(x0 + 24, TOP + 40), aligned_edge=LEFT)
            words, lines, cur = b["name"].upper().split(), [], ""
            for w_ in words:                                     # at most two lines, the width of the box
                trial = (cur + " " + w_).strip()
                if cur and base_text(trial, 28, look.INK, look.DISPLAY, True).width / U > bw - 48:
                    lines.append(cur)
                    cur = w_
                else:
                    cur = trial
            lines.append(cur)
            name = VGroup(*[left_text(ln, 28, look.INK, look.DISPLAY, True, bw - 48).shift(at_px(x0 + 24, TOP + 106 + k * 38)) for k, ln in enumerate(lines)])
            owner = left_text(b["owner"], 20, look.SUB, look.MONO, False, bw - 48).shift(at_px(x0 + 24, TOP + H - 30)) if b["owner"] else VGroup()
            made.append(VGroup(rect, num, name, owner))
            rects.append(rect)
        arrows = VGroup(*[Arrow(at_px(96 + j * (bw + GAP) - GAP + 4, TOP + H / 2), at_px(96 + j * (bw + GAP) - 4, TOP + H / 2), buff=0, color=look.SOFT_LINE, stroke_width=stroke(2),
                                tip_length=12 * U, max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000) for j in range(1, n)])
        texts = VGroup(*[VGroup(m_[1], m_[2], m_[3]) for m_ in made])
        if old is not None:                                      # the story map's boxes grow into the agents
            old_boxes = [c_[0].copy() for c_ in old["cols"]]
            self.add(*old_boxes)
            self.play(FadeOut(old["gone"]), *[ReplacementTransform(ob, rects[j]) for j, ob in enumerate(old_boxes[:n])],
                      *[FadeOut(ob) for ob in old_boxes[n:]], *[FadeIn(rects[j]) for j in range(len(old_boxes), n)],
                      run_time=CHAIN["morph_s"], rate_func=EVEN)
        else:
            self.play(LaggedStart(*[FadeIn(r_) for r_ in rects], lag_ratio=0.2), run_time=0.8 + 0.2 * (n - 1), rate_func=rate_functions.linear)
        self.play(FadeIn(texts, shift=UP * 0.04), *[Create(a_) for a_ in arrows], run_time=CHAIN["text_s"], rate_func=EVEN)
        previous = None
        for j, m_ in enumerate(made):                            # one agent at a time in the red/orange
            anims = [m_[0].animate.set_fill(look.VERM_DARK, opacity=1).set_stroke(look.VERM, width=stroke(2.5)), m_[3].animate.set_color(look.INK), m_[1].animate.set_color(look.INK)]
            if previous is not None:
                anims += [previous[0].animate.set_fill("#101a16", opacity=1).set_stroke(look.NEUTRAL["edge"], width=stroke(1)), previous[3].animate.set_color(look.SUB), previous[1].animate.set_color(look.VERM)]
            self.play(*anims, run_time=CHAIN["hl_s"], rate_func=EVEN)
            self.wait(CHAIN["hl_hold_s"])
            previous = m_
        self.play(previous[0].animate.set_fill("#101a16", opacity=1).set_stroke(look.NEUTRAL["edge"], width=stroke(1)), previous[3].animate.set_color(look.SUB), previous[1].animate.set_color(look.VERM), run_time=CHAIN["hl_s"], rate_func=EVEN)

    def deck_scene(self):
        """A slide deck in the style of the simulation clip (record section 52): the row of slide buttons stays on screen and the chosen one is lit (as the
        personas of the simulation), and under it the slide's headline, sub-line, text and presenter note appear in the panel, one slide after another."""
        slides = FIG["slides"]
        MINT, AMBER = look.SLOTS[0]["edge"], look.SLOTS[5]["edge"]
        TRACK, PANEL, DIMEDGE = look.NEUTRAL["edge"], "#0a0f0d", "#26352f"
        X0, W = 96, 1728
        ppx, gap, pad, CW = 20, 14, 22, 0.6
        pw = [len(sl["button"]) * ppx * CW + 2 * pad for sl in slides]
        rows, run = [[]], 0
        for i, w_ in enumerate(pw):
            if rows[-1] and run + gap + w_ > W:
                rows.append([]); run = 0
            run += (gap if rows[-1] else 0) + w_
            rows[-1].append(i)
        pill_y0, pill_h = 250, 44
        pills = [None] * len(slides)
        for r, members in enumerate(rows):
            x = X0
            for i in members:
                rect = RoundedRectangle(corner_radius=pill_h / 2 * U, width=pw[i] * U, height=pill_h * U).move_to(at_px(x + pw[i] / 2, pill_y0 + r * (pill_h + 12) + pill_h / 2))
                rect.set_fill(opacity=0).set_stroke(TRACK, width=stroke(1.5))
                pills[i] = (rect, txt(slides[i]["button"], ppx, look.SUB).move_to(rect.get_center()))
                x += pw[i] + gap
        top = pill_y0 + len(rows) * (pill_h + 12) - 12 + 30
        panel = RoundedRectangle(corner_radius=12 * U, width=W * U, height=(1000 - top) * U).move_to(at_px(X0 + W / 2, top + (1000 - top) / 2))
        panel.set_fill(PANEL, opacity=1).set_stroke(DIMEDGE, width=stroke(1))

        def wrap_px(text, px, font, bold, width):
            lines, cur = [], ""
            for w_ in text.split():
                trial = (cur + " " + w_).strip()
                if cur and base_text(trial, px, look.INK, font, bold).width / U > width:
                    lines.append(cur)
                    cur = w_
                else:
                    cur = trial
            return lines + ([cur] if cur else [])

        def slide_mobs(sl):
            y, parts = top + 36, {"head": VGroup(), "sub": VGroup(), "body": VGroup(), "note": VGroup()}
            if sl["headline"]:
                for ln in wrap_px(sl["headline"], 46, look.DISPLAY, True, W - 96)[:3]:
                    parts["head"].add(base_text(ln, 46, look.INK, look.DISPLAY, True).shift(at_px(X0 + 48, y + 46)))
                    y += 62
                y += 14
            if sl["sub"]:
                for ln in wrap_px(sl["sub"], 28, look.MONO, False, W - 96)[:2]:
                    parts["sub"].add(base_text(ln, 28, look.SUB).shift(at_px(X0 + 48, y + 28)))
                    y += 42
                y += 14
            if sl["body"]:
                for ln in textwrap.wrap(sl["body"], int((W - 96) / (28 * CW)))[:5]:
                    parts["body"].add(base_text(ln, 28, look.INK if not sl["headline"] else look.SUB).shift(at_px(X0 + 48, y + 28)))
                    y += 42
                y += 14
            if sl["note"]:
                for ln in textwrap.wrap(sl["note"], int((W - 96) / (22 * CW)))[:3]:
                    parts["note"].add(base_text(ln, 22, AMBER).shift(at_px(X0 + 48, y + 22)))
                    y += 34
            if y > 990:
                note(f'{FIG["id"]}: the slide "{sl["button"]}" is longer than the panel; it runs {y - 990:.0f} px too low.')
            return parts

        self.play(FadeIn(VGroup(*[m for p_ in pills for m in p_], panel), rate_func=EVEN), run_time=SIM["intro_s"])
        shown_ = None
        for n, sl in enumerate(slides):
            lights = []
            for i, (rect, label) in enumerate(pills):
                if i == n:
                    lights += [rect.animate.set_fill("#14201c", opacity=1).set_stroke(MINT, width=stroke(2.5)), label.animate.set_color(look.INK)]
                else:
                    lights += [rect.animate.set_fill(opacity=0).set_stroke(DIMEDGE, width=stroke(1.5)), label.animate.set_color(look.DIM)]
            if shown_ is not None:
                lights.append(FadeOut(shown_))
            self.play(*lights, run_time=SIM["light_s"], rate_func=EVEN)
            lit = VGroup(*pills[n])
            self.play(lit.animate.scale(SIM["pulse"]), run_time=SIM["pulse_s"], rate_func=EVEN)
            self.play(lit.animate.scale(1 / SIM["pulse"]), run_time=SIM["pulse_s"], rate_func=EVEN)
            parts = slide_mobs(sl)
            shown_ = VGroup()
            for key, run_s in (("head", DECK["head_s"]), ("sub", DECK["sub_s"]), ("body", DECK["body_s"]), ("note", DECK["note_s"])):
                if len(parts[key]):
                    shown_.add(parts[key])
                    self.play(FadeIn(parts[key], shift=UP * 0.05), run_time=run_s, rate_func=EVEN)
            self.wait(DECK["read_base_s"] + DECK["read_per_char_s"] * (len(sl["headline"]) + len(sl["sub"]) + len(sl["body"]) + len(sl["note"])))

    def stats_scene(self, fig):
        """A grid of big numbers with their labels (record section 50); if a figure backs them, the numbers then shrink and move up and the figure builds
        below, as with a statement (section 41)."""
        stats = fig["stats"]
        if fig.get("support"):                           # numbers with a chart that compares them: the red family is the house orange, the others mint, in the numbers and in the chart (record section 51)
            for st_ in stats:
                if st_["key"] != look.NEUTRAL_KEY:
                    GROUPS[st_["key"]] = 1 if look.is_red_family(st_["key"]) else "mint-solid"
        n, GAP = len(stats), 48
        w = (1728 - (n - 1) * GAP) / n
        TOP = 380
        cells, items = [], []
        for j, st in enumerate(stats):
            x0 = 96 + j * (w + GAP)
            edge = look.style_of(GROUPS, st["key"])["edge"] if st["key"] != look.NEUTRAL_KEY else look.INK
            rule = Line(at_px(x0, TOP), at_px(x0 + 96, TOP)).set_stroke(edge, width=stroke(5))
            value = left_text(st["value"], 76, edge, look.DISPLAY, True, w).shift(at_px(x0, TOP + 100))
            lines = textwrap.wrap(st["label"].upper(), max(int(w / (22 * 0.6)), 12))
            label = VGroup(*[base_text(ln, 22, look.SUB, look.MONO, True).shift(at_px(x0, TOP + 160 + k * 32)) for k, ln in enumerate(lines)])
            cells.append((rule, value, label))
            items.extend([rule, value, label])
        for rule, value, label in cells:
            self.play(Create(rule), run_time=0.3, rate_func=EVEN)
            self.play(FadeIn(value, shift=UP * 0.06), run_time=0.7, rate_func=EVEN)
            self.play(FadeIn(label, shift=UP * 0.04), run_time=0.4, rate_func=EVEN)
        support = next((f for f in PAGE["figures"] if f["id"] == fig.get("support")), None)
        if support:
            self.wait(STATEMENT["hold_s"])
            sc, top_to = STATEMENT["scale"], STATEMENT["top_to"]
            block = VGroup(*items)
            bottom_orig = TOP + 160 + 32 * max(len(textwrap.wrap(st_["label"], max(int(w / (22 * 0.6)), 12))) for st_ in stats)
            self.play(block.animate.scale(sc, about_point=at_px(96, TOP)).shift(UP * (TOP - top_to) * U), run_time=STATEMENT["move_s"], rate_func=EVEN)
            bottom = top_to + (bottom_orig - TOP) * sc
            self.embed(support, {"x0": 96, "y0": int(bottom + 40), "x1": 1824, "y1": 960}, "drawing")

    def panels_scene(self, fig):
        """Two or more graphs side by side, each with its caption, then a text under them (record section 49)."""
        n, GAP = len(fig["panels"]), 48
        w = (1728 - (n - 1) * GAP) / n
        for j, (panel, cap) in enumerate(zip(fig["panels"], fig["captions"])):
            x0 = 96 + j * (w + GAP)
            label = left_text(cap.upper(), 20, look.VERM, look.MONO, True, w).shift(at_px(x0, 340))
            self.play(FadeIn(label, shift=RIGHT * 0.06), run_time=0.4, rate_func=EVEN)
            self.embed(panel, {"x0": x0, "y0": 370, "x1": x0 + w, "y1": 700}, "drawing")
        text = fig.get("text")
        if text:
            if text.get("heading"):
                head = base_text(text["heading"].upper(), 20, look.VERM, look.MONO, True).shift(at_px(96, 770))
                self.play(FadeIn(head, shift=RIGHT * 0.06), run_time=0.4, rate_func=EVEN)
            lines = textwrap.wrap(text["text"], int(1728 / (28 * 0.6)))
            for r, ln in enumerate(lines):
                self.play(FadeIn(base_text(ln, 28, look.INK).shift(at_px(96, 820 + r * 42)), shift=UP * 0.05), run_time=STATEMENT["line_s"], rate_func=EVEN)

    def construct(self):
        if FIG.get("kind") == "stories":
            self.stories_scene()
            if NOTES_FILE and NOTES:
                with open(NOTES_FILE, "a", encoding="utf-8") as f:
                    f.write("\n".join(NOTES) + "\n")
            return
        if FIG.get("kind") == "profiles":
            self.profiles_scene()
            if NOTES_FILE and NOTES:
                with open(NOTES_FILE, "a", encoding="utf-8") as f:
                    f.write("\n".join(NOTES) + "\n")
            return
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
        html_part = FIG.get("kind") in ("cards", "table", "simulation", "profiles", "callouts", "statement", "sequence", "stories", "pipeline", "panels", "stats", "deck", "intro")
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
        phrase_ = EDITS.get("highlight") or FIG.get("highlight")
        if phrase_ and FIG.get("kind") != "statement":
            found = edit_words.find_phrase(words, phrase_)
            if found:
                marked = found
            elif EDITS.get("highlight"):
                note(f'{FIG["id"]}: the words "{EDITS["highlight"]}" are not in the headline "{title_text}"; the highlight stays as it was.')
        title_words, blocks, subline, rects = VGroup(), [], None, []
        sub_y = 222
        if words:
            room = 1728                                          # the title keeps its own width, whatever fill does to the drawing
            layout = None
            for px, max_lines in ((64, 1), (56, 1), (48, 1), (56, 2), (48, 2), (42, 2), (38, 2), (34, 2), (30, 2)):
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
        quiet = EMBED or bool(FIG.get("start_from"))
        if quiet:
            subline, blocks = None, []
        if "subline" in HIDE:
            if subline is None and "hide" in EXPLICIT:
                note(f'{FIG["id"]}: this clip has no subline, so "hide subline" changed nothing.')
            subline = None
        title_in = ([] if "kicker" in HIDE or EMBED else [kicker]) + ([title_words] if len(title_words) else [])
        if quiet:
            title_in = []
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
            if len(texts) == 1 and texts[0].get("rotate"):          # a vertical band: its text runs along it, as on the page (record section 48)
                along = fit(texts[0]["text"].upper(), min(bump(texts[0]["text"], 17), wpx * 0.42), style["name"], look.DISPLAY, True, hpx - 24, "box")
                along.rotate(-texts[0]["rotate"] * np.pi / 180).move_to(at_px(cx, cy))
                return frame, [frame, along]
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
            if EMBED and FIG.get("tag"):                     # in a section clip a table shows its own heading above it (record section 49)
                tag_ = base_text(FIG["tag"].upper(), 20, look.VERM, look.MONO, True).shift(at_px(FIG["x"], FIG["y"] - 24))
                self.play(FadeIn(tag_, shift=RIGHT * 0.06), run_time=0.4, rate_func=EVEN)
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
                    shift_x = FIG.get("indent", 0) if ci == 0 and r.get("icon") else 0
                    cells.append(block.move_to(at_px(xs[ci] + 12 + shift_x, r["y"] + r.get("pad", 12)), aligned_edge=UP + LEFT))
                    if shift_x:                                  # the first column names things we have an icon for: a round badge before the name (record section 42)
                        d = FIG.get("indent", 0) - 12
                        edge = look.SLOTS[0]["edge"]
                        circ = Circle(radius=d / 2 * U).move_to(at_px(xs[0] + 12 + d / 2, r["y"] + r.get("pad", 12) + size * 0.7)).set_fill("#14201c", opacity=1).set_stroke(edge, width=stroke(2))
                        ic = SVGMobject(icons.icon_path(r["icon"])).set_fill(edge, opacity=1).set_stroke(width=0).scale_to_fit_height(d * 0.56 * U).move_to(circ.get_center())
                        cells.append(VGroup(circ, ic))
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

        # ------------------------------------------------------------------ call-outs and a statement (record section 40)
        if FIG.get("kind") in ("callouts", "statement"):
            MINT_ = look.SLOTS[0]["edge"]
            CW = 0.6

            def edge_of_person(person, fallback=None):
                st = look.style_of(GROUPS, person["key"]) if person else look.NEUTRAL
                return st["edge"] if st is not look.NEUTRAL else (fallback or look.INK)

            def wrap_lines(text, per):
                return textwrap.wrap(text, max(per, 20)) or [""]

            def badge(person, cx, cy, d):
                edge = edge_of_person(person)
                circ = Circle(radius=d / 2 * U).move_to(at_px(cx, cy)).set_fill("#14201c", opacity=1).set_stroke(edge, width=stroke(3))
                path = icons.icon_path(person.get("icon"))
                if path:
                    ic = SVGMobject(path).set_fill(edge, opacity=1).set_stroke(width=0).scale_to_fit_height(d * 0.56 * U).move_to(circ.get_center())
                else:
                    ic = txt(person["initials"], d * 0.34, edge, look.DISPLAY, True).move_to(circ.get_center())
                return VGroup(circ, ic), edge

            def name_and_chip(person, x, y_name, edge, name_px=40, chip_px=22):
                nm = base_text(person["name"].upper(), name_px, look.INK, look.DISPLAY, True).shift(at_px(x, y_name))
                chip_t = txt(person["role"].upper(), chip_px, edge, look.MONO, True)
                chip_t.move_to(at_px(x + chip_t.width / U / 2 + 14, y_name + 40))
                chip = RoundedRectangle(corner_radius=14 * U, width=(chip_t.width / U + 28) * U, height=(chip_px + 14) * U).move_to(chip_t.get_center()).set_fill(opacity=0).set_stroke(edge, width=stroke(1.5))
                return VGroup(nm, chip_t, chip)

        if FIG.get("kind") == "statement":
            text = FIG["text"]
            px, lead = 40, 60
            per = int(1560 / (px * CW))
            lines = wrap_lines(text, per)
            while len(lines) * lead > 560 and px > 30:
                px, lead = px - 2, lead - 3
                per = int(1560 / (px * CW))
                lines = wrap_lines(text, per)
            if len(lines) * lead > 560:
                note(f'{FIG["id"]}: the statement is long; it runs {len(lines) * lead - 560:.0f} px past the room even at {px} px.')
            if px < 40:
                note(f'{FIG["id"]}: the statement is drawn at {px} px (not 40) so that it fits.')
            top = max(330, 330 + (560 - len(lines) * lead) / 2 - 20)
            top0, tag = top, None
            if EMBED:                                           # inside a section clip the statement has no title of its own: its label sits above it
                tag = base_text(FIG["label"].upper(), 24, look.VERM, look.MONO, True).shift(at_px(96, top + 20))
                top += 54
            phrase = FIG.get("highlight")
            span, pos, mobs, marks, offsets = None, 0, VGroup(), [], []
            if phrase and phrase.lower() in text.lower():
                a = text.lower().index(phrase.lower())
                span = (a, a + len(phrase))
            for r, ln in enumerate(lines):
                start = text.index(ln, pos)
                pos = start + len(ln)
                base = top + px + r * lead
                mobs.add(base_text(ln, px, look.INK).shift(at_px(96, base)))
                if span and span[0] < pos and span[1] > start:
                    c0, c1 = max(span[0], start) - start, min(span[1], pos) - start
                    mark = Rectangle(width=((c1 - c0) * px * CW + 14) * U, height=px * 1.3 * U).set_fill(look.VERM_DARK, opacity=1).set_stroke(width=0)
                    mark.move_to(at_px(96 + c0 * px * CW + (c1 - c0) * px * CW / 2, base - px * 0.32))
                    marks.append((r, mark))
            rule_y = top + len(lines) * lead + 36
            rule = Line(at_px(96, rule_y), at_px(96 + 180, rule_y)).set_stroke(look.VERM, width=stroke(6))
            if tag is not None:
                self.play(FadeIn(tag, shift=RIGHT * 0.06), run_time=STATEMENT["mark_s"], rate_func=EVEN)
            for r, ln_mob in enumerate(mobs):
                self.play(FadeIn(ln_mob, shift=UP * 0.06), run_time=STATEMENT["line_s"], rate_func=EVEN)
                for rr, mark in marks:
                    if rr == r:
                        self.add(mark)
                        self.bring_to_back(mark)
                        self.play(GrowFromEdge(mark, LEFT), run_time=STATEMENT["mark_s"], rate_func=EVEN)
            self.play(Create(rule), run_time=STATEMENT["rule_s"], rate_func=EVEN)
            support = next((f for f in PAGE["figures"] if f["id"] == FIG.get("support")), None)
            if support:                                         # the finding moves up and shrinks; the figure that backs it builds below (record section 41)
                self.wait(STATEMENT["hold_s"])
                sc, top_to = STATEMENT["scale"], STATEMENT["top_to"]
                block = VGroup(*[m_ for _, m_ in marks], mobs, rule, *([tag] if tag is not None else []))       # the highlight blocks stay behind the text
                self.play(block.animate.scale(sc, about_point=at_px(96, top0)).shift(UP * (top0 - top_to) * U),
                          run_time=STATEMENT["move_s"], rate_func=EVEN)
                bottom = top_to + (rule_y + 10 - top0) * sc
                self.embed(support, {"x0": 96, "y0": int(bottom + 40), "x1": 1824, "y1": 960}, "drawing")

        if FIG.get("kind") == "callouts":
            def hold_for(chars):
                return CALLOUTS["hold_base_s"] + CALLOUTS["hold_per_char_s"] * chars
            for beat in FIG["beats"]:
                person = beat.get("person")
                shown_ = VGroup()
                if person:
                    bdg, edge = badge(person, 96 + 75, 395, 150)
                    head = name_and_chip(person, 96 + 150 + 36, 385, edge)
                    self.play(GrowFromCenter(bdg), run_time=CALLOUTS["badge_s"], rate_func=EVEN)
                    self.play(FadeIn(head, shift=RIGHT * 0.08), run_time=CALLOUTS["head_s"], rate_func=EVEN)
                    shown_.add(bdg, head)
                    label_y, text_y = 560, 620
                else:
                    edge = look.style_of(GROUPS, look.key_of(beat["color"]))["edge"] if look.is_colourful(beat["color"]) else look.INK
                    label_y, text_y = 400, 470
                label = base_text(beat["label"].upper(), 24, edge, look.MONO, True).shift(at_px(96, label_y))
                self.play(FadeIn(label, shift=RIGHT * 0.06), run_time=CALLOUTS["label_s"], rate_func=EVEN)
                shown_.add(label)
                tpx, lead = 34, 50
                lines = wrap_lines(beat["text"], int(1560 / (tpx * CW)))
                while len(lines) * lead + text_y > 980 and tpx > 28:
                    tpx, lead = tpx - 2, lead - 3
                    lines = wrap_lines(beat["text"], int(1560 / (tpx * CW)))
                if len(lines) * lead + text_y > 980:
                    note(f'{FIG["id"]}: the call-out "{beat["label"][:40]}" runs past the frame even at {tpx} px.')
                for r, ln in enumerate(lines):
                    row = base_text(ln, tpx, look.INK).shift(at_px(96, text_y + r * lead))
                    shown_.add(row)
                    self.play(FadeIn(row, shift=UP * 0.05), run_time=CALLOUTS["line_s"], rate_func=EVEN)
                last_item = beat is FIG["beats"][-1] and not FIG.get("thread")
                self.wait(0.6 if last_item else hold_for(len(beat["text"])))
                if not last_item:
                    self.play(FadeOut(shown_), run_time=CALLOUTS["out_s"], rate_func=EVEN)
            th = FIG.get("thread")
            if th:                                                    # the closing paragraph: the people it names, joined by an arrow, then its bold sentence
                shown_ = VGroup()
                ppl = th.get("people", [])
                x_cursor = 96
                made = []
                for person in ppl:
                    nm = base_text(person["name"].upper(), 26, look.INK, look.DISPLAY, True)
                    w_name = nm.width / U
                    cx = x_cursor + max(60, w_name / 2)
                    bdg, edge = badge(person, cx, 380, 120)
                    nm.shift(at_px(cx - w_name / 2, 480))
                    made.append((cx, VGroup(bdg, nm)))
                    x_cursor = cx + max(60, w_name / 2) + 150
                for i, (cx, b_) in enumerate(made):
                    self.play(GrowFromCenter(b_), run_time=CALLOUTS["badge_s"], rate_func=EVEN)
                    shown_.add(b_)
                    if i < len(made) - 1:
                        nx = made[i + 1][0]
                        a_ = Arrow(at_px(cx + 60 + 20, 380), at_px(nx - 60 - 20, 380), buff=0, color=look.SOFT_LINE, stroke_width=stroke(3),
                                   tip_length=14 * U, max_tip_length_to_length_ratio=1, max_stroke_width_to_length_ratio=1000)
                        self.play(GrowArrow(a_), run_time=CALLOUTS["arrow_s"], rate_func=EVEN)
                        shown_.add(a_)
                y0 = 560 if ppl else 400
                if th["label"]:
                    lab = base_text(th["label"].upper(), 24, look.VERM, look.MONO, True).shift(at_px(96, y0))
                    self.play(FadeIn(lab, shift=RIGHT * 0.06), run_time=CALLOUTS["label_s"], rate_func=EVEN)
                    shown_.add(lab)
                hpx = 40
                hl = wrap_lines(th["headline"].upper(), int(1560 / (hpx * 0.92)))
                for r, ln in enumerate(hl):
                    row = base_text(ln, hpx, look.INK, look.DISPLAY, True).shift(at_px(96, y0 + 66 + r * 54))
                    shown_.add(row)
                    self.play(FadeIn(row, shift=UP * 0.05), run_time=CALLOUTS["line_s"], rate_func=EVEN)
                y1 = y0 + 66 + len(hl) * 54 + 20
                if th["text"]:
                    for r, ln in enumerate(wrap_lines(th["text"], int(1560 / (30 * CW)))):
                        row = base_text(ln, 30, look.SUB).shift(at_px(96, y1 + 30 + r * 44))
                        shown_.add(row)
                        self.play(FadeIn(row, shift=UP * 0.05), run_time=CALLOUTS["line_s"], rate_func=EVEN)
                self.wait(0.6)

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

        # ------------------------------------------------------------------ a section clip: its parts one after another under one title (record section 42)
        if FIG.get("kind") == "pipeline":
            self.pipeline_scene(FIG)
        if FIG.get("kind") == "panels":
            self.panels_scene(FIG)
        if FIG.get("kind") == "stats":
            self.stats_scene(FIG)
        if FIG.get("kind") == "deck":
            self.deck_scene()
        if FIG.get("kind") == "sequence":
            title_ids = {id(m_) for g in [kicker, title_words, *rects, subline] if g is not None for m_ in g.get_family()}
            room_ = dict(ROOM_DEFAULT, y1=FIG["room_bottom"]) if FIG.get("room_bottom") else None
            old = None
            sf = next((f for f in PAGE["figures"] if f["id"] == FIG.get("start_from")), None)
            if sf:                                              # the first frame is the last frame of the stories clip: its story map
                new_title, new_rect = house_title(FIG["title"])
                title_ids = {id(m_) for g in [new_title, new_rect] for m_ in g.get_family()}
                old_title, old_rect = house_title(sf["title"])
                cols_, arrows_, owners_, targets_ = layout_story_map(sf["stages"])
                chips_ = VGroup()
                for st_ in sf["stories"]:
                    if st_.get("person") is not None and st_["id"] in targets_:
                        tx_, ty_, ix_ = targets_[st_["id"]]
                        chips_.add(chip_mob(st_["id"], edge_of(sf["people"][st_["person"]]), tx_, ty_), story_map_icon(sf["people"][st_["person"]], ix_, ty_))
                self.add(old_rect, old_title, cols_, arrows_, owners_, chips_)
                self.wait(CHAIN["hold_s"])
                self.play(FadeOut(old_title), FadeOut(old_rect), run_time=0.5, rate_func=EVEN)
                self.play(FadeIn(new_title, shift=DOWN * 0.12), run_time=CHAIN["title_s"], rate_func=SOFT)
                self.play(GrowFromEdge(new_rect, LEFT), run_time=0.5, rate_func=EVEN)
                self.bring_to_front(new_title)
                old = {"cols": cols_, "gone": VGroup(cols_, arrows_, owners_, chips_)}
            for n_, stage in enumerate(FIG["stages"]):
                if n_:                                          # the part before leaves upward, then the next one starts
                    gone = [m_ for m_ in self.mobjects if id(m_) not in title_ids]
                    self.play(*[FadeOut(m_, shift=UP * SEQUENCE["drift"]) for m_ in gone], run_time=SEQUENCE["out_s"], rate_func=EVEN)
                if n_ == 0 and old is not None and stage.get("kind") == "pipeline":
                    self.pipeline_scene(stage, old)
                else:
                    self.embed(stage, room_, stage.get("kind") or "drawing")

        # ------------------------------------------------------------------ source line
        source_text = "SOURCE · " + PROJECT + (" · " + FIG["section"].upper() if FIG.get("section") else "")
        source = txt(source_text, 14, look.DIM)
        if source.width / U > 1728:
            source = txt(source_text, 14 * 1728 / (source.width / U), look.DIM)
        source.move_to(at_px(1840, 994), aligned_edge=RIGHT)
        if "source" not in HIDE and not EMBED:
            self.play(FadeIn(source, rate_func=EVEN), run_time=0.8)

        # ------------------------------------------------------------------ focus: only when the page marks something
        marked_arrows = [(n, s, m) for n, (s, m) in enumerate(built) if s["kind"] in ("arrow", "guide") and s["dash"]] if not EMBED else []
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
        if FIG.get("highlight_names") and box_mobs:                # the drawing holds, then each named container takes the red/orange in turn (record section 48)
            box_steps = [st for st in FIG["steps"] if st["kind"] == "box"]
            wanted = {re.sub(r"\s+", " ", n_).strip().lower(): None for n_ in FIG["highlight_names"]}
            found = {}
            for st, (r_, mob_) in zip(box_steps, box_mobs):
                nm_ = re.sub(r"\s+", " ", st["texts"][0]["text"]).strip().lower() if st["texts"] else ""
                if nm_ in wanted and nm_ not in found:
                    found[nm_] = (st, mob_)
            self.wait(CHAIN["agent_hold_s"])
            previous = None
            for n_ in FIG["highlight_names"]:
                hit = found.get(re.sub(r"\s+", " ", n_).strip().lower())
                if hit is None:
                    note(f'{FIG["id"]}: no box named "{n_}" in this drawing; it is not highlighted.')
                    continue
                st, mob_ = hit
                anims = [mob_[0][0].animate.set_fill(look.VERM_DARK, opacity=1), mob_[0][1].animate.set_stroke(look.VERM, width=stroke(2.5))]
                anims += [m_.animate.set_color(look.INK) for m_ in mob_[1:]]
                if previous is not None:
                    anims += previous
                self.play(*anims, run_time=CHAIN["agent_hl_s"], rate_func=EVEN)
                sty = style_for(st["rect"]["stroke"], st["rect"]["fill"])
                previous = [mob_[0][0].animate.set_fill(sty["fill"], opacity=1), mob_[0][1].animate.set_stroke(sty["edge"], width=stroke(1 if sty is look.NEUTRAL else 2))]
                previous += [mob_[1].animate.set_color(sty["name"])] + ([m_.animate.set_color(sty["sub"]) for m_ in mob_[2:]])
                self.wait(CHAIN["agent_each_s"])
            if previous:
                self.play(*previous, run_time=CHAIN["agent_hl_s"], rate_func=EVEN)
        if EMBED:
            return
        self.wait(MOTION["hold_s"])
        for item in EDITS.get("size", []) if KIND == "drawing" and "size" in EXPLICIT else []:
            for w in item["words"]:
                if " ".join(w.split()).lower() not in SIZED:
                    note(f'{FIG["id"]}: the text "{w}" for size was not found in this clip.')
        if NOTES_FILE and NOTES:
            with open(NOTES_FILE, "a", encoding="utf-8") as f:
                f.write("\n".join(NOTES) + "\n")
