"""Measuring test (2026-10-08), not part of a run: open a page in headless Chromium, read the position, size, colours
and fonts of the page's parts, and report time, browser memory and temperature. Writes one JSON file.
Use: ~/measure-env/bin/python tools/measure_browser.py <link> <out.json>"""
import glob, json, os, sys, threading, time
from playwright.sync_api import sync_playwright

PARTS = "svg, table, canvas, .p-card, .us-card, .adr-card, .figure, .stat-label, .pipe-step, .callout-body, h1, h2, h3"
STYLE = ["color", "backgroundColor", "fontFamily", "fontSize", "fontWeight", "borderTopColor", "borderTopWidth", "borderRadius"]


def temp():
    values = []
    for path in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            values.append(int(open(path).read()) / 1000)
        except (OSError, ValueError):
            pass
    return max(values) if values else 0.0


def browser_memory_mb():
    total = 0
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            if b"chrom" in open(f"/proc/{pid}/cmdline", "rb").read():
                for line in open(f"/proc/{pid}/status"):
                    if line.startswith("VmRSS:"):
                        total += int(line.split()[1])
        except OSError:
            pass
    return total / 1024


peak = {"mem": 0.0, "temp": temp()}
stop = threading.Event()


def watch():
    while not stop.is_set():
        peak["mem"] = max(peak["mem"], browser_memory_mb())
        peak["temp"] = max(peak["temp"], temp())
        time.sleep(0.5)


address, out = sys.argv[1], sys.argv[2]
exe = sys.argv[3] if len(sys.argv) > 3 else None
threading.Thread(target=watch, daemon=True).start()
started, start_temp = time.time(), temp()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto(address, wait_until="networkidle", timeout=60000)
    loaded = time.time() - started
    parts = page.evaluate("""([sel, props]) => [...document.querySelectorAll(sel)].map(e => {
        const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        const style = {}; props.forEach(k => style[k] = c[k]);
        return {tag: e.tagName.toLowerCase(), cls: e.getAttribute('class') || '', x: Math.round(r.x + scrollX), y: Math.round(r.y + scrollY),
                w: Math.round(r.width), h: Math.round(r.height), text: (e.innerText || '').slice(0, 60), style};
    })""", [PARTS, STYLE])
    svg_shapes = page.evaluate("""() => [...document.querySelectorAll('svg')].map(s => [...s.querySelectorAll('rect,path,text,line,circle,ellipse,polyline')].filter(e => e.tagName != 'text' || e.textContent.trim()).slice(0, 1).map(e => {
        const c = getComputedStyle(e); return {tag: e.tagName, fill: c.fill, stroke: c.stroke, strokeWidth: c.strokeWidth, markerEnd: c.markerEnd};
    }))""")
    browser.close()
stop.set()
json.dump({"parts": parts, "svg_first_shapes": svg_shapes}, open(out, "w"), indent=1)
kinds = {}
for part in parts:
    kinds[part["tag"] + "." + part["cls"].split(" ")[0]] = kinds.get(part["tag"] + "." + part["cls"].split(" ")[0], 0) + 1
print("page loaded in %.1f s, whole test %.1f s" % (loaded, time.time() - started))
print("browser peak memory: %.0f MB   temperature: start %.0f C, peak %.0f C" % (peak["mem"], start_temp, peak["temp"]))
print("parts measured:", len(parts))
for name, count in sorted(kinds.items()):
    print("  ", name, count)
print("first shape of each svg (computed from the page's CSS):")
for shapes in svg_shapes:
    print("  ", shapes[0] if shapes else "-")
