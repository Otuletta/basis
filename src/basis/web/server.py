import asyncio
import contextlib
import io
import json
import mimetypes
import os
import re
import secrets
import shutil
import sys
import threading
import time
import traceback
import unicodedata
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qs, quote, unquote, urlsplit

import pypdfium2 as pdfium

from basis.estimate import COLLECTION_SECONDS, describe, estimate, history, typical
from basis.ingest.archives import archive_suffix, hidden
from basis.ingest.cited import Fetcher
from basis.ingest.folder import MAIN_SUFFIXES
from basis.ingest.pdf import PDFIUM_LOCK
from basis.lang import Lang, configured, current, default, from_header, parse, speaking, t
from basis.llm.catalog import ENV_KEYS, LOCAL_MODEL_ENV, local_url, provider_of, ready
from basis.llm.client import LLM, PROVIDER_ENV, detect_provider, env_name, env_text, remember_key
from basis.llm.providers import check_key, local_models
from basis.llm.types import LLMError, ProviderName
from basis.review.collection import Collection
from basis.review.dossier import Dossier
from basis.runner import Outcome, discover, left_at_root, load_all, review, write
from basis.web.library import entry, from_trash, mark, open_file, reveal, to_trash
from basis.web.screens import screens
from basis.web.view import is_review, paper_view, read_receipt, short_name

STATIC = Path(__file__).parent / "static"
INPUT = "entrada"
SCALE = 2
STEPS = (
    (("Leyendo la carpeta", "Reading the folder"), ("Leyendo la carpeta", "Reading the folder")),
    (
        ("Buscando datos", "Fetching cited"),
        ("Buscando datos y código citados", "Fetching cited data and code"),
    ),
    (("Mapeando", "Mapping"), ("Mapeando el artículo", "Mapping the paper")),
    (("Verificando", "Checking"), ("Verificando afirmaciones y datos", "Checking claims and data")),
    (
        ("Revisión adversarial", "Adversarial review"),
        ("Revisión adversarial de los hallazgos", "Adversarial review of the findings"),
    ),
    (("Redactando", "Writing"), ("Redactando la recomendación", "Writing the recommendation")),
)
PHASES = ("leer", "buscar", "mapear", "comprobar", "rebatir", "redactar")
_FETCHING = STEPS[1]
_MAX_BYTES = 2 * 1024**3
_KEY = re.compile(r"[A-Za-z0-9_\-.]{20,300}")
_BODY = 16 * 1024
_CLAIMS = re.compile(r"(?:Verificando (\d+) afirmaci|Checking (\d+) claim)")
_UNSAFE = re.compile(r"[^\w.\- ]+")
_NUMBERED = re.compile(r"^\d+[_\- ]")
_LONGEST_NAME = 80


@dataclass
class Settings:
    out: Path
    provider: str | None = None
    parallel: int = 5
    downloads: Path | None = None
    cache: Path | None = None
    env_file: Path = Path(".env")


class Refused(Exception):
    def __init__(self, status: HTTPStatus, message: str) -> None:
        super().__init__(message)
        self.status = status


@dataclass
class Job:
    id: str
    folder: Path
    state: str = "subiendo"
    language: Lang = Lang.ES
    events: list[str] = field(default_factory=list[str])
    cond: threading.Condition = field(default_factory=threading.Condition)
    loop: asyncio.AbstractEventLoop | None = None
    task: asyncio.Task[Any] | None = None
    received: int = 0
    closed: bool = False

    @property
    def staging(self) -> Path:
        return self.folder / ".subida"

    def emit(self, kind: str, **data: object) -> None:
        with self.cond:
            self.events.append(json.dumps({"tipo": kind, "t": time.time(), **data}, ensure_ascii=False))
            self.cond.notify_all()

    def close(self, state: str) -> None:
        with self.cond:
            self.state = state
            self.closed = True
            self.cond.notify_all()


def _provider(chosen: object) -> ProviderName:
    try:
        return ProviderName(chosen if isinstance(chosen, str) else "")
    except ValueError as error:
        raise Refused(HTTPStatus.BAD_REQUEST, t("Proveedor desconocido.", "Unknown provider.")) from error


def _split(name: str) -> tuple[str, str]:
    suffix = archive_suffix(name) or Path(name).suffix
    if len(suffix) > 10:
        suffix = ""
    return name[: len(name) - len(suffix)], suffix


def safe_name(name: str) -> str:
    name = _UNSAFE.sub("_", unicodedata.normalize("NFC", name)).strip(" ._")
    if len(name) > _LONGEST_NAME:
        stem, suffix = _split(name)
        name = stem[: _LONGEST_NAME - len(suffix)].rstrip(" ._") + suffix
    return name or "artículo"


def _unused(path: Path) -> Path:
    stem, suffix = _split(path.name)
    n = 1
    while path.exists():
        n += 1
        path = path.with_name(f"{stem}_{n}{suffix}")
    return path


