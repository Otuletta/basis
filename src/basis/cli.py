import asyncio
import os
import shlex
import shutil
import signal
import tempfile
import threading
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.live import Live
from rich.markup import escape
from rich.table import Table

from basis.audit import audit
from basis.estimate import describe, estimate, history
from basis.ingest.archives import hidden
from basis.ingest.cited import Fetcher, file_size, recorded_resources
from basis.ingest.folder import Entry, written_by_basis
from basis.lang import LANG_ENV, Lang, current, parse, t
from basis.llm.catalog import LOCAL_MODEL_ENV
from basis.llm.client import LLM, detect_provider, load_env_file
from basis.llm.types import LLMError, ProviderName, Tier, step_name
from basis.render.common import Recorded, duration, money
from basis.review.dossier import Dossier
from basis.runner import COLLECTION, RECORDING, discover, left_at_root, load_all, review, write
from basis.sources import CitedResource
from basis.web.view import INPUT

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help=t(
        "basis: revisa artículos científicos y ancla cada hallazgo a su fuente.",
        "basis: reviews scientific papers and anchors every finding to its source.",
    ),
)
console = Console()
# rdata warns about every R class it cannot convert; those lines would break the live progress board.
warnings.filterwarnings("ignore", module="rdata")
# Shared by every working folder: a replay or an audit finds the files a review downloaded wherever it runs.
_DOWNLOADS = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "basis" / "descargas"
_ENGLISH = current() is Lang.EN
if not _ENGLISH:
    from typer import rich_utils

    rich_utils.ARGUMENTS_PANEL_TITLE = "Argumentos"
    rich_utils.OPTIONS_PANEL_TITLE = "Opciones"
    rich_utils.COMMANDS_PANEL_TITLE = "Comandos"
    rich_utils.DEFAULT_STRING = "[por defecto: {}]"
    rich_utils.REQUIRED_LONG_STRING = "[obligatorio]"
    rich_utils.RICH_HELP = "Escribe [blue]'{command_path} {help_option}'[/] para ver la ayuda."
    rich_utils.ABORTED_TEXT = "Cancelado."


def _stopped(number: int, _: object) -> None:
    raise SystemExit(128 + number)


@app.callback()
def main() -> None:
    """Revisión de evidencia con citas verificables. · Evidence review with verifiable quotes."""
    # Being closed or killed must end like Ctrl+C, so the temporary folders are deleted on the way out.
    if threading.current_thread() is threading.main_thread():
        for name in ("SIGTERM", "SIGHUP"):
            if (number := getattr(signal, name, None)) is not None:
                signal.signal(number, _stopped)


def _command(spanish: str, english: str, help_es: str, help_en: str) -> Callable[[Any], Any]:
    """Each command answers to its Spanish and its English name; help lists the one in the user's language."""

    def register(function: Any) -> Any:
        text = t(help_es, help_en)
        app.command(spanish, help=text, hidden=_ENGLISH)(function)
        app.command(english, help=text, hidden=not _ENGLISH)(function)
        return function

    return register


