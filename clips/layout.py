"""Tidy layout (decision record section 18): right-angle arrows and automatic overlap fixing. Pure Python.

Works on one figure (the dict read_page.figure() makes), in the figure's own units, after the steps are ordered.
  1. Each arrow is tied to the two boxes at its ends (as the page drew it, before anything moves).
  2. Boxes with text that partly overlap are nudged apart (never a box inside a bigger one: that is a container).
  3. Each tied arrow gets a route of right-angle segments: step["route"] = [[x, y], ...], tail first, tip last.
  4. The figure's frame grows to hold what moved. Every move, and every case the rules could not solve, is returned
     as a note.
Words, connections, order and colours are never touched."""

NEAR_BOX = 12.0         # an arrow end this close to a box belongs to it
GAP = 16.0              # clear space left between boxes after a nudge
MAX_SHIFT = 0.25        # a box moves at most this share of its own size along an axis
MIN_FACE = 16.0         # two boxes need this much of their facing sides to overlap for a straight arrow
MARGIN = 6.0            # ports keep this far from the corners of a side
MIN_RUN = 6.0           # space needed between two boxes to run an arrow through it


def _name(step):
    return step["texts"][0]["text"][:40] if step.get("texts") else "a box"


def _right(r):
    return r["x"] + r["w"]


def _bottom(r):
    return r["y"] + r["h"]


def _overlap(a, b):
    """(overlap in x, overlap in y); negative or zero means a gap on that axis."""
    return min(_right(a), _right(b)) - max(a["x"], b["x"]), min(_bottom(a), _bottom(b)) - max(a["y"], b["y"])


def _inside(a, b, tol=1.0):
    """a lies inside b."""
    return a["x"] >= b["x"] - tol and a["y"] >= b["y"] - tol and _right(a) <= _right(b) + tol and _bottom(a) <= _bottom(b) + tol


def _gap(px, py, r):
    dx = max(r["x"] - px, 0, px - _right(r))
    dy = max(r["y"] - py, 0, py - _bottom(r))
    return (dx * dx + dy * dy) ** 0.5


def _box_at(boxes, px, py):
    near = [(_gap(px, py, r), r["w"] * r["h"], n) for n, (_, r) in enumerate(boxes)]
    near = [c for c in near if c[0] <= NEAR_BOX]
    return min(near)[2] if near else None


def _crosses(route, rects):
    """Does any segment of the route run through any of these rectangles (shrunk a little)?"""
    for (x1, y1), (x2, y2) in zip(route, route[1:]):
        lo_x, hi_x, lo_y, hi_y = min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2)
        for r in rects:
            if hi_x > r["x"] + 2 and lo_x < _right(r) - 2 and hi_y > r["y"] + 2 and lo_y < _bottom(r) - 2:
                return True
    return False


# ------------------------------------------------------------------ overlaps

