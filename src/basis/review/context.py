import io
import math
import re
from collections import Counter
from pathlib import Path

import pypdfium2 as pdfium

from basis.ingest.folder import file_sha256
from basis.ingest.pdf import PDFIUM_LOCK
from basis.llm.types import Image
from basis.sources import CITED_STATUS, DOWNLOADS, Block, BlockKind, DocRole, Document, PaperFolder

_ROLE = {
    DocRole.PAPER: "artículo principal",
    DocRole.SUPPLEMENT: "material suplementario",
    DocRole.CORRECTION: "corrección o fe de erratas",
}
_SKIP = {BlockKind.FURNITURE, BlockKind.REFERENCE}
_SUPPLEMENT_BUDGET = 150_000
_RELATED_LIMIT = 6_000
_RELATED_SHARE = 0.15
_TERM = re.compile(r"\d+(?:[.,]\d+)?|[^\W_]+")
_COMMON = frozenset(
    "with that from were this have which these been also than each both after into more only such "  # noqa: SIM905
    "their there when where while using used between other among within those being could would "
    "should about over under most some same then they them what will does showed shown".split()
)
_DATA_BUDGET = 8_000
_CODE_FILES = 60
_LISTED = 60
_IMAGE_SIDE = 1400


def _line(block: Block) -> str:
    if block.kind is BlockKind.HEADING:
        return f"[{block.id}] ## {block.text}"
    if block.kind is BlockKind.TABLE:
        return f"[{block.id}] (tabla)\n{block.text}"
    if block.kind is BlockKind.CAPTION:
        return f"[{block.id}] (leyenda) {block.text}"
    return f"[{block.id}] {block.text}"


def _split(doc: Document, budget: int | None) -> tuple[list[Block], list[Block]]:
    blocks = [b for b in doc.blocks if b.kind not in _SKIP]
    if budget is None:
        return blocks, []
    used = 0
    for i, block in enumerate(blocks):
        used += len(_line(block))
        if used > budget:
            return blocks[:i], blocks[i:]
    return blocks, []


def render_document(doc: Document, budget: int | None = None, name: str | None = None) -> str:
    name = name or Path(doc.path).name
    head = f"### Documento {doc.key}: {_ROLE[doc.role]} ({name}, {len(doc.pages)} páginas)"
    if doc.scanned:
        head += "\nAviso: documento escaneado; el texto procede de OCR y puede tener errores de lectura."
    shown, cut = _split(doc, budget)
    lines = [head, *(_line(b) for b in shown)]
    if cut:
        lines.append(f"[… documento {doc.key} recortado por longitud]")
    return "\n".join(lines)


def supplement_budgets(folder: PaperFolder) -> dict[str, int]:
    """Small supplements go whole; what is left is shared equally by the large ones.

    Supplements that came in the folder are served first; those downloaded from what the paper cites share
    whatever room remains.
    """
    budgets: dict[str, int] = {}
    left = _SUPPLEMENT_BUDGET
    for downloaded in (False, True):
        sizes = {
            d.key: sum(len(_line(b)) for b in _split(d, None)[0])
            for d in folder.documents
            if d.role is DocRole.SUPPLEMENT and _downloaded(folder, d) is downloaded
        }
        pending = sorted(sizes, key=lambda key: sizes[key])
        while pending and sizes[pending[0]] <= left // len(pending):
            key = pending.pop(0)
            budgets[key] = sizes[key]
            left -= sizes[key]
        for key in pending:
            budgets[key] = left // len(pending)
        left -= sum(budgets[key] for key in pending)
    return budgets


def _downloaded(folder: PaperFolder, doc: Document) -> bool:
    return folder.relative(doc.path).startswith(DOWNLOADS)


def _terms(text: str) -> set[str]:
    found: set[str] = set()
    for token in _TERM.findall(text.lower()):
        shortest = 2 if any(c.isdigit() for c in token) else 4
        if len(token) >= shortest and token not in _COMMON:
            found.add(token)
    return found


class Overflow:
    """Supplement blocks that did not fit in the prompt, searchable by what a claim says."""

    def __init__(self, folder: PaperFolder) -> None:
        budgets = supplement_budgets(folder)
        self.blocks = [b for d in folder.documents if d.key in budgets for b in _split(d, budgets[d.key])[1]]
        self.terms = [_terms(b.text) for b in self.blocks]
        everything = (
            [_terms(b.text) for d in folder.documents for b in _split(d, None)[0]] if self.blocks else []
        )
        self.frequency = Counter(t for found in everything for t in found)
        self.total = len(everything)

    def related(self, text: str, limit: int = _RELATED_LIMIT) -> str:
        """Hidden blocks sharing at least three terms and a fair share of the text's rare-term weight."""
        weight = {t: math.log(self.total / self.frequency[t]) for t in _terms(text) if self.frequency[t]}
        whole = sum(weight.values())
        scored: list[tuple[float, int]] = []
        for i, found in enumerate(self.terms):
            shared = weight.keys() & found
            score = sum(weight[t] for t in shared)
            if len(shared) >= 3 and score >= _RELATED_SHARE * whole:
                scored.append((score, i))
        chosen: dict[int, str] = {}
        room = limit
        for _, i in sorted(scored, reverse=True):
            if room < 500:
                break
            chosen[i] = _line(self.blocks[i])[:room]
            room -= len(chosen[i]) + 1
        return "\n".join(chosen[i] for i in sorted(chosen))


