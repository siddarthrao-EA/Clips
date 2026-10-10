"""HTML parts (decision record section 20): turn the card grids and tables the browser found into figures that
draw_figure.py can draw, with their layout worked out here in screen pixels (1920 x 1080), so it can be tested.

  card grid : each card shows its leading short lines (up to 3); a grid assembles row by row
  table     : header first, then row by row; text shrinks to 14 px, then the table is split into parts
Every word comes from the page; nothing is shortened (decision record section 16)."""
import re

from . import edits as edit_words, icons, look

ROOM = {"x0": 96, "y0": 300, "x1": 1824, "y1": 960}          # where a part goes; the title block is above it
SHORT = 70                                                      # a line longer than this is a paragraph, not a card line
MAX_LINES = 3
GAP = 16
MONO_EM, CAPS_EM = 0.6, 0.92                                    # width of one character, in em: IBM Plex Mono, Unbounded capitals
MIN_FIT = 0.65


def _w(text, px, em):
    return len(text) * px * em


def _wrap(text, px, em, avail):
    """Lines of text that fit `avail` pixels (words are not broken unless one is wider than the line)."""
    per = max(int(avail / (px * em)), 4)
    lines, line = [], ""
    for word in text.split(" "):
        while len(word) > per:
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:per])
            word = word[per:]
        if len(line) + len(word) + (1 if line else 0) > per:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word) if line else word
    if line:
        lines.append(line)
    return lines or [""]


def _slug_source(head):
    return head or ""


# ------------------------------------------------------------------ cards

def card_lines(blocks, show_all=False):
    """(lines, number of lines left out). Lines are the card's leading short text blocks, up to MAX_LINES; the largest of
    them (the first, on a tie) is the name. A card whose first block is long still shows that block."""
    texts = [b for b in blocks if b["text"]]
    if show_all:
        taken = texts
    else:
        taken = []
        for b in texts:
            if len(taken) >= MAX_LINES or (taken and len(b["text"]) > SHORT):
                break
            taken.append(b)
    if not taken:
        return [], 0
    big = max(range(len(taken)), key=lambda i: (taken[i]["size"], -i))
    lines = [{"text": b["text"], "role": "name" if i == big else "sub"} for i, b in enumerate(taken)]
    return lines, len(texts) - len(taken)


def _clusters(values, tol):
    out = []
    for v in sorted(values):
        if not out or v - out[-1][-1] > tol:
            out.append([v])
        else:
            out[-1].append(v)
    return out


def _card_key(card):
    top, left = card.get("borderTop") or ["", 0], card.get("borderLeft") or ["", 0]
    colours = []
    for colour, width in (top, left):
        if width >= 2:
            colours.append(look.parse_colour(colour)[0])
    colours.append(look.parse_colour(card.get("bg"))[0])
    return look.key_of(*colours)


