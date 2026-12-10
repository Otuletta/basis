import hashlib
import json
import re
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from basis.ingest.archives import Unpacker, archive_suffix, hidden
from basis.ingest.data import (
    DELIMITED_TEXT,
    TABULAR,
    Table,
    load_tables,
    looks_tabular,
    oversized,
    profile_all,
)
from basis.ingest.pdf import read_pdf
from basis.lang import t
from basis.sources import (
    DOWNLOADS,
    Block,
    Box,
    CitedResource,
    CodeFile,
    DataFile,
    DocRole,
    Document,
    OtherFile,
    Page,
    PaperFolder,
    Word,
)
from basis.text import normalize

_PAPER_NAME = re.compile(r"paper|article|manuscript|main|preprint", re.I)
_CORRECTION_WORDS = re.compile(
    r"\b(?:corrections?|corrigend(?:um|a)|errat(?:um|a)|retractions?|retracted|addend(?:um|a)|amendments?"
    r"|expression of concern)\b"
)
_ELSEVIER = re.compile(r"^\d+-s2\.0-", re.I)
_NOT_PAPER = re.compile(
    r"\b(?:supp|suppl|supplement|supplements|supplemental|supplementary|sapp|sm$|si|esm|moesm|appendix|appendices"
    r"|additional file|extended data|response to|reply to|rebuttal|reviewer|reviewers|peer review"
    r"|cover letter|graphical abstract|source data|mmc|s \d{1,2}|s 0\d{2})\b"
    r"|^(?:fig|figs|figure|figures|table|tables|cover|checklist|reporting|poster|slides|highlights|media)\b"
    r"|\b(?:fig|figs|figure|figures|table|tables|checklist|poster|slides|highlights|media)$"
)
_CAMEL_SUPPLEMENT = re.compile(
    r"\b(?:supp|suppl|supplements?|supplemental|supplementary|appendix|appendices|extended data"
    r"|additional files?|s \d{1,2}|s 0\d{2})\b"
)
_SKIP_NAME = re.compile(r"^(license|licence|copying|notice)(\.\w+)?$", re.I)
_PEER_REVIEW = re.compile(
    r"peer.?review|reviewer|referee|review.?(?:process|report|history|file|comment)|rebuttal|decision.?letter"
    r"|response.?to.?(?:the.?)?(?:reviewer|referee|editor|comment|decision)|pubpeer",
    re.I,
)
_CLEAR_REVIEW = re.compile(
    r"peer.?review|referee.?reports?|decision.?letter|review.?process.?file"
    r"|response.?to.?(?:the.?)?(?:reviewers?|referees?)|pubpeer",
    re.I,
)
_THIRD_PARTY = re.compile(r"correct|errat|corrigend|retract|concern|response.to|reply|commentar", re.I)
_ASSESSMENT_TEXT = re.compile(
    r"peer review file|review process file|reviewers?'? (?:comments|reports?)|reviewer #? ?\d"
    r"|referee(?:'s)? reports?|decision letter|response to (?:the )?(?:reviewers|referees|editor)"
    r"|rebuttal letter|retraction notice|notice of retraction|expression of concern"
)
CODE_LANGUAGES = {
    ".py": "python",
    ".ipynb": "python",
    ".r": "r",
    ".rmd": "r",
    ".qmd": "r",
    ".m": "matlab",
    ".jl": "julia",
    ".do": "stata",
    ".sas": "sas",
    ".sh": "shell",
    ".sql": "sql",
    ".stan": "stan",
    ".c": "c",
    ".cpp": "cpp",
    ".java": "java",
    ".js": "javascript",
    ".ts": "typescript",
    ".go": "go",
    ".rs": "rust",
}
_TEXT = {".md", ".txt", ".rd", ".rst", ".tex", ".csl", ".yaml", ".yml", ".toml", ".cfg", ""}
_TEXT_LIMIT = 200_000
_MARKUP = {".html", ".htm", ".xml", ".nxml"}
_MARKUP_LIMIT = 5_000_000
_MAIN_KINDS = ({".pdf"}, {".docx"}, {".tex"}, {".html", ".htm", ".nxml"}, {".md", ".txt", ".rst"})
MAIN_SUFFIXES = {".pdf", ".docx", ".tex", ".html", ".htm", ".nxml"}
_ARCHIVE_DEPTH = 2
_BREAKS = {
    "p",
    "div",
    "li",
    "tr",
    "br",
    "table",
    "section",
    "sec",
    "article",
    "blockquote",
    "pre",
    "caption",
    "figcaption",
    "title",
    "label",
    "abstract",
    "dt",
    "dd",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
}
_SILENT = {"script", "style", "nav", "footer", "noscript", "svg", "tex-math"}
_MATH = {"math", "mml:math"}
_TEX_COMMENT = re.compile(r"(?<!\\)%.*")
_TEX_DROP = re.compile(
    r"\\(?:cite[tp]?|ref|eqref|label|bibliography|bibliographystyle|usepackage|documentclass|input|include"
    r"|includegraphics)\*?(?:\[[^\]]*\])?\{[^}]*\}"
)
_TEX_INPUT = re.compile(r"\\(?:input|include|subfile)\s*\{([^{}]+)\}|\\input\s+([^\s{}\\%]+)")
_TEX_MAIN = re.compile(r"^[^%\n]*\\documentclass", re.M)
_TEX_NESTING = 8
_RUN_MARK = "ejecucion.json"
_REVIEW_FILES = {
    _RUN_MARK: {_RUN_MARK, "coleccion.md", "coleccion.json", "respuestas.json"},
    "dossier.json": {"dossier.json", "dossier.md"},
}
KEPT_INPUT = "entrada"
_TEX_KEEP = re.compile(
    r"\\(?:textbf|textit|emph|underline|section|subsection|subsubsection|paragraph|title|caption|text|mathrm)"
    r"\*?\{([^{}]*)\}"
)
_TEX_ENVIRONMENT = re.compile(r"\\(?:begin|end)\{[^}]*\}")
_WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_NO_BOX = Box(x0=0, top=0, x1=0, bottom=0)