def _data_section(folder: PaperFolder) -> str:
    if not folder.data:
        return "### Archivos de datos\nNinguno."
    full = sum(len(d.profile) for d in folder.data) <= _DATA_BUDGET
    parts = ["### Archivos de datos"]
    for data in folder.data[:_LISTED]:
        if data.error:
            parts.append(f"- {data.path}: no se pudo leer ({data.error})")
        elif full:
            parts.append(data.profile)
        else:
            heads = [line for line in data.profile.splitlines() if line.startswith(data.path)]
            parts.append("\n".join(f"- {h}" for h in heads))
    if len(folder.data) > _LISTED:
        parts.append(f"- … y {len(folder.data) - _LISTED} archivos de datos más")
    return "\n\n".join(parts)


def _code_section(folder: PaperFolder) -> str:
    if not folder.code:
        return "### Código\nLa carpeta no incluye código."
    lines = [f"- {c.path} ({c.language}, {len(c.lines)} líneas)" for c in folder.code[:_CODE_FILES]]
    if len(folder.code) > _CODE_FILES:
        lines.append(f"- … y {len(folder.code) - _CODE_FILES} archivos de código más")
    return "### Código\n" + "\n".join(lines)


def _cited_section(folder: PaperFolder) -> str:
    lines = [
        "### Recursos citados fuera de la carpeta",
        f"Los archivos bajo {DOWNLOADS} no venían en la carpeta: basis los obtuvo de los recursos que "
        "el propio artículo cita.",
    ]
    for r in folder.cited[:_LISTED]:
        status = CITED_STATUS[r.status]
        lines.append(f"- {r.source}, {r.reference} (citado en {r.cited_at}): {status}. {r.note}")
    return "\n".join(line.rstrip() for line in lines)


def render_folder(folder: PaperFolder) -> str:
    parts = [f"## Carpeta {folder.paper_id}"]
    if folder.readme.strip():
        parts.append("### README de la carpeta\n" + folder.readme.strip())
    if folder.cited:
        parts.append(_cited_section(folder))
    budgets = supplement_budgets(folder)
    for doc in folder.documents:
        name = folder.relative(doc.path) if _downloaded(folder, doc) else None
        parts.append(render_document(doc, budget=budgets.get(doc.key), name=name))
    parts.append(_data_section(folder))
    parts.append(_code_section(folder))
    if folder.other:
        listed = [f"- {o.path}: {o.note}" for o in folder.other[:_LISTED]]
        if len(folder.other) > _LISTED:
            listed.append(f"- … y {len(folder.other) - _LISTED} archivos más")
        parts.append("### Otros archivos\n" + "\n".join(listed))
    return "\n\n".join(parts)


def excerpt(folder: PaperFolder, block_ids: list[str], radius: int = 1) -> str:
    chosen: list[str] = []
    for doc in folder.documents:
        index = {b.id: i for i, b in enumerate(doc.blocks)}
        keep: set[int] = set()
        for block_id in block_ids:
            if block_id in index:
                i = index[block_id]
                keep.update(range(max(0, i - radius), min(len(doc.blocks), i + radius + 1)))
        for i in sorted(keep):
            block = doc.blocks[i]
            if block.kind not in _SKIP:
                chosen.append(_line(block))
    return "\n".join(chosen)


def page_image(path: str, page: int) -> Image | None:
    with PDFIUM_LOCK:
        return _page_image(path, page)


def _page_image(path: str, page: int) -> Image | None:
    pdf = pdfium.PdfDocument(path)
    try:
        if not 1 <= page <= len(pdf):
            return None
        sheet = pdf[page - 1]
        width, height = sheet.get_size()
        bitmap = sheet.render(scale=_IMAGE_SIDE / max(width, height))
        buffer = io.BytesIO()
        bitmap.to_pil().convert("RGB").save(buffer, format="JPEG", quality=85, optimize=True)
        sheet.close()
    finally:
        pdf.close()
    return Image(
        data=buffer.getvalue(),
        label=f"Imagen de la página {page} del documento A ({Path(path).name}):",
        origin=f"{file_sha256(Path(path))}#página={page}@{_IMAGE_SIDE}",
    )
