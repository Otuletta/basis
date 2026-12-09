import asyncio
import base64
import hashlib
import json
import os
import re
from collections.abc import Callable
from typing import Any, Protocol

from basis.lang import t
from basis.llm.catalog import CATALOG, ENV_KEYS, local_url
from basis.llm.types import Image, LLMError, ModelSpec, Part, ProviderName, Raw, Request, Tier, Usage

_TIMEOUT = 600.0
_PUSHBACK = frozenset({429, 503, 529})


def _ignore(_: int) -> None:
    return None


class QuotaExhausted(Exception):
    """A quota of zero for this model: retrying cannot help, so the SDK must not wait for it."""

    status_code = 429


def _watch(
    pushback: Callable[[int], None], quota_zero: bool = False
) -> dict[str, list[Callable[[Any], Any]]]:
    async def observe(response: Any) -> None:
        if response.status_code == 429:
            body = (await response.aread()).decode(errors="replace")
            if quota_zero and "limit: 0" in body:
                raise QuotaExhausted(body[:500])
            if "insufficient_quota" in body:
                response.headers["x-should-retry"] = "false"
                return
        if response.status_code in _PUSHBACK:
            pushback(response.status_code)

    return {"response": [observe]}


class Adapter(Protocol):
    async def send(
        self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any], started: asyncio.Event
    ) -> Raw: ...


def _prefix_key(request: Request[Any]) -> str:
    digest = hashlib.sha256(request.system.encode())
    for part in request.shared:
        digest.update(part.encode() if isinstance(part, str) else part.data)
    return digest.hexdigest()[:32]


class AnthropicAdapter:
    def __init__(self, pushback: Callable[[int], None] = _ignore) -> None:
        import anthropic

        self.client = anthropic.AsyncAnthropic(
            api_key=os.environ[ENV_KEYS[ProviderName.ANTHROPIC]],
            max_retries=6,
            timeout=_TIMEOUT,
            http_client=anthropic.DefaultAsyncHttpxClient(event_hooks=_watch(pushback)),
        )

    @staticmethod
    def _content(parts: list[Part], cache_last: bool) -> list[dict[str, Any]]:
        blocks: list[dict[str, Any]] = []
        for part in parts:
            if isinstance(part, Image):
                blocks.append({"type": "text", "text": part.label})
                data = base64.b64encode(part.data).decode()
                source = {"type": "base64", "media_type": part.media_type, "data": data}
                blocks.append({"type": "image", "source": source})
            else:
                blocks.append({"type": "text", "text": part})
        if cache_last and blocks:
            blocks[-1]["cache_control"] = {"type": "ephemeral"}
        return blocks

    async def send(
        self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any], started: asyncio.Event
    ) -> Raw:
        system: list[dict[str, Any]] = [{"type": "text", "text": request.system}]
        if not request.shared:
            system[0]["cache_control"] = {"type": "ephemeral"}
        content = self._content(request.shared, cache_last=True) + self._content(request.prompt, False)
        async with self.client.messages.stream(
            model=spec.name,
            max_tokens=request.max_tokens,
            system=system,  # pyright: ignore[reportArgumentType]
            messages=[{"role": "user", "content": content}],  # pyright: ignore[reportArgumentType]
            output_config={"effort": spec.effort, "format": {"type": "json_schema", "schema": schema}},  # pyright: ignore[reportArgumentType]
        ) as stream:
            async for event in stream:
                started.set()
                if request.progress and event.type == "text":
                    request.progress(event.snapshot)
            message = await stream.get_final_message()
        started.set()
        text = "".join(block.text for block in message.content if block.type == "text")
        usage = message.usage
        reasoning = 0
        details = getattr(usage, "output_tokens_details", None)
        if details is not None:
            reasoning = int(getattr(details, "thinking_tokens", 0) or 0)
        return Raw(
            text=text,
            usage=Usage(
                input=usage.input_tokens,
                cache_read=usage.cache_read_input_tokens or 0,
                cache_write=usage.cache_creation_input_tokens or 0,
                output=usage.output_tokens,
                reasoning=reasoning,
            ),
            model=message.model,
            truncated=message.stop_reason == "max_tokens",
            refused=message.stop_reason == "refusal",
        )


