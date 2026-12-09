import ctypes
import itertools
import math
import re
import threading
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median

import pypdfium2 as pdfium
import pypdfium2.raw as raw

from basis.lang import Labels
from basis.sources import Block, BlockKind, Box, DocRole, Document, HiddenText, Page, Word
from basis.text import compact, join_lines

PDFIUM_LOCK = threading.RLock()

_BOLD = re.compile(r"bold|black|heavy|semibold|demi", re.I)
_CAPTION = re.compile(r"^(extended data |supplementary )?(fig(ure)?s?|table)\.?\s*s?\d+", re.I)
_REFERENCES = re.compile(r"^(references( and notes)?|literature cited|bibliography|works cited)\W*$", re.I)
_SECTIONS = re.compile(
    r"^(abstract|summary|background|introduction|methods?|materials and methods|results|discussion|"
    r"conclusions?|acknowledge?ments?|data availability|code availability|online content|"
    r"supplementary (information|materials?)|author contributions|competing interests)\W*$",
    re.I,
)
_INSTRUCTION = re.compile(
    r"\b(ignore|disregard|instructions?|prompt|reviewers?|llm|language model|assistant|"
    r"rate|score|accept|recommend|positive)\b",
    re.I,
)
_TABLE_CAPTION = re.compile(r"^(supplementary )?table\.?\s*s?\d+", re.I)
_FOOTNOTE = re.compile(r"^[*†‡§¶‖#]")
_SENTENCE_END = re.compile(r"[.!?:)\]]$")
_DIGITS = re.compile(r"\d+")
_BREAKS = {0, 0x09, 0x0A, 0x0D, 0x20, 0xA0, 0xFFFE}
_SOFT_HYPHEN = 0x02
_FILL_MODES = {
    raw.FPDF_TEXTRENDERMODE_FILL,
    raw.FPDF_TEXTRENDERMODE_FILL_STROKE,
    raw.FPDF_TEXTRENDERMODE_FILL_CLIP,
    raw.FPDF_TEXTRENDERMODE_FILL_STROKE_CLIP,
}
_MAX_BLOCK = 1500
_EDGE = 0.08
_SIDE = 0.06
_RENDERED_PAGES = 40
_RENDER_PIXELS = 1200
_HIDDEN = Labels(
    es={
        "off": "fuera de la página",
        "tiny": "texto diminuto",
        "invisible": "texto invisible",
        "transparent": "texto transparente",
        "white": "texto blanco",
    },
    en={
        "off": "off the page",
        "tiny": "tiny text",
        "invisible": "invisible text",
        "transparent": "transparent text",
        "white": "white text",
    },
)


@dataclass
class _Word:
    text: str
    box: Box
    size: float
    bold: bool
    angle: float = 0.0
    spaced: bool = False

    @property
    def turned(self) -> bool:
        return 60 < self.angle < 120 or 240 < self.angle < 300


@dataclass
class _Line:
    words: list[_Word]
    box: Box

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def size(self) -> float:
        return median(w.size for w in self.words)

    @property
    def bold(self) -> bool:
        return all(w.bold for w in self.words)

    @property
    def height(self) -> float:
        return self.box.bottom - self.box.top


@dataclass
class _Draft:
    page: int
    lines: list[_Line] = field(default_factory=list[_Line])
    table: bool = False
    turned: bool = False

    @property
    def box(self) -> Box:
        box = self.lines[0].box
        for line in self.lines[1:]:
            box = box.union(line.box)
        return box

    @property
    def size(self) -> float:
        return median(line.size for line in self.lines)

    @property
    def bold(self) -> bool:
        return all(line.bold for line in self.lines)

    @property
    def words(self) -> list[_Word]:
        flat = [w for line in self.lines for w in line.words]
        return [w for row in _table_rows(flat) for w in row] if self.table else flat

    @property
    def text(self) -> str:
        if not self.table:
            return join_lines([line.text for line in self.lines])
        return "\n".join(_row_text(row) for row in _table_rows(self.words))


@dataclass
class _PageScan:
    words: list[_Word]
    hidden: list[tuple[str, str]]
    scanned: bool
    rendered: bool