def _count(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _downloaded(n: int) -> str:
    if n == 1:
        return t("1 archivo descargado", "1 downloaded file")
    return t(f"{n} archivos descargados", f"{n} downloaded files")


def _unchecked(files: int, quotes: int = 0) -> str:
    """How many downloaded files, and quotes from them, were left unchecked, with the verb agreeing."""
    single = files == 1 and not quotes
    what = _downloaded(files)
    if quotes:
        what += t(
            f" y {_count(quotes, 'cita')} de {'él' if files == 1 else 'ellos'}",
            f" and {_count(quotes, 'quote')} from {'it' if files == 1 else 'them'}",
        )
    return t(
        f"{what} {'quedó' if single else 'quedaron'} sin comprobar",
        f"{what} {'was' if single else 'were'} not checked",
    )


def _local(model: str | None) -> str | None:
    if not model:
        return None
    os.environ[LOCAL_MODEL_ENV] = model.strip()
    return ProviderName.LOCAL.value


def _language(value: str | None) -> None:
    """--idioma wins over BASIS_IDIOMA, which wins over the system language."""
    if value is None:
        return
    chosen = parse(value)
    if chosen is None:
        console.print(
            t(
                f"[red]No conozco el idioma «{value}». Usa es o en.[/]",
                f"[red]Unknown language “{value}”. Use es or en.[/]",
            )
        )
        raise typer.Exit(2)
    os.environ[LANG_ENV] = chosen.value


def _replay_folder(salida: Path) -> Path:
    return salida.parent / f"{salida.resolve().name}-{t('repeticion', 'replay')}"


def _same_folder(a: Path, b: Path) -> bool:
    """Also when the two differ only in letter case, which macOS and Windows take for the same folder."""
    try:
        return a.samefile(b)
    except OSError:
        return a.resolve() == b.resolve()


def _writable(folder: Path) -> None:
    """Checked before anything is read or billed, so that the dossiers are not lost at the end."""
    try:
        if folder.exists() and not folder.is_dir():
            raise NotADirectoryError(t("es un archivo, no una carpeta", "it is a file, not a folder"))
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".basis-"):
            pass
    except OSError as error:
        console.print(
            t(
                f"[red]No puedo escribir los dossiers en {folder}:[/] {error.strerror or error}. "
                "Elige otra carpeta con --salida.",
                f"[red]Cannot write the dossiers to {folder}:[/] {error.strerror or error}. "
                "Choose another folder with --out.",
            )
        )
        raise typer.Exit(2) from error


_LANGUAGES = {Lang.ES: ("español", "Spanish"), Lang.EN: ("inglés", "English")}


def _board(status: dict[str, str]) -> Table:
    table = Table(box=None, show_header=False, padding=(0, 2))
    shown = {
        "Listo": t("Listo", "Done"),
        "Incompleta": t("Incompleta", "Incomplete"),
        "Con incidencias": t("Con incidencias", "With issues"),
    }
    marks = {"Listo": "[green]✓[/]", "Incompleta": "[yellow]✗[/]", "Con incidencias": "[yellow]![/]"}
    for name, stage in status.items():
        mark = marks.get(stage, "[cyan]•[/]")
        label = step_name(name).capitalize() if name == COLLECTION else name
        table.add_row(mark, label, f"[dim]{shown.get(stage, stage)}[/]")
    return table


_LANGUAGE_HELP = t(
    "Idioma de la revisión y de los mensajes: es o en. Por defecto, BASIS_IDIOMA o el idioma del sistema.",
    "Language of the review and the messages: es or en. Defaults to BASIS_IDIOMA or the system language.",
)
_PROVIDER_HELP = t(
    "anthropic, openai, gemini o local. Por defecto, el de la primera clave encontrada.",
    "anthropic, openai, gemini or local. Defaults to the first key found.",
)
_LOCAL_HELP = t(
    "Usa un modelo de Ollama en este equipo, sin clave ni coste (ej.: qwen3:14b).",
    "Use an Ollama model on this computer, with no key and no cost (e.g. qwen3:14b).",
)


def _keep_pdfs(folders: list[Path], out: Path) -> None:
    """A copy of each paper's PDFs next to its review, as the web app keeps, so its pages can be shown."""
    out = out.resolve()
    for folder in folders:
        for pdf in sorted(folder.rglob("*")):
            inside = pdf.relative_to(folder)
            if pdf.suffix.lower() != ".pdf" or hidden(inside.parts) or out in pdf.resolve().parents:
                continue
            if written_by_basis(pdf, folder):
                continue
            if pdf.is_file():
                target = out / INPUT / folder.name / inside
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(pdf, target)


