"""Read stage (pure Python): pull the theme and the SVG figures out of a saved web page.

A figure becomes a list of steps. Boxes keep the order of the figure's own code. Each arrow is moved so that it
appears before the later of the two boxes it joins (decided 2026-10-06), and a label sitting on an arrow moves with it:
  box    : a rectangle plus the texts that follow it and sit inside it
  labels : texts that are not inside the rectangle before them
  arrow  : a line, or a straight two-point path (with or without an arrow head)
  path   : a free curve
  dot    : a circle or ellipse
  polyline : a line chart
  guide  : a headless line after a polyline (a marker on a chart)
Coordinates stay in the figure's own units; the drawer scales them to the screen.

With `styles` (what the browser measured, see browser_read.py) every shape takes its colours, line width, dashes, arrow
head and fonts from the page's computed style, so styling done in the page's CSS classes is not lost."""
import json, re, sys
from bs4 import BeautifulSoup, NavigableString

from . import htmlparts, layout, look

SHAPES = ("rect", "text", "line", "path", "circle", "ellipse", "polyline")
NOT_SHAPES = {"defs", "marker", "clippath", "mask", "pattern", "symbol"}     # parts of a drawing that are not drawn themselves
INHERITED = ("font-size", "fill", "font-family", "font-weight", "letter-spacing", "text-anchor", "opacity")


def _num(value, default=0.0):
    try:
        return float(re.sub(r"[a-z%]+$", "", str(value).strip()))
    except (TypeError, ValueError):
        return default


def theme(html):
    """Colours and fonts from the page's own style sheet. var(--x) is resolved; first font of each list wins."""
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, flags=re.S))
    variables = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", css))

    def resolve(value):
        for _ in range(5):
            found = re.search(r"var\((--[\w-]+)\)", value or "")
            if not found:
                break
            value = value.replace(found.group(0), variables.get(found.group(1), "").strip())
        return (value or "").strip()

    def rule(selectors, prop):
        for sel in selectors:
            for body in re.findall(r"(?:^|[},\s])" + re.escape(sel) + r"\s*(?:,[^{]*)?\{([^}]*)\}", css):
                found = re.search(r"(?:^|;)\s*" + prop + r"\s*:\s*([^;]+)", body)
                if found:
                    return resolve(found.group(1))
        return ""

    def first_font(value):
        return value.split(",")[0].strip().strip("'\"") if value else ""

    return {
        "background": rule(["body", "html"], "background(?:-color)?") or "#ffffff",
        "text": rule(["body", "html"], "color") or "#111111",
        "body_font": first_font(rule(["body", "html"], "font-family")),
        "heading_font": first_font(rule(["h1", ".doc-title", "h2", ".section-heading"], "font-family")),
        "fonts_link": (re.findall(r'href="(https://fonts\.googleapis\.com/css2[^"]+)"', html) or [""])[0].replace("&amp;", "&"),
    }


_colour = look.parse_colour


def _styled(attrs, st, problems):
    """The shape's attributes, with what the browser measured laid over them."""
    a = dict(attrs)
    fill, fill_alpha, ok_fill = _colour(st.get("fill"))
    stroke, stroke_alpha, ok_stroke = _colour(st.get("stroke"))
    if not (ok_fill and ok_stroke):
        problems.add("a gradient or pattern colour")
    dash = re.sub(r"[a-z%]+", "", (st.get("strokeDasharray") or "").lower()).replace(",", " ").strip()
    a.update({"fill": fill, "stroke": stroke, "stroke-width": st.get("strokeWidth") or "1",
              "stroke-dasharray": "" if dash in ("none", "") else " ".join(dash.split()), "opacity": st.get("opacity") or "1",
              "fill_opacity": fill_alpha * _num(st.get("fillOpacity"), 1.0),
              "stroke_opacity": stroke_alpha * _num(st.get("strokeOpacity"), 1.0)})
    if (st.get("markerEnd") or "none") != "none":
        a["marker-end"] = "1"
    else:
        a.pop("marker-end", None)
    if "fontFamily" in st:
        a.update({"font-family": st["fontFamily"], "font-size": st.get("fontSize") or "10", "font-weight": st.get("fontWeight") or "400",
                  "letter-spacing": st.get("letterSpacing") or "0", "text-anchor": st.get("textAnchor") or "start"})
    return a


