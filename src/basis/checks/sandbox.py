import ast
import asyncio
import contextlib
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from basis.lang import t

ALLOWED = {
    "math",
    "statistics",
    "json",
    "re",
    "collections",
    "itertools",
    "functools",
    "operator",
    "decimal",
    "fractions",
    "datetime",
    "numpy",
    "pandas",
    "scipy",
    "statsmodels",
    "sklearn",
    "rdata",
    "openpyxl",
    "warnings",
    "typing",
    "dataclasses",
    "csv",
    "io",
    "string",
    "heapq",
    "bisect",
    "copy",
    "textwrap",
    "unicodedata",
    "random",
}
_BLOCKED_NAMES = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "globals",
    "locals",
    "vars",
    "breakpoint",
    "input",
    "getattr",
    "setattr",
    "delattr",
    "type",
    "memoryview",
}
_ROOTED = re.compile(r"~[/\w]|[/\\][\w.~-]|\b[A-Za-z]:[/\\]")
# The audit hook keeps Python's own file access inside the workspace and the interpreter's folders, and
# refuses writes, processes, sockets, subinterpreters and the modules known to reach files or the network
# from native code. Native code raises no audit events, so the hook is not a hard boundary: on macOS the
# kernel sandbox also refuses every write, connection and new process and every read in the user and
# temporary folders; elsewhere only the limits on processes, file size and (on Linux) memory stand behind it.
# vet() only rejects obvious misuse.
_PRELUDE = """\
import json as _json
import warnings as _warnings
from pathlib import Path as _Path

import pyreadstat as _pyreadstat

from basis.ingest.data import load_tables as _load_tables

_warnings.filterwarnings("ignore")


def tabla(fuente):
    ruta, _, hoja = fuente.partition("!")
    if not _Path(ruta).resolve().is_relative_to(_Path.cwd().resolve()):
        raise PermissionError("lectura fuera de la carpeta del artículo no permitida")
    tablas = _load_tables(_Path(ruta), ruta)
    for t in tablas:
        if not hoja or t.source.endswith("!" + hoja):
            return t.frame.copy()
    nombres = [t.source.partition("!")[2] for t in tablas]
    parecidas = [t for t, n in zip(tablas, nombres) if n.casefold().startswith(hoja.strip().casefold())]
    if len(parecidas) == 1:
        return parecidas[0].frame.copy()
    raise KeyError(f"No existe la tabla {fuente}. Tablas del archivo: {', '.join(map(repr, nombres))}")


def _guard():
    import mimetypes
    import os
    import sys
    import zoneinfo

    for module in (_pyreadstat, _pyreadstat.pyreadstat, _pyreadstat._readstat_writer):
        for name in [n for n in vars(module) if n.startswith("write")]:
            delattr(module, name)
    real = os.path.realpath
    roots = tuple(
        {real(r) for r in (os.getcwd(), sys.prefix, sys.base_prefix, sys.exec_prefix, *zoneinfo.TZPATH)}
    )
    readable = {"/dev/null", "/dev/urandom", *(real(f) for f in mimetypes.knownfiles)}
    writes = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
    denied = (
        "socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork",
        "os.forkpty", "os.kill", "os.killpg", "pty.", "os.remove", "os.unlink", "os.rmdir", "os.rename",
        "os.replace", "os.mkdir", "os.makedirs", "os.chmod", "os.chown", "os.link", "os.symlink",
        "os.truncate", "os.utime", "os.chdir", "os.chroot", "os.chflags", "os.lchflags", "os.lchmod",
        "shutil.", "ctypes.dlsym", "ctypes.call_function", "ctypes.string_at", "ctypes.wstring_at",
        "ctypes.addressof", "ctypes.cdata", "webbrowser.", "urllib.", "http.", "ftplib.", "smtplib.",
        "imaplib.", "poplib.", "nntplib.", "sqlite3.", "sys.settrace", "sys.setprofile",
        "_winapi.CreateProcess", "os.startfile", "os.setxattr", "os.removexattr",
        "cpython.PyInterpreterState_New",
    )
    natives = {
        "cffi", "_cffi_backend", "tkinter", "_tkinter", "dbm", "_dbm", "_gdbm", "readline", "_testcapi",
        "_testinternalcapi", "_xxsubinterpreters", "_xxinterpchannels", "_readstat_writer",
    }

    def inside(path):
        if path is None or isinstance(path, int):
            return True
        try:
            target = real(os.fsdecode(path))
        except Exception:
            return False
        return target in readable or any(target == r or target.startswith(r + os.sep) for r in roots)

    def hook(event, args):
        if event.startswith(denied):
            raise PermissionError(f"operación no permitida en la comprobación: {event}")
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            if (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & writes
            ):
                raise PermissionError("escritura de archivos no permitida en la comprobación")
            if not inside(path):
                raise PermissionError("lectura fuera de la carpeta del artículo no permitida")
        elif event == "import":
            name = str(args[0])
            if name.partition(".")[0] in natives or name.rpartition(".")[2] in natives:
                raise PermissionError(f"operación no permitida en la comprobación: import {name}")
        elif event in ("os.listdir", "os.scandir", "ctypes.dlopen"):
            if args and not inside(args[0]):
                raise PermissionError("acceso fuera de la carpeta del artículo no permitido")

    sys.addaudithook(hook)
    try:
        import resource
    except ImportError:
        return
    limits = {resource.RLIMIT_NPROC: 0, resource.RLIMIT_FSIZE: 0}
    if sys.platform.startswith("linux"):
        memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        limits[resource.RLIMIT_AS] = max(memory // 4, 4 << 30)
    for limit, value in limits.items():
        resource.setrlimit(limit, (value, value))


_guard()
del _guard

"""