@_command(
    "revisar",
    "review",
    "Revisa una carpeta y escribe un dossier por artículo y el resumen de la colección.",
    "Reviews a folder and writes one dossier per paper plus the collection summary.",
)
def revisar(
    carpeta: Annotated[
        Path,
        typer.Argument(
            help=t(
                "Un PDF, la carpeta de un artículo o una carpeta con varios.",
                "A PDF, a paper's folder or a folder holding several.",
            )
        ),
    ],
    salida: Annotated[
        Path,
        typer.Option(
            "--salida", "--out", "-o", help=t("Dónde escribir los dossiers.", "Where to write the dossiers.")
        ),
    ] = Path("revisiones"),
    proveedor: Annotated[str | None, typer.Option("--proveedor", "--provider", help=_PROVIDER_HELP)] = None,
    local: Annotated[str | None, typer.Option("--local", help=_LOCAL_HELP)] = None,
    paralelo: Annotated[
        int,
        typer.Option(
            "--paralelo", "--parallel", help=t("Artículos revisados a la vez.", "Papers reviewed at once.")
        ),
    ] = 5,
    sin_cache: Annotated[
        bool,
        typer.Option(
            "--sin-cache", "--no-cache", help=t("Ignora las respuestas guardadas.", "Ignore saved replies.")
        ),
    ] = False,
    sin_descargas: Annotated[
        bool,
        typer.Option(
            "--sin-descargas",
            "--no-downloads",
            help=t(
                "No descarga los datos, el código ni los suplementos que cita cada artículo.",
                "Do not download the data, code or supplements each paper cites.",
            ),
        ),
    ] = False,
    repetir: Annotated[
        Path | None,
        typer.Option(
            "--repetir",
            "--replay",
            help=t(
                "Repite exacta una revisión grabada (su carpeta o su respuestas.json), sin clave ni coste.",
                "Repeat a recorded review exactly (its folder or its respuestas.json), "
                "with no key and no cost.",
            ),
        ),
    ] = None,
    idioma: Annotated[str | None, typer.Option("--idioma", "--language", help=_LANGUAGE_HELP)] = None,
) -> None:
    load_env_file(Path(".env"))
    _language(idioma)
    proveedor = _local(local) or proveedor
    fetcher = None if sin_descargas else Fetcher(_DOWNLOADS)
    recording = None if repetir is None else repetir / RECORDING if repetir.is_dir() else repetir
    if recording is not None and _same_folder(salida, recording.parent):
        elsewhere = shlex.quote(str(_replay_folder(salida)))
        console.print(
            t(
                f"[red]La repetición escribiría en {salida}, la carpeta de la grabación, y la "
                f"sobrescribiría. Elige otra carpeta de salida, por ejemplo: --salida {elsewhere}[/]",
                f"[red]The replay would write to {salida}, the recording's own folder, and overwrite it. "
                f"Choose another output folder, for example: --out {elsewhere}[/]",
            )
        )
        raise typer.Exit(2)
    _writable(salida)
    try:
        folders = discover(carpeta)
        if left := left_at_root(carpeta, folders):
            names = ", ".join(p.name for p in left)
            console.print(
                t(
                    f"[yellow]Cada artículo está en su carpeta; no reviso lo suelto en la raíz:[/] {names}",
                    f"[yellow]Each paper has its own folder; loose files at the root are skipped:[/] {names}",
                )
            )
        if recording is not None:
            llm = LLM.replaying(recording)
            fetcher = Fetcher(_DOWNLOADS, recorded=recorded_resources(recording))
        else:
            cache = None if sin_cache else Path(".cache/basis/llm.sqlite")
            llm = LLM(detect_provider(proveedor), cache_path=cache)
    except (FileNotFoundError, LLMError) as error:
        console.print(f"[red]{error}[/]")
        raise typer.Exit(2) from error
    if llm.recorded_language is not None:
        if llm.recorded_language is not current():
            spanish, english = _LANGUAGES[llm.recorded_language]
            console.print(
                t(
                    f"[yellow]Una repetición conserva el idioma de su grabación:[/] los dossiers y los "
                    f"mensajes que siguen salen en {spanish}.",
                    f"[yellow]A replay keeps the language of its recording:[/] the dossiers and the "
                    f"messages below come out in {english}.",
                )
            )
        os.environ[LANG_ENV] = llm.recorded_language.value

    models = ", ".join(sorted({llm.spec(tier).name for tier in Tier}))
    setup = f"{llm.provider.value} ({models})"
    if llm.recorded is not None:
        setup = t(
            f"repitiendo la grabación de {repetir} · {setup} · sin llamar a ningún modelo",
            f"repeating the recording in {repetir} · {setup} · without calling any model",
        )
    console.print(f"[bold]basis[/] · {_count(len(folders), t('artículo', 'paper'))} · {setup}")
    loaded = load_all(folders)
    if llm.recorded is None and llm.provider is ProviderName.LOCAL:
        console.print(
            t(
                "Estimado: sin coste. Con un modelo local, el tiempo depende de tu equipo.",
                "Estimate: no cost. With a local model, the time depends on your computer.",
            )
        )
    elif llm.recorded is None and loaded:
        papers = [describe(item.folder) for item in loaded.values()]
        guess = estimate(llm.provider, papers, paralelo, history(salida))
        mine = (
            t(" (ajustado con tus revisiones anteriores)", " (adjusted with your earlier reviews)")
            if guess.calibrated
            else ""
        )
        console.print(
            t(
                f"Estimado: ≈ ${guess.cost:.2f} y ≈ {duration(guess.seconds)}{mine}",
                f"Estimate: ≈ ${guess.cost:.2f} and ≈ {duration(guess.seconds)}{mine}",
            )
        )
    status = {f.name: t("En cola", "Queued") for f in folders}

    with Live(_board(status), console=console, refresh_per_second=8, transient=False) as live:

        def notify(name: str, stage: str) -> None:
            status[name] = stage
            live.update(_board(status))

        outcome = asyncio.run(
            review(folders, llm, notify, parallel=max(1, paralelo), fetcher=fetcher, loaded=loaded)
        )

    command = t("revisar", "review")
    replay = (
        f"uv run basis {command} {shlex.quote(str(carpeta))} "
        f"--{t('repetir', 'replay')} {shlex.quote(str(salida))} "
        f"--{t('salida', 'out')} {shlex.quote(str(_replay_folder(salida)))}"
        if llm.recorded is None and llm.replies
        else None
    )
    write(outcome, llm, salida)
    try:
        _keep_pdfs(folders, salida)
    except OSError as error:
        console.print(
            t(
                f"[yellow]No pude guardar los PDF junto a la revisión:[/] {error}. "
                "basis abrir no podrá mostrar sus páginas.",
                f"[yellow]Could not keep the PDFs with the review:[/] {error}. "
                "basis open will not be able to show their pages.",
            )
        )
    cost = sum(c.cost for c in llm.calls)
    failed = {d.folder for d in outcome.dossiers if d.errors and not d.claims}
    if llm.recorded is not None:
        calls, spent = t("respuestas grabadas", "recorded replies"), t("sin coste", "no cost")
    else:
        calls, spent = t("llamadas", "calls"), t(f"coste {money(cost)}", f"cost {money(cost)}")
    console.print(
        t(
            f"\n[green]Hecho[/] en {duration(outcome.seconds)} · {spent} · {len(llm.calls)} {calls}",
            f"\n[green]Done[/] in {duration(outcome.seconds)} · {spent} · {len(llm.calls)} {calls}",
        )
    )
    fetched = [
        f
        for d in outcome.dossiers
        for r in d.cited
        for f in r.files
        if f.path not in outcome.lost.get(d.folder, [])
    ]
    if fetched:
        size = file_size(sum(f.size for f in fetched))
        console.print(
            t(
                f"Obtenido de lo que citan los artículos: {_count(len(fetched), 'archivo')}, {size}.",
                f"Fetched from what the papers cite: {_count(len(fetched), 'file')}, {size}.",
            )
        )
    for dossier in outcome.dossiers:
        if dossier.folder in failed:
            console.print(
                t(
                    f"[yellow]Revisión incompleta:[/] {dossier.folder}. {dossier.errors[0]}",
                    f"[yellow]Incomplete review:[/] {dossier.folder}. {dossier.errors[0]}",
                )
            )
        elif dossier.folder in outcome.lost:
            console.print(
                t(
                    f"[yellow]Repetición inexacta:[/] {dossier.folder}. {dossier.errors[0]}",
                    f"[yellow]Inexact replay:[/] {dossier.folder}. {dossier.errors[0]}",
                )
            )
        elif dossier.errors:
            console.print(
                t(
                    f"[yellow]Revisión con incidencias:[/] {dossier.folder}. {dossier.errors[0]} "
                    "(todas en el apartado Incidencias del dossier)",
                    f"[yellow]Review with issues:[/] {dossier.folder}. {dossier.errors[0]} "
                    "(all of them under Issues in the dossier)",
                )
            )
    if outcome.collection.errors:
        console.print(
            t(
                "[yellow]Resumen de la colección incompleto[/] (ver Incidencias en coleccion.md)",
                "[yellow]Incomplete collection summary[/] (see Issues in coleccion.md)",
            )
        )
    recorded = None if llm.recorded is None else Recorded.read(llm.recorded)
    if recorded is not None and recorded.cost is not None and recorded.seconds is not None:
        spent, took = money(recorded.cost), duration(recorded.seconds)
        console.print(
            t(
                f"La revisión grabada costó {spent} y tardó {took}.",
                f"The recorded review cost {spent} and took {took}.",
            )
        )
    console.print(
        t(
            f"Dossiers en [bold]{salida}[/]: dossier.md y dossier.json por artículo, y coleccion.md.",
            f"Dossiers in [bold]{salida}[/]: dossier.md and dossier.json per paper, plus coleccion.md.",
        )
    )
    check = f"{shlex.quote(str(carpeta))} -o {shlex.quote(str(salida))}"
    console.print(
        t(
            f"[dim]Para comprobar cada cita en sus archivos: {escape(f'uv run basis auditar {check}')}[/]",
            f"[dim]To check every quote against its files: {escape(f'uv run basis audit {check}')}[/]",
        ),
        soft_wrap=True,
    )
    if replay:
        console.print(
            t(
                f"[dim]Para repetirla exacta, sin clave ni coste: {escape(replay)}[/]",
                f"[dim]To repeat it exactly, with no key and no cost: {escape(replay)}[/]",
            ),
            soft_wrap=True,
        )
    if failed or outcome.lost:
        raise typer.Exit(1)