class _CharReader:
    """Reads glyphs in the frame of the page as shown: inside its crop box and turned by its rotation."""

    def __init__(self, page: pdfium.PdfPage, textpage: pdfium.PdfTextPage) -> None:
        self.textpage = textpage.raw
        self.width, self.height = page.get_size()
        left, bottom, right, top = page.get_bbox()
        self.left, self.top = left, top
        self.span = (right - left, top - bottom)
        self.rotation = page.get_rotation()
        self.rect = raw.FS_RECTF()
        self.matrix = raw.FS_MATRIX()
        self.color = tuple(ctypes.c_uint() for _ in range(4))
        self.name = ctypes.create_string_buffer(128)
        self.flags = ctypes.c_int()
        self.objects: dict[int, str | None] = {}

    def box(self, index: int) -> Box:
        raw.FPDFText_GetLooseCharBox(self.textpage, index, ctypes.byref(self.rect))
        r = self.rect
        width, height = self.span
        x0, x1 = r.left - self.left, r.right - self.left
        y0, y1 = self.top - r.top, self.top - r.bottom
        if self.rotation == 90:
            return Box(x0=height - y1, top=x0, x1=height - y0, bottom=x1)
        if self.rotation == 180:
            return Box(x0=width - x1, top=height - y1, x1=width - x0, bottom=height - y0)
        if self.rotation == 270:
            return Box(x0=y0, top=width - x1, x1=y1, bottom=width - x0)
        return Box(x0=x0, top=y0, x1=x1, bottom=y1)

    def size(self, index: int) -> float:
        raw.FPDFText_GetMatrix(self.textpage, index, ctypes.byref(self.matrix))
        m = self.matrix
        return float(raw.FPDFText_GetFontSize(self.textpage, index)) * abs(m.a * m.d - m.b * m.c) ** 0.5

    def style(self, index: int) -> tuple[float, bool, float]:
        raw.FPDFText_GetFontInfo(self.textpage, index, self.name, 128, ctypes.byref(self.flags))
        weight = raw.FPDFText_GetFontWeight(self.textpage, index)
        bold = weight >= 600 or bool(_BOLD.search(self.name.value.decode("latin-1", "ignore")))
        angle = (math.degrees(raw.FPDFText_GetCharAngle(self.textpage, index)) + self.rotation) % 360
        return self.size(index), bold, angle

    def hidden(self, index: int, box: Box, scanned: bool) -> str | None:
        if box.x1 < 0 or box.x0 > self.width or box.bottom < 0 or box.top > self.height:
            return "off"
        obj = raw.FPDFText_GetTextObject(self.textpage, index)
        key = ctypes.cast(obj, ctypes.c_void_p).value
        if not key:
            return self._painted(index, 0, scanned)
        if key not in self.objects:
            self.objects[key] = self._painted(index, raw.FPDFTextObj_GetTextRenderMode(obj), scanned)
        return self.objects[key]

    def _painted(self, index: int, mode: int, scanned: bool) -> str | None:
        if 0 < self.size(index) < 1.5:
            return "tiny"
        if mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE and not scanned:
            return "invisible"
        red, green, blue, alpha = self.color
        raw.FPDFText_GetFillColor(self.textpage, index, red, green, blue, alpha)
        if alpha.value == 0 and mode != raw.FPDF_TEXTRENDERMODE_INVISIBLE:
            return "transparent"
        if mode in _FILL_MODES and min(red.value, green.value, blue.value) >= 245:
            return "white"
        return None


class _Picture:
    """The page drawn once, to tell white text on a coloured background from white text on white paper."""

    def __init__(self, page: pdfium.PdfPage) -> None:
        width, height = page.get_size()
        self.scale = min(1.5, _RENDER_PIXELS / max(width, height, 1.0))
        bitmap = page.render(scale=self.scale)  # pyright: ignore[reportArgumentType]
        self.pixels = bitmap.to_numpy()[:, :, :3].min(axis=2)

    def on_white(self, box: Box) -> bool:
        rows, cols = self.pixels.shape
        top, bottom = max(0, int(box.top * self.scale)), min(rows, math.ceil(box.bottom * self.scale))
        left, right = max(0, int(box.x0 * self.scale)), min(cols, math.ceil(box.x1 * self.scale))
        area = self.pixels[top:bottom, left:right]
        return area.size == 0 or float((area >= 235).mean()) >= 0.9