class OpenAIAdapter:
    def __init__(self, pushback: Callable[[int], None] = _ignore) -> None:
        import openai

        self.client = openai.AsyncOpenAI(
            api_key=os.environ[ENV_KEYS[ProviderName.OPENAI]],
            max_retries=6,
            timeout=_TIMEOUT,
            http_client=openai.DefaultAsyncHttpxClient(event_hooks=_watch(pushback)),
        )

    @staticmethod
    def _content(parts: list[Part], cache_last: bool = False) -> list[dict[str, Any]]:
        blocks: list[dict[str, Any]] = []
        for part in parts:
            if isinstance(part, Image):
                blocks.append({"type": "input_text", "text": part.label})
                url = f"data:{part.media_type};base64,{base64.b64encode(part.data).decode()}"
                blocks.append({"type": "input_image", "image_url": url, "detail": "high"})
            else:
                blocks.append({"type": "input_text", "text": part})
        if cache_last and blocks:
            blocks[-1]["prompt_cache_breakpoint"] = {"mode": "explicit"}
        return blocks

    async def send(
        self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any], started: asyncio.Event
    ) -> Raw:
        # Left to itself OpenAI caches the whole prompt, which no other call repeats; the folder repeats.
        system = self._content([request.system], cache_last=not request.shared)
        content = self._content(request.shared, cache_last=True) + self._content(request.prompt)
        messages = [{"role": "developer", "content": system}, {"role": "user", "content": content}]
        stream = await self.client.responses.create(  # pyright: ignore[reportCallIssue,reportUnknownVariableType]
            model=spec.name,
            input=messages,  # pyright: ignore[reportArgumentType]
            text={"format": {"type": "json_schema", "name": "respuesta", "schema": schema, "strict": True}},
            reasoning={"effort": spec.effort},  # pyright: ignore[reportArgumentType]
            max_output_tokens=request.max_tokens,
            prompt_cache_key=_prefix_key(request),
            prompt_cache_options={"mode": "explicit"},
            store=False,
            stream=True,
        )
        final: Any = None
        text = ""
        async for event in stream:
            started.set()
            if request.progress and event.type == "response.output_text.delta":
                text += event.delta
                request.progress(text)
            if event.type in ("response.completed", "response.incomplete", "response.failed"):
                final = event.response
        started.set()
        if final is None:
            raise RuntimeError(
                t("OpenAI cerró la respuesta sin resultado", "OpenAI closed the response without a result")
            )
        if final.status == "failed":
            raise RuntimeError(
                t(f"OpenAI devolvió un error: {final.error}", f"OpenAI returned an error: {final.error}")
            )
        usage = final.usage
        cached = int(usage.input_tokens_details.cached_tokens or 0) if usage else 0
        written = int(getattr(usage.input_tokens_details, "cache_write_tokens", 0) or 0) if usage else 0
        reason = getattr(final.incomplete_details, "reason", None) if final.incomplete_details else None
        return Raw(
            text=final.output_text or "",
            usage=Usage(
                input=(usage.input_tokens - cached - written) if usage else 0,
                cache_read=cached,
                cache_write=written,
                output=usage.output_tokens if usage else 0,
                reasoning=int(usage.output_tokens_details.reasoning_tokens or 0) if usage else 0,
            ),
            model=final.model,
            truncated=reason == "max_output_tokens",
            refused=reason == "content_filter",
        )


