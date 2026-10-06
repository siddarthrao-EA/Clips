"""Read stage (pure Python): pull the theme and the SVG figures out of a saved web page.

A figure becomes a list of steps in exactly the order of the figure's own code:
  box    : a rectangle plus the texts that follow it and sit inside it
  labels : texts that are not inside the rectangle before them
  arrow  : a line (with or without an arrow head)
  path   : a free curve
Coordinates stay in the figure's own units; the drawer scales them to the screen."""
import json, re, sys
from bs4 import BeautifulSoup, NavigableString

SHAPES = ("rect", "text", "line", "path")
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


def _caption(svg):
    """The lines of text just before the figure, inside the nearest block that has any."""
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
                lines.append(text)
        if lines:
            return lines[-2:]
        node = parent
    return []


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
            yield name, attrs, re.sub(r"\s+", " ", child.get_text()).strip() if name == "text" else ""


def figure(svg, index):
    box = [_num(v) for v in re.split(r"[ ,]+", (svg.get("viewbox") or "").strip()) if v] or [0, 0, 100, 100]
    root = {k: v for k, v in svg.attrs.items() if k in INHERITED and isinstance(v, str)}
    steps, open_rect, skipped = [], None, []
    for name, a, words in _items(svg, root):
        if name == "rect":
            open_rect = {"x": _num(a.get("x")), "y": _num(a.get("y")), "w": _num(a.get("width")), "h": _num(a.get("height")),
                         "rx": _num(a.get("rx")), "fill": a.get("fill", "none"), "stroke": a.get("stroke", "none"),
                         "stroke_width": _num(a.get("stroke-width"), 1.0), "dash": a.get("stroke-dasharray", ""),
                         "opacity": _num(a.get("opacity"), 1.0)}
            steps.append({"kind": "box", "rect": open_rect, "texts": []})
        elif name == "text":
            if not words:
                continue
            t = {"x": _num(a.get("x")), "y": _num(a.get("y")), "text": words, "size": _num(a.get("font-size"), 10.0),
                 "fill": a.get("fill", "#000000"), "anchor": a.get("text-anchor", "start"),
                 "bold": str(a.get("font-weight", "")) in ("bold", "600", "700", "800", "900"),
                 "spacing": _num(a.get("letter-spacing")), "opacity": _num(a.get("opacity"), 1.0),
                 "font": a.get("font-family", "").split(",")[0].strip().strip("'\"")}
            r = open_rect
            inside = r and r["x"] <= t["x"] <= r["x"] + r["w"] and r["y"] <= t["y"] <= r["y"] + r["h"]
            if inside and steps[-1]["kind"] == "box":
                steps[-1]["texts"].append(t)
            elif steps and steps[-1]["kind"] == "labels":
                steps[-1]["texts"].append(t)
            else:
                steps.append({"kind": "labels", "texts": [t]})
        elif name == "line":
            steps.append({"kind": "arrow", "x1": _num(a.get("x1")), "y1": _num(a.get("y1")), "x2": _num(a.get("x2")),
                          "y2": _num(a.get("y2")), "stroke": a.get("stroke", "#000000"),
                          "stroke_width": _num(a.get("stroke-width"), 1.0), "head": bool(a.get("marker-end")),
                          "dash": a.get("stroke-dasharray", ""), "opacity": _num(a.get("opacity"), 1.0)})
        elif name == "path":
            steps.append({"kind": "path", "d": a.get("d", ""), "stroke": a.get("stroke", "none"), "fill": a.get("fill", "none"),
                          "stroke_width": _num(a.get("stroke-width"), 1.0), "dash": a.get("stroke-dasharray", ""),
                          "opacity": _num(a.get("opacity"), 1.0)})
    for other in svg.find_all(["circle", "ellipse", "polygon", "polyline", "image", "use"]):
        skipped.append(other.name)
    caption = _caption(svg)
    return {"id": f"figure-{index:02d}", "label": caption[0] if len(caption) > 1 else "", "title": caption[-1] if caption else "",
            "viewbox": box, "steps": steps, "not_drawn": sorted(set(skipped))}


def read(html):
    soup = BeautifulSoup(html, "html.parser")
    figures = [figure(svg, i + 1) for i, svg in enumerate(s for s in soup.find_all("svg") if s.find(["rect", "line", "path", "text"]))]
    return {"theme": theme(html), "figures": [f for f in figures if len(f["steps"]) >= 2]}


if __name__ == "__main__":
    page = read(open(sys.argv[1], encoding="utf-8").read())
    json.dump(page, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("theme:", page["theme"])
    for f in page["figures"]:
        kinds = [s["kind"] for s in f["steps"]]
        print(f["id"], "|", f["label"], "|", f["title"], "|", {k: kinds.count(k) for k in sorted(set(kinds))}, "| not drawn:", f["not_drawn"])