@dataclass
class Loaded:
    folder: PaperFolder
    tables: list[Table]
    unpackers: list[Unpacker] = field(default_factory=list[Unpacker])

    def close(self) -> None:
        """Deletes the files extracted from its archives, once nothing needs them."""
        for unpacker in self.unpackers:
            unpacker.close()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def written_by_basis(path: Path, root: Path | None = None) -> bool:
    """Outputs a previous run left in the folder, recognised by the file that each output folder holds, and,
    below root, the copies of the papers that a review keeps in its entrada/ folder."""
    if any(path.name in names and (path.parent / mark).is_file() for mark, names in _REVIEW_FILES.items()):
        return True
    if root is None or not path.is_relative_to(root):
        return False
    folder = root
    for part in path.relative_to(root).parts[:-1]:
        if part == KEPT_INPUT and (folder / _RUN_MARK).is_file():
            return True
        folder /= part
    return False


def correction_name(stem: str) -> bool:
    return bool(_CORRECTION_WORDS.search(_tokens(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stem))))


def supporting_name(stem: str) -> bool:
    """A file named like a supplement, a figure, a reply to reviewers or a correction, not like a paper."""
    stem = _ELSEVIER.sub("", stem)
    camel = _tokens(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stem))
    return bool(correction_name(stem) or _NOT_PAPER.search(_tokens(stem)) or _CAMEL_SUPPLEMENT.search(camel))


def loose_papers(files: list[Path]) -> list[Path]:
    """The loose files that are each a paper of their own: two or more PDF or Word documents, or two or more
    archives when there is no document, none named like a supplement or a correction, none the same paper
    in another format, and no other kind of main document beside them. Empty when they make a single paper:
    a README describes one paper's folder, and a lone "paper.pdf" makes the other documents its material."""
    documents = [p for p in files if p.suffix.lower() in (".pdf", ".docx")]
    archives = [p for p in files if archive_suffix(p.name)]
    papers = documents or archives
    others = [p for p in files if p.suffix.lower() in MAIN_SUFFIXES or archive_suffix(p.name)]
    stems = {document_stem(p).casefold() for p in papers}
    if len(papers) < 2 or len(others) > len(papers) or len(stems) < len(papers):
        return []
    if any(p.stem.lower() == "readme" for p in files):
        return []
    if sum(bool(_PAPER_NAME.search(document_stem(p))) for p in papers) == 1:
        return []
    if any(supporting_name(document_stem(p)) for p in papers):
        return []
    return sorted(papers, key=lambda p: p.parts)


def document_stem(path: Path) -> str:
    suffix = archive_suffix(path.name)
    return path.name[: -len(suffix)] if suffix else path.stem


Entry = tuple[Path, str]