def _op(a, which):
    """Opacity of a shape's own fill or stroke: its own opacity (and every group around it) times the colour's see-through part."""
    return _num(a.get("opacity"), 1.0) * _num(a.get(which + "_opacity"), 1.0)


def _caption(svg):
    """The last two lines of text just before the figure, inside the nearest block that has any: [(text, node)]."""
    node = svg
    for _ in range(4):
        parent = node.parent
        if parent is None:
            break
        lines = []
        for sibling in parent.children:
            if sibling is node:
                break
            text = sibling if isinstance(sibling, NavigableString) else sibling.get_text(" ")
            text = re.sub(r"\s+", " ", str(text)).strip()
            if text:
                lines.append((text, None if isinstance(sibling, NavigableString) else sibling))
        if lines:
            return lines[-2:]
        node = parent
    return []


def _emphasis(node):
    """Words the page itself emphasises inside a heading: bold, italic or marked text, or text with its own colour."""
    if node is None or not hasattr(node, "find_all"):
        return []
    words = []
    for tag in node.find_all(True):
        style = (tag.get("style") or "").lower().replace(" ", "")
        if tag.name in ("em", "i", "strong", "b", "mark") or "font-style:italic" in style or "color:" in style:
            words += [w for w in re.split(r"\s+", tag.get_text(" ").strip()) if w]
    return words


def _items(node, inherited):
    """Shapes in code order. Groups are opened up; their settings pass down to what is inside."""
    for child in node.children:
        name = getattr(child, "name", None)
        if name in (None, "defs", "title", "desc", "marker"):
            continue
        attrs = dict(inherited)
        attrs.update({k: v for k, v in child.attrs.items() if isinstance(v, str)})
        if name == "g":
            yield from _items(child, {k: v for k, v in attrs.items() if k in INHERITED})
        elif name in SHAPES:
            yield name, attrs, re.sub(r"\s+", " ", child.get_text()).strip() if name == "text" else "", child


NEAR_BOX, NEAR_ARROW = 12.0, 20.0     # in the figure's own units


def _gap(px, py, r):
    """Distance from a point to a rectangle (0 when the point is inside it)."""
    dx = max(r["x"] - px, 0, px - (r["x"] + r["w"]))
    dy = max(r["y"] - py, 0, py - (r["y"] + r["h"]))
    return (dx * dx + dy * dy) ** 0.5


def _to_line(px, py, a):
    """Distance from a point to an arrow's line."""
    vx, vy = a["x2"] - a["x1"], a["y2"] - a["y1"]
    along = max(0.0, min(1.0, ((px - a["x1"]) * vx + (py - a["y1"]) * vy) / ((vx * vx + vy * vy) or 1.0)))
    return ((px - a["x1"] - along * vx) ** 2 + (py - a["y1"] - along * vy) ** 2) ** 0.5


def arrows_first(steps):
    """Move every arrow to just before the later of the two boxes it joins, so a box never waits for its arrow.
    An arrow that points back to an earlier box comes straight after the box it leaves. Labels on an arrow go with it."""
    boxes = [s for s in steps if s["kind"] == "box"]
    arrows = [s for s in steps if s["kind"] == "arrow"]

    def box_at(px, py):
        near = [(_gap(px, py, b["rect"]), b["rect"]["w"] * b["rect"]["h"], i) for i, b in enumerate(boxes)]
        near = [n for n in near if n[0] <= NEAR_BOX]
        return min(near)[2] if near else None

    before, after, kept = {}, {}, []            # box number -> arrows shown just before / just after it
    riders = {id(a): [] for a in arrows}        # labels that travel with an arrow
    for s in steps:
        if s["kind"] != "labels":
            continue
        stay = []
        for t in s["texts"]:
            close = [(_to_line(t["x"], t["y"], a), n) for n, a in enumerate(arrows)]
            close = [c for c in close if c[0] <= NEAR_ARROW]
            (riders[id(arrows[min(close)[1]])] if close else stay).append(t)
        s["texts"] = stay
    for a in arrows:
        src, dst = box_at(a["x1"], a["y1"]), box_at(a["x2"], a["y2"])
        if dst is not None and (src is None or dst >= src):
            before.setdefault(dst, []).append(a)
        elif src is not None:
            after.setdefault(src, []).append(a)
        else:
            a["_stay"] = True

    def with_riders(a):
        return [a] + ([{"kind": "labels", "texts": riders[id(a)], "rider": True}] if riders[id(a)] else [])

    out, n = [], -1
    for s in steps:
        if s["kind"] == "box":
            n += 1
            for a in before.get(n, []):
                out += with_riders(a)
            out.append(s)
            for a in after.get(n, []):
                out += with_riders(a)
        elif s["kind"] == "arrow":
            if s.pop("_stay", False):
                out += with_riders(s)
        elif s["kind"] != "labels" or s["texts"]:
            out.append(s)
    return out