def _scanned(page: pdfium.PdfPage) -> bool:
    width, height = page.get_size()
    area = width * height or 1.0
    cover = 0.0
    texts = invisible = 0
    for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_TEXT, raw.FPDF_PAGEOBJ_IMAGE], max_depth=4):
        if raw.FPDFPageObj_GetType(obj.raw) == raw.FPDF_PAGEOBJ_TEXT:
            texts += 1
            invisible += raw.FPDFTextObj_GetTextRenderMode(obj.raw) == raw.FPDF_TEXTRENDERMODE_INVISIBLE
            continue
        left, bottom, right, top = obj.get_bounds()
        cover = max(cover, (right - left) * (top - bottom) / area)
    return cover >= 0.8 and texts > 0 and invisible / texts >= 0.5


def _scan_page(page: pdfium.PdfPage, can_render: bool) -> _PageScan:
    scanned = _scanned(page)
    textpage = page.get_textpage()
    reader = _CharReader(page, textpage)
    found: list[tuple[_Word, str | None]] = []
    chars: list[str] = []
    box: Box | None = None
    reason: str | None = None
    style: tuple[float, bool, float] = (0.0, False, 0.0)
    spaced = False

    def flush() -> None:
        nonlocal chars, box, spaced
        if chars and box is not None:
            size, bold, angle = style
            word = _Word("".join(chars), box, size or box.bottom - box.top, bold, angle, spaced)
            found.append((word, reason))
            spaced = False
        chars, box = [], None

    for index in range(raw.FPDFText_CountChars(textpage.raw)):
        code = raw.FPDFText_GetUnicode(textpage.raw, index)
        if code in _BREAKS or 0xD800 <= code <= 0xDFFF:
            flush()
            spaced = True
            continue
        char_box = reader.box(index)
        char_reason = reader.hidden(index, char_box, scanned)
        if box is not None:
            unit = max(box.bottom - box.top, 1.0)
            jumped = char_box.top > box.bottom - 0.3 * unit or char_box.bottom < box.top + 0.3 * unit
            if jumped or char_box.x0 < box.x0 - 1 or char_reason != reason:
                flush()
        if box is None:
            style = reader.style(index)
            reason = char_reason
        chars.append("-" if code == _SOFT_HYPHEN else chr(code))
        box = char_box if box is None else box.union(char_box)
        if code == _SOFT_HYPHEN:
            flush()
    flush()

    rendered = can_render and any(r == "white" for _, r in found)
    if rendered:
        picture = _Picture(page)
        found = [(w, r) for w, r in found if r != "white" or picture.on_white(w.box)]
    textpage.close()

    hidden: list[tuple[str, str]] = []
    for word, why in found:
        if why is None:
            continue
        if hidden and hidden[-1][1] == why:
            hidden[-1] = (f"{hidden[-1][0]} {word.text}", why)
        else:
            hidden.append((word.text, why))
    words = [w for w, why in found if why is None]
    return _PageScan(words=words, hidden=hidden, scanned=scanned, rendered=rendered)


def _lines(words: list[_Word]) -> list[_Line]:
    lines: list[_Line] = []
    for word in words:
        current = lines[-1] if lines else None
        if current is not None:
            height = word.box.bottom - word.box.top
            overlap = min(current.box.bottom, word.box.bottom) - max(current.box.top, word.box.top)
            same_row = overlap > 0.4 * min(current.height, height)
            forward = word.box.x0 >= current.box.x1 - 0.5 * word.size
            if same_row and forward and word.box.x0 - current.box.x1 < 6 * word.size:
                current.words.append(word)
                current.box = current.box.union(word.box)
                continue
        lines.append(_Line(words=[word], box=word.box))
    return lines