def _tokens(name: str) -> str:
    spaced = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", name.lower())
    return " ".join(re.split(r"[^a-z0-9]+", spaced))


def _folders(rel: str) -> list[str]:
    """The folders on the way to a file, with archives read as folders of the same name."""
    names: list[str] = []
    for part in rel.split("/")[:-1]:
        suffix = archive_suffix(part)
        names.append(part[: -len(suffix)] if suffix else part)
    return names


def _depth(rel: str) -> int:
    """How deep a file sits, not counting archives or the single folder an archive is often wrapped in."""
    depth, wrapper = 0, None
    for part in rel.split("/")[:-1]:
        suffix = archive_suffix(part)
        if suffix:
            wrapper = part[: -len(suffix)].lower()
        elif part.lower() == wrapper:
            wrapper = None
        else:
            depth, wrapper = depth + 1, None
    return depth


def _fragment(path: Path) -> bool:
    if path.suffix.lower() != ".tex":
        return False
    with path.open(encoding="utf-8", errors="replace") as handle:
        return _TEX_MAIN.search(handle.read(100_000)) is None


def _rank(entry: Entry) -> tuple[bool, int, bool, bool, int, int]:
    path, rel = entry
    suffix, stem = path.suffix.lower(), path.stem
    unlikely = any(supporting_name(n) for n in (*_folders(rel), stem)) or _fragment(path)
    top, pdf, named = _depth(rel) == 0, suffix == ".pdf", bool(_PAPER_NAME.search(stem))
    if suffix in _MAIN_KINDS[-1]:
        tier = 0
    else:
        tier = 4 if top and pdf else 3 if top and named else 2 if pdf else 1 if top else 0
    kind = next(len(_MAIN_KINDS) - i for i, kinds in enumerate(_MAIN_KINDS) if suffix in kinds)
    return (not unlikely, tier, stem.lower() == "paper", named, kind, path.stat().st_size)


def assessment_name(name: str, document: bool) -> bool:
    """A downloaded file named like someone's assessment of the paper. Data and code are refused only for an
    unmistakable name, since a study of peer review may have reviewer_ratings.csv; a document also for
    reviewers, corrections, retractions, replies and commentaries."""
    if document:
        return bool(_PEER_REVIEW.search(name) or _THIRD_PARTY.search(name))
    return bool(_CLEAR_REVIEW.search(name))


def _reads_like_assessment(document: Document) -> bool:
    opening = " ".join(b.text for b in document.blocks[:6])[:600]
    return bool(_ASSESSMENT_TEXT.search(normalize(opening)))


def _skipped_assessment() -> str:
    return t(
        "no se leyó: parece una evaluación de terceros (revisión por pares, carta del editor o retractación)",
        "not read: it looks like a third-party assessment (peer review, decision letter or retraction)",
    )


def paper_text(path: Path) -> bool:
    """Plain text that may be the paper itself: named like one, and neither a table nor a correction."""
    return (
        path.suffix.lower() in _MAIN_KINDS[-1]
        and bool(_PAPER_NAME.search(path.stem))
        and not correction_name(path.stem)
        and not looks_tabular(path)
    )


def _paper(entries: list[Entry]) -> Entry | None:
    """The main document. Names that say supplement, figure, response or correction rule a file out first;
    then a top-level PDF, a top-level document named like a paper, any PDF, any other document; plain text
    only when named like a paper. Ties go to the name "paper", a paper-like name, the format, the size."""
    candidates = [e for e in entries if e[0].suffix.lower() in MAIN_SUFFIXES or paper_text(e[0])]
    return max(candidates, key=_rank) if candidates else None


def _tex_expanded(main: Path, entries: list[Entry]) -> tuple[str, list[Entry]]:
    """The LaTeX source with \\input and \\include files pasted in, and the entries that were pasted."""
    known = {path.resolve(): (path, rel) for path, rel in entries}
    used: dict[Path, Entry] = {}
    budget = [_MARKUP_LIMIT]

    def find(name: str, here: Path) -> Entry | None:
        for base in dict.fromkeys((main.parent, here.parent)):
            for candidate in (base / f"{name}.tex", base / name):
                entry = known.get(candidate.resolve())
                if entry is not None and entry[0] != main and entry[0] not in used and candidate.is_file():
                    return entry
        return None

    def expand(path: Path, depth: int) -> str:
        text = _TEX_COMMENT.sub("", path.read_text(encoding="utf-8", errors="replace"))

        def paste(match: re.Match[str]) -> str:
            entry = find((match.group(1) or match.group(2)).strip(), path) if depth < _TEX_NESTING else None
            if entry is None or entry[0].stat().st_size > budget[0]:
                return ""
            used[entry[0]] = entry
            budget[0] -= entry[0].stat().st_size
            return f"\n\n{expand(entry[0], depth + 1)}\n\n"

        return _TEX_INPUT.sub(paste, text)

    return expand(main, 0), list(used.values())