def fix_overlaps(boxes, notes, label):
    """boxes: [(step, rect)] of boxes that have text. Moves boxes apart; returns nothing, changes the steps."""
    moved = {}
    holds = [any(o is not r and _inside(o, r) for _, o in boxes) for _, r in boxes]        # a box that contains others stays put
    for _ in range(3):
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i][1], boxes[j][1]
                ox, oy = _overlap(a, b)
                if ox <= 0 or oy <= 0 or _inside(a, b) or _inside(b, a):
                    continue
                done = False
                for axis in sorted(("x", "y"), key=lambda ax: ox if ax == "x" else oy):
                    amount = (ox if axis == "x" else oy) + GAP
                    size_a, size_b = (a["w"], b["w"]) if axis == "x" else (a["h"], b["h"])
                    sign = 1 if ((b["x"] + b["w"] / 2) - (a["x"] + a["w"] / 2) if axis == "x" else (b["y"] + b["h"] / 2) - (a["y"] + a["h"] / 2)) >= 0 else -1
                    if holds[i] and holds[j]:
                        continue
                    shares = (0.0, 1.0) if holds[i] else (1.0, 0.0) if holds[j] else (0.5, 0.5)
                    move_a, move_b = -sign * amount * shares[0], sign * amount * shares[1]
                    if abs(move_a) > MAX_SHIFT * size_a + 1e-9 or abs(move_b) > MAX_SHIFT * size_b + 1e-9:
                        continue
                    trial_a, trial_b = dict(a), dict(b)
                    for r, d in ((trial_a, move_a), (trial_b, move_b)):
                        r[axis] += d
                    clash = any(o is not a and o is not b and not _inside(o, t) and not _inside(t, o) and min(_overlap(t, o)) > 0
                                for t in (trial_a, trial_b) for _, o in boxes)
                    if clash or _overlap(trial_a, trial_b)[0] > 0 and _overlap(trial_a, trial_b)[1] > 0:
                        continue
                    for step, r, d in ((boxes[i][0], a, move_a), (boxes[j][0], b, move_b)):
                        if d:
                            r[axis] += d
                            for t in step["texts"]:
                                t["x" if axis == "x" else "y"] += d
                            key = id(step)
                            dx, dy, _ = moved.get(key, (0.0, 0.0, step))
                            moved[key] = (dx + (d if axis == "x" else 0), dy + (d if axis == "y" else 0), step)
                    done = changed = True
                    break
                if not done:
                    note = f'{label}"{_name(boxes[i][0])}" and "{_name(boxes[j][0])}" overlap and could not be moved apart within the limits; left as the page has them.'
                    if note not in notes:
                        notes.append(note)
        if not changed:
            break
    for dx, dy, step in moved.values():
        parts = []
        if round(dx):
            parts.append(f'{abs(round(dx))} {"right" if dx > 0 else "left"}')
        if round(dy):
            parts.append(f'{abs(round(dy))} {"down" if dy > 0 else "up"}')
        if parts:
            notes.append(f'{label}"{_name(step)}" moved {" and ".join(parts)} (the page\'s own units) to clear an overlap.')


# ------------------------------------------------------------------ routes
# An arrow leaves one side of its box and enters one side of the other. Which sides, and where along each side
# ("ports"), decide the route. Arrows that share a side spread out along it, in the order of where they come from.

def _centre(r):
    return r["x"] + r["w"] / 2, r["y"] + r["h"] / 2


def _side(r, edge):
    """(the fixed coordinate of the side, the lowest and highest position along it, True if the side is horizontal)."""
    if edge == "top":
        return r["y"], r["x"], _right(r), True
    if edge == "bottom":
        return _bottom(r), r["x"], _right(r), True
    if edge == "left":
        return r["x"], r["y"], _bottom(r), False
    return _right(r), r["y"], _bottom(r), False


def _point(r, edge, along):
    fixed, _, _, horizontal = _side(r, edge)
    return [along, fixed] if horizontal else [fixed, along]


def _candidates(s, d):
    """The ways an arrow can run from box s to box d, best first: (kind, side of s, side of d)."""
    ox, oy = _overlap(s, d)
    gx, gy = -ox, -oy
    (cxs, cys), (cxd, cyd) = _centre(s), _centre(d)
    right, below = cxd > cxs, cyd > cys
    side_s, side_d = ("right", "left") if right else ("left", "right")
    vert_s, vert_d = ("bottom", "top") if below else ("top", "bottom")
    if gx >= MIN_RUN and gy < 0:
        return [("h", side_s, side_d)]
    if gy >= MIN_RUN and gx < 0:
        return [("v", vert_s, vert_d)]
    if gx >= MIN_RUN and gy >= MIN_RUN:
        return [("l1", side_s, vert_d), ("l2", vert_s, side_d), ("z1", side_s, side_d), ("z2", vert_s, vert_d)]
    return []