def _breaks(draft: _Draft, line: _Line, size_tolerance: float) -> bool:
    prev = draft.lines[-1]
    unit = max(prev.size, 1.0)
    if abs(line.size - draft.size) > size_tolerance or line.bold != draft.bold:
        return True
    if line.box.top < prev.box.top - unit:
        return True
    box = draft.box
    if line.box.x0 > box.x1 or line.box.x1 < box.x0:
        return True
    if line.box.top - prev.box.bottom > 0.6 * max(prev.height, 1.0):
        return True
    if 0.8 * unit < line.box.x0 - prev.box.x0 < 4 * unit and _SENTENCE_END.search(prev.text):
        return True
    if len(draft.lines) >= 2 and prev.box.x1 < box.x1 - 3 * unit and _SENTENCE_END.search(prev.text):
        return True
    return len(draft.text) > _MAX_BLOCK and bool(_SENTENCE_END.search(prev.text))


def _center(word: _Word) -> float:
    return (word.box.top + word.box.bottom) / 2


def _table_rows(words: list[_Word]) -> list[list[_Word]]:
    rows: list[list[_Word]] = []
    for word in sorted(words, key=_center):
        if rows and abs(_center(word) - median(_center(w) for w in rows[-1])) < 0.5 * word.size:
            rows[-1].append(word)
        else:
            rows.append([word])
    return [sorted(row, key=lambda w: w.box.x0) for row in rows]


def _row_text(row: list[_Word]) -> str:
    text = row[0].text
    for prev, word in itertools.pairwise(row):
        text += " | " if word.box.x0 - prev.box.x1 > 1.2 * word.size else " "
        text += word.text
    return text


def _merge_tables(drafts: list[_Draft]) -> list[_Draft]:
    merged: list[_Draft] = []
    run: list[_Draft] = []

    def close() -> None:
        if len(run) >= 5:
            merged.append(_Draft(page=run[0].page, lines=[line for d in run for line in d.lines], table=True))
        else:
            merged.extend(run)
        run.clear()

    for draft in drafts:
        short = len(draft.words) <= 6 and not _CAPTION.match(draft.text)
        if short:
            run.append(draft)
        else:
            close()
            merged.append(draft)
    close()
    return merged


def _touching(a: Box, b: Box, size: float) -> bool:
    across = min(a.x1, b.x1) - max(a.x0, b.x0)
    along = max(a.top, b.top) - min(a.bottom, b.bottom)
    return across > 0 and along < 0.5 * size


def _upright(draft: _Draft) -> _Draft:
    """Text set sideways, such as a margin notice or an axis title, arrives one letter per word; the letters
    are joined back into words without changing which block they belong to."""
    words = draft.words
    if draft.table or sum(w.turned for w in words) * 2 <= len(words):
        return draft
    joined: list[_Word] = []
    for word in words:
        last = joined[-1] if joined else None
        if (
            last
            and last.turned
            and word.turned
            and not word.spaced
            and _touching(last.box, word.box, word.size)
        ):
            joined[-1] = _Word(
                last.text + word.text, last.box.union(word.box), last.size, last.bold, last.angle
            )
        else:
            joined.append(word)
    return _Draft(page=draft.page, lines=[_Line(words=joined, box=draft.box)], turned=True)


def _drafts(lines: list[_Line], page: int, size_tolerance: float) -> list[_Draft]:
    drafts: list[_Draft] = []
    for line in lines:
        if not drafts or _breaks(drafts[-1], line, size_tolerance):
            drafts.append(_Draft(page=page))
        drafts[-1].lines.append(line)
    return _merge_tables(drafts)


def _absorb_tables(drafts: list[_Draft], body_size: float, heights: list[float]) -> list[_Draft]:
    out: list[_Draft] = []
    table: _Draft | None = None
    for draft in drafts:
        text = draft.text
        cell = (
            table is not None
            and draft.page == table.page
            and draft.size < body_size - 0.5
            and (draft.table or len(text.split()) <= 25)
            and not _FOOTNOTE.match(text)
            and not _CAPTION.match(text)
            and not _at_edge(draft.box, heights[draft.page - 1])
        )
        if cell and table is not None:
            table.lines.extend(draft.lines)
            continue
        table = None
        out.append(draft)
        if _TABLE_CAPTION.match(text):
            table = _Draft(page=draft.page, table=True)
            out.append(table)
    return [d for d in out if d.lines]