def relative_upload(raw: str) -> Path | None:
    """The dropped file's path inside the upload, or None for system files that are skipped."""
    parts = [p for p in raw.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or any(p == ".." or ":" in p for p in parts):
        raise Refused(HTTPStatus.BAD_REQUEST, t("Ruta de archivo no válida.", "Invalid file path."))
    if hidden(parts):
        return None
    return Path(*[safe_name(p) for p in parts])


def _main(path: Path) -> bool:
    return path.suffix.lower() in MAIN_SUFFIXES or archive_suffix(path.name) is not None


def arrange(staging: Path, target: Path) -> tuple[list[Path], list[str]]:
    """One numbered folder per paper. A single loose document takes everything else dropped with it as its
    material; several loose documents are one paper each, and each dropped folder holds one or more papers.
    Papers already numbered, as in a collection folder, keep their names, so their review is the same one
    `basis revisar` makes of that folder and replays from it."""
    target.mkdir(parents=True, exist_ok=True)
    entries = sorted(staging.iterdir(), key=lambda p: p.name.lower()) if staging.is_dir() else []
    papers = [p for p in entries if p.is_file() and _main(p)]
    groups: list[tuple[str, list[Path]]] = []
    notes: list[str] = []
    if len(papers) == 1:
        groups.append((papers[0].stem, entries))
    else:
        groups += [(p.stem, [p]) for p in papers]
        loose = [p for p in entries if p.is_file() and not _main(p)]
        if loose:
            names = ", ".join(p.name for p in loose[:3]) + ("…" if len(loose) > 3 else "")
            notes.append(
                t(
                    f"No usé {names}: con varios artículos sueltos no sé a cuál pertenecen. "
                    "Para revisar un artículo con sus datos, suelta su carpeta.",
                    f"{names} not used: with several loose papers there is no telling which one they belong "
                    "to. To review a paper with its data, drop its folder.",
                )
                if papers
                else t(
                    f"No usé {names}: los datos de un artículo van dentro de su carpeta.",
                    f"{names} not used: a paper's data go inside its folder.",
                )
            )
        for folder in (p for p in entries if p.is_dir()):
            try:
                found = discover(folder)
            except FileNotFoundError:
                notes.append(
                    t(
                        f"La carpeta {folder.name} no tiene ningún artículo (PDF, Word, LaTeX o HTML).",
                        f"The folder {folder.name} holds no paper (PDF, Word, LaTeX or HTML).",
                    )
                )
                continue
            groups += [(p.name, [p]) for p in found]
            if left := left_at_root(folder, found):
                skipped = ", ".join(p.name for p in left[:3]) + ("…" if len(left) > 3 else "")
                notes.append(
                    t(
                        f"No usé {skipped}: cada artículo de {folder.name} está en su carpeta.",
                        f"{skipped} not used: each paper in {folder.name} has its own folder.",
                    )
                )
    roots: list[Path] = []
    names = [safe_name(name) for name, _ in groups]
    numbered = all(_NUMBERED.match(n) for n in names) and len({n.casefold() for n in names}) == len(names)
    for n, ((_, items), name) in enumerate(zip(groups, names, strict=True), start=1):
        root = target / (name if numbered else f"{n:02d}_{name}")
        if len(items) == 1 and items[0].is_dir():
            shutil.move(items[0], root)
        else:
            root.mkdir()
            for item in items:
                shutil.move(item, root / item.name)
        roots.append(root)
    shutil.rmtree(staging, ignore_errors=True)
    return roots, notes


@lru_cache(maxsize=48)
def render_page(path: Path, modified: float, page: int) -> bytes:
    del modified
    with PDFIUM_LOCK:
        pdf = pdfium.PdfDocument(str(path))
        try:
            if not 1 <= page <= len(pdf):
                raise Refused(HTTPStatus.NOT_FOUND, t("Esa página no existe.", "That page does not exist."))
            image = pdf[page - 1].render(scale=SCALE).to_pil()
        finally:
            pdf.close()
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, "PNG", optimize=False, compress_level=3)
    return buffer.getvalue()


