import asyncio
import hashlib
import heapq
import itertools
import json
import os
import re
import sqlite3
import threading
import time
from collections import Counter
from collections.abc import AsyncGenerator, Coroutine
from contextlib import asynccontextmanager, suppress
from dataclasses import replace
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from basis import __version__
from basis.lang import Lang, current, parse, t
from basis.llm.catalog import (
    ENV_KEYS,
    HAIKU_LONG,
    HAIKU_LONG_PROMPT,
    LOCAL_MODEL_ENV,
    models_for,
    ready,
    spec_named,
)
from basis.llm.providers import Adapter, account_problem, make_adapter, no_credit, rejected_key
from basis.llm.schema import family_schema, strict_schema
from basis.llm.types import Call, LLMError, ModelSpec, ProviderName, Raw, Request, Tier, Usage, step_name

_MAX_OUTPUT = 64_000
_ATTEMPTS = 3


def env_text(path: Path) -> str:
    """The .env text, also when an editor or PowerShell saved it with a BOM or as UTF-16."""
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", "replace")
    return data.decode("utf-8-sig", "replace")


def env_name(line: str) -> str:
    return line.partition("=")[0].strip().removeprefix("export ").strip()


def load_env_file(path: Path = Path(".env")) -> None:
    if not path.is_file():
        return
    for line in env_text(path).splitlines():
        _, sep, value = line.strip().partition("=")
        name = env_name(line)
        if sep and name and not name.startswith("#") and not os.environ.get(name):
            os.environ[name] = re.split(r"\s#", value.strip(), maxsplit=1)[0].strip().strip('"').strip("'")


def remember_key(path: Path, name: str, value: str) -> None:
    """Writes or replaces one variable in the .env file, readable only by this user."""
    lines = env_text(path).splitlines() if path.is_file() else []
    kept = [line for line in lines if env_name(line) != name]
    at = next((i for i, line in enumerate(lines) if env_name(line) == name), len(kept))
    kept.insert(min(at, len(kept)), f"{name}={value}")
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as sink:
            sink.write("\n".join(kept) + "\n")
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise


def price(spec: ModelSpec, usage: Usage) -> float:
    prompt = usage.input + usage.cache_read + usage.cache_write
    if spec.name == HAIKU_LONG.name and prompt > HAIKU_LONG_PROMPT:
        return usage.cost(HAIKU_LONG)
    return usage.cost(spec)


def _parse[T: BaseModel](request: Request[T], text: str) -> T:
    if not request.family:
        return request.schema.model_validate_json(text)
    data = json.loads(text)
    if isinstance(data, dict) and "respuesta" in data:
        data = data["respuesta"]
    return request.schema.model_validate(data)


PROVIDER_ENV = "BASIS_PROVEEDOR"


def detect_provider(preferred: str | None = None) -> ProviderName:
    preferred = preferred or os.environ.get(PROVIDER_ENV)
    if preferred:
        try:
            provider = ProviderName(preferred.strip().lower())
        except ValueError as error:
            raise LLMError(
                t(
                    f"No conozco «{preferred}». Usa anthropic, openai, gemini o local.",
                    f"Unknown provider “{preferred}”. Use anthropic, openai, gemini or local.",
                )
            ) from error
        if provider is ProviderName.LOCAL and not ready(provider):
            raise LLMError(
                t(
                    f"Pediste un modelo local, pero falta su nombre: usa --local o define {LOCAL_MODEL_ENV} "
                    "con un modelo de Ollama, por ejemplo qwen3:14b.",
                    f"You asked for a local model but did not name it: use --local or set {LOCAL_MODEL_ENV} "
                    "to an Ollama model, for example qwen3:14b.",
                )
            )
        if not ready(provider):
            raise LLMError(
                t(
                    f"Pediste {provider.value}, pero {ENV_KEYS[provider]} no está definida.",
                    f"You asked for {provider.value}, but {ENV_KEYS[provider]} is not set.",
                )
            )
        return provider
    for provider in ProviderName:
        if ready(provider):
            return provider
    names = ", ".join(ENV_KEYS.values())
    raise LLMError(
        t(
            f"No encontré ninguna clave de API. Define una de estas variables: {names}. "
            "También vale un archivo .env en la carpeta desde la que ejecutas basis (copia .env.example), "
            "o un modelo de Ollama en este equipo con --local.",
            f"No API key found. Set one of these variables: {names}. "
            "A .env file in the folder you run basis from also works (copy .env.example), "
            "or an Ollama model on this computer with --local.",
        )
    )


def _status(error: Exception) -> int | None:
    for attribute in ("status_code", "code", "status"):
        value = getattr(error, attribute, None)
        if isinstance(value, int):
            return value
    return None


