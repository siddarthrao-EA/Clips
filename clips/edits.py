"""Edits a redo line can ask for (decision record sections 28 and 29). Pure Python, so run.py and the drawer share one reading of the file.

  <clip name> | hide kicker, subline, source | highlight "Relationship Map" | fill | size +1 "Governance", "Risk & Cost" | scale 120% | text +2

hide       leave parts of the title block out
highlight  the words of the headline that go in the orange block (a phrase, in quotes)
fill       drawings: the side margins go from 96 px to 48 px, so the drawing is about 5.6% bigger (tables: the same room)
size       drawings: these texts get N pixels bigger (pixels on the 1920 x 1080 picture); can be given more than once.
           `size +1 labels` means every small label of a drawing (the loose texts that are not inside a box)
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
                labels = bool(number) and number.group(3).strip().lower() == "labels"
                if not number or not (words or labels) or not -5 <= float(number.group(1)) <= 10:
                    problems.append(f'{name}: "size {rest.strip()}" is not understood (use size +1 "First text", "Second text"  or  size +1 labels)')
                else:
                    edits.setdefault("size", []).append({"delta": float(number.group(1)), "words": [] if labels else words, "labels": labels})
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


# The problem part of a statement (decision record section 40, Siddarth's rule: in the precise problem statement of SLUDGE the highlight is
# "structurally cannot scale"): the first "cannot" phrase, with an adverb before it and the verb after it. Only if there is none, the first
# "unable to", "fails to" or "no way to" phrase.
_ADVERB = r"(?:(?!(?:family|supply|reply|apply|assembly|only|early|daily|likely|italy)\b)[A-Za-z]{4,}ly\s+)?"
_CANNOT = re.compile(r"\b(" + _ADVERB + r"(?:cannot|can't|can\u2019t|can not)\s+[A-Za-z]+)", re.I)
_OTHER = re.compile(r"\b(" + _ADVERB + r"(?:unable to|fails? to|no way to)\s+[A-Za-z]+)", re.I)


def problem_phrase(text):
    """The words of `text` that name the problem (see above), or None."""
    for pattern in (_CANNOT, _OTHER):
        found = pattern.search(text or "")
        if found:
            return found.group(1)
    return None


def size_delta(edits, text, label=False):
    """Pixels to add to this text (0 if no size edit names it); label=True for a loose label of a drawing (`size +1 labels`)."""
    key = " ".join(text.split()).lower()
    return sum(item["delta"] for item in edits.get("size", [])
               if (label and item.get("labels")) or any(" ".join(w.split()).lower() == key for w in item["words"]))


DEFAULTS_FILE = "defaults.txt"


def load_defaults(root=None):
    """The edits every clip gets (defaults.txt in the repo, the line whose name is `*`), or {}. Problems are returned as the second value."""
    import os
    path = os.path.join(root or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), DEFAULTS_FILE)
    try:
        parsed, problems = parse(open(path, encoding="utf-8").read())
    except OSError:
        return {}, []
    return parsed.get("*", {}), problems


def merge(defaults, own):
    """The edits for one clip: the defaults, then what the clip's own redo line asks for. hide adds up; size adds up; the others of the clip win.
    "explicit" lists the keys the clip's own line asked for: only those are reported when they do not apply to the clip."""
    out = {k: (list(v) if isinstance(v, list) else v) for k, v in (defaults or {}).items()}
    for key, value in (own or {}).items():
        if key == "hide":
            out["hide"] = sorted(set(out.get("hide", [])) | set(value))
        elif key == "size":
            out["size"] = out.get("size", []) + list(value)
        else:
            out[key] = value
    out["explicit"] = sorted((own or {}).keys())
    return out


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
        parts.append(f'{"all labels" if item.get("labels") else "text " + ", ".join(item["words"])} {item["delta"]:+g} px')
    if "scale" in edits:
        parts.append(f'table scaled to {edits["scale"] * 100:g}%')
    if "text" in edits:
        parts.append(f'cell text {edits["text"]:+g} px')
    return "; ".join(parts)