class App:
    def __init__(
        self,
        settings: Settings,
        make_llm: Callable[[], LLM] | None = None,
        check: Callable[[ProviderName, str], str | None] = check_key,
        models: Callable[[], list[dict[str, Any]]] = local_models,
    ) -> None:
        self.settings = settings
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.job: Job | None = None
        self.trashed: dict[str, Path] = {}
        self.make_llm = make_llm or self._llm
        self.check = check
        self.models = models
        settings.out.mkdir(parents=True, exist_ok=True)

    def _llm(self) -> LLM:
        provider = detect_provider(self.settings.provider)
        return LLM(provider, cache_path=self.settings.cache)

    def use_key(self, raw: object, chosen: object, remember: object) -> dict[str, Any]:
        """A key pasted in the page: checked with its provider, used from now on and, if asked, kept in .env.
        It is never sent back to the page nor written anywhere else."""
        key = raw.strip() if isinstance(raw, str) else ""
        if not _KEY.fullmatch(key):
            raise Refused(
                HTTPStatus.BAD_REQUEST,
                t(
                    "Eso no parece una clave de API. Pégala entera.",
                    "That does not look like an API key. Paste all of it.",
                ),
            )
        provider = _provider(chosen) if chosen else provider_of(key)
        if provider is None or provider is ProviderName.LOCAL:
            raise Refused(
                HTTPStatus.BAD_REQUEST,
                t(
                    "No reconozco la clave. Elige Anthropic, OpenAI o Gemini.",
                    "Unrecognised key. Choose Anthropic, OpenAI or Gemini.",
                ),
            )
        self._idle()
        if problem := self.check(provider, key):
            raise Refused(HTTPStatus.BAD_REQUEST, problem)
        with self.lock:
            os.environ[ENV_KEYS[provider]] = key
            self.settings.provider = provider.value
        kept = remember is True and self._keep((ENV_KEYS[provider], key), (PROVIDER_ENV, provider.value))
        return {"proveedor": provider.value, "recordada": kept}

    def choose(self, chosen: object) -> dict[str, Any]:
        """Switches to a provider this machine already has a key, or a local model, for."""
        provider = _provider(chosen)
        if not ready(provider):
            raise Refused(
                HTTPStatus.BAD_REQUEST,
                t(
                    "Ese proveedor aún no tiene clave en este ordenador.",
                    "That provider has no key on this computer yet.",
                ),
            )
        self._idle()
        with self.lock:
            self.settings.provider = provider.value
        kept = self._saved(provider) and self._keep((PROVIDER_ENV, provider.value))
        return {"proveedor": provider.value, "recordada": kept}

    def local(self) -> dict[str, Any]:
        """The models Ollama offers on this machine, or why there are none."""
        try:
            return {"url": local_url(), "modelos": self.models()}
        except LLMError as error:
            return {"url": local_url(), "modelos": [], "problema": str(error)}

    def use_local(self, chosen: object, remember: object) -> dict[str, Any]:
        """A model Ollama has on this machine, used from now on and, if asked, kept in .env."""
        name = chosen.strip() if isinstance(chosen, str) else ""
        if not name:
            raise Refused(HTTPStatus.BAD_REQUEST, t("Elige un modelo.", "Choose a model."))
        self._idle()
        try:
            found = self.models()
        except LLMError as error:
            raise Refused(HTTPStatus.BAD_REQUEST, str(error)) from error
        if not any(model["nombre"] == name for model in found):
            raise Refused(
                HTTPStatus.BAD_REQUEST,
                t(
                    f"Ollama no tiene el modelo «{name}» en este ordenador.",
                    f"Ollama does not have the model “{name}” on this computer.",
                ),
            )
        with self.lock:
            os.environ[LOCAL_MODEL_ENV] = name
            self.settings.provider = ProviderName.LOCAL.value
        kept = remember is True and self._keep(
            (LOCAL_MODEL_ENV, name), (PROVIDER_ENV, ProviderName.LOCAL.value)
        )
        return {"proveedor": ProviderName.LOCAL.value, "modelo": name, "recordada": kept}

    def _idle(self) -> None:
        if self.job and self.job.state == "en_curso":
            raise Refused(
                HTTPStatus.CONFLICT,
                t(
                    "Espera a que termine la revisión para cambiar de modelo.",
                    "Wait for the review to finish before changing the model.",
                ),
            )

    def _keep(self, *pairs: tuple[str, str]) -> bool:
        try:
            for name, value in pairs:
                remember_key(self.settings.env_file, name, value)
        except OSError:
            return False
        return True

    def _saved(self, provider: ProviderName) -> bool:
        """Whether .env holds what this provider needs, so choosing it there survives a restart."""
        name = LOCAL_MODEL_ENV if provider is ProviderName.LOCAL else ENV_KEYS[provider]
        try:
            lines = env_text(self.settings.env_file).splitlines()
        except OSError:
            return False
        return any(env_name(line) == name and line.partition("=")[2].strip() for line in lines)

    def provider(self) -> tuple[str | None, str | None]:
        try:
            return detect_provider(self.settings.provider).value, None
        except (LLMError, ValueError) as error:
            return None, str(error)

    def review_folder(self, review_id: str) -> Path:
        out = self.settings.out.resolve()
        if review_id == "~":
            return out
        folder = (out / review_id).resolve()
        if folder.parent != out or review_id.startswith(".") or not folder.is_dir():
            raise Refused(HTTPStatus.NOT_FOUND, t("No encontré esa revisión.", "That review was not found."))
        return folder

    def saved(self) -> list[dict[str, Any]]:
        out = self.settings.out.resolve()
        found = [("~", out)] if is_review(out) else []
        found += [
            (p.name, p) for p in out.iterdir() if p.is_dir() and not p.name.startswith(".") and is_review(p)
        ]
        rows: list[dict[str, Any]] = []
        for review_id, folder in found:
            try:
                collection = Collection.model_validate_json(
                    (folder / "coleccion.json").read_text(encoding="utf-8")
                )
            except (OSError, ValueError):
                continue
            receipt = read_receipt(folder)
            names = [short_name(p.paper_id, p.title) for p in collection.papers]
            rows.append(
                {
                    "id": review_id,
                    "nombres": names,
                    "inicio": receipt.get("inicio_utc", ""),
                    "coste": receipt.get("coste_usd", collection.cost_usd),
                    "proveedor": receipt.get("proveedor", ""),
                    "repeticion": bool(receipt.get("repite_una_grabacion")),
                }
            )
        rows.sort(key=lambda r: str(r["inicio"]), reverse=True)
        return rows

    def library(self) -> dict[str, Any]:
        """Every saved review with its papers, their marks and their files, newest first."""
        rows: list[dict[str, Any]] = []
        for r in self.saved():
            try:
                folder = self.review_folder(r["id"])
                row = entry(r["id"], folder, r["inicio"], r["coste"], r["proveedor"])
                rows.append({**row, "repeticion": r["repeticion"]})
            except (OSError, ValueError, Refused):
                continue
        return {"carpeta": str(self.settings.out.resolve()), "revisiones": rows}

    def show(self, review_id: str | None) -> dict[str, Any]:
        folder = self.review_folder(review_id) if review_id else self.settings.out.resolve()
        if not reveal(folder):
            raise Refused(
                HTTPStatus.SERVICE_UNAVAILABLE,
                t("No pude abrir el gestor de archivos.", "The file manager could not be opened."),
            )
        return {"ok": True}

    def open_in(self, review_id: str, raw: str) -> dict[str, Any]:
        folder = self.review_folder(review_id)
        parts = [p for p in raw.replace("\\", "/").split("/") if p not in ("", ".")]
        path = (folder / Path(*parts)).resolve() if parts else folder
        if (
            any(p == ".." or ":" in p for p in parts)
            or hidden(parts)
            or not path.is_relative_to(folder)
            or not path.is_file()
        ):
            raise Refused(HTTPStatus.NOT_FOUND, t("No encontré ese archivo.", "That file was not found."))
        done = open_file(path)
        if done == "nada":
            raise Refused(
                HTTPStatus.SERVICE_UNAVAILABLE,
                t("No pude abrirlo en este equipo.", "It could not be opened on this computer."),
            )
        return {"accion": done}

    def trash(self, review_id: str) -> dict[str, Any]:
        with self.lock:
            folder = self.review_folder(review_id)
            busy = (
                self.job is not None
                and self.job.id == review_id
                and self.job.state in ("subiendo", "en_curso")
            )
            if review_id == "~" or busy or not is_review(folder):
                raise Refused(
                    HTTPStatus.CONFLICT,
                    t("Esa revisión no se puede mover ahora.", "That review cannot be moved right now."),
                )
            try:
                where = to_trash(folder)
            except OSError as error:
                raise Refused(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    t(
                        f"No pude moverla a la papelera: {error.strerror or error}",
                        f"It could not be moved to the trash: {error.strerror or error}",
                    ),
                ) from error
            if where is not None:
                self.trashed[review_id] = where
            return {"deshacer": where is not None}

    def restore(self, review_id: str) -> dict[str, Any]:
        with self.lock:
            trashed = self.trashed.get(review_id)
            back = self.settings.out.resolve() / review_id
            if trashed is None or not trashed.is_dir() or back.exists():
                raise Refused(
                    HTTPStatus.CONFLICT,
                    t(
                        "Ya no la puedo traer de vuelta desde la papelera.",
                        "It can no longer be brought back from the trash.",
                    ),
                )
            from_trash(trashed, back)
            del self.trashed[review_id]
            return {"ok": True}

    def adopt(self, job: Job) -> dict[str, Any]:
        """Takes in a review saved somewhere else: the uploaded folder must hold its coleccion.json."""
        with self.lock:
            if job.state != "subiendo":
                raise Refused(
                    HTTPStatus.CONFLICT, t("Esta revisión ya empezó.", "This review has already started.")
                )
            staging = job.staging
            roots = (
                [staging]
                if is_review(staging)
                else sorted(p for p in staging.iterdir() if p.is_dir() and is_review(p))
                if staging.is_dir()
                else []
            )
            problem = (
                t(
                    "Esa carpeta no es una revisión de basis: le falta coleccion.json.",
                    "That folder is not a basis review: it has no coleccion.json.",
                )
                if not roots
                else t(
                    "Esa carpeta tiene varias revisiones de basis. Súbelas de una en una.",
                    "That folder holds several basis reviews. Upload them one at a time.",
                )
                if len(roots) > 1
                else ""
            )
            if not problem:
                try:
                    Collection.model_validate_json((roots[0] / "coleccion.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    problem = t("Su coleccion.json no se puede leer.", "Its coleccion.json cannot be read.")
            if problem:
                shutil.rmtree(job.folder, ignore_errors=True)
                self.job = None
                raise Refused(HTTPStatus.BAD_REQUEST, problem)
            out = self.settings.out.resolve()
            name = safe_name(roots[0].name if roots[0] != staging else job.id)
            target, n = out / name, 1
            while target.exists():
                n += 1
                target = out / f"{name}_{n}"
            shutil.move(roots[0], target)
            shutil.rmtree(job.folder, ignore_errors=True)
            job.close("adoptada")
            self.job = None
            return {"id": target.name}

    def estimate(self, provider: str | None) -> dict[str, Any] | None:
        """One paper of ordinary length with this provider, before the papers are on disk. A local model costs
        nothing and its time depends on the machine, so it gets none."""
        if provider is None or provider == ProviderName.LOCAL.value:
            return None
        guess = typical(ProviderName(provider), history(self.settings.out))
        return {
            "coste": round(guess.cost, 4),
            "segundos": round(guess.seconds, 1),
            "coleccion": COLLECTION_SECONDS,
            "paralelo": self.settings.parallel,
            "ajustada": guess.calibrated,
        }

    def status(self) -> dict[str, Any]:
        provider, problem = self.provider()
        saved = self.saved()
        job = self.job
        return {
            "proveedor": provider,
            "disponibles": [p.value for p in ProviderName if ready(p)],
            "modelo_local": os.environ.get(LOCAL_MODEL_ENV) or None,
            "problema": problem,
            "estimacion": self.estimate(provider),
            "en_curso": job.id if job and job.state == "en_curso" else None,
            "revisiones": [
                {"id": r["id"], "nombres": r["nombres"], "inicio": r["inicio"], "coste": r["coste"]}
                for r in saved
            ],
            "descargas": self.settings.downloads is not None,
            "idioma": current().value,
            "idioma_fijado": configured() is not None,
        }

    def create(self) -> Job:
        with self.lock:
            if self.job and self.job.state == "en_curso":
                raise Refused(
                    HTTPStatus.CONFLICT,
                    t(
                        "Ya hay una revisión en curso. Espera a que termine o detenla.",
                        "A review is already running. Wait for it to finish or stop it.",
                    ),
                )
            if self.job and self.job.state == "subiendo":
                shutil.rmtree(self.job.folder, ignore_errors=True)
            stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            folder = self.settings.out / stamp
            n = 1
            while folder.exists():
                n += 1
                folder = self.settings.out / f"{stamp}_{n}"
            folder.mkdir(parents=True)
            self.job = Job(id=folder.name, folder=folder)
            return self.job

    def current(self, job_id: str) -> Job:
        job = self.job
        if job is None or job.id != job_id:
            raise Refused(
                HTTPStatus.NOT_FOUND,
                t("Esa revisión ya no está en curso.", "That review is no longer running."),
            )
        return job

    def receive(self, job: Job, raw_path: str, size: int, read: Callable[[int], bytes]) -> None:
        if job.state != "subiendo":
            raise Refused(
                HTTPStatus.CONFLICT, t("Esta revisión ya empezó.", "This review has already started.")
            )
        if job.received + size > _MAX_BYTES:
            raise Refused(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                t("Los archivos pasan de 2 GB en total.", "The files add up to more than 2 GB."),
            )
        relative = relative_upload(raw_path)
        target = job.staging / relative if relative else None
        if target is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target = _unused(target)
        left = size
        with open(target, "wb") if target else contextlib.nullcontext() as sink:
            while left > 0:
                chunk = read(min(left, 1 << 20))
                if not chunk:
                    raise Refused(HTTPStatus.BAD_REQUEST, t("La subida se cortó.", "The upload was cut off."))
                left -= len(chunk)
                if sink is not None:
                    sink.write(chunk)
        job.received += size

    def start(self, job: Job) -> dict[str, Any]:
        with self.lock:
            if job.state != "subiendo":
                raise Refused(
                    HTTPStatus.CONFLICT, t("Esta revisión ya empezó.", "This review has already started.")
                )
            roots, notes = arrange(job.staging, job.folder / INPUT)
            if not roots:
                shutil.rmtree(job.folder, ignore_errors=True)
                self.job = None
                raise Refused(
                    HTTPStatus.BAD_REQUEST,
                    " ".join([t("No encontré ningún artículo.", "No paper found."), *notes]),
                )
            try:
                llm = self.make_llm()
            except (LLMError, ValueError) as error:
                shutil.rmtree(job.folder, ignore_errors=True)
                self.job = None
                raise Refused(HTTPStatus.BAD_REQUEST, str(error)) from error
            job.state = "en_curso"
            job.language = current()
        papers = [{"clave": r.name, "nombre": short_name(r.name, _readable(r.name))} for r in roots]
        steps = [t(*label) for _, label in self._steps()]
        job.emit("inicio", articulos=papers, etapas=steps, avisos=notes, inicio=time.time())
        threading.Thread(target=self._run, args=(job, roots, llm), daemon=True).start()
        return {"id": job.id, "articulos": papers, "avisos": notes}

    def stop(self, job: Job) -> None:
        if job.state == "en_curso" and job.loop and job.task:
            job.loop.call_soon_threadsafe(job.task.cancel)

    def _steps(self) -> list[tuple[tuple[str, str], tuple[str, str]]]:
        return [step for step in STEPS if step is not _FETCHING or self.settings.downloads]

    def _run(self, job: Job, roots: list[Path], llm: LLM) -> None:
        with speaking(job.language):
            self._review(job, roots, llm)

    def _review(self, job: Job, roots: list[Path], llm: LLM) -> None:
        chosen = self._steps()
        steps = [prefixes for prefixes, _ in chosen]
        phases = [PHASES[STEPS.index(step)] for step in chosen]
        sources = job.folder / INPUT

        def notify(name: str, stage: str) -> None:
            if name == "coleccion":
                if stage != "Listo":
                    job.emit("coleccion")
                return
            step = next((i for i, prefix in enumerate(steps) if stage.startswith(prefix)), None)
            if step is None:
                return
            claims = _CLAIMS.match(stage)
            count = int(claims.group(1) or claims.group(2)) if claims else None
            job.emit("etapa", clave=name, etapa=step, fase=phases[step], afirmaciones=count)

        def watch(name: str, kind: str, data: dict[str, object]) -> None:
            if kind == "titulo":
                title = str(data["titulo"])
                job.emit("titulo", clave=name, titulo=title, nombre=short_name(name, title))
            else:
                job.emit(kind, clave=name, **data)

        def finished(dossier: Dossier) -> None:
            view = paper_view(dossier, pages=(sources / dossier.folder).is_dir())
            job.emit("articulo", datos=view.model_dump(mode="json"), marcas=[mark(c) for c in dossier.claims])

        def meter() -> None:
            last: dict[str, float] = {}
            while not job.closed:
                calls = list(llm.calls)
                costs: dict[str, float] = {}
                for c in calls:
                    costs[c.paper] = costs.get(c.paper, 0.0) + c.cost
                costs = {k: round(v, 4) for k, v in costs.items()}
                if costs != last:
                    job.emit("coste", total=round(sum(costs.values()), 4), articulos=costs)
                    last = costs
                with job.cond:
                    job.cond.wait(timeout=1.0)

        async def everything() -> Outcome:
            for root in roots:
                job.emit("etapa", clave=root.name, etapa=0, fase=PHASES[0], afirmaciones=None)
            loaded = await asyncio.to_thread(load_all, roots)
            if loaded and llm.recorded is None and llm.provider is not ProviderName.LOCAL:
                papers = [describe(item.folder) for item in loaded.values()]
                guess = estimate(llm.provider, papers, self.settings.parallel, history(self.settings.out))
                job.emit(
                    "estimacion",
                    coste=round(guess.cost, 4),
                    segundos=round(guess.seconds, 1),
                    ajustada=guess.calibrated,
                )
            fetcher = Fetcher(self.settings.downloads) if self.settings.downloads else None
            return await review(
                roots,
                llm,
                notify,
                parallel=self.settings.parallel,
                fetcher=fetcher,
                finished=finished,
                loaded=loaded,
                watch=watch,
            )

        loop = asyncio.new_event_loop()
        job.loop = loop
        threading.Thread(target=meter, daemon=True).start()
        try:
            job.task = loop.create_task(everything())
            outcome = loop.run_until_complete(job.task)
            write(outcome, llm, job.folder)
            job.emit("fin")
            job.close("lista")
        except asyncio.CancelledError:
            shutil.rmtree(job.folder, ignore_errors=True)
            job.emit("detenida")
            job.close("detenida")
        except Exception as error:
            job.emit(
                "error",
                mensaje=t(
                    f"La revisión falló: {type(error).__name__}: {error}",
                    f"The review failed: {type(error).__name__}: {error}",
                ),
            )
            job.close("fallida")
            if not is_review(job.folder):
                shutil.rmtree(job.folder, ignore_errors=True)
        finally:
            loop.close()

    def page(self, review_id: str, paper: str, file: str, number: int) -> bytes:
        sources = (self.review_folder(review_id) / INPUT).resolve()
        path = (sources / paper / file).resolve()
        if not path.is_relative_to(sources) or path.suffix.lower() != ".pdf" or not path.is_file():
            raise Refused(HTTPStatus.NOT_FOUND, t("No tengo ese PDF.", "That PDF is not here."))
        return render_page(path, path.stat().st_mtime, number)


def _readable(folder: str) -> str:
    return re.sub(r"^\d+_", "", folder).replace("_", " ").strip() or folder


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    answered = False

    def log_message(self, format: str, *args: Any) -> None:
        pass

    @property
    def app(self) -> App:
        return cast("Server", self.server).app

    def _allowed_host(self) -> bool:
        port = cast("Server", self.server).server_port
        return self.headers.get("Host", "") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def end_headers(self) -> None:
        self.answered = True
        super().end_headers()

    def _send(self, status: int, body: bytes, kind: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        headers = {
            "Content-Type": kind,
            "Content-Length": str(len(body)),
            "Cache-Control": "no-cache",
            "X-Content-Type-Options": "nosniff",
            **(extra or {}),
        }
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data: object, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _language(self) -> Lang:
        """The page's choice, sent with each request or kept in a cookie, then the one given to basis,
        then the browser's."""
        return (
            parse(self.headers.get("X-Basis-Idioma"))
            or parse(self._cookie(LANG_COOKIE))
            or configured()
            or from_header(self.headers.get("Accept-Language"))
            or default()
        )

    def _cookie(self, name: str) -> str | None:
        for part in (self.headers.get("Cookie") or "").split(";"):
            key, _, value = part.strip().partition("=")
            if key == name:
                return value.strip().strip('"')
        return None

    def _page(self, name: str, **values: str) -> bytes:
        html = (
            (STATIC / name)
            .read_text(encoding="utf-8")
            .replace('<html lang="es">', f'<html lang="{current().value}">')
        )
        for key, value in values.items():
            html = html.replace("{{" + key + "}}", value)
        return html.encode()

    def _handle(self, routes: Callable[[list[str], dict[str, list[str]]], None]) -> None:
        url = urlsplit(self.path)
        parts = [unquote(p) for p in url.path.split("/") if p]
        self.answered = False
        with speaking(self._language()):
            try:
                if not self._allowed_host():
                    raise Refused(HTTPStatus.FORBIDDEN, t("Host no permitido.", "Host not allowed."))
                routes(parts, parse_qs(url.query))
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Refused as error:
                self._fail(parts, error.status, str(error))
            except Exception:
                traceback.print_exc()
                self._fail(
                    parts,
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    t(
                        "Algo falló dentro de basis. Vuelve a intentarlo.",
                        "Something failed inside basis. Try again.",
                    ),
                )

    def _fail(self, parts: list[str], status: HTTPStatus, message: str) -> None:
        self.close_connection = True
        if self.answered:
            return
        with contextlib.suppress(OSError):
            if parts[:1] == ["api"]:
                self._json({"error": message}, status)
            else:
                self._send(status, message.encode(), "text/plain; charset=utf-8")

    def do_GET(self) -> None:
        self._handle(self._get)

    def do_POST(self) -> None:
        self._handle(self._post)

    def do_PUT(self) -> None:
        self._handle(self._post)

    def _get(self, parts: list[str], query: dict[str, list[str]]) -> None:
        if not parts:
            html = self._page("index.html", token=self.app.token)
            self._send(200, html, "text/html; charset=utf-8", {"Content-Security-Policy": _CSP})
        elif parts[0] == "static":
            self._static(parts[1:])
        elif parts[0] == "revision" and 2 <= len(parts) <= 4:
            self._screen(parts[1:])
        elif parts == ["api", "estado"]:
            self._json(self.app.status())
        elif parts == ["api", "local"]:
            self._json(self.app.local())
        elif parts == ["api", "biblioteca"]:
            self._json(self.app.library())
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "eventos":
            self._events(self.app.current(parts[2]))
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "pagina":
            try:
                number = int(query.get("p", ["0"])[0])
            except ValueError as error:
                raise Refused(HTTPStatus.BAD_REQUEST, t("Página no válida.", "Invalid page.")) from error
            image = self.app.page(
                parts[2], query.get("articulo", [""])[0], query.get("archivo", [""])[0], number
            )
            self._send(200, image, "image/png", {"Cache-Control": "max-age=3600"})
        else:
            raise Refused(HTTPStatus.NOT_FOUND, t("No existe.", "Not found."))

    def _post(self, parts: list[str], query: dict[str, list[str]]) -> None:
        if self.headers.get("X-Basis") != self.app.token:
            raise Refused(
                HTTPStatus.FORBIDDEN,
                t(
                    "Esta página es de una sesión anterior de basis. Recárgala.",
                    "This page belongs to an earlier basis session. Reload it.",
                ),
            )
        length = self.headers.get("Content-Length") or "0"
        if not length.isdigit():
            raise Refused(HTTPStatus.BAD_REQUEST, t("Petición no válida.", "Invalid request."))
        size = int(length)
        if (
            self.command == "POST"
            and parts[:1] == ["api"]
            and parts[1:] in (["clave"], ["proveedor"], ["local"])
        ):
            if not 0 < size <= _BODY:
                raise Refused(HTTPStatus.BAD_REQUEST, t("Petición no válida.", "Invalid request."))
            try:
                body = json.loads(self.rfile.read(size))
            except ValueError as error:
                raise Refused(HTTPStatus.BAD_REQUEST, t("Petición no válida.", "Invalid request.")) from error
            if not isinstance(body, dict):
                raise Refused(HTTPStatus.BAD_REQUEST, t("Petición no válida.", "Invalid request."))
            fields = cast("dict[str, object]", body)
            if parts[1] == "clave":
                self._json(
                    self.app.use_key(fields.get("clave"), fields.get("proveedor"), fields.get("recordar"))
                )
            elif parts[1] == "proveedor":
                self._json(self.app.choose(fields.get("proveedor")))
            else:
                self._json(self.app.use_local(fields.get("modelo"), fields.get("recordar")))
            return
        if (
            self.command == "PUT"
            and len(parts) == 4
            and parts[:2] == ["api", "revisiones"]
            and parts[3] == "archivos"
        ):
            job = self.app.current(parts[2])
            self.app.receive(job, query.get("ruta", [""])[0], size, self.rfile.read)
            self._json({"ok": True})
            return
        if size:
            self.rfile.read(size)
        if parts == ["api", "revisiones"]:
            self._json({"id": self.app.create().id})
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "iniciar":
            self._json(self.app.start(self.app.current(parts[2])))
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "detener":
            self.app.stop(self.app.current(parts[2]))
            self._json({"ok": True})
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "adoptar":
            self._json(self.app.adopt(self.app.current(parts[2])))
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "mostrar":
            self._json(self.app.show(parts[2]))
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "abrir":
            self._json(self.app.open_in(parts[2], query.get("ruta", [""])[0]))
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "papelera":
            self._json(self.app.trash(parts[2]))
        elif len(parts) == 4 and parts[:2] == ["api", "revisiones"] and parts[3] == "recuperar":
            self._json(self.app.restore(parts[2]))
        elif parts == ["api", "carpeta"]:
            self._json(self.app.show(None))
        else:
            raise Refused(HTTPStatus.NOT_FOUND, t("No existe.", "Not found."))

    def _screen(self, parts: list[str]) -> None:
        """The collection, one paper, or one paper's dossier, with the review's data inside the page."""
        review_id = parts[0]
        folder = self.app.review_folder(review_id)
        if not is_review(folder):
            raise Refused(
                HTTPStatus.NOT_FOUND,
                t("Esa revisión aún no ha terminado.", "That review has not finished yet."),
            )
        try:
            data = screens(review_id, folder)
        except (OSError, ValueError) as error:
            raise Refused(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                t(
                    "Esta revisión tiene un archivo dañado y no se puede mostrar.",
                    "This review has a damaged file and cannot be shown.",
                ),
            ) from error
        papers = {p["codigo"]: p for p in data["articulos"]}
        base = f"/revision/{quote(review_id, safe='~')}"
        if len(parts) == 1 and len(papers) == 1:
            return self._redirect(f"{base}/{quote(next(iter(papers)))}")
        code = parts[1] if len(parts) > 1 else None
        if code is not None and code not in papers:
            raise Refused(
                HTTPStatus.NOT_FOUND,
                t("Ese artículo no está en la revisión.", "That paper is not in the review."),
            )
        if len(parts) == 3 and parts[2] != "dossier":
            raise Refused(HTTPStatus.NOT_FOUND, t("No existe.", "Not found."))
        if len(parts) == 3 and code is not None and papers[code]["fallido"]:
            return self._redirect(f"{base}/{quote(code)}")
        if len(parts) == 3:
            page, payload = "dossier.html", {**data["dossier"], "paper": code}
        else:
            page = "articulo.html" if code else "coleccion.html"
            payload = {k: v for k, v in data.items() if k != "dossier"} | {
                "revision": review_id,
                "articulo": code,
            }
        embedded = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
        html = self._page(page, datos=embedded)
        self._send(200, html, "text/html; charset=utf-8", {"Content-Security-Policy": _CSP})

    def _redirect(self, location: str) -> None:
        self._send(HTTPStatus.FOUND, b"", "text/plain; charset=utf-8", {"Location": location})

    def _static(self, parts: list[str]) -> None:
        path = STATIC.joinpath(*parts).resolve()
        if not parts or not path.is_relative_to(STATIC.resolve()) or not path.is_file():
            raise Refused(HTTPStatus.NOT_FOUND, t("No existe.", "Not found."))
        kind = (
            _TYPES.get(path.suffix.lower())
            or mimetypes.guess_type(path.name)[0]
            or "application/octet-stream"
        )
        if kind.startswith("text/") or kind == "application/javascript":
            kind += "; charset=utf-8"
        self._send(200, path.read_bytes(), kind)

    def _events(self, job: Job) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.close_connection = True
        last = self.headers.get("Last-Event-ID", "")
        sent = int(last) + 1 if last.isdigit() else 0
        while True:
            with job.cond:
                if sent >= len(job.events) and not job.closed:
                    job.cond.wait(timeout=15)
                batch = job.events[sent:]
                done = job.closed
            chunk = "".join(f"id: {sent + i}\ndata: {e}\n\n" for i, e in enumerate(batch)) or ": sigue\n\n"
            self.wfile.write(chunk.encode())
            self.wfile.flush()
            sent += len(batch)
            if done and sent >= len(job.events):
                return


LANG_COOKIE = "basis_idioma"
_CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'"
)


_TYPES = {
    ".js": "text/javascript",
    ".css": "text/css",
    ".html": "text/html",
    ".woff2": "font/woff2",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, app: App, port: int) -> None:
        self.app = app
        super().__init__(("127.0.0.1", port), Handler)


def serve(app: App, port: int, open_browser: bool = True, announce: Callable[[str], None] = print) -> None:
    server = None
    for candidate in range(port, port + 20):
        try:
            server = Server(app, candidate)
            break
        except OSError:
            continue
    if server is None:
        raise OSError(
            t(
                f"No encontré un puerto libre entre {port} y {port + 19}.",
                f"No free port found between {port} and {port + 19}.",
            )
        )
    url = f"http://127.0.0.1:{server.server_port}/"
    announce(url)
    if open_browser:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    finally:
        server.server_close()
