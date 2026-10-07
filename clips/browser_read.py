"""Browser step: open the page in headless Chromium and write down, for every drawing on it, the style the page's own
CSS gives each shape (colours, line width, dashes, arrow head, fonts). The reader (read_page.py) lays this over the
shapes' attributes, so a figure styled by CSS classes looks as it does on the page.

Runs with ~/measure-env/bin/python (Playwright and Chromium live there, apart from Manim's environment).
Usage:  python -m clips.browser_read <link> <out.json> [path to a Chromium to use]
The output is a list with one entry per <svg> in the page, each a list with one style per shape, in document order
(rect, text, line, path, circle, ellipse, polyline; shapes inside defs, markers and the like are left out)."""
import json, sys
from playwright.sync_api import sync_playwright

READ = """() => {
  const SKIP = 'defs, marker, clipPath, mask, pattern, symbol';
  const own = e => { let o = 1; for (let n = e; n && n.tagName.toLowerCase() !== 'svg'; n = n.parentElement) o *= parseFloat(getComputedStyle(n).opacity); return o; };
  return [...document.querySelectorAll('svg')].map(svg =>
    [...svg.querySelectorAll('rect,text,line,path,circle,ellipse,polyline')].filter(e => !e.closest(SKIP)).map(e => {
      const c = getComputedStyle(e);
      return {fill: c.fill, stroke: c.stroke, strokeWidth: c.strokeWidth, strokeDasharray: c.strokeDasharray, markerEnd: c.markerEnd,
              opacity: String(own(e)), fillOpacity: c.fillOpacity, strokeOpacity: c.strokeOpacity,
              fontFamily: c.fontFamily, fontSize: c.fontSize, fontWeight: c.fontWeight, letterSpacing: c.letterSpacing, textAnchor: c.textAnchor};
    }));
}"""


def main(link, out, exe=None):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(link, wait_until="load", timeout=60000)
            page.evaluate("document.fonts.ready")
            styles = page.evaluate(READ)
        finally:
            browser.close()
    json.dump(styles, open(out, "w", encoding="utf-8"))
    print(len(styles), "drawings,", sum(len(s) for s in styles), "shapes")


if __name__ == "__main__":
    main(*sys.argv[1:4])