def _build(kind, s, d, edge_s, edge_d, ps, pd):
    """The route (list of points) for a kind of arrow with its two ports (positions along the sides used)."""
    a, b = _point(s, edge_s, ps), _point(d, edge_d, pd)
    if kind in ("h", "z1"):
        if kind == "h" and abs(a[1] - b[1]) < 1.0:
            return [a, [b[0], a[1]]]
        xm = (a[0] + b[0]) / 2
        return [a, [xm, a[1]], [xm, b[1]], b]
    if kind in ("v", "z2"):
        if kind == "v" and abs(a[0] - b[0]) < 1.0:
            return [a, [a[0], b[1]]]
        ym = (a[1] + b[1]) / 2
        return [a, [a[0], ym], [b[0], ym], b]
    if kind == "l1":
        return [a, [b[0], a[1]], b]
    return [a, [a[0], b[1]], b]                                  # l2


def _solve_ports(ends, r, edge):
    """Positions along one side for every arrow end that uses it: evenly spread, in the order of where the arrows come
    from; an end that is pinned (a straight arrow) keeps its place and the others keep clear of it."""
    _, lo, hi, _ = _side(r, edge)
    lo, hi = (lo + MARGIN, hi - MARGIN) if hi - lo > 4 * MARGIN else ((lo + hi) / 2, (lo + hi) / 2)
    ends.sort(key=lambda e: e["other"])
    count = len(ends)
    pos = [lo + (hi - lo) * (i + 1) / (count + 1) if count > 1 else (lo + hi) / 2 for i in range(count)]
    pinned = [e.get("pin") is not None for e in ends]
    for i, e in enumerate(ends):
        if pinned[i]:
            pos[i] = e["pin"]
    spacing = 10.0
    for i in range(1, count):
        if not pinned[i] and pos[i] < pos[i - 1] + spacing:
            pos[i] = pos[i - 1] + spacing
    for i in range(count - 2, -1, -1):
        if not pinned[i] and pos[i] > pos[i + 1] - spacing:
            pos[i] = pos[i + 1] - spacing
    for i, e in enumerate(ends):
        e["port"] = min(max(pos[i], r_lo(r, edge)), r_hi(r, edge))


def r_lo(r, edge):
    return _side(r, edge)[1]


def r_hi(r, edge):
    return _side(r, edge)[2]


def _rider_spot(route):
    """(x, y, anchor) for a label that rides on a route: the middle of its longest segment, clear of the line."""
    best = max(zip(route, route[1:]), key=lambda p: abs(p[1][0] - p[0][0]) + abs(p[1][1] - p[0][1]))
    (x1, y1), (x2, y2) = best
    if abs(x2 - x1) >= abs(y2 - y1):
        return (x1 + x2) / 2, y1 - 8, "middle"
    return x1 + 8, (y1 + y2) / 2 + 4, "start"


