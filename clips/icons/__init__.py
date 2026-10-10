"""Icons for profile clips (decision record section 38): Phosphor, MIT licence, a curated set under clips/icons/phosphor/{regular,fill}.
Pure Python: finds the icon for a role."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
_CONCEPTS = None


def concepts():
    global _CONCEPTS
    if _CONCEPTS is None:
        data = json.load(open(os.path.join(HERE, "concepts.json"), encoding="utf-8"))
        _CONCEPTS = [(k, v) for k, v in data.items() if not k.startswith("_")]
    return _CONCEPTS


def icon_name(*texts):
    """The Phosphor icon for the first role word found in these texts (whole words), or None."""
    joined = " ".join(t.lower() for t in texts if t)
    for word, name in concepts():
        if re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", joined):
            return name
    return None


def icon_path(name, weight="fill"):
    path = os.path.join(HERE, "phosphor", weight, f"{name}.svg")
    return path if name and os.path.isfile(path) else None