class GeminiAdapter:
    def __init__(self, pushback: Callable[[int], None] = _ignore) -> None:
        from google import genai
        from google.genai import types

        self.types = types
        options = types.HttpOptions(
            timeout=int(_TIMEOUT * 1000),
            retry_options=types.HttpRetryOptions(attempts=6, initial_delay=2.0, max_delay=60.0),
            async_client_args={"event_hooks": _watch(pushback, quota_zero=True)},
        )
        self.client = genai.Client(api_key=os.environ[ENV_KEYS[ProviderName.GEMINI]], http_options=options)

    def _parts(self, parts: list[Part]) -> list[Any]:
        out: list[Any] = []
        for part in parts:
            if isinstance(part, Image):
                out.append(self.types.Part.from_text(text=part.label))
                out.append(self.types.Part.from_bytes(data=part.data, mime_type=part.media_type))
            else:
                out.append(self.types.Part.from_text(text=part))
        return out

    async def send(
        self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any], started: asyncio.Event
    ) -> Raw:
        types = self.types
        config = types.GenerateContentConfig(
            system_instruction=request.system,
            response_mime_type="application/json",
            response_json_schema=schema,
            thinking_config=types.ThinkingConfig(thinking_level=spec.effort.upper()),  # pyright: ignore[reportArgumentType]
            media_resolution=types.MediaResolution.MEDIA_RESOLUTION_MEDIUM,
            max_output_tokens=request.max_tokens,
        )
        contents = [types.Content(role="user", parts=self._parts(request.shared + request.prompt))]
        chunks: list[str] = []
        last: Any = None
        stream = await self.client.aio.models.generate_content_stream(
            model=spec.name, contents=contents, config=config
        )
        async for chunk in stream:
            started.set()
            if chunk.text:
                chunks.append(chunk.text)
                if request.progress:
                    request.progress("".join(chunks))
            last = chunk
        started.set()
        meta = last.usage_metadata if last is not None else None
        prompt = int(meta.prompt_token_count or 0) if meta else 0
        cached = int(meta.cached_content_token_count or 0) if meta else 0
        thoughts = int(meta.thoughts_token_count or 0) if meta else 0
        candidates = int(meta.candidates_token_count or 0) if meta else 0
        finish = None
        if last is not None and last.candidates:
            finish = str(last.candidates[0].finish_reason or "")
        return Raw(
            text="".join(chunks),
            usage=Usage(
                input=prompt - cached,
                cache_read=cached,
                output=candidates + thoughts,
                reasoning=thoughts,
            ),
            model=spec.name,
            truncated=bool(finish and "MAX_TOKENS" in finish),
            refused=bool(finish and ("SAFETY" in finish or "PROHIBITED" in finish)),
        )


_LOCAL_SECONDS = 1800.0
_TOO_LONG = re.compile(r"request \((\d+) tokens\) exceeds")
_IMAGE_TOKENS = 1000


class _LocalError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status


class _TooLong(Exception):
    def __init__(self, tokens: int) -> None:
        super().__init__(f"{tokens} tokens")
        self.tokens = tokens


def _context_limit(info: dict[str, Any]) -> int:
    found = (v for k, v in (info.get("model_info") or {}).items() if k.endswith(".context_length"))
    return int(next(found, 8192))


def _context_for(tokens: int, limit: int) -> int:
    size = 8192
    while size < tokens:
        size *= 2
    return min(size, limit)


def _unreachable() -> str:
    return t(
        f"No pude conectar con Ollama en {local_url()}. Ábrelo y vuelve a intentarlo.",
        f"Could not connect to Ollama at {local_url()}. Open it and try again.",
    )


