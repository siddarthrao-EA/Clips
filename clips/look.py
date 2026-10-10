"""The house look (decision record section 16): palette, colour groups and the few rules that need no drawing.
Pure Python, so run.py can use it without Manim. Reference: docs/look/sludge_fig72_scene.py."""
import colorsys, re

BG, INK, SUB, DIM = "#0f1714", "#f1eee6", "#a8bcb0", "#7f948a"
SOFT_LINE, VERM, VERM_DARK = "#cfd8d1", "#e0482b", "#bc3419"
DISPLAY, MONO = "Unbounded", "IBM Plex Mono"
FONT_FILES = [      # free fonts, fetched onto the Surface (name on disk, address)
    ("Unbounded[wght].ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/unbounded/Unbounded%5Bwght%5D.ttf"),
    ("IBMPlexMono-Regular.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexmono/IBMPlexMono-Regular.ttf"),
    ("IBMPlexMono-Bold.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexmono/IBMPlexMono-Bold.ttf"),
]
FONT_FAMILIES = [DISPLAY, MONO]

# One entry per colour group, in the order groups first appear in a project: mint, vermilion, pink, cyan, lavender, amber.
SLOTS = [
    {"fill": "#14201c", "edge": "#8fd1a3", "name": INK, "sub": SUB},
    {"fill": VERM_DARK, "edge": VERM, "name": INK, "sub": "#f7d9d2"},
    {"fill": "#f3a3ba", "edge": "#f3a3ba", "name": "#1a1210", "sub": "#4a2c34"},
    {"fill": "#14201c", "edge": "#3bb8d9", "name": INK, "sub": SUB},
    {"fill": "#14201c", "edge": "#b9a7f0", "name": INK, "sub": SUB},
    {"fill": "#14201c", "edge": "#e8c870", "name": INK, "sub": SUB},
]
NEUTRAL = {"fill": "#1b2b26", "edge": "#3d5a4f", "name": INK, "sub": SUB}
NEUTRAL_KEY = "neutral"


def _rgb(colour):
    found = re.fullmatch(r"#([0-9a-f]{6})", (colour or "").strip().lower())
    return tuple(int(found.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4)) if found else None


def parse_colour(value):
    """(hex colour or 'none', opacity, understood) from a computed CSS colour."""
    v = (value or "").strip().lower()
    if v in ("", "none", "transparent"):
        return "none", 1.0, True
    if v.startswith("#"):
        return (v if len(v) == 7 else "#" + "".join(c * 2 for c in v[1:4])), 1.0, True
    found = re.match(r"rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)", v)
    scale = 1
    if not found:
        found, scale = re.match(r"color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+%?))?\s*\)", v), 255
    if not found:
        return "none", 1.0, False                      # a gradient or pattern: not drawn
    alpha = found.group(4) or "1"
    alpha = float(alpha[:-1]) / 100 if alpha.endswith("%") else float(alpha)
    r, g, b = (max(0, min(255, round(float(found.group(i)) * scale))) for i in (1, 2, 3))
    return f"#{r:02x}{g:02x}{b:02x}", alpha, True


def is_colourful(colour, floor=0.15):
    """A colour that carries meaning (not white, grey, black, none)."""
    rgb = _rgb(colour)
    if not rgb:
        return False
    _, saturation, value = colorsys.rgb_to_hsv(*rgb)
    return saturation >= floor and value >= 0.25               # a near-black is a dark neutral, whatever its tint


def key_of(*colours):
    """The colour group of a shape: the first colour among those given (outline first, then fill) that is not neutral."""
    for colour in colours:
        if is_colourful(colour):
            return colour.lower()
    return NEUTRAL_KEY


def group_keys(figure):
    """Colour groups of a figure, in the order its steps come."""
    if figure.get("kind") == "cards":
        for card in figure["cards"]:
            yield card["key"]
        return
    if figure.get("kind") == "callouts":
        for beat in figure["beats"]:
            if beat.get("person"):
                yield beat["person"]["key"]
        for person in (figure.get("thread") or {}).get("people", []):
            yield person["key"]
        return
    if figure.get("kind") == "stats":
        for st in figure["stats"]:
            yield st["key"]
        return
    if figure.get("kind") in ("statement", "sequence"):
        return
    if figure.get("kind") in ("profiles", "stories"):
        for person in figure["people"]:
            yield person["key"]
        return
    if figure.get("kind") == "intro":
        for stat in figure["stats"]:
            yield key_of(stat["color"])
        return
    for step in figure["steps"]:
        kind = step["kind"]
        if kind == "box":
            yield key_of(step["rect"]["stroke"], step["rect"]["fill"])
        elif kind == "dot":
            yield key_of(step["stroke"], step["fill"])
        elif kind in ("arrow", "path", "polyline", "guide") and not step.get("dash"):
            yield key_of(step["stroke"])
        if kind in ("labels", "box", "dot"):
            for text in step.get("texts", []):
                yield key_of(text["fill"])


def is_red_family(key):
    """A red or coral colour (the page's 'cost of inaction' colour): hue near red, clearly saturated."""
    rgb = _rgb(key)
    if not rgb:
        return False
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    return (h * 360 <= 18 or h * 360 >= 345) and s >= 0.55 and v >= 0.4


def assign_groups(pages):
    """{colour: slot number} for a whole project, by order of first appearance across its pages (they are given in order).
    Neutral is not a group. Returns (groups, how many groups there are)."""
    groups = {}
    for page in pages:
        for figure in page["figures"]:
            for key in group_keys(figure):
                if key != NEUTRAL_KEY and key not in groups:
                    groups[key] = len(groups)
    return groups


MINT_SOLID = {"fill": "#2f7a54", "edge": "#8fd1a3", "name": INK, "sub": "#d4efdc"}      # the mint as strong as the orange, for a pair that is compared (record section 51)


def style_of(groups, key):
    if key == NEUTRAL_KEY or key not in groups:
        return NEUTRAL
    if groups[key] == "mint-solid":
        return MINT_SOLID
    return SLOTS[groups[key] % len(SLOTS)]


def project_title(name):
    """'the-autonomous-hr' becomes 'THE AUTONOMOUS HR'."""
    return re.sub(r"[-_]+", " ", name).upper()