@_command(
    "abrir",
    "open",
    "Abre basis en el navegador: sueltas tus artículos y lees la revisión a medida que se escribe.",
    "Opens basis in the browser: drop your papers and read the review as it is written.",
)
def abrir(
    salida: Annotated[
        Path,
        typer.Option(
            "--salida",
            "--out",
            "-o",
            help=t(
                "Dónde guardar las revisiones y buscar las anteriores.",
                "Where to save the reviews and look for earlier ones.",
            ),
        ),
    ] = Path("revisiones"),
    proveedor: Annotated[str | None, typer.Option("--proveedor", "--provider", help=_PROVIDER_HELP)] = None,
    local: Annotated[str | None, typer.Option("--local", help=_LOCAL_HELP)] = None,
    paralelo: Annotated[
        int,
        typer.Option(
            "--paralelo", "--parallel", help=t("Artículos revisados a la vez.", "Papers reviewed at once.")
        ),
    ] = 5,
    puerto: Annotated[
        int,
        typer.Option(
            "--puerto",
            "--port",
            help=t(
                "Puerto local; si está ocupado, usa el siguiente libre.",
                "Local port; if it is taken, the next free one is used.",
            ),
        ),
    ] = 8765,
    sin_cache: Annotated[
        bool,
        typer.Option(
            "--sin-cache", "--no-cache", help=t("Ignora las respuestas guardadas.", "Ignore saved replies.")
        ),
    ] = False,
    sin_descargas: Annotated[
        bool,
        typer.Option(
            "--sin-descargas",
            "--no-downloads",
            help=t(
                "No descarga los datos, el código ni los suplementos citados.",
                "Do not download the cited data, code or supplements.",
            ),
        ),
    ] = False,
    sin_navegador: Annotated[
        bool,
        typer.Option(
            "--sin-navegador",
            "--no-browser",
            help=t(
                "No abre el navegador; solo muestra la dirección.",
                "Do not open the browser; only show the address.",
            ),
        ),
    ] = False,
    idioma: Annotated[str | None, typer.Option("--idioma", "--language", help=_LANGUAGE_HELP)] = None,
) -> None:
    from basis.web.server import App, Settings, serve

    load_env_file(Path(".env"))
    _language(idioma)
    proveedor = _local(local) or proveedor
    settings = Settings(
        out=salida,
        provider=proveedor,
        parallel=max(1, paralelo),
        downloads=None if sin_descargas else _DOWNLOADS,
        cache=None if sin_cache else Path(".cache/basis/llm.sqlite"),
    )
    try:
        web = App(settings)
    except OSError as error:
        console.print(
            t(
                f"[red]No puedo usar {salida} para guardar las revisiones:[/] {error.strerror or error}.",
                f"[red]Cannot use {salida} to save the reviews:[/] {error.strerror or error}.",
            )
        )
        raise typer.Exit(2) from error
    provider, problem = web.provider()
    if problem:
        console.print(
            t(
                "[yellow]Aún no hay ninguna clave de API.[/] Pégala en la página que se abre.",
                "[yellow]There is no API key yet.[/] Paste it in the page that opens.",
            )
        )

    def announce(url: str) -> None:
        model = f" ({os.environ.get(LOCAL_MODEL_ENV)})" if provider == ProviderName.LOCAL.value else ""
        who = f" · {provider}{model}" if provider else ""
        console.print(
            t(
                f"[bold]basis[/] está abierto en [bold]{url}[/]{who} · Ctrl+C para cerrar",
                f"[bold]basis[/] is open at [bold]{url}[/]{who} · Ctrl+C to close",
            )
        )

    try:
        serve(web, puerto, open_browser=not sin_navegador, announce=announce)
    except KeyboardInterrupt:
        console.print(t("\nCerrado.", "\nClosed."))
    except OSError as error:
        console.print(f"[red]{error}[/]")
        raise typer.Exit(2) from error


