"""Edits a redo line can ask for (decision record sections 28 and 29). Pure Python, so run.py and the drawer share one reading of the file.

  <clip name> | hide kicker, subline, source | highlight "Relationship Map" | fill | size +1 "Governance", "Risk & Cost" | scale 120% | text +2

hide       leave parts of the title block out
highlight  the words of the headline that go in the orange block (a phrase, in quotes)
fill       drawings: the side margins go from 96 px to 48 px, so the drawing is about 5.6% bigger (tables: the same room)
size       drawings: these texts get N pixels bigger (pixels on the 1920 x 1080 picture); can be given more than once
scale      tables: width and height grow by this much (120% = 20% bigger), as far as the frame allows
text       tables: all cell text gets N pixels bigger
Other `|` fields on the line (kind, summary of the generated list) are ignored."""
import re

HIDE_WORDS = ("kicker", "subline", "source")
FIELDS = ("hide", "highlight", "fill", "size", "scale", "text")
QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'"})     # a text editor may turn " into curly quotes


def _quoted(text):
    return [q.strip() for q in re.findall(r'"([^"]*)"', text) if q.strip()]


def _number(text, what, problems, name, low, high):
    found = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*(px)?\s*$", text)
    if not found or not low <= float(found.group(1)) <= high:
        problems.append(f'{name}: "{what} {text.strip()}" is not understood (use a number from {low:+d} to {high:+d}, for example {what} +2)')
        return None
    return float(found.group(1))


def parse(text):
    """({clip name: edits}, problems) from the uncommented lines of redo.txt. edits is a dict that has only the keys that were asked for:
    hide (sorted list), highlight (str), fill (True), size (list of {"delta", "words"}), scale (float, 1.2 = 120%), text (int)."""
    text = text.translate(QUOTES)
    out, problems = {}, []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split("|")]
        name, edits = fields[0], {}
        if not name:
            continue
        for field in fields[1:]:
            word, _, rest = field.partition(" ")
            word = word.lower()
            if word not in FIELDS:
                continue                                                  # kind and summary fields of the generated list
            if word == "hide":
                words = [w for w in re.split(r"[,\s]+", rest.strip().lower()) if w]
                bad = [w for w in words if w not in HIDE_WORDS]
                for w in bad:
                    problems.append(f'{name}: "{w}" is not something that can be hidden (use: {", ".join(HIDE_WORDS)})')
                edits["hide"] = sorted(set(words) - set(bad))
            elif word == "highlight":
                phrase = (_quoted(rest) or [rest.strip()])[0]
                if phrase:
                    edits["highlight"] = phrase
                else:
                    problems.append(f'{name}: highlight needs the words to highlight, for example highlight "Relationship Map"')
            elif word == "fill":
                edits["fill"] = True
            elif word == "size":
                number = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*(px)?\s*(.*)$", rest)
                words = _quoted(rest)
                if not number or not words or not -5 <= float(number.group(1)) <= 10:
                    problems.append(f'{name}: "size {rest.strip()}" is not understood (use size +1 "First text", "Second text")')
                else:
                    edits.setdefault("size", []).append({"delta": float(number.group(1)), "words": words})
            elif word == "scale":
                pct = re.match(r"^\s*(\d+(?:\.\d+)?)\s*%\s*$", rest)
                value = float(pct.group(1)) / 100 if pct else None
                if value is None or not 0.5 <= value <= 3:
                    problems.append(f'{name}: "scale {rest.strip()}" is not understood (use a percentage from 50% to 300%, for example scale 120%)')
                else:
                    edits["scale"] = value
            elif word == "text":
                value = _number(rest, "text", problems, name, -5, 10)
                if value is not None:
                    edits["text"] = value
        out[name] = edits
    return out, problems


def norm(word):
    return re.sub(r"\W", "", word).lower()


def find_phrase(words, phrase):
    """Positions of the words of the headline that make up `phrase` (every place where the phrase occurs, words in a row)."""
    wanted = [norm(w) for w in phrase.split() if norm(w)]
    heads = [norm(w) for w in words]
    found = []
    if not wanted:
        return found
    for i in range(len(heads) - len(wanted) + 1):
        if heads[i:i + len(wanted)] == wanted:
            found.extend(range(i, i + len(wanted)))
    return found


def size_delta(edits, text):
    """Pixels to add to this text (0 if no size edit names it)."""
    key = " ".join(text.split()).lower()
    return sum(item["delta"] for item in edits.get("size", []) if any(" ".join(w.split()).lower() == key for w in item["words"]))


def describe(edits):
    """The edits in words, for the run's Notes."""
    parts = []
    if edits.get("hide"):
        parts.append("without " + ", ".join(edits["hide"]))
    if edits.get("highlight"):
        parts.append(f'highlighting "{edits["highlight"]}"')
    if edits.get("fill"):
        parts.append("with the side margins reduced (fill)")
    for item in edits.get("size", []):
        parts.append(f'text {", ".join(item["words"])} {item["delta"]:+g} px')
    if "scale" in edits:
        parts.append(f'table scaled to {edits["scale"] * 100:g}%')
    if "text" in edits:
        parts.append(f'cell text {edits["text"]:+g} px')
    return "; ".join(parts)