def layout_cards(cards, columns):
    """Positions (screen pixels) of every card in a grid with this many columns, filling the room; row by row."""
    n = len(cards)
    rows = -(-n // columns)
    room_w, room_h = ROOM["x1"] - ROOM["x0"], ROOM["y1"] - ROOM["y0"]
    width = min((room_w - (columns - 1) * GAP) / columns, 600)
    need = max(24 + 17 * 1.4 + 20 * (max(len(c["lines"]), 1) - 1) + 8 for c in cards)
    height = max(110, need, min((room_h - (rows - 1) * GAP) / rows, 150))           # a short grid gets taller cards, up to 150 px
    total_h = rows * height + (rows - 1) * GAP
    total_w = columns * width + (columns - 1) * GAP
    x0 = ROOM["x0"] + (room_w - total_w) / 2
    y0 = ROOM["y0"] + max((room_h - total_h) / 2, 0)
    boxes = [{"x": x0 + (i % columns) * (width + GAP), "y": y0 + (i // columns) * (height + GAP), "w": width, "h": height} for i in range(n)]
    return boxes, total_h, rows


def build_cards(group, index, page_title, notes, project=""):
    """A figure dict for one card grid, or None."""
    cards = []
    hidden_total = 0
    for c in group["cards"]:
        lines, hidden = card_lines(c["blocks"], group.get("all", False))
        if not lines:
            continue
        hidden_total += hidden
        cards.append({"lines": lines, "hidden": hidden, "key": _card_key(c), "x": c["rect"]["x"], "y": c["rect"]["y"]})
    if len(cards) < 2:
        return None
    columns = len(_clusters([c["x"] for c in cards], 12)) or 1
    columns = max(1, min(columns, len(cards)))
    boxes, total_h, rows = layout_cards(cards, columns)
    room_h = ROOM["y1"] - ROOM["y0"]
    changed = False
    while total_h > room_h and columns < 4 and columns < len(cards):          # too tall: more columns, in reading order
        columns += 1
        boxes, total_h, rows = layout_cards(cards, columns)
        changed = True
    fid = f"cards-{index:02d}"
    if total_h > room_h:
        notes.append(f"{fid}: {len(cards)} cards do not fit the frame even in {columns} columns; drawn smaller than planned.")
    if changed:
        notes.append(f"{fid}: {len(cards)} cards are drawn in {columns} columns (the page has them in a different layout) to fit the frame.")
    for card, box in zip(cards, boxes):
        card.update(box)
    return {"id": fid, "kind": "cards", "label": group.get("label", ""), "title": group.get("heading", ""), "caption": group.get("lead", ""),
            "emphasis": group.get("emphasis", []), "section": page_title, "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1],
            "cards": cards, "columns": columns, "rows": rows, "hidden": hidden_total,
            "summary": f"{len(cards)} cards, {columns} per row" + (f" (+ {hidden_total} more lines hidden)" if hidden_total else "")}


# ------------------------------------------------------------------ tables

ICON_D = 36              # the round icon badge in the first column of a table (record section 42)

def _column_widths(table, avail, size):
    """Pixel width of every column: the page's proportions, never narrower than the longest word of the column."""
    n = max(len(r["cells"]) for r in table["rows"])
    page = [0.0] * n
    for r in table["rows"]:
        for i, w in enumerate(r.get("widths", [])[:n]):
            page[i] = max(page[i], w)
    page = [w or 1.0 for w in page]
    em = size * MONO_EM
    word = [8 * em] * n
    full = [8 * em] * n
    for r in table["rows"]:
        for i, cell in enumerate(r["cells"][:n]):
            extra = table.get("indent", 0) if i == 0 else 0
            word[i] = max(word[i], max((len(w) for w in cell.split(" ")), default=0) * em + 28 + extra)
            full[i] = max(full[i], len(cell) * em + 28 + extra)
    natural = sum(min(f, 520) for f in full)
    total = min(avail, max(natural, 0.45 * avail))
    widths = [total * w / sum(page) for w in page]
    for _ in range(4):                                                  # lift narrow columns, take from the wide ones
        short = [i for i in range(n) if widths[i] < word[i]]
        if not short:
            break
        need = sum(word[i] - widths[i] for i in short)
        donors = [i for i in range(n) if widths[i] > word[i]]
        spare = sum(widths[i] - word[i] for i in donors)
        for i in short:
            widths[i] = word[i]
        if spare > 0:
            for i in donors:
                widths[i] -= need * (widths[i] - word[i]) / spare
    return widths


def _table_layout(table, size, avail_w):
    """Row heights and wrapped cell lines at one text size. Returns (widths, header, body)."""
    widths = _column_widths(table, avail_w, size)
    head_size, em = max(size - 2, 12), size * MONO_EM
    line_h = size * 1.45
    rows = []
    for r in table["rows"]:
        cells = []
        for i, w in enumerate(widths):
            text = r["cells"][i] if i < len(r["cells"]) else ""
            cut = table.get("indent", 0) if i == 0 and not r["head"] else 0
            cells.append(_wrap(text, head_size if r["head"] else size, CAPS_EM if r["head"] else MONO_EM, w - 24 - cut))
        h = max(len(c) for c in cells) * (head_size * 1.4 if r["head"] else line_h) + 24
        if not r["head"] and table.get("indent"):
            h = max(h, ICON_D + 24)
        rows.append({"head": r["head"], "cells": cells, "h": h, "icon": r.get("icon")})
    header = [r for r in rows if r["head"]][:1]
    body = [r for r in rows if not r["head"]]
    return widths, header, body, head_size, size


def build_table(table, index, page_title, notes):
    """Figure dicts for one table: one, or several parts when it is too tall at the smallest text size."""
    rows = [r for r in table["rows"] if any(c for c in r["cells"])]
    if len(rows) < 2:
        return []
    body_rows = [r for r in rows if not (r["head"])]
    names = [icons.icon_name(r["cells"][0]) if r["cells"] else None for r in body_rows]
    if len(body_rows) >= 2 and all(names):                       # a first column that names things we have an icon for (record section 42)
        for r, nm in zip(body_rows, names):
            r["icon"] = nm
        table = dict(table, rows=rows, indent=ICON_D + 12)
    else:
        table = dict(table, rows=rows)
    room_w, room_h = ROOM["x1"] - ROOM["x0"], ROOM["y1"] - ROOM["y0"]
    chosen = None
    for size in (18, 17, 16, 15, 14):
        widths, header, body, head_size, size = _table_layout(table, size, room_w)
        if sum(r["h"] for r in header + body) <= room_h:
            chosen = (widths, header, body, head_size, size)
            break
    if chosen is None:
        chosen = (widths, header, body, head_size, size)                  # 14 px: split into parts
    widths, header, body, head_size, size = chosen
    head_h = sum(r["h"] for r in header)
    parts, current, used = [], [], head_h
    for r in body:
        if current and used + r["h"] > room_h:
            parts.append(current)
            current, used = [], head_h
        current.append(r)
        used += r["h"]
    if current or not parts:
        parts.append(current)
    total_w = sum(widths)
    out = []
    for p, chunk in enumerate(parts, 1):
        height = head_h + sum(r["h"] for r in chunk)
        x0, y0 = ROOM["x0"] + (room_w - total_w) / 2, ROOM["y0"] + max((room_h - height) / 2, 0)
        y, laid = y0, []
        for r in header + chunk:
            laid.append({"y": y, "h": r["h"], "head": r["head"], "cells": r["cells"], "icon": r.get("icon")})
            y += r["h"]
        fid = f"table-{index:02d}" + (f"-part{p}" if len(parts) > 1 else "")
        out.append({"id": fid, "kind": "table", "table": index, "part": p if len(parts) > 1 else 0, "parts": len(parts),
                    "label": table.get("label", ""), "title": table.get("heading", "") or table.get("caption", ""),
                    "caption": table.get("lead", ""), "emphasis": table.get("emphasis", []), "section": page_title,
                    "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1],
                    "indent": table.get("indent", 0), "page_y": table.get("rect", {}).get("y", 0), "x": x0, "y": y0, "w": total_w, "h": height, "widths": widths, "size": size, "head_size": head_size, "rows": laid,
                    "summary": f"{len(table['rows'])} rows x {len(widths)} columns" + (f", part {p} of {len(parts)}" if len(parts) > 1 else "")})
    if len(parts) > 1:
        notes.append(f"table-{index:02d}: split into {len(parts)} parts (too tall for one frame at the smallest text size, 14 px); each part repeats the header row.")
    return out


def restyle_table(fig, scale=1.0, delta=0, room=ROOM):
    """The same table, `scale` times as wide and as high, with its text `delta` px bigger (redo.txt: scale, text), laid out again from the
    words in its cells. As large as the frame allows: if it would not fit, the scale comes down by 5% steps, then the text delta by 1 px.
    Returns (new figure dict, notes)."""
    notes = []
    texts = [[" ".join(lines) for lines in r["cells"]] for r in fig["rows"]]
    heads = [r["head"] for r in fig["rows"]]
    icon_of = [r.get("icon") for r in fig["rows"]]
    indent = fig.get("indent", 0)
    room_w, room_h = room["x1"] - room["x0"], room["y1"] - room["y0"]

    def lay(s, d):
        size, head = fig["size"] + d, fig["head_size"] + d
        total = min(sum(fig["widths"]) * s, room_w)
        widths = [w * total / sum(fig["widths"]) for w in fig["widths"]]
        rows = []
        for cells, is_head, icon in zip(texts, heads, icon_of):
            lines = [_wrap(t, head if is_head else size, CAPS_EM if is_head else MONO_EM, w - 24 - (indent if ci == 0 and not is_head else 0))
                     for ci, (t, w) in enumerate(zip(cells, widths))]
            h = max(len(c) for c in lines) * (head * 1.4 if is_head else size * 1.45) + 24
            if indent and not is_head:
                h = max(h, ICON_D + 24)
            rows.append({"head": is_head, "cells": lines, "h": h, "pad": 12, "icon": icon})
        want = fig["h"] * s
        have = sum(r["h"] for r in rows)
        if have < want:                                               # the extra height is shared as padding above and below the text
            extra = (want - have) / len(rows)
            for r in rows:
                r["h"] += extra
                r["pad"] = 12 + extra / 2
        return widths, rows, size, head

    s, d = scale, delta
    while True:
        widths, rows, size, head = lay(s, d)
        if sum(r["h"] for r in rows) <= room_h or (s <= 1.0 and d <= 0):
            break
        if s > 1.0:
            s = max(1.0, round(s - 0.05, 2))
        else:
            d -= 1
    height = sum(r["h"] for r in rows)
    if (round(s, 2), d) != (round(scale, 2), delta):
        notes.append(f'{fig["id"]}: the table does not fit the frame at scale {scale * 100:g}% and text {delta:+g} px; drawn at scale {s * 100:g}% and text {d:+g} px.')
    if sum(widths) < sum(fig["widths"]) * s - 1:
        notes.append(f'{fig["id"]}: the table cannot be wider than the frame ({room_w:g} px); it was made as wide as the frame.')
    total = sum(widths)
    x0, y0 = room["x0"] + (room_w - total) / 2, room["y0"] + max((room_h - height) / 2, 0)
    y, laid = y0, []
    for r in rows:
        laid.append(dict(r, y=y))
        y += r["h"]
    return dict(fig, x=x0, y=y0, w=total, h=height, widths=widths, size=size, head_size=head, rows=laid), notes


# ------------------------------------------------------------------ simulation

def _plain(text, keep_end=False):
    """Text of a snippet of HTML: tags dropped, entities read, spaces tidied (keep_end: a space at the end stays, as in "driver: ")."""
    import html
    raw = html.unescape(re.sub(r"<[^>]+>", "", text or ""))
    return " ".join(raw.split()) + (" " if keep_end and raw.endswith(" ") else "")


def _timing(ms):
    """The page's own rule for the time shown under a stage: 0 counts as 300 ms; under a second in ms, else in s with one decimal."""
    ms = ms or 300
    return f"{ms}ms" if ms < 1000 else f"{ms / 1000:.1f}s"


def build_simulation(sim, index, page_title, notes):
    """A figure dict for one scripted simulation (the page's own scenarios, stages and output lines), or None if the page does not have them."""
    data, stages, buttons = sim.get("scenarios") or [], sim.get("stages") or [], sim.get("buttons") or []
    scenarios = []
    for n, item in enumerate(data):
        if not item.get("output") or len(item.get("timings") or []) < len(stages):
            continue
        strong = re.search(r"<strong>(.*?)</strong>", item.get("desc", ""), flags=re.S)
        who = _plain(strong.group(1)) if strong else ""
        rest = _plain(re.sub(r"<strong>.*?</strong>", "", item.get("desc", ""), count=1, flags=re.S))
        lines = []
        for line in item["output"]:
            if line and line[0] in ("comment", "warn"):
                lines.append([(line[0], _plain(line[1] if len(line) > 1 else ""))])
            else:
                lines.append([(line[k], _plain(line[k + 1], keep_end=True)) for k in range(0, len(line) - 1, 2)])
        blocked = 3 if any(l[0][0] == "comment" and "failed-grounding" in l[0][1] for l in lines if l) else None     # the page's rule: from the 4th stage on
        scenarios.append({"button": buttons[n] if n < len(buttons) else who, "who": who, "desc": rest, "timings": [_timing(t) for t in item["timings"][:len(stages)]],
                          "lines": [l for l in lines if l], "blocked_from": blocked})
    if not scenarios or not stages:
        return None
    heading = re.sub(r"^\s*\d+\s*[.·:\-—–]?\s*", "", sim.get("heading", "")) or "Simulation"
    fid = f"sim-{index:02d}"
    return {"id": fid, "kind": "simulation", "label": sim.get("heading", ""), "title": heading, "caption": sim.get("lead", ""), "emphasis": [],
            "section": page_title, "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1],
            "stages": [{"name": st["name"], "owner": st["owner"]} for st in stages], "scenarios": scenarios,
            "summary": f"{len(scenarios)} scenarios, {len(stages)} stages, {min(len(s['lines']) for s in scenarios)} to {max(len(s['lines']) for s in scenarios)} output lines each"}


def build_deck(deck, index, page_title, notes):
    """A figure dict for a slide deck shown as a carousel, or None (record section 52). A headline written in brackets is a placeholder, not a headline."""
    slides = []
    for n, pn in enumerate(deck["panels"]):
        head = pn.get("headline", "").strip()
        if head.startswith("(") and head.endswith(")"):
            head = ""
        slides.append({"button": deck["buttons"][n] if n < len(deck["buttons"]) else f"{n + 1}", "headline": head, "sub": pn.get("sub", ""),
                       "body": pn.get("body", ""), "note": pn.get("note", "")})
    if len(slides) < 2:
        return None
    heading = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", deck.get("heading", "")).strip() or "Deck"
    return {"id": f"deck-{index:02d}", "kind": "deck", "label": deck.get("heading", ""), "title": heading, "caption": "", "emphasis": [], "section": page_title,
            "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "slides": slides, "summary": f"{len(slides)} slides: " + ", ".join(s_["button"] for s_ in slides)}


# ------------------------------------------------------------------ profiles

TITLES = {"lord", "dr", "mr", "mrs", "ms", "miss", "sir", "dame", "prof"}


def _initials(name):
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", name) if w.lower() not in TITLES]
    return "".join(w[0].upper() for w in words[:2]) or "?"


def build_profiles(group, index, page_title, notes):
    """A figure dict for a group of profile cards (a name, a role and labelled fields on each), or None."""
    people = []
    for card in group["cards"]:
        p = card["profile"]
        hexes = [look.parse_colour(p.get("roleColor", ""))[0], look.parse_colour(p.get("roleBg", ""))[0]]
        name = icons.icon_name(p.get("role", ""))
        people.append({"name": p["name"], "role": p.get("role", ""), "fields": p["fields"], "icon": name if icons.icon_path(name) else None,
                       "initials": _initials(p["name"]), "key": look.key_of(*hexes)})
    if len(people) < 2:
        return None
    fid = f"profiles-{index:02d}"
    title = group.get("heading", "") or group.get("label", "")
    return {"id": fid, "kind": "profiles", "label": group.get("label", ""), "title": title, "caption": group.get("lead", ""), "emphasis": group.get("emphasis", []),
            "section": page_title, "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "people": people,
            "summary": f"{len(people)} people, {min(len(p['fields']) for p in people)} to {max(len(p['fields']) for p in people)} fields each"}


STORY_ID = re.compile(r"^\s*([A-Za-z]{1,5}-\d+)\s*[\u00b7|:\u2014\u2013-]\s*(.+)$")
ANY_ID = re.compile(r"\b[A-Za-z]{1,5}-\d+\b")


def story_cards(group):
    """[{id, name, text, ac}] when every card of the group is a user story (an id and a name, the story, then an AC line), else None."""
    out = []
    for c in group["cards"]:
        b = [x["text"] for x in c["blocks"]]
        m = STORY_ID.match(b[0]) if b else None
        if not m or len(b) < 3 or not re.match(r"(?i)^AC\b", b[-1]):
            return None
        out.append({"id": m.group(1).upper(), "name": m.group(2).strip(), "text": " ".join(b[1:-1]), "ac": b[-1]})
    return out if len(out) >= 2 else None


def build_stories(group, stories, index, page_title, notes):
    """The user-story clip (record section 46): a board of the people, each story told by its person, and the page's story map assembled from the numbers."""
    stages = []
    for box in (group.get("figure") or {}).get("boxes", []):
        ids = [i.upper() for t in box for i in ANY_ID.findall(t)]
        texts = [t for t in box if not ANY_ID.search(t)]
        if ids and texts:
            stages.append({"name": texts[0], "ids": ids, "owner": texts[-1] if len(texts) > 1 else ""})
    heading = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", group.get("heading", "")).strip() or group.get("heading", "") or "User stories"
    if not stages:
        notes.append(f"stories-{index:02d}: no story map (a figure of boxes naming the stories) follows the stories on the page; the clip ends on the board.")
    return {"id": f"stories-{index:02d}", "kind": "stories", "label": group.get("heading", ""), "title": heading, "caption": "", "emphasis": [], "section": page_title,
            "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "stories": stories, "stages": stages, "people": [], "board_title": "",
            "summary": f"{len(stories)} stories" + (f", story map in {len(stages)} stages" if stages else "")}


def link_story_people(figures, notes):
    """Each story is told by a person of the profile board it belongs to: the profiles clip whose people carry the most of the story names. The board
    (people, colours, icons, title) is taken from that clip, so the stories clip starts where the profiles clip ends."""
    boards = [f for f in figures if f.get("kind") == "profiles"]
    for fig in figures:
        if fig.get("kind") != "stories":
            continue
        best, hits = None, 0
        for b in boards:
            names = [_tokens(p["name"]) for p in b["people"]]
            n = sum(1 for st in fig["stories"] if any(_tokens(st["name"]) & t and len(_tokens(st["name"]) & t) >= min(2, len(t)) for t in names))
            if n > hits:
                best, hits = b, n
        if best is None:
            notes.append(f'{fig["id"]}: no profiles board holds the people of these stories; the stories clip is not drawn.')
            fig["skip"] = True
            continue
        fig["people"], fig["board_title"] = best["people"], best["title"] or best["label"]
        for st in fig["stories"]:
            toks = _tokens(st["name"])
            st["person"] = next((i for i, p in enumerate(best["people"]) if toks & _tokens(p["name"]) and len(toks & _tokens(p["name"])) >= min(2, len(_tokens(p["name"])))), None)
            if st["person"] is None:
                notes.append(f'{fig["id"]}: {st["id"]} ({st["name"]}) is not on the profile board; its story is not drawn.')
    return [f for f in figures if not f.get("skip")]


ADR_REF = re.compile(r"\s*[\u00b7|,;]?\s*ADR-\d+(?:\s*,\s*\d+)*", re.I)


def pipeline_boxes(group):
    """[{num, name, owner}] when every card of the group is a numbered step (a number, a name, then who owns it), else None. References to decision
    records (ADR-01, 07) are not shown (record section 47)."""
    out = []
    for c in group["cards"]:
        b = [x["text"] for x in c["blocks"]]
        if len(b) < 2 or not re.match(r"^\d{1,2}$", b[0].strip()):
            return None
        owner = ADR_REF.sub("", b[2]).strip(" \u00b7|,;") if len(b) > 2 else ""
        out.append({"num": b[0].strip(), "name": b[1].strip(), "owner": owner})
    return out if len(out) >= 3 else None


def build_pipeline(group, boxes, index, page_title):
    heading = group.get("heading", "")
    title = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", heading).strip() or heading
    return {"id": f"pipeline-{index:02d}", "kind": "pipeline", "label": heading, "title": title, "caption": "", "emphasis": [], "section": page_title,
            "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "boxes": boxes, "summary": f"{len(boxes)} steps: " + ", ".join(b["name"] for b in boxes)}


ROOM_FREE_BOTTOM = 790       # a section clip of figures keeps the bottom of the frame free for text laid in later (record section 47)


def link_chains(html_figures, drawings):
    """A section that opens with a numbered pipeline and then has drawings becomes one clip: the pipeline, then each drawing in the page's order; it
    starts from the story map of the stories clip before it, if there is one. The bottom of the frame is left free. The pipeline's own clip and the
    drawings' own clips are not made twice: the pipeline is replaced, the drawings are still made (record section 47)."""
    out = list(html_figures)
    for pf in [f for f in html_figures if f.get("kind") == "pipeline"]:
        mine = [d for d in drawings if d.get("section") == pf["label"]]
        if not mine:
            continue
        num = lambda t: int(re.match(r"\s*(\d+)", t).group(1)) if re.match(r"\s*(\d+)", t or "") else None
        before = [f for f in html_figures if f.get("kind") == "stories" and f.get("stages") and num(f["label"]) is not None and num(pf["label"]) is not None and num(f["label"]) < num(pf["label"])]
        start = max(before, key=lambda f: num(f["label"]))["id"] if before else None
        n = num(pf["label"]) or int(re.search(r"-(\d+)", pf["id"]).group(1))
        seq = {"id": f"chain-{n:02d}", "kind": "sequence", "label": pf["label"], "title": pf["title"], "caption": "", "emphasis": [], "section": pf["section"],
               "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "stages": [pf] + [dict(d) for d in mine[:-1]] + [dict(mine[-1], highlight_names=[b["name"] for b in pf["boxes"]])], "start_from": start, "room_bottom": ROOM_FREE_BOTTOM,
               "summary": f'{pf["summary"]}, then ' + ", then ".join(d.get("label") or d["id"] for d in mine) + (f", starting from the story map ({start})" if start else "")}
        out = [f for f in out if f is not pf]
        out.append(seq)
    return out


def link_dashboards(html_figures, drawings, sections):
    """A section with tables, then one figure of two or more graphs, and a text marked data-clip="text" becomes one clip (record section 49): each table with
    its heading above it, then the graphs side by side with their captions, then the text under them. The tables of such a section are not made as clips of
    their own; the graphs are (they are drawings)."""
    out = list(html_figures)
    norm = lambda t: re.sub(r"\W+", " ", t or "").strip().lower()
    num = lambda t: int(re.match(r"\s*(\d+)", t).group(1)) if re.match(r"\s*(\d+)", t or "") else None
    for sec in sections:
        items = sec["items"]
        tables = [i for i in items if i["type"] == "table"]
        figs = [i for i in items if i["type"] == "figure" and len(i["panels"]) >= 2]
        texts = [i for i in items if i["type"] == "text"]
        if not tables or len(figs) != 1:
            continue
        tfigs = []
        for ti in tables:
            hit = [f for f in out if f.get("kind") == "table" and not f.get("part") and norm(f.get("title")) == norm(ti["title"])]
            if len(hit) != 1:
                break
            tfigs.append(hit[0])
        if len(tfigs) != len(tables):
            continue
        panels = []
        for cap in figs[0]["panels"]:
            hit = [d for d in drawings if norm(d.get("section")) == norm(sec["heading"]) and cap and (norm(d.get("title")) == norm(cap) or norm(d.get("label")) == norm(cap))]
            if len(hit) != 1:
                break
            panels.append(hit[0])
        if len(panels) != len(figs[0]["panels"]):
            continue
        title = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", sec["heading"]).strip() or sec["heading"]
        n = num(sec["heading"]) or 0
        stage_tables = [dict(t, tag=t["title"]) if norm(t["title"]) not in (norm(sec["heading"]), norm(title)) else t for t in tfigs]
        text = texts[0] if texts else None
        stage = {"id": f"panels-{n:02d}", "kind": "panels", "label": figs[0]["label"], "title": title, "caption": "", "emphasis": [], "section": tfigs[0]["section"],
                 "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "panels": [dict(p) for p in panels], "captions": figs[0]["panels"], "text": text}
        seq = {"id": f"dash-{n:02d}", "kind": "sequence", "label": sec["heading"], "title": title, "caption": "", "emphasis": [], "section": tfigs[0]["section"],
               "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "stages": stage_tables + [stage],
               "summary": f"{len(tfigs)} tables, then {len(panels)} graphs side by side" + (f', then the text "{text["heading"]}"' if text else "")}
        out = [f for f in out if all(f is not t for t in tfigs)]
        out.append(seq)
    return out


def stat_cards(group):
    """[{value, label, key}] when every card of the group is a big number over a small label (a stat), else None (record section 50)."""
    out = []
    for c in group["cards"]:
        b = c["blocks"]
        if len(b) != 2 or not re.search(r"\d", b[0]["text"]) or b[0]["size"] < 1.5 * b[1]["size"]:
            return None
        out.append({"value": b[0]["text"], "label": b[1]["text"], "key": look.key_of(look.parse_colour(b[0].get("color", ""))[0])})
    return out if len(out) >= 2 else None


def build_stats(group, stats, index, page_title, notes):
    heading = group.get("heading", "")
    title = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", heading).strip() or heading
    return {"id": f"stats-{index:02d}", "kind": "stats", "label": heading, "title": title, "caption": "", "emphasis": [], "section": page_title,
            "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "stats": stats, "page_y": group["rect"]["y"],
            "support_label": (group.get("figure") or {}).get("label", ""),
            "summary": f"{len(stats)} numbers: " + ", ".join(s_["value"] for s_ in stats)}


def link_profile_colours(figures, drawings):
    """Each person gets the colour group of the box with their name in a drawing of the page (SLUDGE: the relationship map, Fig 2.1), if there is one;
    otherwise the colour of their role tag stays."""
    boxes = []
    for fig in drawings:
        for step in fig.get("steps", []):
            if step.get("kind") == "box" and step.get("texts"):
                words = {w.lower() for t in step["texts"] for w in re.findall(r"[A-Za-z][A-Za-z'-]+", t["text"])} - TITLES
                boxes.append((words, look.key_of(step["rect"].get("stroke"), step["rect"].get("fill"))))
    for fig in figures:
        if fig.get("kind") != "profiles":
            continue
        for person in fig["people"]:
            tokens = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'-]+", person["name"])} - TITLES
            tokens = {t for t in tokens if len(t) >= 3}
            for words, key in boxes:
                if tokens & words:
                    person["key"] = key
                    break


# ------------------------------------------------------------------ call-outs and statements

NOT_NAMES = TITLES | {"the", "and", "for", "with", "from", "that", "this", "has", "was", "his", "her"}


def _tokens(text):
    return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'-]+", text or "")} - NOT_NAMES


def _person_card(person):
    return {k: person[k] for k in ("name", "role", "icon", "initials", "key")}


def build_callouts(sec, index, page_title, notes):
    """(callouts figure or None, [statement figures]) for one section: its coloured call-outs become the beats of one clip (with a final beat for a
    paragraph that follows them and has a bold sentence), its one plain call-out is a statement clip of its own."""
    heading = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", sec.get("heading", "")).strip()
    flow = sec["flow"]
    coloured = [f for f in flow if f["type"] == "callout" and not f["plain"]]
    plain = [f for f in flow if f["type"] == "callout" and f["plain"]]
    fig = None
    marked = [f for f in flow if f["type"] == "callout" and f.get("mark") == "statement"]
    if marked:                                                   # the page says which call-outs are statements (data-clip="statement"); the others are not drawn
        left_out = [f["label"] for f in flow if f["type"] == "callout" and f not in marked]
        if left_out:
            notes.append(f'{sec.get("heading", "")}: the call-outs {", ".join(chr(34) + l + chr(34) for l in left_out)} are not drawn, because other call-outs of this section are marked as statements.')
        coloured, plain = [], [dict(f, plain=True) for f in marked]
    if len(coloured) == 1:                                       # one call-out alone is a statement, not a clip of beats
        plain = [dict(coloured[0], plain=True)] + plain
        coloured = []
    if coloured:
        last = max(i for i, f in enumerate(flow) if f is coloured[-1])
        thread = None
        for f in flow[last + 1:]:
            if f["type"] == "callout":
                break
            if f["type"] == "para" and f.get("strong"):
                thread = {"label": f["before"].rstrip(": ").strip(), "headline": f["strong"], "text": f["after"], "text_all": f["text"]}
                break
        beats = [{"label": c["label"], "text": c["body"], "color": look.parse_colour(c["color"])[0], "text_all": c["label"] + " " + c["body"]} for c in coloured]
        title = sec.get("kicker", "") or heading
        fig = {"id": f"callouts-{index:02d}", "kind": "callouts", "label": sec.get("heading", ""), "title": title, "caption": "", "emphasis": [],
               "section": page_title, "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "beats": beats, "thread": thread,
               "highlight": edit_words.problem_phrase(title),
               "summary": f"{len(beats)} call-outs" + (", 1 closing paragraph" if thread else "")}
    statements = []
    tables_in = [i for i, f in enumerate(flow) if f["type"] == "table"]
    for n, c in enumerate(plain, 1):
        statements.append({"id": f"statement-{index:02d}{'' if len(plain) == 1 else chr(96 + n)}", "kind": "statement", "label": c["label"], "title": c["label"], "caption": "",
                           "emphasis": [], "section": page_title, "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "text": c["body"],
                           "highlight": (edit_words.problem_phrase(c["body"]) if re.search(r"problem", c["label"], re.I) else None), "support_label": c.get("figure", ""),
                           "table_before": sec.get("heading", "") if len(tables_in) == 1 and tables_in[0] < next(i for i, f in enumerate(flow) if f["type"] == "callout" and f["label"] == c["label"] and f["body"] == c["body"]) else "",
                           "summary": f'"{c["label"]}", {len(c["body"].split())} words'})
    return fig, statements


def link_statement_support(html_figures, figures):
    """A statement whose call-out is followed by a figure on the page (record section 41) names it: statement["support"] = the id of that drawing."""
    norm = lambda t: re.sub(r"\W+", " ", t or "").strip().lower()
    for st in html_figures:
        label = st.pop("support_label", "") if st.get("kind") in ("statement", "stats") else ""
        if not label:
            continue
        hit = next((f for f in figures if f.get("kind") is None and norm(label) in (norm(f.get("label")), norm(f.get("title")))), None)
        if hit:
            st["support"] = hit["id"]
            st["summary"] += f', with {hit.get("label") or hit.get("title") or hit["id"]}'


def link_sequences(html_figures):
    """A section that has one table and then one or more statements, the last backed by a figure, becomes one clip (record sections 42 and 44):
    the table, the statements, the figure, in the page's order. The sequence replaces the table clip and the statement clips in the list."""
    out = list(html_figures)
    groups = {}
    for st in html_figures:
        heading = st.pop("table_before", "") if st.get("kind") == "statement" else ""
        if st.get("kind") == "stats" and st.get("support"):          # a grid of numbers with its figure plays like a statement after the section's table
            if any(f.get("kind") == "table" and f.get("title") == st["label"] and not f.get("part") and f.get("page_y", 0) < st.get("page_y", 0) for f in html_figures):
                heading = st["label"]
        if heading:
            groups.setdefault(heading, []).append(st)
    for heading, sts in groups.items():
        if not sts[-1].get("support"):
            continue
        tables = [f for f in out if f.get("kind") == "table" and f.get("title") == heading and not f.get("part")]
        if len(tables) != 1:
            continue
        tb = tables[0]
        title = re.sub(r"^\s*\d+\s*[.\u00b7:\-\u2014\u2013]?\s*", "", heading).strip() or heading
        n = int(re.search(r"-(\d+)", sts[0]["id"]).group(1))
        names = ", then ".join(f'"{s_["label"]}"' if s_["kind"] == "statement" else s_["summary"] for s_ in sts)
        seq = {"id": f"sequence-{n:02d}", "kind": "sequence", "label": heading, "title": title, "caption": "", "emphasis": [], "section": sts[0]["section"],
               "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "stages": [tb] + sts,
               "summary": f'{tb["summary"]}, then {names}, then its figure'}
        out = [f for f in out if f is not tb and f not in sts]
        out.append(seq)
    for f in out:
        f.pop("table_before", None)
    return out


def link_callout_people(figures):
    """A beat that names a person of a profile group (or a closing paragraph that names two) gets that person's badge: icon, name, role, colour."""
    people = [p for f in figures if f.get("kind") == "profiles" for p in f["people"]]
    if not people:
        return

    def found(text):
        t = _tokens(text)
        scored = []
        for p in people:
            hits = len(t & {w for w in _tokens(p["name"]) if len(w) >= 3})
            if hits:
                scored.append((hits, p))
        return scored

    for f in figures:
        if f.get("kind") != "callouts":
            continue
        for beat in f["beats"]:
            scored = found(beat["text_all"])
            if scored:
                beat["person"] = _person_card(max(scored, key=lambda x: x[0])[1])
        if f.get("thread"):
            names = []
            for p in people:                                                  # in the order they are named in the paragraph
                toks = {w for w in _tokens(p["name"]) if len(w) >= 3}
                idx = [m.start() for w in toks for m in re.finditer(r"(?<![A-Za-z])" + re.escape(w) + r"(?![A-Za-z])", f["thread"]["text_all"], re.I)]
                if idx:
                    names.append((min(idx), p))
            f["thread"]["people"] = [_person_card(p) for _, p in sorted(names, key=lambda x: x[0])][:3]


# ------------------------------------------------------------------ project intro

COUNT = re.compile(r"^(\D*)(\d[\d,]*(?:\.\d+)?)(\D*)$")


def build_intro(intro, page_title, notes):
    """A figure dict for the project intro (the page's title and first strip of big numbers), or None (a page needs at least two numbers)."""
    name, expansion = intro.get("name", ""), intro.get("expansion", "")
    if not intro.get("title") or not name or len(intro.get("stats", [])) < 2:
        return None
    stats = []
    for st in intro.get("stats", []):
        found = COUNT.match(st["value"])
        count = None
        if found:                                                  # a simple number counts up; a range such as 3.1k-8.2k just appears
            digits = found.group(2)
            count = {"prefix": found.group(1), "suffix": found.group(3), "target": float(digits.replace(",", "")),
                     "decimals": len(digits.split(".")[1]) if "." in digits else 0, "commas": "," in digits}
        stats.append({"value": st["value"], "label": st["label"], "color": look.parse_colour(st.get("color", ""))[0], "count": count})
    return {"id": "intro-01", "kind": "intro", "label": "", "title": intro["title"], "caption": "", "emphasis": [], "section": page_title,
            "steps": [], "not_drawn": [], "viewbox": [0, 0, 1, 1], "name": name, "expansion": expansion, "stats": stats,
            "summary": f'title "{name}", {len(stats)} numbers'}


# ------------------------------------------------------------------ the page

def build(parts, notes):
    """(figures, listing lines for what could not be drawn) from the browser's parts of one page."""
    page_title = re.split(r"\s+[—–-]\s+", (parts.get("title") or "").strip())[0]
    figures, listed = [], []
    profile_n = 0
    story_n = 0
    for n, group in enumerate(parts.get("cards", []), 1):
        boxes = pipeline_boxes(group)
        if boxes:
            figures.append(build_pipeline(group, boxes, n, page_title))
            continue
        stats = stat_cards(group)
        if stats:
            figures.append(build_stats(group, stats, n, page_title, notes))
            continue
        stories = story_cards(group)
        if stories:
            story_n += 1
            figures.append(build_stories(group, stories, story_n, page_title, notes))
            continue
        if len(group["cards"]) >= 2 and all(c.get("profile") for c in group["cards"]):
            profile_n += 1
            fig = build_profiles(group, profile_n, page_title, notes)
        else:
            fig = build_cards(group, n, page_title, notes)
        if fig:
            figures.append(fig)
    for n, table in enumerate(parts.get("tables", []), 1):
        figures.extend(build_table(table, n, page_title, notes))
    for n, sec in enumerate(parts.get("callouts", []), 1):
        fig, statements = build_callouts(sec, n, page_title, notes)
        if fig:
            figures.append(fig)
        figures.extend(statements)
    if parts.get("intro"):
        fig = build_intro(parts["intro"], page_title, notes)
        if fig:
            figures.append(fig)
    for n, sim in enumerate(parts.get("simulations", []), 1):
        fig = build_simulation(sim, n, page_title, notes)
        if fig:
            figures.append(fig)
        else:
            listed.append({"kind": "simulation", "title": sim.get("heading", ""), "summary": "its scenarios could not be read from the page; it will not be drawn"})
    for n, deck in enumerate(parts.get("decks", []), 1):
        fig = build_deck(deck, n, page_title, notes)
        if fig:
            figures.append(fig)
    for group in parts.get("diagrams", []):
        listed.append({"kind": "diagram", "title": group.get("heading", ""), "summary": "not built yet; it will not be drawn"})
    return figures, listed