def _retryable(error: Exception) -> bool:
    status = _status(error)
    if status == 429 and ("limit: 0" in str(error) or no_credit(error)):
        return False
    # 200: the provider sent an error event after the stream had started, such as overloaded_error.
    return status is None or status in (200, 408, 409, 429) or status >= 500


class _Cache:
    """The web server opens the cache in one thread and reviews in another."""

    def __init__(self, path: Path) -> None:
        self.lock = threading.Lock()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            self.db = sqlite3.connect(path, check_same_thread=False)
            self.db.execute(
                "create table if not exists replies (key text primary key, text text, model text)"
            )
        except (OSError, sqlite3.Error) as error:
            raise LLMError(
                t(
                    f"No pude abrir la caché de respuestas en {path}: {error}. Ejecuta basis desde una "
                    "carpeta en la que puedas escribir, o usa --sin-cache.",
                    f"Could not open the reply cache at {path}: {error}. Run basis from a folder you can "
                    "write to, or use --no-cache.",
                )
            ) from error

    def get(self, key: str) -> tuple[str, str] | None:
        with self.lock:
            row = self.db.execute("select text, model from replies where key = ?", (key,)).fetchone()
        return (str(row[0]), str(row[1])) if row else None

    def put(self, key: str, text: str, model: str) -> None:
        with self.lock:
            self.db.execute("insert or replace into replies values (?, ?, ?)", (key, text, model))
            self.db.commit()


class _Recorded:
    def __init__(self, replies: dict[str, tuple[str, str]]) -> None:
        self.replies = replies

    def get(self, key: str) -> tuple[str, str] | None:
        return self.replies.get(key)

    def put(self, key: str, text: str, model: str) -> None:
        pass


class _Offline:
    async def send(
        self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any], started: asyncio.Event
    ) -> Raw:
        raise LLMError(
            t(
                "Al repetir una revisión grabada no se llama a ningún modelo.",
                "Repeating a recorded review never calls a model.",
            )
        )


