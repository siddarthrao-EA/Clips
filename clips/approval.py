"""The parts list (decision record section 20): card grids and tables are found by rules, so the run stops after reading
and writes parts.txt. Siddarth deletes the lines he does not want and types `clips approve`; only those are drawn."""

HEADER = ["# Parts found on the pages. Delete the line of any part you do not want, then save this file and type:  clips approve",
          "# Only the name before the first | counts. Do not change names or add lines."]


def listing(figures, listed):
    """figures: [(file name, figure dict)] of card grids and tables; listed: [(page number, item)] of things not built yet."""
    lines = list(HEADER)
    for file, fig in figures:
        title = fig.get("title") or fig.get("label") or ""
        lines.append(f'{file} | {fig["kind"]} | {fig["summary"]}' + (f' | {title}' if title else ""))
    if listed:
        lines += ["#", "# Found, but not built yet (these will not be drawn):"]
        for number, item in listed:
            lines.append(f'#   page {number:02d}: {item["kind"]}: {item.get("title") or "no title"}')
    return "\n".join(lines) + "\n"


def approved(text):
    """The set of file names left in the text."""
    names = set()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "|" in line:
            names.add(line.split("|", 1)[0].strip())
    return names


HIDE_WORDS = ("kicker", "subline", "source")      # the parts of a clip's title block that a redo line can hide


def parse_redo(text):
    """({file name: set of words to hide}, problems) from the uncommented lines of redo.txt. A line is
    `name | hide kicker, subline, source`; other `|` fields (kind, summary) are ignored. Only words in HIDE_WORDS are accepted."""
    import re
    hide, problems = {}, []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split("|")]
        name = fields[0]
        if not name:
            continue
        hide.setdefault(name, set())
        for field in fields[1:]:
            found = re.match(r"(?i)^hide\s+(.+)$", field)
            if not found:
                continue
            for word in re.split(r"[,\s]+", found.group(1).strip().lower()):
                if not word:
                    continue
                if word in HIDE_WORDS:
                    hide[name].add(word)
                else:
                    problems.append(f'{name}: "{word}" is not something that can be hidden (use: {", ".join(HIDE_WORDS)})')
    return hide, problems
