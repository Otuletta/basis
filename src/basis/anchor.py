import re
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field
from rapidfuzz import fuzz, process

from basis.ingest.data import cell
from basis.sources import Block, Box, CodeFile, Document
from basis.text import compact, normalize, normalize_comparisons, unify

_ELLIPSIS = re.compile(r"\s*(?:\[\s*\.\.\.\s*\]|\.\.\.|…)\s*")
_NUMBER = re.compile(r"(?:(?<![\w.)\]%])-)?\d+(?:[.,]\d+)*")
_DETACHED_SIGN = re.compile(r"(^|[=(\[<>:;,]\s?)-\s(?=\d)")
_COMPARISON = re.compile(r"[<>]=?")
_FUZZY_SCORE = 90.0
_RELOCATE_SCORE = 93.0
_MIN_FUZZY = 15
_MIN_RELOCATE = 12
_MIN_QUOTE = 12
_MIN_NUMERIC_QUOTE = 5
_NEGATIONS = {
    "not",
    "no",
    "never",
    "without",
    "none",
    "neither",
    "nor",
    "cannot",
    "nothing",
    "nobody",
    "nunca",
    "sin",
    "ni",
    "ningún",
    "ninguna",
    "ninguno",
    "tampoco",
    "jamás",
}
_NEGATING_PREFIXES = ("non", "un", "in", "im", "ir", "dis")
_UP = {
    "increase",
    "increased",
    "increases",
    "increasing",
    "higher",
    "greater",
    "larger",
    "more",
    "above",
    "positive",
    "positively",
    "up",
    "upregulated",
    "gain",
    "elevated",
    "raised",
    "improved",
    "better",
    "aumento",
    "aumentó",
    "aumentaron",
    "mayor",
    "mayores",
    "más",
    "superior",
}
_DOWN = {
    "decrease",
    "decreased",
    "decreases",
    "decreasing",
    "lower",
    "smaller",
    "fewer",
    "less",
    "below",
    "negative",
    "negatively",
    "down",
    "downregulated",
    "loss",
    "reduced",
    "worsened",
    "worse",
    "disminución",
    "disminuyó",
    "disminuyeron",
    "menor",
    "menores",
    "menos",
    "inferior",
}


class AnchorStatus(StrEnum):
    EXACT = "exacta"
    NORMALIZED = "normalizada"
    FUZZY = "aproximada"
    RELOCATED = "reubicada"
    REJECTED = "rechazada"


class Anchor(BaseModel):
    status: AnchorStatus
    blocks: list[str] = Field(default_factory=list[str])
    page: int | None = None
    text: str = ""
    boxes: list[Box] = Field(default_factory=list[Box])

    @property
    def ok(self) -> bool:
        return self.status is not AnchorStatus.REJECTED


def extend(text: str, word: str) -> str:
    """Joins quoted words the way the audit expects them: no space after a line-break hyphen."""
    return text + word if not text or text.endswith("-") else f"{text} {word}"


def row_text(frame: pd.DataFrame, row: int) -> str:
    """How a cited table row reads: the header for row 0, otherwise its non-empty column: value pairs."""
    if row == 0:
        return " | ".join(str(c) for c in frame.columns)
    return " | ".join(f"{c}: {cell(v)}" for c, v in frame.iloc[row - 1].items() if cell(v))


@dataclass(frozen=True)
class _Entry:
    blocks: tuple[Block, ...]
    keys: str
    owners: tuple[tuple[int, int], ...]
    plain: str


def _entry(blocks: tuple[Block, ...]) -> _Entry:
    keys: list[str] = []
    owners: list[tuple[int, int]] = []
    for b, block in enumerate(blocks):
        for w, word in enumerate(block.words):
            key = compact(word.text)
            keys.append(key)
            owners.extend([(b, w)] * len(key))
    return _Entry(blocks, "".join(keys), tuple(owners), normalize(" ".join(b.text for b in blocks)))


def _figures(text: str) -> list[str]:
    """Signed numbers and comparison signs, which compact keys drop or blur."""
    text = _DETACHED_SIGN.sub(r"\1-", normalize_comparisons(text))
    numbers = [n.replace(",", "") for n in _NUMBER.findall(text)]
    return numbers + _COMPARISON.findall(text)


