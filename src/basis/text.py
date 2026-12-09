import re
import unicodedata

_SINGLE_QUOTES = (0x2018, 0x2019, 0x201A, 0x2032)
_DOUBLE_QUOTES = (0x201C, 0x201D, 0x201E)
_DASHES = (0x2010, 0x2012, 0x2013, 0x2014, 0x2212)
_EQUIVALENTS = str.maketrans(
    {chr(c): "'" for c in _SINGLE_QUOTES}
    | {chr(c): '"' for c in _DOUBLE_QUOTES}
    | {chr(c): "-" for c in _DASHES}
    | {chr(0xD7): "x", chr(0xB7): "."}
)
_COMPARISONS = str.maketrans({"≤": "<=", "⩽": "<=", "≦": "<=", "≥": ">=", "⩾": ">=", "≧": ">="})
_SPACES = re.compile(r"\s+")
_NOT_KEY = re.compile(r"[^0-9a-z%.<>=]")


def unify(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_EQUIVALENTS)
    return _SPACES.sub(" ", text).strip()


def normalize(text: str) -> str:
    return unify(text).lower()


def normalize_comparisons(text: str) -> str:
    return normalize(text).translate(_COMPARISONS)


def compact(text: str) -> str:
    return _NOT_KEY.sub("", normalize_comparisons(text))


def _broken_word(out: str, line: str) -> bool:
    return len(out) > 1 and out[-2].isalpha() and out[-2].islower() and line[:1].islower()


def join_lines(lines: list[str]) -> str:
    out = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if not out:
            out = line
        elif out.endswith("-") and _broken_word(out, line):
            out = out[:-1] + line
        elif out.endswith("-"):
            out += line
        else:
            out += " " + line
    return out