def _signature(text: str) -> str:
    return _DIGITS.sub("#", compact(text))


def _is_heading(draft: _Draft, body_size: float, scanned: bool) -> bool:
    text = draft.text
    if _SECTIONS.match(text) or _REFERENCES.match(text):
        return True
    if scanned or draft.table or draft.turned:
        return False
    words = len(text.split())
    if words == 0 or words > 14 or (text.endswith(".") and words > 3):
        return False
    return draft.bold or draft.size > body_size + 0.8


def _notable(text: str) -> bool:
    words = [w for w in text.split() if sum(c.isalpha() for c in w) >= 2]
    return len(words) >= 6 or (len(words) >= 3 and bool(_INSTRUCTION.search(text)))


def _at_edge(box: Box, height: float) -> bool:
    return box.bottom < _EDGE * height or box.top > (1 - _EDGE) * height


def _at_side(box: Box, width: float) -> bool:
    return box.x1 < _SIDE * width or box.x0 > (1 - _SIDE) * width


def read_pdf(path: Path, key: str, role: DocRole) -> Document:
    with PDFIUM_LOCK:
        return _read_pdf(path, key, role)


def _read_pdf(path: Path, key: str, role: DocRole) -> Document:
    pages: list[Page] = []
    widths: list[float] = []
    drafts: list[_Draft] = []
    hidden: list[HiddenText] = []
    sizes: Counter[float] = Counter()
    scanned_pages = rendered = 0
    pdf = pdfium.PdfDocument(path)
    try:
        for index in range(len(pdf)):
            number = index + 1
            page = pdf[index]
            width, height = page.get_size()
            scan = _scan_page(page, rendered < _RENDERED_PAGES)
            page.close()
            scanned_pages += scan.scanned
            rendered += scan.rendered
            widths.append(width)
            for word in scan.words:
                sizes[round(word.size, 1)] += len(word.text)
            drafts.extend(_drafts(_lines(scan.words), number, 2.0 if scan.scanned else 0.6))
            hidden.extend(
                HiddenText(doc=key, page=number, text=text, reason=_HIDDEN[reason])
                for text, reason in scan.hidden
                if _notable(text)
            )
            pages.append(Page(number=number, height=height, chars=sum(len(w.text) for w in scan.words)))
    finally:
        pdf.close()

    scanned = scanned_pages > len(pages) / 2
    body_size = sizes.most_common(1)[0][0] if sizes else 10.0
    drafts = [_upright(d) for d in _absorb_tables(drafts, body_size, [p.height for p in pages])]
    edge = Counter(_signature(d.text) for d in drafts if _at_edge(d.box, pages[d.page - 1].height))

    blocks: list[Block] = []
    counters: Counter[int] = Counter()
    in_references = False
    for draft in drafts:
        text = draft.text
        if not text.strip():
            continue
        repeated = edge[_signature(text)] >= 2 or len(text.split()) <= 3
        margin = _at_edge(draft.box, pages[draft.page - 1].height) and repeated
        if margin or (draft.turned and _at_side(draft.box, widths[draft.page - 1])):
            kind = BlockKind.FURNITURE
        elif _CAPTION.match(text):
            kind = BlockKind.CAPTION
        elif draft.table:
            kind = BlockKind.TABLE
        elif _is_heading(draft, body_size, scanned):
            kind = BlockKind.HEADING
            in_references = bool(_REFERENCES.match(text))
        elif in_references:
            kind = BlockKind.REFERENCE
        else:
            kind = BlockKind.BODY
        counters[draft.page] += 1
        blocks.append(
            Block(
                id=f"{key}:{draft.page}.{counters[draft.page]}",
                doc=key,
                page=draft.page,
                text=text,
                words=[Word(text=w.text, box=w.box) for w in draft.words],
                kind=kind,
            )
        )

    return Document(
        key=key, path=str(path), role=role, pages=pages, blocks=blocks, hidden=hidden, scanned=scanned
    )