_SANDBOX_EXEC = Path("/usr/bin/sandbox-exec")
_PROFILE = """\
(version 1)
(allow default)
(deny network*)
(deny process-fork)
(deny file-write* (require-not (literal "/dev/null")))
(deny file-read-data (subpath (param "HOME")) (subpath (param "TEMP")) (subpath (param "LAUNCH"))
    (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/folders"))
(allow file-read-data (subpath (param "WORK")) (subpath (param "PREFIX")) (subpath (param "BASE"))
    (subpath (param "CODE")))
"""
_PARAMS = ("HOME", "TEMP", "LAUNCH", "WORK", "PREFIX", "BASE", "CODE")
_SYSTEM = ("/usr", "/System", "/Library", "/Applications", "/private", "/opt", "/bin", "/sbin", "/dev")


def _seatbelt(values: dict[str, str]) -> list[str]:
    return [str(_SANDBOX_EXEC), *[f for k in _PARAMS for f in ("-D", f"{k}={values[k]}")], "-p", _PROFILE]


def launched() -> str:
    """The folder basis was started from, where its .env lives, so it is unreadable even outside the home
    folder; the home folder stands in when that folder holds the system files Python itself needs."""
    here = os.path.realpath(os.getcwd())
    if here == os.sep or any(s == here or s.startswith(here.rstrip(os.sep) + os.sep) for s in _SYSTEM):
        return str(Path.home())
    return here


@functools.cache
def _seatbelt_works() -> bool:
    """sandbox-exec exists on macOS but refuses to run inside another sandbox; then the guard stands alone."""
    if sys.platform != "darwin" or not _SANDBOX_EXEC.exists():
        return False
    probe = [*_seatbelt(dict.fromkeys(_PARAMS, "/nonexistent")), "/usr/bin/true"]
    return subprocess.run(probe, capture_output=True, check=False).returncode == 0


_GUARD_ENGLISH = (
    ("operación no permitida en la comprobación", "operation not allowed in the check"),
    ("escritura de archivos no permitida en la comprobación", "writing files is not allowed in the check"),
    (
        "lectura fuera de la carpeta del artículo no permitida",
        "reading outside the paper's folder is not allowed",
    ),
    (
        "acceso fuera de la carpeta del artículo no permitido",
        "access outside the paper's folder is not allowed",
    ),
    ("No existe la tabla", "No table named"),
    ("Tablas del archivo", "Tables in the file"),
)


def _spoken(line: str) -> str:
    """The sandbox's own messages, in the language of the review; the script itself only speaks Spanish."""
    for spanish, english in _GUARD_ENGLISH:
        line = line.replace(spanish, t(spanish, english))
    return line


async def _tail(stream: asyncio.StreamReader | None, keep: int) -> str:
    kept = b""
    while stream is not None and (chunk := await stream.read(1 << 16)):
        kept = (kept + chunk)[-keep:]
    return kept.decode("utf-8", "replace")


@dataclass(frozen=True)
class RunResult:
    ok: bool
    value: object
    error: str