class OllamaAdapter:
    """A model that Ollama serves on this machine. Its own API, not the OpenAI-compatible one: only there can
    basis size the context and forbid Ollama from silently cutting a long paper short."""

    def __init__(self, transport: Any = None) -> None:
        import httpx2

        self.client = httpx2.AsyncClient(
            base_url=local_url(), timeout=httpx2.Timeout(_LOCAL_SECONDS, connect=10.0), transport=transport
        )
        self.context = 0
        self.models: dict[str, tuple[int, frozenset[str]]] = {}

    async def _model(self, name: str) -> tuple[int, frozenset[str]]:
        import httpx2

        if name not in self.models:
            try:
                reply = await self.client.post("/api/show", json={"model": name})
            except httpx2.TransportError as error:
                raise LLMError(_unreachable()) from error
            if reply.status_code == 404:
                raise LLMError(
                    t(
                        f"Ollama no tiene el modelo «{name}». Descárgalo con «ollama pull {name}».",
                        f"Ollama does not have the model “{name}”. Download it with “ollama pull {name}”.",
                    )
                )
            reply.raise_for_status()
            info = reply.json()
            self.models[name] = (_context_limit(info), frozenset(info.get("capabilities") or ()))
        return self.models[name]

    @staticmethod
    def _message(parts: list[Part], vision: bool) -> dict[str, Any]:
        texts: list[str] = []
        images: list[str] = []
        for part in parts:
            if isinstance(part, Image) and vision:
                texts.append(part.label)
                images.append(base64.b64encode(part.data).decode())
            elif isinstance(part, Image):
                texts.append(f"{part.label} [imagen no disponible: este modelo solo lee texto]")
            else:
                texts.append(part)
        message: dict[str, Any] = {"role": "user", "content": "\n\n".join(texts)}
        if images:
            message["images"] = images
        return message

    async def send(
        self, spec: ModelSpec, request: Request[Any], schema: dict[str, Any], started: asyncio.Event
    ) -> Raw:
        limit, abilities = await self._model(spec.name)
        user = self._message(request.shared + request.prompt, "vision" in abilities)
        guess = (len(request.system) + len(user["content"])) // 3 + _IMAGE_TOKENS * len(
            user.get("images", ())
        )
        self.context = max(self.context, _context_for(guess + request.max_tokens, limit))
        options = {"num_ctx": self.context, "num_predict": request.max_tokens}
        body: dict[str, Any] = {
            "model": spec.name,
            "messages": [{"role": "system", "content": request.system}, user],
            "format": schema,
            "stream": True,
            "truncate": False,
            "shift": False,
            "options": options,
        }
        if "thinking" in abilities:
            body["think"] = True
        try:
            return await self._chat(spec, body, request, started)
        except _TooLong as error:
            needed = error.tokens + request.max_tokens
            if needed > limit:
                raise LLMError(
                    t(
                        f"{spec.name} admite {limit} tokens y esta parte de la revisión necesita {needed}. "
                        "Usa un modelo local con más contexto.",
                        f"{spec.name} accepts {limit} tokens and this part of the review needs {needed}. "
                        "Use a local model with more context.",
                    )
                ) from error
            self.context = max(self.context, _context_for(needed, limit))
            options["num_ctx"] = self.context
            return await self._chat(spec, body, request, started)

    async def _chat(
        self, spec: ModelSpec, body: dict[str, Any], request: Request[Any], started: asyncio.Event
    ) -> Raw:
        import httpx2

        text = ""
        last: dict[str, Any] = {}
        try:
            async with self.client.stream("POST", "/api/chat", json=body) as response:
                if response.status_code != 200:
                    raw = (await response.aread()).decode(errors="replace")
                    try:
                        problem = str(json.loads(raw).get("error") or raw)
                    except ValueError:
                        problem = raw
                    if response.status_code == 400 and (found := _TOO_LONG.search(problem)):
                        raise _TooLong(int(found.group(1)))
                    if "more system memory" in problem:
                        context = body["options"]["num_ctx"]
                        raise LLMError(
                            t(
                                f"Tu equipo no tiene memoria suficiente para {spec.name} con "
                                f"{context} tokens de contexto. Prueba un modelo más pequeño.",
                                f"Your computer does not have enough memory for {spec.name} with "
                                f"{context} tokens of context. Try a smaller model.",
                            )
                        )
                    raise _LocalError(response.status_code, problem[:300])
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    chunk = json.loads(line)
                    if chunk.get("error"):
                        raise _LocalError(500, str(chunk["error"])[:300])
                    started.set()
                    piece = (chunk.get("message") or {}).get("content") or ""
                    if piece:
                        text += piece
                        if request.progress:
                            request.progress(text)
                    last = chunk
        except httpx2.ConnectError as error:
            raise LLMError(_unreachable()) from error
        started.set()
        return Raw(
            text=text,
            usage=Usage(
                input=int(last.get("prompt_eval_count") or 0), output=int(last.get("eval_count") or 0)
            ),
            model=spec.name,
            truncated=last.get("done_reason") == "length",
        )