class _MarkupText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self._current: list[str] = []
        self._silent = 0
        self._head = False
        self._math: list[bool] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "head":
            self._head = True
        elif tag == "body" or (tag in _BREAKS and tag != "title"):
            self._head = False
        if tag in _MATH:
            spoken = dict(attrs).get("alttext")
            self._math.append(bool(spoken))
            if spoken:
                self._current.append(f" {spoken} ")
                self._silent += 1
        elif tag in _SILENT:
            self._silent += 1
        elif tag in _BREAKS:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self._head = False
        elif tag in _MATH:
            if self._math and self._math.pop():
                self._silent = max(0, self._silent - 1)
        elif tag in _SILENT:
            self._silent = max(0, self._silent - 1)
        elif tag in _BREAKS:
            self._flush()
        elif tag in ("td", "th"):
            self._current.append(" | ")

    def handle_data(self, data: str) -> None:
        if not self._silent and not self._head:
            self._current.append(data)

    def _flush(self) -> None:
        text = " ".join("".join(self._current).split()).strip(" |")
        if text:
            self.paragraphs.append(text)
        self._current = []

    def read(self, text: str) -> list[str]:
        self.feed(text)
        self.close()
        self._flush()
        return self.paragraphs


def _tex_paragraphs(text: str) -> list[str]:
    text = _TEX_DROP.sub("", _TEX_COMMENT.sub("", text))
    for _ in range(3):
        text = _TEX_KEEP.sub(r"\1", text)
    text = _TEX_ENVIRONMENT.sub("\n\n", text)
    for raw, plain in (("\\%", "%"), ("\\&", "&"), ("\\_", "_"), ("\\\\", "\n"), ("~", " ")):
        text = text.replace(raw, plain)
    return text.split("\n\n")


def _paragraph_document(paragraphs: list[str], key: str, path: str, role: DocRole) -> Document:
    blocks: list[Block] = []
    for text in (p.strip() for p in paragraphs):
        if not text:
            continue
        words = [Word(text=t, box=_NO_BOX) for t in text.split()]
        blocks.append(Block(id=f"{key}:1.{len(blocks) + 1}", doc=key, page=1, text=text, words=words))
    chars = sum(len(b.text) for b in blocks)
    page = Page(number=1, height=0, chars=chars)
    return Document(key=key, path=path, role=role, pages=[page], blocks=blocks)