def guides(steps):
    """A line without a head that comes after a line chart is a marker on that chart, not a connection."""
    seen = False
    for s in steps:
        seen = seen or s["kind"] == "polyline"
        if seen and s["kind"] == "arrow" and not s["head"]:
            s["kind"] = "guide"
    return steps


NEAR_DOT = 40.0


def timeline(steps):
    """Dots sitting on a horizontal line are a timeline: they appear left to right, each with the label next to it,
    straight after the line. Other dots stay where the code has them."""
    for axis_at, axis in enumerate(steps):
        if axis["kind"] != "arrow" or axis["head"] or abs(axis["y1"] - axis["y2"]) > 1:
            continue
        low, high = sorted((axis["x1"], axis["x2"]))
        on = [i for i, s in enumerate(steps) if s["kind"] == "dot" and abs(s["cy"] - axis["y1"]) <= max(s["rx"], s["ry"]) + 4
              and low - s["rx"] <= s["cx"] <= high + s["rx"]]
        if len(on) < 2:
            continue
        dots = [steps[i] for i in on]
        for s in steps:
            if s["kind"] != "labels":
                continue
            stay = []
            for t in s["texts"]:
                close = [(((t["x"] - d["cx"]) ** 2 + (t["y"] - d["cy"]) ** 2) ** 0.5, n) for n, d in enumerate(dots)]
                close = [c for c in close if c[0] <= NEAR_DOT]
                (dots[min(close)[1]]["texts"] if close else stay).append(t)
            s["texts"] = stay
        rest = [s for i, s in enumerate(steps) if i not in on and not (s["kind"] == "labels" and not s["texts"])]
        at = rest.index(axis) + 1
        return rest[:at] + sorted(dots, key=lambda d: d["cx"]) + rest[at:]
    return steps


def _points(text):
    numbers = [_num(v) for v in re.split(r"[ ,]+", (text or "").strip()) if v]
    return list(zip(numbers[0::2], numbers[1::2]))


def _straight(d):
    """The two ends of a path that is one straight line (M x y L x y), or None."""
    found = re.fullmatch(r"\s*M\s*(-?[\d.]+)[ ,]+(-?[\d.]+)\s*L\s*(-?[\d.]+)[ ,]+(-?[\d.]+)\s*", d or "")
    return [float(v) for v in found.groups()] if found else None


def panel_labels(steps):
    """A box that holds a chart (a line inside it and no other box) is a panel: the texts written in it stay where the page puts them, as labels, and are
    not centred in the box like the text of a card (record section 50)."""
    def pts(t):
        return t.get("points") if t["kind"] == "polyline" else ([(t["x1"], t["y1"]), (t["x2"], t["y2"])] if t["kind"] == "guide" and "x1" in t else None)

    out = []
    for i, st in enumerate(steps):
        out.append(st)
        if st["kind"] != "box" or not st["texts"]:
            continue
        r, later = st["rect"], steps[i + 1:]
        within = lambda x, y: r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["h"]
        lines = [t for t in later if pts(t) and all(within(x, y) for x, y in pts(t))]
        boxes = [t for t in later if t["kind"] == "box" and within(t["rect"]["x"], t["rect"]["y"])]
        if lines and not boxes:
            out.append({"kind": "labels", "texts": [dict(t, bold=t.get("bold", False)) for t in st["texts"]]})
            st["texts"] = []
    return out