def local_models(transport: Any = None) -> list[dict[str, Any]]:
    """The models Ollama has on this machine that can write text, with how much text each one takes in."""
    import httpx2

    found: list[dict[str, Any]] = []
    try:
        with httpx2.Client(base_url=local_url(), timeout=_CHECK_SECONDS, transport=transport) as client:
            for tag in client.get("/api/tags").raise_for_status().json().get("models") or []:
                name = str(tag.get("name") or tag.get("model") or "")
                info = client.post("/api/show", json={"model": name}).raise_for_status().json()
                abilities = info.get("capabilities") or []
                if name and "completion" in abilities:
                    found.append(
                        {
                            "nombre": name,
                            "contexto": _context_limit(info),
                            "imagenes": "vision" in abilities,
                            "bytes": int(tag.get("size") or 0),
                        }
                    )
    except (httpx2.HTTPError, ValueError, AttributeError) as error:
        raise LLMError(
            t(
                f"No encontré Ollama en {local_url()}. "
                "Ábrelo (se instala desde ollama.com) y vuelve a intentarlo.",
                f"Could not find Ollama at {local_url()}. "
                "Open it (install it from ollama.com) and try again.",
            )
        ) from error
    return sorted(found, key=lambda m: str(m["nombre"]))


def make_adapter(provider: ProviderName, pushback: Callable[[int], None] = _ignore) -> Adapter:
    if provider is ProviderName.ANTHROPIC:
        return AnthropicAdapter(pushback)
    if provider is ProviderName.OPENAI:
        return OpenAIAdapter(pushback)
    if provider is ProviderName.LOCAL:
        return OllamaAdapter()
    return GeminiAdapter(pushback)


_CHECK_SECONDS = 15.0
_BAD_KEY = ("api key not valid", "api_key_invalid", "api key expired")
_CHECK_NAMES = {
    ProviderName.ANTHROPIC: "Anthropic",
    ProviderName.OPENAI: "OpenAI",
    ProviderName.GEMINI: "Google (Gemini)",
}


def _status_of(error: Exception) -> int | None:
    for attribute in ("status_code", "code", "status"):
        value = getattr(error, attribute, None)
        if isinstance(value, int):
            return value
    return None


def no_credit(error: Exception) -> bool:
    """OpenAI's code for an account without credit; its SDK keeps the code out of the message."""
    return "insufficient_quota" in f"{error} {getattr(error, 'body', '')}"


def rejected_key(error: Exception) -> bool:
    """The provider does not take the key at all: a 401, or Gemini's 400 for a key that is not valid."""
    status, text = _status_of(error), str(error).lower()
    return status == 401 or (status == 400 and any(sign in text for sign in _BAD_KEY))


