import asyncio
import atexit
import contextlib
import json
import platform
import re
import shutil
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from basis import __version__
from basis.estimate import Paper, describe
from basis.ingest.archives import archive_suffix, hidden
from basis.ingest.cited import Fetcher
from basis.ingest.folder import (
    MAIN_SUFFIXES,
    FolderProblem,
    Loaded,
    document_stem,
    extend_folder,
    load_folder,
    loose_papers,
    paper_text,
    supporting_name,
    written_by_basis,
)
from basis.lang import current, speaking, t
from basis.llm.client import LLM
from basis.llm.types import Tier, reason
from basis.render.common import Recorded
from basis.render.markdown import collection_markdown, dossier_markdown
from basis.review.collection import Collection, build_collection
from basis.review.dossier import Dossier, provisional
from basis.review.pipeline import PaperReview, run_stats
from basis.sources import PaperFolder

Notify = Callable[[str, str], None]
Watch = Callable[[str, str, dict[str, object]], None]
_GENERIC = re.compile(
    r"(?:supp|suppl|supplements?|supplementary|si|esm|appendix|appendices|extended|additional|online|fig|figs"
    r"|figures?|tables?|data|datasets?|code|scripts|src|source|materials?|information|info|files|raw"
    r"|processed|results|outputs?|docs?|documentation|images|img|media|assets|analysis|notebooks|methods)"
)
_NEUTRAL = re.compile(r"and|[0-9]+|papers?|pdfs?|manuscripts?|articles?|main|preprints?")
_LEGIBLE_PAGE = 200
RECORDING = "respuestas.json"
COLLECTION = "coleccion"