def tidy(figure):
    """Tidy one figure in place. Returns the notes (strings) for the run."""
    steps = figure["steps"]
    notes = []
    label = f'{figure["id"]}: '
    all_boxes = [(s, s["rect"]) for s in steps if s["kind"] == "box"]
    if len(all_boxes) < 2:
        return notes
    # 1. tie arrows to boxes, from the page's own positions
    ties = []
    for n, s in enumerate(steps):
        if s["kind"] != "arrow":
            continue
        a, b = _box_at(all_boxes, s["x1"], s["y1"]), _box_at(all_boxes, s["x2"], s["y2"])
        if a is None or b is None or a == b:
            continue
        ra, rb = all_boxes[a][1], all_boxes[b][1]
        if _inside(rb, ra) or _inside(ra, rb):
            continue
        ties.append((n, a, b))
    # 2. overlaps between boxes that have text
    fix_overlaps([(s, r) for s, r in all_boxes if s["texts"]], notes, label)
    # 3. choose how each arrow runs
    plans = []
    for n, a, b in ties:
        s, d = all_boxes[a][1], all_boxes[b][1]
        options = _candidates(s, d)
        if not options:
            notes.append(f'{label}an arrow between "{_name(all_boxes[a][0])}" and "{_name(all_boxes[b][0])}" is kept as drawn: the boxes touch or overlap.')
            continue
        others = [r for st, r in all_boxes if st["texts"] and r is not s and r is not d and not _inside(s, r) and not _inside(d, r)]
        chosen, blocked = None, False
        for kind, es, ed in options:
            route = _build(kind, s, d, es, ed, sum(_side(s, es)[1:3]) / 2, sum(_side(d, ed)[1:3]) / 2)
            if not _crosses(route, others):
                chosen = (kind, es, ed)
                break
        if chosen is None:
            chosen, blocked = options[0], True
        plans.append({"n": n, "a": a, "b": b, "s": s, "d": d, "kind": chosen[0], "es": chosen[1], "ed": chosen[2],
                      "others": others, "blocked": blocked})
    # 4. ports: straight arrows between the same two boxes share the facing part of the two sides, pinned to it
    pair_groups = {}
    for plan in plans:
        if plan["kind"] in ("h", "v"):
            ox, oy = _overlap(plan["s"], plan["d"])
            if (oy if plan["kind"] == "h" else ox) >= MIN_FACE:
                pair_groups.setdefault((min(plan["a"], plan["b"]), max(plan["a"], plan["b"]), plan["kind"]), []).append(plan)
    for group in pair_groups.values():
        s, d, kind = group[0]["s"], group[0]["d"], group[0]["kind"]
        if kind == "h":
            lo, hi = max(s["y"], d["y"]) + MARGIN, min(_bottom(s), _bottom(d)) - MARGIN
        else:
            lo, hi = max(s["x"], d["x"]) + MARGIN, min(_right(s), _right(d)) - MARGIN
        if lo >= hi:
            continue
        for index, plan in enumerate(group):
            page = steps[plan["n"]]                                            # a lone arrow keeps the place the page gave it
            wanted = (page["y1"] + page["y2"]) / 2 if kind == "h" else (page["x1"] + page["x2"]) / 2
            plan["pin"] = lo + (hi - lo) * (index + 1) / (len(group) + 1) if len(group) > 1 else min(max(wanted, lo), hi)
    registry = {}
    for plan in plans:
        for role, box, edge, other_box in (("s", plan["a"], plan["es"], plan["d"]), ("d", plan["b"], plan["ed"], plan["s"])):
            horizontal = _side(all_boxes[box][1], edge)[3]
            other = _centre(other_box)[0] if horizontal else _centre(other_box)[1]
            end = {"plan": plan, "role": role, "other": other, "pin": plan.get("pin")}
            plan[role + "_end"] = end
            registry.setdefault((box, edge), []).append(end)
    for (box, edge), ends in registry.items():
        _solve_ports(ends, all_boxes[box][1], edge)
    # 5. the routes
    for plan in plans:
        route = _build(plan["kind"], plan["s"], plan["d"], plan["es"], plan["ed"], plan["s_end"]["port"], plan["d_end"]["port"])
        if plan["blocked"] or _crosses(route, plan["others"]):
            notes.append(f'{label}an arrow from "{_name(all_boxes[plan["a"]][0])}" to "{_name(all_boxes[plan["b"]][0])}" runs through another box.')
        steps[plan["n"]]["route"] = route
        n = plan["n"]
        if n + 1 < len(steps) and steps[n + 1]["kind"] == "labels" and steps[n + 1].get("rider"):      # labels riding on the arrow
            x, y, anchor = _rider_spot(route)
            for k, t in enumerate(steps[n + 1]["texts"]):
                t["x"], t["y"], t["anchor"] = x, y - 14 * k, anchor
    # 6. the frame must hold everything
    vx, vy, vw, vh = figure["viewbox"]
    xs = [vx, vx + vw] + [r["x"] for _, r in all_boxes] + [_right(r) for _, r in all_boxes]
    ys = [vy, vy + vh] + [r["y"] for _, r in all_boxes] + [_bottom(r) for _, r in all_boxes]
    for st in steps:
        for x, y in st.get("route", []):
            xs.append(x)
            ys.append(y)
    figure["viewbox"] = [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]
    return notes
