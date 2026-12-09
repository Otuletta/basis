"""Archives are read as folders of the same name; their files are extracted outside the paper folder."""

import atexit
import gzip
import shutil
import tarfile
import tempfile
import zipfile
from collections.abc import Generator, Iterable
from contextlib import closing
from pathlib import Path, PurePosixPath
from typing import Protocol

from basis.lang import t

_TARS = (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz")
_SYSTEM = {"__MACOSX", "__pycache__", "node_modules"}
_BROKEN = (zipfile.BadZipFile, tarfile.ReadError, gzip.BadGzipFile, EOFError)


class _Readable(Protocol):
    def read(self, size: int = -1, /) -> bytes: ...


def archive_suffix(name: str) -> str | None:
    lower = name.lower()
    return next((s for s in (*_TARS, ".zip", ".gz") if lower.endswith(s) and len(lower) > len(s)), None)


def hidden(parts: Iterable[str]) -> bool:
    """Dotfiles and the folders that operating systems and tools leave behind."""
    return any(p.startswith(".") or p in _SYSTEM for p in parts)


def _members(archive: Path) -> Generator[tuple[str, _Readable | None]]:
    """Each file in the archive with a handle to read it, or None when that one file cannot be opened."""
    suffix = archive_suffix(archive.name)
    if suffix == ".zip":
        with zipfile.ZipFile(archive) as bundle:
            for info in bundle.infolist():
                if info.is_dir():
                    continue
                try:
                    if info.flag_bits & 0x1:
                        raise RuntimeError("encrypted")
                    handle = bundle.open(info)
                except (OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile):
                    yield info.filename, None
                    continue
                with handle:
                    yield info.filename, handle
    elif suffix in _TARS:
        with tarfile.open(archive, "r:*") as bundle:
            for member in bundle:
                handle = bundle.extractfile(member) if member.isreg() else None
                if handle is not None:
                    with handle:
                        yield member.name, handle
    elif suffix == ".gz":
        with gzip.open(archive) as handle:
            yield archive.name[: -len(".gz")], handle


def safe_path(name: str) -> PurePosixPath | None:
    name = name.replace("\\", "/")
    if name.endswith("/"):
        return None
    path = PurePosixPath(name)
    parts = [p for p in path.parts if p not in ("", ".", "/")]
    if not parts or path.is_absolute() or ".." in parts or ":" in parts[0]:
        return None
    if hidden(parts):
        return None
    return PurePosixPath(*parts)


class Unpacker:
    """Extracts archive members into a private temporary folder, within a total size and file budget."""

    def __init__(self, max_bytes: int = 1 << 30, max_files: int = 5_000) -> None:
        self.bytes_left = max_bytes
        self.files_left = max_files
        self._home: Path | None = None
        self._count = 0

    def _target(self) -> Path:
        if self._home is None:
            self._home = Path(tempfile.mkdtemp(prefix="basis-archivos-"))
            atexit.register(self.close)
        self._count += 1
        return self._home / str(self._count)

    def close(self) -> None:
        """Deletes what was extracted; a long-running server would otherwise keep it until it exits."""
        if self._home is not None:
            atexit.unregister(self.close)
            shutil.rmtree(self._home, ignore_errors=True)
            self._home = None

    def unpack(self, archive: Path, rel: str) -> tuple[list[tuple[Path, str]], str]:
        """The extracted files as (real path, folder-relative path), and a note on what was read."""
        target = self._target()
        found: dict[PurePosixPath, Path] = {}
        taken: set[str] = set()
        failed = 0
        stop = ""
        with closing(_members(archive)) as members:
            while True:
                try:
                    item = next(members, None)
                except _BROKEN:
                    stop = t(
                        "está dañado o no es un comprimido válido", "it is damaged or not a valid archive"
                    )
                    break
                except Exception as error:
                    detail = str(error).replace(str(target), rel)[:160]
                    stop = t(f"no se pudo leer entero: {detail}", f"it could not be read in full: {detail}")
                    break
                if item is None:
                    break
                name, handle = item
                inner = safe_path(name)
                if inner is None or inner.as_posix().casefold() in taken:
                    continue
                taken.add(inner.as_posix().casefold())
                if handle is None:
                    failed += 1
                    continue
                if self.files_left <= 0:
                    stop = t("se alcanzó el límite de archivos", "the file limit was reached")
                    break
                self.files_left -= 1
                real = target / inner
                try:
                    real.parent.mkdir(parents=True, exist_ok=True)
                    copied = self._copy(handle, real)
                except Exception:
                    if real.is_file():
                        real.unlink()
                    failed += 1
                    continue
                if not copied:
                    stop = t("se alcanzó el límite de tamaño", "the size limit was reached")
                    break
                if real.stat().st_size:
                    found[inner] = real
                else:
                    real.unlink()
        extracted = [(found[inner], f"{rel}/{inner.as_posix()}") for inner in sorted(found)]
        count = len(extracted)
        note = t(
            "archivo comprimido; " + ("se leyó 1 archivo" if count == 1 else f"se leyeron {count} archivos"),
            "archive; " + ("1 file was read" if count == 1 else f"{count} files were read"),
        )
        if failed:
            note += t(
                "; 1 no se pudo abrir" if failed == 1 else f"; {failed} no se pudieron abrir",
                "; 1 could not be opened" if failed == 1 else f"; {failed} could not be opened",
            )
        return extracted, f"{note} ({stop})" if stop else note

    def _copy(self, handle: _Readable, real: Path) -> bool:
        with real.open("wb") as out:
            while chunk := handle.read(1 << 20):
                self.bytes_left -= len(chunk)
                if self.bytes_left < 0:
                    break
                out.write(chunk)
        if self.bytes_left < 0:
            real.unlink()
            return False
        return True