def figure(svg, index, styles=None, problems=None):
    problems = set() if problems is None else problems
    box = [_num(v) for v in re.split(r"[ ,]+", (svg.get("viewbox") or "").strip()) if v] or [0, 0, 100, 100]
    root = {k: v for k, v in svg.attrs.items() if k in INHERITED and isinstance(v, str)}
    steps, open_rect, skipped = [], None, []
    for name, a, words, tag in _items(svg, root):
        if styles is not None and id(tag) in styles:
            a = _styled(a, styles[id(tag)], problems)
        if name == "rect":
            open_rect = {"x": _num(a.get("x")), "y": _num(a.get("y")), "w": _num(a.get("width")), "h": _num(a.get("height")),
                         "rx": _num(a.get("rx")), "fill": a.get("fill", "none"), "stroke": a.get("stroke", "none"),
                         "stroke_width": _num(a.get("stroke-width"), 1.0), "dash": a.get("stroke-dasharray", ""),
                         "opacity": _num(a.get("opacity"), 1.0), "fill_opacity": _num(a.get("fill_opacity"), 1.0),
                         "stroke_opacity": _num(a.get("stroke_opacity"), 1.0)}
            steps.append({"kind": "box", "rect": open_rect, "texts": []})
        elif name == "text":
            if not words:
                continue
            t = {"x": _num(a.get("x")), "y": _num(a.get("y")), "text": words, "size": _num(a.get("font-size"), 10.0),
                 "fill": a.get("fill", "#000000"), "anchor": a.get("text-anchor", "start"),
                 "bold": str(a.get("font-weight", "")) in ("bold", "600", "700", "800", "900"),
                 "spacing": _num(a.get("letter-spacing")), "opacity": _op(a, "fill"),
                 "font": str(a.get("font-family", "")).split(",")[0].strip().strip("'\"")}
            if t["fill"] == "none":
                t["fill"] = "#000000"
            m_ = re.search(r"rotate\(\s*(-?[\d.]+)", str(tag.get("transform", ""))) if tag is not None else None
            if m_ and round(abs(float(m_.group(1)))) % 180 == 90:                 # text written along a vertical band (record section 48)
                t["rotate"] = -90 if round(float(m_.group(1))) in (-90, 270) else 90
            r = open_rect
            inside = r and r["x"] <= t["x"] <= r["x"] + r["w"] and r["y"] <= t["y"] <= r["y"] + r["h"]
            if inside and steps[-1]["kind"] == "box":
                steps[-1]["texts"].append(t)
            elif steps and steps[-1]["kind"] == "labels":
                steps[-1]["texts"].append(t)
            else:
                steps.append({"kind": "labels", "texts": [t]})
        elif name in ("line", "path") and (name == "line" or _straight(a.get("d"))):
            x1, y1, x2, y2 = ([_num(a.get(k)) for k in ("x1", "y1", "x2", "y2")] if name == "line" else _straight(a.get("d")))
            steps.append({"kind": "arrow", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "stroke": a.get("stroke", "#000000"),
                          "stroke_width": _num(a.get("stroke-width"), 1.0), "head": bool(a.get("marker-end")),
                          "dash": a.get("stroke-dasharray", ""), "opacity": _op(a, "stroke")})
        elif name == "path":
            if a.get("marker-end"):
                skipped.append("an arrow head on a bent line")
            steps.append({"kind": "path", "d": a.get("d", ""), "stroke": a.get("stroke", "none"), "fill": a.get("fill", "none"),
                          "stroke_width": _num(a.get("stroke-width"), 1.0), "dash": a.get("stroke-dasharray", ""),
                          "opacity": _op(a, "stroke")})
        elif name == "polyline":
            points = _points(a.get("points"))
            if len(points) >= 2:
                steps.append({"kind": "polyline", "points": points, "stroke": a.get("stroke", "none"),
                              "stroke_width": _num(a.get("stroke-width"), 1.0), "dash": a.get("stroke-dasharray", ""),
                              "opacity": _op(a, "stroke")})
        elif name in ("circle", "ellipse"):
            rx = _num(a.get("r")) if name == "circle" else _num(a.get("rx"))
            ry = rx if name == "circle" else _num(a.get("ry"))
            steps.append({"kind": "dot", "cx": _num(a.get("cx")), "cy": _num(a.get("cy")), "rx": rx, "ry": ry,
                          "fill": a.get("fill", "none"), "stroke": a.get("stroke", "none"),
                          "stroke_width": _num(a.get("stroke-width"), 1.0), "dash": a.get("stroke-dasharray", ""),
                          "opacity": _num(a.get("opacity"), 1.0), "fill_opacity": _num(a.get("fill_opacity"), 1.0),
                          "stroke_opacity": _num(a.get("stroke_opacity"), 1.0), "texts": []})
    for other in svg.find_all(["polygon", "image", "use"]):
        if not any(p.name in NOT_SHAPES for p in other.parents):
            skipped.append(other.name)
    steps = arrows_first(timeline(guides(panel_labels(steps))))
    caption = _caption(svg)
    label = caption[0][0] if len(caption) > 1 else ""
    heading = caption[0][1] if len(caption) > 1 else (caption[-1][1] if caption else None)    # the line used as the title
    section = svg.find_previous("h2") or svg.find_previous(["h1", "h3"])      # the section the figure sits under
    fig = {"id": f"figure-{index:02d}", "label": label, "title": caption[-1][0] if caption else "",
           "emphasis": _emphasis(heading), "section": re.sub(r"\s+", " ", section.get_text(" ")).strip() if section else "",
           "viewbox": box, "steps": steps, "not_drawn": sorted(set(skipped))}
    fig["layout_notes"] = layout.tidy(fig)                      # right-angle arrows, overlaps nudged apart (record section 18)
    return fig