def _docx_paragraphs(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    body = root.find(f"{_WORD_NS}body")
    out: list[str] = []
    for child in body if body is not None else []:
        if child.tag == f"{_WORD_NS}p":
            out.append("".join(t.text or "" for t in child.iter(f"{_WORD_NS}t")))
        elif child.tag == f"{_WORD_NS}tbl":
            rows = [
                " | ".join("".join(t.text or "" for t in cell.iter(f"{_WORD_NS}t")) for cell in row)
                for row in child.iter(f"{_WORD_NS}tr")
            ]
            out.append("\n".join(rows))
    return out


def _code_lines(path: Path) -> list[str]:
    if path.suffix.lower() != ".ipynb":
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    notebook = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    lines: list[str] = []
    for number, cell in enumerate(notebook.get("cells", []), start=1):
        if cell.get("cell_type") == "code":
            source = cell.get("source", [])
            text = "".join(source) if isinstance(source, list) else str(source)
            lines.append(f"# --- celda {number} ---")
            lines.extend(text.splitlines())
    return lines


def _is_document(path: Path) -> bool:
    suffix = path.suffix.lower()
    if suffix in TABULAR or suffix in CODE_LANGUAGES:
        return False
    return suffix not in DELIMITED_TEXT or not looks_tabular(path)


def _is_text(path: Path) -> bool:
    if path.suffix.lower() not in _TEXT or path.stat().st_size > _TEXT_LIMIT:
        return False
    try:
        path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return False
    return True


class FolderProblem(Exception):
    pass


def _unreadable(error: Exception) -> str:
    text = str(error)
    if "password" in text.lower():
        return t("está protegido con contraseña", "it is password-protected")
    if "Data format error" in text or "File error" in text:
        return t("está dañado o no es un PDF válido", "it is damaged or not a valid PDF")
    return text[:200]


def _read_document(path: Path, key: str, role: DocRole) -> Document:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return read_pdf(path, key, role)
    if suffix == ".docx":
        paragraphs = _docx_paragraphs(path)
    else:
        text = path.read_text(encoding="utf-8", errors="replace")
        if suffix in _MARKUP:
            paragraphs = _MarkupText().read(text)
        elif suffix == ".tex":
            paragraphs = _tex_paragraphs(text)
        else:
            paragraphs = text.split("\n\n")
    return _paragraph_document(paragraphs, key, str(path), role)


class _Reader:
    """Turns folder files into documents, tables and code, opening archives along the way."""

    def __init__(self, base: Loaded | None = None, downloaded: bool = False) -> None:
        folder = base.folder if base else None
        self.downloaded = downloaded
        self.documents = list(folder.documents) if folder else []
        self.data = list(folder.data) if folder else []
        self.code = list(folder.code) if folder else []
        self.other = list(folder.other) if folder else []
        self.unpacked = dict(folder.unpacked) if folder else {}
        self.tables = list(base.tables) if base else []
        self.counts = {p: sum(d.key[0] == p for d in self.documents) for p in "SC"}
        self.entries: list[Entry] = []
        self.unpacker = Unpacker()

    def next_key(self, role: DocRole) -> str:
        prefix = "C" if role is DocRole.CORRECTION else "S"
        self.counts[prefix] += 1
        return f"{prefix}{self.counts[prefix]}"

    def note(self, rel: str, text: str) -> None:
        self.other.append(OtherFile(path=rel, note=text))

    def document(self, path: Path, rel: str, role: DocRole) -> None:
        document = _read_document(path, self.next_key(role), role)
        if self.downloaded and _reads_like_assessment(document):
            self.counts[document.key[0]] -= 1
            self.note(rel, _skipped_assessment())
            return
        self.documents.append(document)

    def add(self, path: Path, rel: str, depth: int) -> None:
        suffix = archive_suffix(path.name)
        if suffix and path.with_name(path.name[: -len(suffix)]).exists():
            opened = rel[: -len(suffix)]
            self.note(
                rel,
                t(
                    f"archivo comprimido; no se abrió porque su contenido ya está en {opened}",
                    f"archive; not opened because its contents are already in {opened}",
                ),
            )
        elif suffix and depth >= _ARCHIVE_DEPTH:
            self.note(
                rel,
                t(
                    f"archivo comprimido; no se abrió por estar dentro de otros {depth} comprimidos",
                    f"archive; not opened because it sits inside {depth} other archives",
                ),
            )
        elif suffix:
            members, summary = self.unpacker.unpack(path, rel)
            self.note(rel, summary)
            for member, member_rel in members:
                self.unpacked[member_rel] = member
                self.add(member, member_rel, depth + 1)
        else:
            self.entries.append((path, rel))

    def read(self, path: Path, rel: str) -> None:
        suffix = path.suffix.lower()
        role = DocRole.CORRECTION if correction_name(path.stem) else DocRole.SUPPLEMENT
        as_table = False
        try:
            as_table = suffix in TABULAR or (suffix in DELIMITED_TEXT and looks_tabular(path))
            if suffix in (".pdf", ".docx"):
                self.document(path, rel, role)
            elif as_table and (problem := oversized(path, self.downloaded)):
                self.data.append(DataFile(path=rel, sha256=file_sha256(path), error=problem))
            elif as_table:
                loaded = load_tables(path, rel)
                self.tables.extend(loaded)
                self.data.append(DataFile(path=rel, sha256=file_sha256(path), profile=profile_all(loaded)))
            elif suffix in CODE_LANGUAGES:
                language = CODE_LANGUAGES[suffix]
                lines = _code_lines(path)
                self.code.append(CodeFile(path=rel, language=language, sha256=file_sha256(path), lines=lines))
            elif _SKIP_NAME.match(path.name):
                self.note(rel, t("licencia", "license"))
            elif (suffix in _MARKUP and path.stat().st_size <= _MARKUP_LIMIT) or _is_text(path):
                self.document(path, rel, role)
            else:
                self.note(rel, t("formato no soportado", "unsupported format"))
        except Exception as error:
            if as_table and suffix in DELIMITED_TEXT and _is_text(path):
                self.document(path, rel, role)
            elif as_table:
                self.data.append(DataFile(path=rel, sha256=file_sha256(path), error=str(error)[:300]))
            else:
                self.note(
                    rel,
                    t(f"no se pudo leer: {_unreadable(error)}", f"could not be read: {_unreadable(error)}"),
                )


def load_folder(root: Path) -> Loaded:
    reader = _Reader()
    try:
        return _load(root.resolve(), reader)
    except BaseException:
        reader.unpacker.close()
        raise


def _load(root: Path, reader: _Reader) -> Loaded:
    files = sorted(
        (
            p
            for p in root.rglob("*")
            if p.is_file() and not hidden(p.relative_to(root).parts) and not written_by_basis(p, root)
        ),
        key=lambda p: p.relative_to(root).parts,
    )
    readme_path = next((p for p in files if p.parent == root and p.name.lower() == "readme.md"), None)
    readme = readme_path.read_text(encoding="utf-8", errors="replace") if readme_path else ""
    for path in files:
        rel = path.relative_to(root).as_posix()
        if not path.resolve().is_relative_to(root):
            reader.note(rel, t("enlace a algo fuera de la carpeta", "a link to something outside the folder"))
        elif path != readme_path:
            reader.add(path, rel, 0)

    paper = _paper(reader.entries)
    skip: set[Path] = set()
    if paper is not None:
        parts: list[Entry] = []
        try:
            if paper[0].suffix.lower() == ".tex":
                source, parts = _tex_expanded(paper[0], reader.entries)
                paragraphs = _tex_paragraphs(source)
                reader.documents.append(_paragraph_document(paragraphs, "A", str(paper[0]), DocRole.PAPER))
            else:
                reader.documents.append(_read_document(paper[0], "A", DocRole.PAPER))
        except Exception as error:
            raise FolderProblem(
                t(
                    f"No se pudo abrir {paper[1]}: {_unreadable(error)}.",
                    f"Could not open {paper[1]}: {_unreadable(error)}.",
                )
            ) from error
        for _, rel in parts:
            reader.note(
                rel,
                t(
                    f"incluido en el documento principal ({paper[1]})",
                    f"included in the main document ({paper[1]})",
                ),
            )
        skip = {path for path, _ in (*parts, paper)}
    for path, rel in reader.entries:
        if path not in skip:
            reader.read(path, rel)

    folder = PaperFolder(
        paper_id=root.name,
        root=root,
        readme=readme,
        documents=reader.documents,
        data=reader.data,
        code=reader.code,
        other=reader.other,
        unpacked=reader.unpacked,
    )
    return Loaded(folder=folder, tables=reader.tables, unpackers=[reader.unpacker])


def folder_hashes(folder: PaperFolder) -> set[str]:
    hashes = {d.sha256 for d in folder.data} | {c.sha256 for c in folder.code}
    return hashes | {file_sha256(Path(d.path)) for d in folder.documents}


def extend_folder(loaded: Loaded, files: list[Entry], cited: list[CitedResource]) -> Loaded:
    """The folder plus the files downloaded from what the paper cites, read the same way as its own."""
    reader = _Reader(loaded, downloaded=True)
    try:
        return _extend(loaded, files, cited, reader)
    except BaseException:
        reader.unpacker.close()
        raise


def _extend(loaded: Loaded, files: list[Entry], cited: list[CitedResource], reader: _Reader) -> Loaded:
    known = folder_hashes(loaded.folder)
    for path, rel in files:
        reader.unpacked[rel] = path
        reader.add(path, rel, 0)
    for path, rel in reader.entries:
        inside = rel.split("/", 2)[2] if rel.startswith(DOWNLOADS) and rel.count("/") >= 2 else rel
        if assessment_name(inside, _is_document(path)):
            reader.note(rel, _skipped_assessment())
            continue
        digest = file_sha256(path)
        if digest in known:
            reader.note(
                rel,
                t("copia de un archivo que ya está en la carpeta", "a copy of a file already in the folder"),
            )
            continue
        known.add(digest)
        reader.read(path, rel)
    update = {
        "documents": reader.documents,
        "data": reader.data,
        "code": reader.code,
        "other": reader.other,
        "unpacked": reader.unpacked,
        "cited": cited,
    }
    unpackers = [*loaded.unpackers, reader.unpacker]
    return Loaded(folder=loaded.folder.model_copy(update=update), tables=reader.tables, unpackers=unpackers)