def _detail(error: Exception) -> str:
    """The provider's own explanation, without the status line and the JSON around it."""
    body = getattr(error, "body", None)
    inner = body.get("error", body) if isinstance(body, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    message = inner.get("message") if isinstance(inner, dict) else getattr(error, "message", None)  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    return " ".join(str(message or error).split())[:240].rstrip(" .") + "."


def account_problem(provider: ProviderName, error: Exception) -> str | None:
    """What the account lacks when that, not the request, is why a call failed."""
    name = _CHECK_NAMES.get(provider)
    if name is None:
        return None
    text, status = str(error).lower(), _status_of(error)
    if status == 400 and "credit balance" in text:
        return t(
            f"Tu cuenta de {name} no tiene saldo. Recárgala en la consola de {name} y vuelve a intentarlo.",
            f"Your {name} account has no balance. Top it up in the {name} console and try again.",
        )
    if status == 429 and no_credit(error):
        return t(
            f"Tu cuenta de {name} no tiene saldo ni cuota. Añade crédito y vuelve a intentarlo.",
            f"Your {name} account has no balance or quota. Add credit and try again.",
        )
    if status == 429 and "limit: 0" in text:
        return t(
            f"Tu clave de {name} no tiene cuota para los modelos que usa basis: las claves gratuitas no "
            "alcanzan. Activa la facturación del proyecto en Google AI Studio y vuelve a intentarlo.",
            f"Your {name} key has no quota for the models basis uses: free keys are not "
            "enough. Enable billing for the project in Google AI Studio and try again.",
        )
    if status == 403 and not any(spec.name.lower() in text for spec in CATALOG[provider].values()):
        detail = _detail(error)
        return t(
            f"{name} no deja usar tu cuenta o tu clave (403): {detail} Revisa los permisos de la clave y el "
            f"estado de la cuenta en la consola de {name}.",
            f"{name} refuses your account or key (403): {detail} Check the key's permissions and the "
            f"account's status in the {name} console.",
        )
    return None


def _probe(provider: ProviderName, key: str) -> None:
    """One output token from the model that decides whether basis can run with this account: the only way
    to learn that it has no credit, or that a free key cannot use that model. It costs a tiny fraction of a
    cent."""
    models = CATALOG[provider]
    if provider is ProviderName.ANTHROPIC:
        import anthropic

        anthropic.Anthropic(api_key=key, max_retries=0, timeout=_CHECK_SECONDS).messages.create(
            model=models[Tier.FAST].name, max_tokens=1, messages=[{"role": "user", "content": "ok"}]
        )
    elif provider is ProviderName.OPENAI:
        import openai

        spec = models[Tier.FAST]
        openai.OpenAI(api_key=key, max_retries=0, timeout=_CHECK_SECONDS).responses.create(
            model=spec.name,
            input="ok",
            max_output_tokens=16,
            reasoning={"effort": spec.effort},  # pyright: ignore[reportArgumentType]
            store=False,
        )
    else:
        from google import genai
        from google.genai import types

        options = types.HttpOptions(timeout=int(_CHECK_SECONDS * 1000))
        config = types.GenerateContentConfig(
            max_output_tokens=1, thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW)
        )
        client = genai.Client(api_key=key, http_options=options)
        client.models.generate_content(model=models[Tier.TOP].name, contents="ok", config=config)


def check_key(provider: ProviderName, key: str) -> str | None:
    """Why this key cannot run basis, or None if it can: the provider must accept it (listing models is
    free) and the account must have credit. Only a reply that says so rejects the key; any other failure of
    that last check is left for the review to report."""
    try:
        if provider is ProviderName.ANTHROPIC:
            import anthropic

            anthropic.Anthropic(api_key=key, max_retries=0, timeout=_CHECK_SECONDS).models.list(limit=1)
        elif provider is ProviderName.OPENAI:
            import openai

            openai.OpenAI(api_key=key, max_retries=0, timeout=_CHECK_SECONDS).models.list()
        else:
            from google import genai
            from google.genai import types

            options = types.HttpOptions(timeout=int(_CHECK_SECONDS * 1000))
            client = genai.Client(api_key=key, http_options=options)
            next(iter(client.models.list(config={"page_size": 1})), None)
    except Exception as error:
        name = _CHECK_NAMES[provider]
        status = _status_of(error)
        if status == 429:
            return None
        if status in (400, 401, 403):
            return t(
                f"{name} rechazó la clave. Cópiala de nuevo, entera, desde tu cuenta.",
                f"{name} rejected the key. Copy it again, in full, from your account.",
            )
        if status is None:
            return t(
                f"No pude conectar con {name}. Revisa la conexión a internet y vuelve a intentarlo.",
                f"Could not connect to {name}. Check your internet connection and try again.",
            )
        return t(
            f"{name} respondió con un error ({status}). Vuelve a intentarlo en un momento.",
            f"{name} responded with an error ({status}). Try again in a moment.",
        )
    try:
        _probe(provider, key)
    except Exception as error:
        return account_problem(provider, error)
    return None
