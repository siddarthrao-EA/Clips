"""Pages of a project (pure Python, no browser): find the pages of a design-document set from its landing page, give
each a page number, and make the file name of each clip.

A project is the landing page plus every page it links to in the same folder of the same site (at most two clicks
deep). Other sites, other folders, anchors, PDFs and other files are not followed (decision record, section 14)."""
import re, unicodedata
from urllib.parse import urldefrag, urljoin, urlsplit, urlunsplit

MAX_PAGES, MAX_DEPTH = 30, 2


def normal(url):
    """The address without anchor or query; 'index.html' and the folder itself are the same page."""
    parts = urlsplit(urldefrag(url.strip())[0])
    path = re.sub(r"/index\.html?$", "/", parts.path) or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, "", ""))


def folder_of(url):
    path = urlsplit(url).path
    return path if path.endswith("/") else path.rsplit("/", 1)[0] + "/"


def wanted(url, landing):
    """Is this address a page of the project that starts at `landing`?"""
    a, b = urlsplit(url), urlsplit(landing)
    return (a.scheme in ("http", "https") and a.netloc == b.netloc and a.path.startswith(folder_of(landing))
            and (a.path.endswith("/") or a.path.lower().endswith((".html", ".htm"))))


def links(html, base):
    """Every link on a page as an absolute address, in the order of the page."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        href = a["href"].strip()
        if href and not href.startswith(("mailto:", "tel:", "javascript:", "#")):
            out.append(urljoin(base, href))
    return out


def discover(link, fetch, max_pages=MAX_PAGES, max_depth=MAX_DEPTH):
    """(pages, capped, problems). `fetch(address)` returns the page's html or raises. The landing page is first.
    capped is True when there are more than max_pages pages; then the list is only the first max_pages."""
    landing = normal(link)
    pages, depth, queue, problems, capped = [landing], {landing: 0}, [landing], [], False
    while queue:
        here = queue.pop(0)
        if depth[here] >= max_depth:
            continue
        try:
            html = fetch(here)
        except Exception as problem:
            problems.append(f"{here}: {str(problem)[:100]}")
            if here == landing:
                return [], False, problems
            continue
        for found in links(html, here):
            found = normal(found)
            if found in depth or not wanted(found, landing):
                continue
            if len(pages) >= max_pages:
                return pages, True, problems
            depth[found] = depth[here] + 1
            pages.append(found)
            queue.append(found)
    return pages, capped, problems


def numbered(pages):
    """[(page number, address)]. The number is the one in the file name (page-08.html is 8). The landing page is 1.
    A page without a number (page-glossary.html) gets the next free number after the highest one, in order."""
    taken, out = {}, {}
    if pages:
        taken[1], out[pages[0]] = pages[0], 1
    for url in pages[1:]:
        found = re.match(r"(?i)page[-_ ]?0*(\d+)", url.rstrip("/").rsplit("/", 1)[-1])
        if found and int(found.group(1)) not in taken:
            taken[int(found.group(1))] = url
            out[url] = int(found.group(1))
    top = max(taken) if taken else 1
    for url in pages:
        if url not in out:
            top += 1
            out[url] = top
    return sorted((n, u) for u, n in out.items())


def slug(*texts, words=4, longest=30):
    """A short readable name from a figure's label (or, if it has none, its heading): 'Fig. 1.1 — System Context' gives 'system-context'."""
    for text in texts:
        text = re.sub(r"(?i)^\s*(fig(ure)?\.?|table|tbl\.?)\s*[\d.]+\s*[—–:.\-]*\s*", "", text or "")
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
        parts = [w for w in re.split(r"[^a-z0-9]+", text) if w][:words]
        name = ""
        for w in parts:
            if len(name) + len(w) + (1 if name else 0) > longest:
                break
            name += ("-" if name else "") + w
        if name:
            return name
    return ""


def file_name(page_number, figure, kind="fig"):
    """page07_fig01_agent-topology; the item number is the figure's own number on its page (figure-08 is fig08).
    Card grids and tables: page07_cards02_..., page09_table01_..._part2."""
    if figure.get("kind") in ("cards", "table", "simulation", "intro", "profiles", "callouts", "statement", "sequence", "stories", "pipeline", "panels", "stats", "deck"):
        kind = {"simulation": "sim"}.get(figure["kind"], figure["kind"])
        number = int(re.search(r"-(\d+)", figure["id"]).group(1))
        name = (slug(figure.get("title"), figure.get("label")) if figure["kind"] == "profiles" else
                slug(figure.get("label"), figure.get("title")) if figure["kind"] in ("callouts", "statement", "sequence", "stories", "pipeline", "panels", "stats", "deck") else
                slug(figure.get("name") if figure["kind"] == "intro" else figure.get("label"), figure.get("title")))
        part = f"_part{figure['part']}" if figure.get("part") else ""
        return f"page{page_number:02d}_{kind}{number:02d}" + (f"_{name}" if name else "") + part
    number = int(re.search(r"(\d+)$", figure["id"]).group(1))
    name = slug(figure.get("label"), figure.get("title"))
    return f"page{page_number:02d}_{kind}{number:02d}" + (f"_{name}" if name else "")
