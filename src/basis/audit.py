"""Checks a finished review against the files on disk, without calling any model."""

import re
from collections.abc import Collection
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel

from basis.anchor import BLOCK_ID, extend, merge_boxes, row_text
from basis.ingest.folder import Entry, FolderProblem, Loaded, extend_folder, file_sha256, load_folder
from basis.lang import t
from basis.review.dossier import Citation, Dossier
from basis.sources import Block, Word

_ROW = re.compile(r"^(.*)#fila=(\d+)$")
_LINES = re.compile(r"^(.*)#L(\d+)(?:-L(\d+))?$")


@dataclass
class Audit:
    citations: int = 0
    files: int = 0
    problems: list[str] = field(default_factory=list[str])
    unchecked: list[str] = field(default_factory=list[str])
    """Downloaded files that could not be fetched again, unchanged, so neither they nor their quotes were
    checked."""
    unchecked_citations: int = 0

    @property
    def ok(self) -> bool:
        return not self.problems


def citations_in(value: object) -> list[Citation]:
    """Every citation in a dossier, wherever it sits, once each."""
    found: dict[tuple[str, str, int | None], Citation] = {}

    def walk(item: object) -> None:
        if isinstance(item, Citation):
            found.setdefault((item.source, item.text, item.page), item)
        elif isinstance(item, BaseModel):
            for name in type(item).model_fields:
                walk(getattr(item, name))
        elif isinstance(item, list | tuple):
            for element in item:  # pyright: ignore[reportUnknownVariableType]
                walk(element)

    walk(value)
    return list(found.values())


class _Sources:
    def __init__(self, loaded: Loaded) -> None:
        self.folder = loaded.folder
        self.tables = {t.source: t for t in loaded.tables}
        self.code = {c.path: c for c in loaded.folder.code}

    def _following(self, block: Block) -> Block | None:
        doc = self.folder.document(block.doc)
        if doc is None:
            return None
        position = next(i for i, b in enumerate(doc.blocks) if b.id == block.id)
        return next((b for b in doc.blocks[position + 1 :] if b.words), None)

    def check(self, citation: Citation) -> str | None:
        """What is wrong with a citation, or None when its text is in the source as cited."""
        source = citation.source
        if BLOCK_ID.match(source):
            return self._text(citation)
        if source.endswith("#encabezado") or _ROW.match(source):
            return self._row(citation)
        if _LINES.match(source):
            return self._lines(citation)
        return t(f"{source}: tipo de fuente desconocido", f"{source}: unknown source type")

    def _block(self, citation: Citation) -> Block | None:
        key, _, place = citation.source.partition(":")
        doc = next((d for d in self.folder.documents if self.folder.relative(d.path) == citation.file), None)
        doc = doc or self.folder.document(key)
        return doc.block(f"{doc.key}:{place}") if doc else None

    def _text(self, citation: Citation) -> str | None:
        """The quote must be the words of the cited block, in order, as the anchoring step joins them,
        optionally running on into the next block; its page and highlight boxes must match too."""
        block = self._block(citation)
        if block is None:
            return t(
                f"{citation.source}: el bloque no existe en la fuente",
                f"{citation.source}: the block does not exist in the source",
            )
        window = [block, *filter(None, [self._following(block)])]
        words: list[tuple[Block, Word]] = [(b, w) for b in window for w in b.words]
        spans: list[list[tuple[Block, Word]]] = []
        for start in range(len(block.words) if citation.text else 0):
            text = ""
            for end in range(start, len(words)):
                text = extend(text, words[end][1].text)
                if text == citation.text:
                    spans.append(words[start : end + 1])
                if not citation.text.startswith(text) or text == citation.text:
                    break
        if not spans:
            return t(
                f"{citation.source}: el texto citado no aparece en ese lugar",
                f"{citation.source}: the quoted text does not appear at that place",
            )
        if citation.page is not None and citation.page != block.page:
            return t(
                f"{citation.source}: el texto está en la página {block.page}, no en la {citation.page}",
                f"{citation.source}: the text is on page {block.page}, not on page {citation.page}",
            )
        drawn = [merge_boxes([(b.page, w.box) for b, w in span]) for span in spans]
        if citation.boxes and citation.boxes not in drawn:
            return t(
                f"{citation.source}: el recuadro de la cita no coincide con el texto en la página",
                f"{citation.source}: the highlight box of the quote does not match the text on the page",
            )
        return None

    def _row(self, citation: Citation) -> str | None:
        source = citation.source
        header = source.endswith("#encabezado")
        match = _ROW.match(source)
        name = source.removesuffix("#encabezado") if header else match.group(1) if match else source
        table = self.tables.get(name)
        if table is None:
            return t(
                f"{source}: la tabla no existe en la fuente",
                f"{source}: the table does not exist in the source",
            )
        frame = table.frame
        row = 0 if header else int(match.group(2)) if match else 0
        if row > len(frame):
            return t(
                f"{source}: la tabla solo tiene {len(frame)} filas",
                f"{source}: the table only has {len(frame)} rows",
            )
        expected = row_text(frame, row)
        return (
            None
            if expected == citation.text
            else t(
                f"{source}: la fila no coincide con la citada",
                f"{source}: the row does not match the quoted one",
            )
        )

    def _lines(self, citation: Citation) -> str | None:
        match = _LINES.match(citation.source)
        code = self.code.get(match.group(1)) if match else None
        if code is None:
            return t(
                f"{citation.source}: el archivo de código no existe en la fuente",
                f"{citation.source}: the code file does not exist in the source",
            )
        first = int(match.group(2)) if match else 0
        last = int(match.group(3) or first) if match else 0
        expected = "\n".join(code.lines[first - 1 : last])
        return (
            None
            if expected == citation.text
            else t(
                f"{citation.source}: las líneas no coinciden", f"{citation.source}: the lines do not match"
            )
        )


def _among(path: str, files: Collection[str]) -> bool:
    return any(path == f or path.startswith(f"{f}/") for f in files)


def audit(
    root: Path, dossier: Dossier, downloaded: list[Entry] | None = None, unfetched: Collection[str] = ()
) -> Audit:
    """Downloaded holds the files the review took from what the paper cites, already fetched again;
    unfetched, those that could not be."""
    report = Audit()
    try:
        loaded = load_folder(root)
    except FolderProblem as error:
        if dossier.files or citations_in(dossier):
            report.problems.append(str(error))
        return report
    try:
        if downloaded:
            loaded = extend_folder(loaded, downloaded, dossier.cited)
        _check(loaded, dossier, set(unfetched), report)
    finally:
        loaded.close()
    return report


def _check(loaded: Loaded, dossier: Dossier, unfetched: set[str], report: Audit) -> None:
    sources = _Sources(loaded)
    for record in dossier.files:
        if _among(record.path, unfetched):
            report.unchecked.append(record.path)
            continue
        path = loaded.folder.locate(record.path)
        report.files += 1
        if not path.is_file():
            report.problems.append(
                t(f"{record.path}: el archivo ya no está", f"{record.path}: the file is no longer there")
            )
        elif file_sha256(path) != record.sha256:
            report.problems.append(
                t(
                    f"{record.path}: el archivo cambió desde la revisión",
                    f"{record.path}: the file has changed since the review",
                )
            )
    for citation in citations_in(dossier):
        if _among(citation.file or citation.source.split("#")[0], unfetched):
            report.unchecked_citations += 1
            continue
        report.citations += 1
        if problem := sources.check(citation):
            report.problems.append(problem)
