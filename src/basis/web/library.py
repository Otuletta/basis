"""The saved reviews as the cover's drawer lists them, and what the reader can do with their files: show
them in the file manager, open one, send a review to the trash and bring it back."""

import ctypes
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote

from basis.ingest.archives import hidden
from basis.review.collection import Collection, paper_codes
from basis.review.dossier import ClaimReview, Dossier
from basis.web.view import INPUT, short_name

FILES_SHOWN = 60
OPENABLE = frozenset(
    {".pdf", ".md", ".txt", ".json", ".csv", ".tsv", ".png", ".jpg", ".jpeg", ".gif", ".webp"}
)
_TEXT = frozenset({".md", ".txt", ".json", ".csv", ".tsv"})
_CODED = re.compile(r"^\d+_\S+$")


def mark(c: ClaimReview) -> list[Any]:
    """Verdict, confidence, and -1 with no open doubt, 0 with one, 1 when one of them is major."""
    doubts = [f for f in c.findings if f.status != "descartado"]
    major = any(f.severity == "mayor" for f in doubts)
    return [c.verdict, c.confidence, (1 if major else 0) if doubts else -1]


def _title(d: Dossier) -> str:
    return "" if d.title in (d.folder, d.paper_id) or _CODED.match(d.title) else d.title


@lru_cache(maxsize=512)
def _papers(folder: Path, stamp: tuple[float, ...]) -> tuple[dict[str, Any], ...]:
    del stamp
    order = [
        row.paper_id
        for row in Collection.model_validate_json(
            (folder / "coleccion.json").read_text(encoding="utf-8")
        ).papers
    ]
    found = [
        (p.parent.name, Dossier.model_validate_json(p.read_text(encoding="utf-8")))
        for p in folder.glob("*/dossier.json")
        if p.parent.name != INPUT
    ]
    found.sort(key=lambda x: order.index(x[1].paper_id) if x[1].paper_id in order else len(order))
    codes = paper_codes([d for _, d in found])
    return tuple(
        {
            "codigo": codes[d.paper_id],
            "carpeta": name,
            "corto": short_name(d.folder, d.title),
            "titulo": _title(d),
            "campo": d.field,
            "rec": d.recommendation,
            "fallido": not d.claims and bool(d.errors),
            "marcas": [mark(c) for c in d.claims],
            "proveedor": d.run.provider,
        }
        for name, d in found
    )


def _order(path: str) -> tuple[bool, str]:
    return (not path.endswith(".md"), path.lower())


def _listed(root: Path, base: Path) -> list[str]:
    if not root.is_dir():
        return []
    found: list[str] = []
    for here, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not hidden([d]))
        found += [
            (Path(here) / n).relative_to(base).as_posix()
            for n in names
            if not hidden([n]) and (Path(here) / n).is_file()
        ]
    return sorted(found, key=lambda p: _order(p.removeprefix(root.relative_to(base).as_posix() + "/")))


def entry(review_id: str, folder: Path, started: str, cost: object, provider: object) -> dict[str, Any]:
    """One saved review: its papers with a mark per claim, and the files a reader may want to reach."""
    sources = [folder / "coleccion.json", *folder.glob("*/dossier.json")]
    stamp = tuple(sorted(p.stat().st_mtime for p in sources if p.is_file()))
    papers: list[dict[str, Any]] = []
    for paper in _papers(folder, stamp):
        own = _listed(folder / paper["carpeta"], folder) + _listed(folder / INPUT / paper["carpeta"], folder)
        papers.append({**paper, "archivos": own[:FILES_SHOWN], "mas": max(0, len(own) - FILES_SHOWN)})
    loose = [p.name for p in folder.iterdir() if p.is_file() and not hidden([p.name])]
    return {
        "id": review_id,
        "carpeta": folder.name,
        "inicio": started,
        "coste": cost,
        "proveedor": provider or next((p["proveedor"] for p in papers), ""),
        "archivos": sorted(loose, key=_order),
        "articulos": papers,
    }


def _run(args: list[str]) -> bool:
    try:
        done = subprocess.run(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0


def _start(args: list[str]) -> bool:
    try:
        subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        return False
    return True


def reveal(path: Path) -> bool:
    """Shows a folder, or the folder a file sits in with that file selected, in the system's file manager."""
    if sys.platform == "darwin":
        return _run(["open", str(path)] if path.is_dir() else ["open", "-R", str(path)])
    if sys.platform == "win32":
        return _start(["explorer", str(path)] if path.is_dir() else ["explorer", f"/select,{path}"])
    return _start(["xdg-open", str(path if path.is_dir() else path.parent)])


def open_file(path: Path) -> str:
    """Opens a document with the reader's own app. Anything that might run (code, notebooks, office files
    with macros) is shown in its folder instead, never opened."""
    suffix = path.suffix.lower()
    if suffix in OPENABLE:
        if sys.platform == "darwin":
            if _run(["open", str(path)]) or (suffix in _TEXT and _run(["open", "-t", str(path)])):
                return "abierto"
        elif sys.platform == "win32":
            try:
                os.startfile(path)
                return "abierto"
            except OSError:
                pass
        elif _start(["xdg-open", str(path)]):
            return "abierto"
    return "mostrado" if reveal(path) else "nada"


def _free(folder: Path, name: str) -> Path:
    target, n = folder / name, 1
    while target.exists() or target.is_symlink():
        n += 1
        target = folder / f"{name} {n}"
    return target


def _freedesktop() -> Path:
    data = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(data) / "Trash"


def to_trash(path: Path) -> Path | None:
    """Moves a review into the system's trash and says where it went, when basis can bring it back from
    there (the Windows recycle bin cannot be reached that way, so there it gives None)."""
    if sys.platform == "win32":
        _recycle(path)
        return None
    if sys.platform == "darwin":
        bin_ = Path.home() / ".Trash"
        bin_.mkdir(exist_ok=True)
        target = _free(bin_, path.name)
        shutil.move(path, target)
        return target
    trash = _freedesktop()
    (trash / "files").mkdir(parents=True, exist_ok=True)
    (trash / "info").mkdir(parents=True, exist_ok=True)
    target = _free(trash / "files", path.name)
    info = trash / "info" / f"{target.name}.trashinfo"
    with open(info, "x", encoding="utf-8") as note:
        note.write(
            f"[Trash Info]\nPath={quote(str(path.resolve()))}\n"
            f"DeletionDate={datetime.now():%Y-%m-%dT%H:%M:%S}\n"
        )
    try:
        shutil.move(path, target)
    except OSError:
        info.unlink(missing_ok=True)
        raise
    return target


def from_trash(trashed: Path, back: Path) -> None:
    shutil.move(trashed, back)
    if sys.platform not in ("darwin", "win32"):
        (_freedesktop() / "info" / f"{trashed.name}.trashinfo").unlink(missing_ok=True)


def _recycle(path: Path) -> None:
    if sys.platform != "win32":
        raise OSError("the recycle bin exists only on Windows")
    from ctypes import wintypes

    class _Operation(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", ctypes.c_uint16),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    delete, silent, no_confirm, allow_undo, no_error_ui = 3, 0x4, 0x10, 0x40, 0x400
    operation = _Operation(None, delete, f"{path}\0", None, silent | no_confirm | allow_undo | no_error_ui)
    if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation)) or operation.fAnyOperationsAborted:
        raise OSError(f"Windows did not move {path.name} to the recycle bin")