async def _restored(cited: list[CitedResource]) -> tuple[list[Entry], list[str]]:
    """The downloaded files the review used, fetched again, and those that could not be."""
    if not any(r.files for r in cited):
        return [], []
    async with Fetcher(_DOWNLOADS) as fetcher:
        _, entries, missing = await fetcher.restore(cited)
    return entries, [f.path for f in missing]


@_command(
    "auditar",
    "audit",
    "Comprueba, sin llamar a ningún modelo, que cada cita está tal cual en sus archivos sin cambios.",
    "Checks, without calling any model, that every quote is verbatim in its files and the files "
    "are unchanged.",
)
def auditar(
    carpeta: Annotated[
        Path, typer.Argument(help=t("La misma carpeta que revisaste.", "The same folder you reviewed."))
    ],
    salida: Annotated[
        Path,
        typer.Option(
            "--salida", "--out", "-o", help=t("Dónde están los dossiers.", "Where the dossiers are.")
        ),
    ] = Path("revisiones"),
    idioma: Annotated[str | None, typer.Option("--idioma", "--language", help=_LANGUAGE_HELP)] = None,
) -> None:
    load_env_file(Path(".env"))
    _language(idioma)
    try:
        folders = discover(carpeta)
    except FileNotFoundError as error:
        console.print(f"[red]{error}[/]")
        raise typer.Exit(2) from error
    citations = files = problems = unchecked = unchecked_citations = 0
    quote, file, problem_word = t("cita", "quote"), t("archivo", "file"), t("problema", "problem")
    for root in folders:
        path = salida / root.name / "dossier.json"
        if not path.is_file():
            console.print(
                t(
                    f"[yellow]•[/] {root.name}: no encontré su dossier en {salida}",
                    f"[yellow]•[/] {root.name}: its dossier was not found in {salida}",
                )
            )
            problems += 1
            continue
        try:
            dossier = Dossier.model_validate_json(path.read_text(encoding="utf-8"))
        except ValueError:
            console.print(
                t(
                    f"[red]✗[/] {root.name}: su dossier en {salida} no se puede leer",
                    f"[red]✗[/] {root.name}: its dossier in {salida} cannot be read",
                )
            )
            problems += 1
            continue
        result = audit(root, dossier, *asyncio.run(_restored(dossier.cited)))
        citations += result.citations
        files += result.files
        problems += len(result.problems)
        unchecked += len(result.unchecked)
        unchecked_citations += result.unchecked_citations
        mark = "[red]✗[/]" if not result.ok else "[yellow]•[/]" if result.unchecked else "[green]✓[/]"
        counted = f"{_count(result.citations, quote)}, {_count(result.files, file)}"
        console.print(f"{mark} {root.name}: {counted}")
        for problem in result.problems:
            console.print(f"    [red]{problem}[/]")
        if result.unchecked:
            names = ", ".join(result.unchecked[:3]) + ("…" if len(result.unchecked) > 3 else "")
            console.print(
                t(
                    f"    [yellow]Sin comprobar, al no poder descargarse de nuevo tal cual: "
                    f"{_downloaded(len(result.unchecked))} ({names})[/]",
                    f"    [yellow]Not checked, as they could not be downloaded again unchanged: "
                    f"{_downloaded(len(result.unchecked))} ({names})[/]",
                )
            )
    if problems:
        checked = t(
            f"{_count(citations, quote)} y {_count(files, file)}",
            f"{_count(citations, quote)} and {_count(files, file)}",
        )
        console.print(
            t(
                f"\n[red]{_count(problems, problem_word)}[/] en {checked}.",
                f"\n[red]{_count(problems, problem_word)}[/] in {checked}.",
            )
            + (f" {_unchecked(unchecked)}." if unchecked else "")
        )
        raise typer.Exit(1)
    if unchecked:
        checked = t(
            f"{_count(citations, quote)} y {_count(files, file)}",
            f"{_count(citations, quote)} and {_count(files, file)}",
        )
        left = _unchecked(unchecked, unchecked_citations)
        console.print(
            t(
                f"\n[yellow]Todo lo comprobado coincide[/] ({checked}), pero {left}, al no poder descargarse "
                "de nuevo tal cual. Revisa la conexión a internet y repite la auditoría.",
                f"\n[yellow]Everything checked matches[/] ({checked}), but {left}, as they could not be "
                "downloaded again unchanged. Check the internet connection and run the audit again.",
            )
        )
        raise typer.Exit(1)
    console.print(
        t(
            f"\n[green]Todo coincide:[/] {_count(citations, quote)} tal cual en sus fuentes "
            f"y {_count(files, file)} sin cambios desde la revisión.",
            f"\n[green]Everything matches:[/] {_count(citations, quote)} verbatim in their sources "
            f"and {_count(files, file)} unchanged since the review.",
        )
    )