def vet(code: str) -> str | None:
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return t(
            f"sintaxis inválida: {error.msg} (línea {error.lineno})",
            f"invalid syntax: {error.msg} (line {error.lineno})",
        )
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for name in names:
                if name.split(".")[0] not in ALLOWED:
                    allowed = ", ".join(sorted(ALLOWED))
                    return t(
                        f"importación no permitida: {name} (se permiten {allowed})",
                        f"import not allowed: {name} (allowed: {allowed})",
                    )
        elif isinstance(node, ast.Name) and (
            node.id in _BLOCKED_NAMES or (node.id.startswith("_") and node.id != "_")
        ):
            return t(f"nombre no permitido: {node.id}", f"name not allowed: {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr != "__name__":
            return t(f"atributo no permitido: {node.attr}", f"attribute not allowed: {node.attr}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            lowered = node.value.lower()
            if "://" in lowered or "__" in lowered or ".." in lowered or _ROOTED.match(lowered):
                return t(
                    f"cadena no permitida {node.value[:60]!r}: usa rutas relativas a la carpeta, "
                    "sin '..', '__', rutas absolutas ni direcciones de red",
                    f"string not allowed {node.value[:60]!r}: use paths relative to the folder, "
                    "without '..', '__', absolute paths or network addresses",
                )
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
            modes = [a.value for a in node.args[1:2] if isinstance(a, ast.Constant)]
            modes += [
                k.value.value for k in node.keywords if k.arg == "mode" and isinstance(k.value, ast.Constant)
            ]
            if any(isinstance(m, str) and set(m) & set("wax+") for m in modes):
                return t("escritura de archivos no permitida", "writing files is not allowed")
    return None


_WINDOWS_ESSENTIALS = ("SYSTEMROOT", "WINDIR")


class Workspace:
    def __init__(self, files: dict[str, Path]) -> None:
        """Read-only copies of the data files, each at its folder-relative path."""
        self._temp = tempfile.TemporaryDirectory(prefix="basis-")
        self.path = Path(self._temp.name)
        self._slots = asyncio.Semaphore(3)
        for rel, source in files.items():
            target = self.path / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            target.chmod(0o444)
        self._confine: list[str] = []
        if _seatbelt_works():
            home, temp, code = Path.home(), tempfile.gettempdir(), Path(__file__).parents[2]
            paths = (home, temp, launched(), self.path, sys.prefix, sys.base_prefix, code)
            self._confine = _seatbelt({k: os.path.realpath(p) for k, p in zip(_PARAMS, paths, strict=True)})

    def close(self) -> None:
        for path in self.path.rglob("*"):
            if path.is_file():
                path.chmod(0o644)
        self._temp.cleanup()

    async def run(self, code: str, timeout: float = 90.0) -> RunResult:
        problem = vet(code)
        if problem:
            return RunResult(False, None, t(f"Código rechazado: {problem}", f"Code rejected: {problem}"))
        async with self._slots:
            return await self._run(code, timeout)

    async def _run(self, code: str, timeout: float) -> RunResult:
        script = self.path / f"_tarea_{time.monotonic_ns()}.py"
        script.write_text(_PRELUDE + code, encoding="utf-8")
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.path), "MPLBACKEND": "Agg"}
        env |= dict.fromkeys(("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"), "1")
        env |= {name: os.environ[name] for name in _WINDOWS_ESSENTIALS if name in os.environ}
        process = await asyncio.create_subprocess_exec(
            *self._confine,
            sys.executable,
            "-I",
            "-B",
            "-X",
            "utf8",
            str(script),
            cwd=self.path,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err, _ = await asyncio.wait_for(
                asyncio.gather(_tail(process.stdout, 16_384), _tail(process.stderr, 8_192), process.wait()),
                timeout=timeout,
            )
        except TimeoutError:
            process.kill()
            await process.wait()
            return RunResult(
                False, None, t(f"Se agotó el tiempo ({timeout:.0f} s)", f"Timed out ({timeout:.0f} s)")
            )
        except asyncio.CancelledError:
            with contextlib.suppress(ProcessLookupError):
                process.kill()
            await process.wait()
            raise
        finally:
            script.unlink(missing_ok=True)
        stdout = out[-4000:]
        stderr = err[-2000:]
        if process.returncode != 0:
            last = (
                _spoken(stderr.strip().splitlines()[-1])
                if stderr.strip()
                else t(f"código de salida {process.returncode}", f"exit code {process.returncode}")
            )
            return RunResult(False, None, last)
        for line in reversed(stdout.strip().splitlines()):
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict) and "valor" in payload:
                return RunResult(True, payload["valor"], "")
        return RunResult(
            False,
            None,
            t(
                "El código no imprimió un JSON con la clave 'valor'",
                "The code did not print a JSON with the key 'valor'",
            ),
        )