class _Throttle:
    """Concurrency limit that learns the provider's ceiling from rejections and climbs back below it.

    Waiting calls with a lower priority number go first; equal priorities keep their arrival order.
    """

    def __init__(self, limit: int, floor: int = 4, calm: float = 10.0) -> None:
        self.ceiling = self.limit = limit
        self.floor = min(floor, limit)
        self.calm = calm
        self.quiet_from = 0.0
        self.active = 0
        self.pushbacks: Counter[int] = Counter()
        self._waiting: list[tuple[int, int, asyncio.Future[None]]] = []
        self._arrivals = itertools.count()

    def pushback(self, status: int) -> None:
        self.pushbacks[status] += 1
        self.quiet_from = time.monotonic() + self.calm
        if self.active <= self.limit:
            self.ceiling = max(self.floor, self.active - 1)
            self.limit = max(self.floor, self.ceiling * 3 // 4)

    @asynccontextmanager
    async def slot(self, priority: int = 1) -> AsyncGenerator[None]:
        await self._acquire(priority)
        ok = False
        try:
            yield
            ok = True
        finally:
            self._release(ok)

    async def _acquire(self, priority: int) -> None:
        if self.active < self.limit and not self._waiting:
            self.active += 1
            return
        slot = asyncio.get_running_loop().create_future()
        entry = (priority, next(self._arrivals), slot)
        heapq.heappush(self._waiting, entry)
        try:
            await slot
        except asyncio.CancelledError:
            if slot.done() and not slot.cancelled():
                self.active -= 1
            else:
                with suppress(ValueError):
                    self._waiting.remove(entry)
                    heapq.heapify(self._waiting)
            self._wake()
            raise

    def _release(self, ok: bool) -> None:
        if ok and self.limit < self.ceiling and time.monotonic() >= self.quiet_from:
            self.limit += 1
        self.active -= 1
        self._wake()

    def _wake(self) -> None:
        while self._waiting and self.active < self.limit:
            _, _, slot = heapq.heappop(self._waiting)
            if not slot.done():
                self.active += 1
                slot.set_result(None)


class LLM:
    def __init__(
        self,
        provider: ProviderName,
        cache_path: Path | None = None,
        concurrency: int = 24,
        adapter: Adapter | None = None,
    ) -> None:
        self.provider = provider
        self.throttle = _Throttle(1 if provider is ProviderName.LOCAL else concurrency)
        self.adapter = adapter or make_adapter(provider, self.throttle.pushback)
        self.models = models_for(provider)
        self.calls: list[Call] = []
        self.origin = time.perf_counter()
        self.cache: _Cache | _Recorded | None = _Cache(cache_path) if cache_path else None
        self.notes: list[str] = []
        self.replies: dict[str, tuple[str, str]] = {}
        self.failed: dict[str, str] = {}
        self.recorded: dict[str, Any] | None = None
        self.recorded_language: Lang | None = None
        self._failures: dict[str, str] = {}

    @classmethod
    def replaying(cls, path: Path) -> "LLM":
        """An LLM that answers only from a recording, so the run needs no key and no network."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            provider = ProviderName(data["proveedor"])
            llm = cls(provider, adapter=_Offline())
            for tier, name in data["modelos"].items():
                llm.models[Tier(tier)] = spec_named(provider, name)
            replies = {key: (reply["texto"], reply["modelo"]) for key, reply in data["respuestas"].items()}
            failures = {str(key): str(message) for key, message in data["fallos"].items()}
            original = dict(data["original"])
            language = parse(data.get("idioma", Lang.ES.value))
        except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
            raise LLMError(
                t(
                    f"No pude leer las respuestas grabadas en {path}.",
                    f"Could not read the recorded replies in {path}.",
                )
            ) from error
        llm.cache = _Recorded(replies)
        llm.recorded = original
        llm.recorded_language = language or Lang.ES
        llm._failures = failures
        return llm

    def save_replies(self, path: Path, original: dict[str, Any], extra: dict[str, Any] | None = None) -> None:
        """Every reply this run used, and every call that failed, so anyone can repeat the run exactly."""
        data = (extra or {}) | {
            "basis": __version__,
            "proveedor": self.provider.value,
            "idioma": (self.recorded_language or current()).value,
            "modelos": {tier.value: spec.name for tier, spec in self.models.items()},
            "original": self.recorded or original,
            "respuestas": {key: {"modelo": m, "texto": t} for key, (t, m) in sorted(self.replies.items())},
            "fallos": dict(sorted(self.failed.items())),
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def spec(self, tier: Tier) -> ModelSpec:
        return self.models[tier]

    def _key(self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any]) -> str:
        digest = hashlib.sha256()
        key = [spec.provider, spec.name, spec.effort, request.system, schema]
        digest.update(json.dumps(key, ensure_ascii=False, sort_keys=True).encode())
        for part in [*request.shared, "\x00", *request.prompt]:
            if isinstance(part, str):
                digest.update(part.encode())
            else:
                digest.update(part.label.encode() + (part.origin.encode() if part.origin else part.data))
        return digest.hexdigest()

    def _downgrade(self, spec: ModelSpec, error: Exception, wanted: Tier) -> ModelSpec | None:
        """The next model down when this one is out of reach with this key. A refusal (403) counts only when
        it names the model; otherwise it is about the account, the organization or the key, and every
        other model would be refused as well."""
        status = _status(error)
        quota_zero = status == 429 and "limit: 0" in str(error)
        if status == 403 and spec.name.lower() not in str(error).lower():
            return None
        if status not in (403, 404) and not quota_zero:
            return None
        tier = next((t for t, s in self.models.items() if s.name == spec.name), None)
        if tier is None:
            current = self.spec(wanted)
            return current if current.name != spec.name else None
        order = [Tier.TOP, Tier.MID, Tier.FAST]
        lower = order[order.index(tier) + 1 :]
        if not lower:
            return None
        fallback = self.models[lower[0]]
        for each, s in list(self.models.items()):
            if s.name == spec.name:
                self.models[each] = fallback
        return fallback

    def _fell_back(self, missing: list[str], used: str) -> None:
        for name in missing:
            note = t(
                f"{name} no está disponible con esta clave; se usó {used}.",
                f"{name} is not available with this key; {used} was used instead.",
            )
            if note not in self.notes:
                self.notes.append(note)

    async def ask[T: BaseModel](
        self, request: Request[T], paper: str, started: asyncio.Event | None = None
    ) -> T:
        started = started or asyncio.Event()
        spec = self.spec(request.tier)
        if request.family and spec.provider is ProviderName.LOCAL:
            # Ollama reuses a cached prompt whatever the format: a local model gets only the one it must use.
            request = replace(request, family=())
        if request.family:
            schema = family_schema(request.family, refs=spec.provider is ProviderName.ANTHROPIC)
            hint = f"Formato de respuesta: {request.schema.__name__}, dentro de «respuesta»."
            request = replace(request, prompt=[*request.prompt, hint])
        else:
            schema = strict_schema(request.schema)
        key = self._key(spec, request, schema)
        if self.cache and (hit := self.cache.get(key)):
            try:
                parsed = _parse(request, hit[0])
            except ValueError:
                parsed = None
            if parsed is not None:
                started.set()
                self.replies[key] = hit
                self.calls.append(Call(request.task, paper, hit[1], Usage(), 0.0, 0.0, True))
                return parsed
        if self.recorded is not None:
            if key in self._failures:
                self.failed[key] = self._failures[key]
            step = step_name(request.task)
            raise LLMError(
                self.failed.get(key)
                or t(
                    f"La respuesta de este paso ({step}) no está grabada: la carpeta o la versión de basis "
                    "no son las de la grabación.",
                    f"The reply to this step ({step}) is not in the recording: the folder or the basis "
                    "version differ from the recorded ones.",
                )
            )

        try:
            return await self._send(spec, request, schema, paper, started)
        except LLMError as error:
            self.failed[key] = str(error)
            raise

    async def _send[T: BaseModel](
        self, spec: ModelSpec, request: Request[T], schema: dict[str, Any], paper: str, started: asyncio.Event
    ) -> T:
        queued = time.perf_counter()
        total = Usage()
        cost = 0.0
        last_error: Exception | None = None
        async with self.throttle.slot(request.priority):
            clock = time.perf_counter()
            waited, start = clock - queued, clock - self.origin
            missing: list[str] = []
            try:
                attempt = downgrades = 0
                while attempt < _ATTEMPTS:
                    attempt += 1
                    try:
                        raw: Raw = await self.adapter.send(spec, request, schema, started)
                    except LLMError:
                        raise
                    except Exception as error:
                        if rejected_key(error):
                            raise LLMError(
                                t(
                                    f"La clave de {spec.provider.value} fue rechazada ({_status(error)}).",
                                    f"The {spec.provider.value} key was rejected ({_status(error)}).",
                                )
                            ) from error
                        if downgrades < len(Tier) and (
                            fallback := self._downgrade(spec, error, request.tier)
                        ):
                            missing.append(spec.name)
                            spec, attempt, downgrades = fallback, attempt - 1, downgrades + 1
                            continue
                        if problem := account_problem(spec.provider, error):
                            raise LLMError(problem) from error
                        if _retryable(error) and attempt < _ATTEMPTS:
                            last_error = error
                            await asyncio.sleep(2.0 * attempt)
                            continue
                        raise LLMError(f"{spec.name}: {type(error).__name__}: {str(error)[:300]}") from error
                    total = Usage(
                        total.input + raw.usage.input,
                        total.cache_read + raw.usage.cache_read,
                        total.cache_write + raw.usage.cache_write,
                        total.output + raw.usage.output,
                        total.reasoning + raw.usage.reasoning,
                    )
                    cost += price(spec, raw.usage)
                    if raw.refused:
                        last_error = LLMError(
                            t(f"{spec.name} se negó a responder.", f"{spec.name} refused to answer.")
                        )
                        break
                    if raw.truncated:
                        request = replace(request, max_tokens=min(request.max_tokens * 2, _MAX_OUTPUT))
                        last_error = LLMError(
                            t(
                                f"{spec.name} agotó el límite de salida.",
                                f"{spec.name} ran out of output tokens.",
                            )
                        )
                        continue
                    try:
                        parsed = _parse(request, raw.text)
                    except ValueError as error:
                        last_error = error
                        continue
                    seconds = time.perf_counter() - clock
                    self.calls.append(
                        Call(request.task, paper, raw.model, total, cost, seconds, False, waited, start)
                    )
                    saved = self._key(spec, request, schema)
                    self.replies[saved] = (raw.text, raw.model)
                    if self.cache:
                        self.cache.put(saved, raw.text, raw.model)
                    self._fell_back(missing, spec.name)
                    return parsed
                step = step_name(request.task)
                raise LLMError(
                    t(
                        f"Sin respuesta válida del modelo en este paso ({step}): {last_error}",
                        f"No valid reply from the model at this step ({step}): {last_error}",
                    )
                )
            except LLMError:
                if total != Usage():
                    seconds = time.perf_counter() - clock
                    self.calls.append(
                        Call(request.task, paper, spec.name, total, cost, seconds, False, waited, start)
                    )
                raise

    async def _safe[T: BaseModel](
        self, request: Request[T], paper: str, started: asyncio.Event | None = None
    ) -> T | LLMError:
        try:
            return await self.ask(request, paper, started)
        except LLMError as error:
            return error

    def staggered[T: BaseModel](
        self, requests: list[Request[T]], paper: str, warm: bool = False
    ) -> list[Coroutine[Any, Any, T | LLMError]]:
        """The first request writes the shared cache; the rest start once it is streaming.

        With a warm cache there is nothing to wait for, so every request starts at once.
        """
        if warm:
            return [self._safe(r, paper) for r in requests]
        started = asyncio.Event()

        async def first() -> T | LLMError:
            try:
                return await self._safe(requests[0], paper, started)
            finally:
                started.set()

        async def later(request: Request[T]) -> T | LLMError:
            with suppress(TimeoutError):
                await asyncio.wait_for(started.wait(), timeout=180)
            return await self._safe(request, paper)

        return [first(), *(later(r) for r in requests[1:])] if requests else []