def _numbers_hold(quote: str, found: str) -> bool:
    pool = _figures(found)
    for figure in _figures(quote):
        if figure not in pool:
            return False
        pool.remove(figure)
    return True


def _long_enough(segments: list[str]) -> bool:
    size = sum(map(len, segments))
    digits = sum(ch.isdigit() for seg in segments for ch in seg)
    return size >= _MIN_QUOTE or (digits >= 2 and size >= _MIN_NUMERIC_QUOTE)


def _words(text: str) -> Counter[str]:
    return Counter(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", normalize(text)))


def _flips_direction(a: Counter[str], b: Counter[str]) -> bool:
    only_a, only_b = set(a - b), set(b - a)
    return bool((only_a & _UP and only_b & _DOWN) or (only_a & _DOWN and only_b & _UP))


def _negating(word: str) -> bool:
    return word in _NEGATIONS or word.endswith("n't")


def _hides_negation(entry: _Entry, segments: list[str], start: int) -> bool:
    """Whether an ellipsis leaves out a negation where the quote breaks off or resumes, as in "did [not]
    reduce"; one deeper inside the omitted text does not change what the quoted words say."""
    cursor = start + len(segments[0])
    for segment in segments[1:]:
        at = entry.keys.find(segment, cursor)
        edges = {entry.owners[cursor - 1], entry.owners[at]}
        left_out = [o for o in dict.fromkeys(entry.owners[cursor:at]) if o not in edges]
        for b, w in left_out[:1] + left_out[-2:]:
            if any(_negating(word) for word in _words(entry.blocks[b].words[w].text)):
                return True
        cursor = at + len(segment)
    return False


def _same_polarity(quote: str, found: str) -> bool:
    a, b = _words(quote), _words(found)
    if _flips_direction(a, b):
        return False
    for word in (a - b) + (b - a):
        if _negating(word):
            return False
        for prefix in _NEGATING_PREFIXES:
            root = word[len(prefix) :]
            if word.startswith(prefix) and root and (root in a or root in b):
                return False
    return True


def _segments(quote: str) -> list[str]:
    return [k for k in (compact(part) for part in _ELLIPSIS.split(quote)) if k]


def _find(entry: _Entry, segments: list[str], after: int = 0) -> tuple[int, int] | None:
    start = entry.keys.find(segments[0], after)
    if start < 0:
        return None
    cursor = start + len(segments[0])
    for segment in segments[1:]:
        at = entry.keys.find(segment, cursor)
        if at < 0:
            return None
        cursor = at + len(segment)
    return start, cursor


def _fuzzy(entry: _Entry, key: str) -> tuple[int, int, float] | None:
    if len(key) < _MIN_FUZZY or len(key) > len(entry.keys):
        return None
    hit = fuzz.partial_ratio_alignment(key, entry.keys, score_cutoff=_FUZZY_SCORE)
    if hit is None:
        return None
    return hit.dest_start, hit.dest_end, hit.score


def merge_boxes(boxes: list[tuple[int, Box]]) -> list[Box]:
    merged: list[tuple[int, Box]] = []
    for page, box in boxes:
        if merged:
            last_page, last = merged[-1]
            same_line = last_page == page and abs(last.top - box.top) < 0.5 * (box.bottom - box.top)
            if same_line and box.x0 >= last.x0:
                merged[-1] = (page, last.union(box))
                continue
        merged.append((page, box))
    return [box for _, box in merged]


def _anchor(entry: _Entry, span: tuple[int, int], status: AnchorStatus) -> Anchor:
    start, end = span
    first, last = entry.owners[start], entry.owners[max(start, end - 1)]
    picked: list[tuple[Block, int]] = []
    for b in range(first[0], last[0] + 1):
        block = entry.blocks[b]
        lo = first[1] if b == first[0] else 0
        hi = last[1] if b == last[0] else len(block.words) - 1
        picked.extend((block, w) for w in range(lo, hi + 1))
    text = ""
    for block, w in picked:
        text = extend(text, block.words[w].text)
    used = list(dict.fromkeys(block.id for block, _ in picked))
    return Anchor(
        status=status,
        blocks=used,
        page=picked[0][0].page,
        text=text,
        boxes=merge_boxes([(block.page, block.words[w].box) for block, w in picked]),
    )


class TextIndex:
    def __init__(self, documents: list[Document]) -> None:
        self._order: list[Block] = [b for doc in documents for b in doc.blocks if b.words]
        self._position = {block.id: i for i, block in enumerate(self._order)}
        self._single = [_entry((block,)) for block in self._order]

    def _pair(self, i: int) -> _Entry | None:
        if i + 1 >= len(self._order) or self._order[i].doc != self._order[i + 1].doc:
            return None
        return _entry((self._order[i], self._order[i + 1]))

    def _try(self, entry: _Entry, quote: str, relocated: bool) -> Anchor | None:
        segments = _segments(quote)
        if not segments or not _long_enough(segments):
            return None
        span = _find(entry, segments)
        if span is not None:
            exact = all(normalize(p) in entry.plain for p in _ELLIPSIS.split(quote) if p.strip())
            if relocated:
                status = AnchorStatus.RELOCATED
            else:
                status = AnchorStatus.EXACT if exact else AnchorStatus.NORMALIZED
            while span is not None:
                found = _anchor(entry, span, status)
                hides = len(segments) > 1 and _hides_negation(entry, segments, span[0])
                if not hides and _numbers_hold(quote, found.text):
                    return found
                span = _find(entry, segments, span[0] + 1)
            return None
        if len(segments) > 1:
            return None
        hit = _fuzzy(entry, segments[0])
        if hit is None or (relocated and hit[2] < _RELOCATE_SCORE):
            return None
        found = _anchor(entry, hit[:2], AnchorStatus.FUZZY)
        if not _numbers_hold(quote, found.text) or not _same_polarity(quote, found.text):
            return None
        if relocated:
            found.status = AnchorStatus.RELOCATED
        return found

    def anchor(self, claimed: str, quote: str) -> Anchor:
        claimed = claimed.strip()
        position = self._position.get(claimed)
        if position is not None:
            nearby = [self._single[position], self._pair(position)]
            if position > 0:
                nearby.append(self._pair(position - 1))
            for entry in nearby:
                found = self._try(entry, quote, relocated=False) if entry else None
                if found is not None:
                    if claimed not in found.blocks:
                        found.status = AnchorStatus.RELOCATED
                    return found
        return self._relocate(quote)

    def _relocate(self, quote: str) -> Anchor:
        segments = _segments(quote)
        rejected = Anchor(status=AnchorStatus.REJECTED)
        if not segments or sum(map(len, segments)) < _MIN_RELOCATE:
            return rejected
        exact = [entry for entry in self._single if _find(entry, segments) is not None]
        if len(exact) == 1 or (exact and len(segments[0]) >= 40):
            found = self._try(exact[0], quote, relocated=True)
            return found or rejected
        if exact or len(segments) > 1:
            return rejected
        key = segments[0]
        pool = [i for i, entry in enumerate(self._single) if len(entry.keys) >= len(key)]
        best = process.extract(
            key,
            [self._single[i].keys for i in pool],
            scorer=fuzz.partial_ratio,
            score_cutoff=_RELOCATE_SCORE,
            limit=5,
        )
        for _, _, position in best:
            found = self._try(self._single[pool[position]], quote, relocated=True)
            if found is not None:
                return found
        return rejected


_DATA_ROW = re.compile(r"#\s*(?:fila|row)\s*=?\s*(\d+)", re.I)
_CODE_LINES = re.compile(r"#\s*L?(\d+)(?:\s*-\s*L?(\d+))?$", re.I)


def _as_number(text: str) -> float | None:
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def _cell_hit(part: str, cells: list[str]) -> bool:
    number = _as_number(part)
    for value in cells:
        if part == value:
            return True
        if number is not None:
            other = _as_number(value)
            if other is not None and abs(other - number) < 1e-9:
                return True
        elif len(part) >= 3 and part in value and not value.startswith("-" + part):
            return True
    return False


def _signed(text: str) -> str:
    """A cell or quoted value as a key that, unlike compact keys, keeps the minus of a negative number."""
    key = compact(text)
    return "-" + key if key[:1].isdigit() and unify(text).lstrip().startswith("-") else key


def _quote_parts(quote: str, columns: set[str]) -> list[str]:
    rendered = [piece.partition(":") for piece in quote.split(" | ")]
    if all(sep and compact(head) in columns for head, sep, _ in rendered):
        return [key for _, _, value in rendered if (key := _signed(value))]
    return [key for part in re.split(r"[|;\t]|,\s", quote) if (key := _signed(part))]


class DataIndex:
    def __init__(self, tables: list[Any]) -> None:
        self._tables = {t.source: t for t in tables}
        self._rows: dict[str, list[list[str]]] = {}

    def _cells(self, source: str) -> list[list[str]]:
        if source not in self._rows:
            frame = self._tables[source].frame
            header = [compact(str(c)) for c in frame.columns]
            rows = [[_signed(cell(v)) for v in row] for row in frame.itertuples(index=False)]
            self._rows[source] = [header, *rows]
        return self._rows[source]

    def knows(self, claimed: str) -> bool:
        return bool(self._match(claimed))

    def _match(self, claimed: str) -> list[str]:
        base = _DATA_ROW.sub("", claimed).strip()
        if base in self._tables:
            return [base]
        return [s for s in self._tables if s.split("!")[0] == base.split("!")[0]]

    def anchor(self, claimed: str, quote: str) -> Anchor:
        rejected = Anchor(status=AnchorStatus.REJECTED)
        wanted = _DATA_ROW.search(claimed)
        for source in self._match(claimed):
            rows = self._cells(source)
            parts = _quote_parts(quote, set(rows[0]))
            if not parts or (len(parts) == 1 and len(parts[0]) < 6):
                continue
            order = list(range(len(rows)))
            if wanted:
                hint = int(wanted.group(1))
                order.sort(key=lambda i: abs(i - hint))
            for i in order:
                if not all(_cell_hit(p, rows[i]) for p in parts):
                    continue
                text = row_text(self._tables[source].frame, i)
                label = f"{source}#fila={i}" if i else f"{source}#encabezado"
                exact = not wanted or int(wanted.group(1)) == i
                status = AnchorStatus.EXACT if exact else AnchorStatus.RELOCATED
                return Anchor(status=status, blocks=[label], text=text)
        return rejected


def _code_key(text: str) -> str:
    return "".join(normalize(text).split())


class CodeIndex:
    def __init__(self, files: list[CodeFile]) -> None:
        self._files = {f.path: f for f in files}

    def anchor(self, claimed: str, quote: str) -> Anchor:
        rejected = Anchor(status=AnchorStatus.REJECTED)
        path, _, lines = claimed.partition("#")
        code = self._files.get(path.strip())
        key = _code_key(quote)
        if code is None or len(compact(quote)) < 8:
            return rejected
        keys = [_code_key(line) for line in code.lines]
        joined = "".join(keys)
        at = joined.find(key)
        if at < 0:
            return rejected
        starts: list[int] = []
        total = 0
        for k in keys:
            starts.append(total)
            total += len(k)
        first = max(i for i, s in enumerate(starts) if s <= at)
        last = max(i for i, s in enumerate(starts) if s <= at + len(key) - 1)
        match = _CODE_LINES.search("#" + lines) if lines else None
        claimed_first = int(match.group(1)) if match else None
        status = AnchorStatus.EXACT if claimed_first in (None, first + 1) else AnchorStatus.RELOCATED
        if claimed_first is not None and abs(claimed_first - (first + 1)) <= 2:
            status = AnchorStatus.EXACT
        label = f"{code.path}#L{first + 1}" + (f"-L{last + 1}" if last > first else "")
        text = "\n".join(code.lines[first : last + 1])
        return Anchor(status=status, blocks=[label], text=text)


BLOCK_ID = re.compile(r"^[A-Z]\d*:\d+\.\d+$")


class EvidenceGate:
    def __init__(self, documents: list[Document], tables: list[Any], code: list[CodeFile]) -> None:
        self.text = TextIndex(documents)
        self.data = DataIndex(tables)
        self.code = CodeIndex(code)
        self._code_paths = {c.path for c in code}

    def anchor(self, source: str, quote: str) -> Anchor:
        source = source.strip().strip("[]")
        if BLOCK_ID.match(source):
            return self.text.anchor(source, quote)
        if source.split("#")[0].strip() in self._code_paths:
            return self.code.anchor(source, quote)
        if self.data.knows(source):
            return self.data.anchor(source, quote)
        return self.text.anchor(source, quote)