@dataclass
class Outcome:
    dossiers: list[Dossier]
    collection: Collection
    seconds: float
    started: str
    papers: dict[str, Paper] = field(default_factory=dict[str, Paper])
    lost: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Per paper, the files its recorded review used that a replay could not get back."""


def _reviewable(path: Path) -> bool:
    return path.suffix.lower() in MAIN_SUFFIXES or archive_suffix(path.name) is not None


def _words(folder: Path) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9]+", folder.name.lower()) if w]


def _generic_name(folder: Path) -> bool:
    """A name that says nothing about which paper is inside: "1", "2019", "paper", "pdf", "supplementary"."""
    return all(_GENERIC.fullmatch(w) or _NEUTRAL.fullmatch(w) for w in _words(folder))


def _material(folder: Path, files: list[Path]) -> bool:
    """Folders named with words like "supplementary", "figures" or "data" belong to a paper; so do those named
    only with a number or a word like "paper", unless they hold a main document, as numbered papers do."""
    if not _generic_name(folder):
        return False
    return any(_GENERIC.fullmatch(w) for w in _words(folder)) or not any(
        (f.suffix.lower() in MAIN_SUFFIXES or paper_text(f)) and not supporting_name(f.stem) for f in files
    )


def left_at_root(target: Path, folders: list[Path]) -> list[Path]:
    """Documents at the root of a collection whose papers are in subfolders: no review takes them in."""
    target = target.resolve()
    if not target.is_dir() or not folders or any(f.parent != target for f in folders):
        return []
    return sorted(
        p
        for p in target.iterdir()
        if p.is_file() and _reviewable(p) and not hidden([p.name]) and not written_by_basis(p)
    )


def _inputs(folder: Path, target: Path) -> list[Path]:
    return [
        f
        for f in folder.rglob("*")
        if f.is_file() and not hidden(f.relative_to(target).parts) and not written_by_basis(f, target)
    ]


def _alone(document: Path) -> Path:
    """A loose document gets a folder of its own, so nothing lying next to it is taken for its material."""
    home = Path(tempfile.mkdtemp(prefix="basis-"))
    atexit.register(shutil.rmtree, home, ignore_errors=True)
    folder = home / document_stem(document)
    folder.mkdir()
    shutil.copy2(document, folder / document.name)
    return folder


def discover(target: Path) -> list[Path]:
    """The target itself if it holds a paper, otherwise each subfolder that holds one; a single document is
    reviewed on its own, and so is each of several loose documents that are clearly separate papers."""
    target = target.resolve()
    if target.is_file():
        if _reviewable(target):
            return [_alone(target)]
        raise FileNotFoundError(
            t(
                f"{target.name} no es un artículo que basis sepa leer (PDF, Word, LaTeX o HTML).",
                f"{target.name} is not a paper basis can read (PDF, Word, LaTeX or HTML).",
            )
        )
    if not target.is_dir():
        raise FileNotFoundError(t(f"No existe la carpeta {target}", f"The folder {target} does not exist"))
    top = [p for p in target.iterdir() if p.is_file() and not hidden([p.name]) and not written_by_basis(p)]
    folders = {
        p: _inputs(p, target)
        for p in sorted(target.iterdir(), key=lambda p: p.name)
        if p.is_dir() and not hidden([p.name])
    }
    inner = [p for p, files in folders.items() if files]
    if (
        not top
        and len(inner) == 1
        and not any(f.parent == inner[0] and _reviewable(f) for f in folders[inner[0]])
    ):
        with contextlib.suppress(FileNotFoundError):
            found = discover(inner[0])
            if len(found) > 1:
                return found
    holding = [p for p, files in folders.items() if any(_reviewable(f) for f in files)]
    papers = [p for p in holding if not _material(p, folders[p])]
    if any(_reviewable(p) for p in top):
        described = [
            p
            for p in papers
            if any(f.parent == p and f.stem.lower() == "readme" for f in folders[p])
            and any(f.parent == p and _reviewable(f) for f in folders[p])
        ]
        if len(described) >= 2:
            return papers
        separate = [] if holding else loose_papers(top)
        return [_alone(p) for p in separate] if separate else [target]
    rest = [p for p, files in folders.items() if files and p not in papers]
    if (
        len(papers) == 1
        and all(_material(p, folders[p]) for p in rest)
        and (top or rest or _generic_name(papers[0]))
    ):
        return [target]
    if papers:
        return papers
    if any(paper_text(p) for p in top) or holding:
        return [target]
    raise FileNotFoundError(
        t(
            f"No encontré ningún artículo (PDF, Word, LaTeX o HTML) dentro de {target}",
            f"No paper (PDF, Word, LaTeX or HTML) found in {target}",
        )
    )


def unreadable(folder: PaperFolder) -> str | None:
    """Why the main document cannot be reviewed, if it cannot: nothing to quote means nothing to review."""
    paper = folder.document("A")
    if paper is None:
        return t(
            "No encontré el documento principal del artículo (PDF, Word, LaTeX o HTML).",
            "The paper's main document (PDF, Word, LaTeX or HTML) was not found.",
        )
    if not paper.path.lower().endswith(".pdf"):
        if sum(len(b.text) for b in paper.blocks) < _LEGIBLE_PAGE:
            name = Path(paper.path).name
            return t(f"{name} está vacío o casi no tiene texto.", f"{name} is empty or has almost no text.")
        return None
    legible = sum(p.chars >= _LEGIBLE_PAGE for p in paper.pages)
    if legible == 0 or (len(paper.pages) >= 3 and legible < len(paper.pages) / 3):
        name = Path(paper.path).name
        return t(
            f"{name} casi no tiene texto legible ({legible} de {len(paper.pages)} páginas): "
            "parece un escaneo sin capa de texto. basis no revisa lo que no puede citar; "
            "pasa el documento por un OCR y vuelve a ejecutar.",
            f"{name} has almost no readable text ({legible} of {len(paper.pages)} pages): "
            "it looks like a scan without a text layer. basis does not review what it cannot quote; "
            "run the document through OCR and try again.",
        )
    return None


def _empty(root: Path, error: Exception, llm: LLM) -> Dossier:
    return provisional(
        paper_id=root.name,
        folder=root.name,
        title=root.name,
        summary=t(
            "No fue posible leer esta carpeta, así que no hay revisión de contenido.",
            "This folder could not be read, so there is no review of its content.",
        ),
        rationale=t(
            "La carpeta no pudo procesarse; la recomendación es provisional y de baja confianza.",
            "The folder could not be processed; the recommendation is provisional and low-confidence.",
        ),
        errors=[str(error) if isinstance(error, FolderProblem) else reason(error)],
        run=run_stats(llm, root.name, 0.0),
    )


def load_all(folders: list[Path]) -> dict[Path, Loaded]:
    """Every folder read up front, side by side, so its size is known before any model is called; the ones
    that fail are read again, and reported, by the review itself."""

    language = current()

    def read(root: Path) -> Loaded | None:
        with speaking(language):
            try:
                return load_folder(root)
            except Exception:
                return None

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(folders)))) as pool:
        loaded = dict(zip(folders, pool.map(read, folders), strict=True))
    return {root: item for root, item in loaded.items() if item is not None}


async def with_cited(loaded: Loaded, fetcher: Fetcher) -> tuple[Loaded, list[str]]:
    """The folder plus what its paper cites outside it, as far as the sources and the limits allow, and the
    files that a recorded review used but could not be got back."""
    cited, files = await fetcher.collect(loaded.folder)
    got = {rel for _, rel in files}
    lost = [f.path for r in cited for f in r.files if f.path not in got]
    extended = await asyncio.to_thread(extend_folder, loaded, files, cited) if cited else loaded
    return extended, lost


def _lost(paths: list[str]) -> str:
    names = ", ".join(Path(p).name for p in paths[:3]) + ("…" if len(paths) > 3 else "")
    return t(
        f"No pude recuperar {len(paths)} de los archivos que usó la revisión grabada ({names}), así que esta "
        "repetición no puede ser exacta. Revisa la conexión a internet y vuelve a ejecutarla.",
        f"Could not get back {len(paths)} of the files the recorded review used ({names}), so this replay "
        "cannot be exact. Check the internet connection and run it again.",
    )


async def _one(
    root: Path,
    llm: LLM,
    gate: asyncio.Semaphore,
    notify: Notify,
    fetcher: Fetcher | None,
    ready: dict[Path, Loaded],
    papers: dict[str, Paper],
    lost: dict[str, list[str]],
    watch: Watch | None = None,
) -> Dossier:
    async with gate:
        name = root.name
        notes: list[str] = []
        loaded: Loaded | None = None
        try:
            notify(name, t("Leyendo la carpeta", "Reading the folder"))
            loaded = ready.pop(root, None) or await asyncio.to_thread(load_folder, root)
            if problem := unreadable(loaded.folder):
                raise FolderProblem(problem)
            papers[name] = describe(loaded.folder)
            if fetcher is not None:
                notify(name, t("Buscando datos y código citados", "Fetching cited data and code"))
                try:
                    loaded, missing = await with_cited(loaded, fetcher)
                except Exception as error:
                    notes.append(
                        t(
                            f"No se pudo obtener lo que cita el artículo: {reason(error)}",
                            f"Could not fetch what the paper cites: {reason(error)}",
                        )
                    )
                else:
                    if missing:
                        lost[name] = missing
                        notes.append(_lost(missing))
            seen = partial(watch, name) if watch else None
            dossier = await PaperReview(loaded, llm, lambda stage: notify(name, stage), seen).run()
        except Exception as error:
            dossier = _empty(root, error, llm)
        finally:
            if loaded is not None:
                loaded.close()
        dossier.errors[:0] = notes
        failed = dossier.errors and not dossier.claims
        notify(name, "Incompleta" if failed else "Con incidencias" if dossier.errors else "Listo")
        return dossier


async def review(
    folders: list[Path],
    llm: LLM,
    notify: Notify,
    parallel: int = 5,
    fetcher: Fetcher | None = None,
    finished: Callable[[Dossier], None] | None = None,
    loaded: dict[Path, Loaded] | None = None,
    watch: Watch | None = None,
) -> Outcome:
    started = datetime.now(UTC).isoformat(timespec="seconds")
    clock = time.perf_counter()
    gate = asyncio.Semaphore(parallel)
    ready = dict(loaded or {})
    papers: dict[str, Paper] = {}
    lost: dict[str, list[str]] = {}

    async def one(root: Path) -> Dossier:
        dossier = await _one(root, llm, gate, notify, fetcher, ready, papers, lost, watch)
        if finished is not None:
            finished(dossier)
        return dossier

    try:
        async with contextlib.AsyncExitStack() as stack:
            if fetcher is not None:
                await stack.enter_async_context(fetcher)
            dossiers = list(await asyncio.gather(*(one(root) for root in folders)))
    finally:
        for left in ready.values():
            left.close()
    notify(COLLECTION, t("Resumen de la colección", "Collection summary"))
    collection = await build_collection(dossiers, llm)
    notify(COLLECTION, "Listo")
    seconds = time.perf_counter() - clock
    return Outcome(dossiers, collection, seconds, started, papers, lost)


def _paper_row(dossier: Dossier, outcome: Outcome, llm: LLM) -> dict[str, object]:
    row: dict[str, object] = {
        "carpeta": dossier.folder,
        "coste_usd": dossier.run.cost_usd,
        "segundos": dossier.run.seconds,
        "completa": bool(dossier.claims),
    }
    if paper := outcome.papers.get(dossier.folder):
        mine = [c for c in llm.calls if c.paper == dossier.paper_id]
        row |= {
            "caracteres": paper.chars,
            "con_datos": paper.data,
            "sin_cache": bool(mine) and not any(c.local_cache for c in mine) and llm.recorded is None,
        }
    return row


def _receipt(outcome: Outcome, llm: LLM) -> dict[str, object]:
    calls = llm.calls
    return {
        "basis": __version__,
        "python": platform.python_version(),
        "inicio_utc": outcome.started,
        "segundos": round(outcome.seconds, 1),
        "proveedor": llm.provider.value,
        "repite_una_grabacion": llm.recorded is not None,
        **({"grabacion": llm.recorded} if llm.recorded is not None else {}),
        "modelos": {tier.value: llm.spec(tier).name for tier in Tier},
        "coste_usd": round(sum(c.cost for c in calls), 4),
        "llamadas": len(calls),
        "avisos_de_limite": {str(k): v for k, v in sorted(llm.throttle.pushbacks.items())},
        "tokens": {
            "entrada": sum(c.usage.input for c in calls),
            "escritura_cache": sum(c.usage.cache_write for c in calls),
            "lectura_cache": sum(c.usage.cache_read for c in calls),
            "salida": sum(c.usage.output for c in calls),
            "razonamiento": sum(c.usage.reasoning for c in calls),
        },
        "articulos": [_paper_row(d, outcome, llm) for d in outcome.dossiers],
        "notas": llm.notes,
        "detalle": [
            {
                "tarea": c.task,
                "articulo": c.paper,
                "modelo": c.model,
                "entrada": c.usage.input,
                "escritura_cache": c.usage.cache_write,
                "lectura_cache": c.usage.cache_read,
                "salida": c.usage.output,
                "coste_usd": round(c.cost, 5),
                "segundos": round(c.seconds, 2),
                "espera": round(c.waited, 2),
                "inicio": round(c.start, 2),
                "cache_local": c.local_cache,
            }
            for c in calls
        ],
    }


def write(outcome: Outcome, llm: LLM, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    recorded = None if llm.recorded is None else Recorded.read(llm.recorded)
    for d in outcome.dossiers:
        folder = out / d.folder
        folder.mkdir(exist_ok=True)
        (folder / "dossier.md").write_text(dossier_markdown(d, recorded), encoding="utf-8")
        (folder / "dossier.json").write_text(d.model_dump_json(indent=2), encoding="utf-8")
    total = sum(c.cost for c in llm.calls)
    summary = collection_markdown(outcome.collection, total, recorded)
    (out / "coleccion.md").write_text(summary, encoding="utf-8")
    (out / "coleccion.json").write_text(outcome.collection.model_dump_json(indent=2), encoding="utf-8")
    receipt = _receipt(outcome, llm)
    (out / "ejecucion.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    if llm.replies:
        original = {
            "inicio_utc": outcome.started,
            "segundos": receipt["segundos"],
            "coste_usd": receipt["coste_usd"],
            "articulos": {
                d.folder: {"coste_usd": d.run.cost_usd, "segundos": d.run.seconds} for d in outcome.dossiers
            },
        }
        resources = {d.paper_id: [r.model_dump(mode="json") for r in d.cited] for d in outcome.dossiers}
        llm.save_replies(out / RECORDING, original, {"recursos": resources})
