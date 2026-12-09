from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from basis.lang import Labels


class Box(BaseModel):
    x0: float
    top: float
    x1: float
    bottom: float

    def union(self, other: "Box") -> "Box":
        return Box(
            x0=min(self.x0, other.x0),
            top=min(self.top, other.top),
            x1=max(self.x1, other.x1),
            bottom=max(self.bottom, other.bottom),
        )


class Word(BaseModel):
    text: str
    box: Box


class BlockKind(StrEnum):
    BODY = "body"
    HEADING = "heading"
    CAPTION = "caption"
    TABLE = "table"
    REFERENCE = "reference"
    FURNITURE = "furniture"


class Block(BaseModel):
    id: str
    doc: str
    page: int
    text: str
    words: list[Word] = Field(default_factory=list[Word])
    kind: BlockKind = BlockKind.BODY


class Page(BaseModel):
    number: int
    height: float
    chars: int


class DocRole(StrEnum):
    PAPER = "paper"
    SUPPLEMENT = "supplement"
    CORRECTION = "correction"


class HiddenText(BaseModel):
    doc: str
    page: int
    text: str
    reason: str


class Document(BaseModel):
    key: str
    path: str
    role: DocRole
    pages: list[Page]
    blocks: list[Block]
    hidden: list[HiddenText] = Field(default_factory=list[HiddenText])
    scanned: bool = False

    def block(self, block_id: str) -> Block | None:
        return next((b for b in self.blocks if b.id == block_id), None)


class DataFile(BaseModel):
    path: str
    sha256: str
    profile: str = ""
    error: str | None = None


class CodeFile(BaseModel):
    path: str
    language: str
    sha256: str
    lines: list[str]


class OtherFile(BaseModel):
    path: str
    note: str


DOWNLOADS = "descargas/"
CitedStatus = Literal[
    "obtenido",
    "ya_en_la_carpeta",
    "acceso_restringido",
    "demasiado_grande",
    "no_disponible",
    "no_descargado",
    "no_compatible",
]
CITED_STATUS = Labels(
    es={
        "obtenido": "obtenido",
        "ya_en_la_carpeta": "ya estaba en la carpeta",
        "acceso_restringido": "acceso restringido",
        "demasiado_grande": "demasiado grande",
        "no_disponible": "no disponible",
        "no_descargado": "no descargado",
        "no_compatible": "fuente no compatible",
    },
    en={
        "obtenido": "retrieved",
        "ya_en_la_carpeta": "already in the folder",
        "acceso_restringido": "restricted access",
        "demasiado_grande": "too large",
        "no_disponible": "not available",
        "no_descargado": "not downloaded",
        "no_compatible": "unsupported source",
    },
)


class FetchedFile(BaseModel):
    path: str
    url: str
    sha256: str
    size: int


class CitedResource(BaseModel):
    """A dataset, repository or supplement the paper points to outside its folder, and what became of it."""

    source: str
    reference: str
    cited_at: str
    status: CitedStatus
    note: str = ""
    files: list[FetchedFile] = Field(default_factory=list[FetchedFile])


class PaperFolder(BaseModel):
    paper_id: str
    root: Path
    readme: str
    documents: list[Document]
    data: list[DataFile]
    code: list[CodeFile]
    other: list[OtherFile]
    unpacked: dict[str, Path] = Field(default_factory=dict[str, Path])
    cited: list[CitedResource] = Field(default_factory=list[CitedResource])

    @property
    def paper(self) -> Document:
        return next(d for d in self.documents if d.role is DocRole.PAPER)

    def document(self, key: str) -> Document | None:
        return next((d for d in self.documents if d.key == key), None)

    def locate(self, rel: str) -> Path:
        """Where a folder-relative file is on disk; files inside archives live in a temporary folder."""
        return self.unpacked.get(rel, self.root / rel)

    def relative(self, path: str) -> str:
        real = Path(path)
        if real.is_relative_to(self.root):
            return real.relative_to(self.root).as_posix()
        return next((rel for rel, p in self.unpacked.items() if p == real), real.as_posix())

    def find_block(self, block_id: str) -> Block | None:
        key = block_id.split(":", 1)[0]
        doc = self.document(key)
        return doc.block(block_id) if doc else None