def _shapes(svg):
    return [t for t in svg.find_all(SHAPES) if not any(p.name in NOT_SHAPES for p in t.parents)]


def _match(soup_svgs, measured, notes):
    """Pair every shape the reader sees with what the browser measured for it, or say why not."""
    if measured is None:
        return [None] * len(soup_svgs)
    if len(measured) != len(soup_svgs):
        notes.append("The browser and the reader found a different number of drawings on the page, so the page's own "
                     "style rules were not applied. Colours come from the shapes' own attributes.")
        return [None] * len(soup_svgs)
    out, skipped = [], 0
    for svg, got in zip(soup_svgs, measured):
        tags = _shapes(svg)
        if len(tags) != len(got):
            skipped += 1
            out.append(None)
        else:
            out.append({id(t): st for t, st in zip(tags, got)})
    if skipped:
        notes.append(f"{skipped} drawing(s) were built by the page's own script, so the page's style rules could not be "
                     "matched to them; their colours come from the shapes' own attributes.")
    return out


def read(html, measured=None):
    """measured: what browser_read.py wrote (a list per drawing of one style per shape), or None.
    Returns the theme, the figures, and notes: why something was not drawn or was drawn differently."""
    soup = BeautifulSoup(html, "html.parser")
    notes, problems = [], set()
    parts = None
    if isinstance(measured, dict):                           # the browser step gives {"styles": ..., "parts": ...}
        measured, parts = measured.get("styles"), measured.get("parts")
    svgs = soup.find_all("svg")
    paired = _match(svgs, measured, notes)
    figures, left_out = [], []
    for position, svg in enumerate(svgs):
        if not svg.find(["rect", "line", "path", "text", "circle", "ellipse", "polyline"]):
            continue
        fig = figure(svg, len(figures) + len(left_out) + 1, paired[position], problems)
        (figures if len(fig["steps"]) >= 2 else left_out).append(fig)
    for fig in figures:
        notes.extend(fig.get("layout_notes", []))
    for fig in left_out:
        notes.append(f'{fig["id"]} ({fig["title"] or "no caption"}) was left out: it has fewer than two steps to assemble'
                     + (f' and contains {", ".join(fig["not_drawn"])}, which are not drawn.' if fig["not_drawn"] else "."))
    if problems:
        notes.append("Some shapes use " + " and ".join(sorted(problems)) + ", which is not drawn (drawn without colour).")
    listed = []
    if parts:
        html_figures, listed = htmlparts.build(parts, notes)
        htmlparts.link_profile_colours(html_figures, figures)
        htmlparts.link_callout_people(html_figures)
        html_figures = htmlparts.link_story_people(html_figures, notes)
        html_figures = htmlparts.link_chains(html_figures, figures)
        html_figures = htmlparts.link_dashboards(html_figures, figures, parts.get("sections", []))
        htmlparts.link_statement_support(html_figures, figures)
        html_figures = htmlparts.link_sequences(html_figures)
        figures.extend(html_figures)
    return {"theme": theme(html), "figures": figures, "notes": notes, "listed": listed}


if __name__ == "__main__":
    measured = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else None     # the browser step's output
    page = read(open(sys.argv[1], encoding="utf-8").read(), measured)
    for note in page["notes"]:
        print("note:", note)
    page.pop("notes")
    json.dump(page, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("theme:", page["theme"])
    for f in page["figures"]:
        kinds = [s["kind"] for s in f["steps"]]
        print(f["id"], "|", f["label"], "|", f["title"], "|", {k: kinds.count(k) for k in sorted(set(kinds))}, "| not drawn:", f["not_drawn"])
