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

