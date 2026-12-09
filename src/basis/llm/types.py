from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel

from basis.lang import Labels, t


class Tier(StrEnum):
    FAST = "rapido"
    MID = "medio"
    TOP = "alto"


class ProviderName(StrEnum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GEMINI = "gemini"
    LOCAL = "local"


@dataclass(frozen=True)
class Image:
    data: bytes
    label: str
    media_type: str = "image/jpeg"
    origin: str = ""
    """What the image shows, independent of how this machine renders and compresses it."""


Part = str | Image


@dataclass
class Request[T: BaseModel]:
    task: str
    tier: Tier
    system: str
    shared: list[Part]
    prompt: list[Part]
    schema: type[T]
    max_tokens: int = 12_000
    family: tuple[type[BaseModel], ...] = ()
    progress: Callable[[str], None] | None = None
    priority: int = 1


@dataclass(frozen=True)
class ModelSpec:
    provider: ProviderName
    name: str
    effort: str
    input: float
    output: float
    cache_read: float
    cache_write: float


@dataclass
class Usage:
    input: int = 0
    cache_read: int = 0
    cache_write: int = 0
    output: int = 0
    reasoning: int = 0

    def cost(self, spec: ModelSpec) -> float:
        return (
            self.input * spec.input
            + self.cache_read * spec.cache_read
            + self.cache_write * spec.cache_write
            + self.output * spec.output
        ) / 1_000_000


@dataclass
class Raw:
    text: str
    usage: Usage
    model: str
    truncated: bool = False
    refused: bool = False


@dataclass
class Call:
    task: str
    paper: str
    model: str
    usage: Usage
    cost: float
    seconds: float
    local_cache: bool
    waited: float = 0.0
    start: float = 0.0


class LLMError(RuntimeError):
    pass


def reason(error: BaseException) -> str:
    """An error as the reader should see it: model errors already say what happened in words."""
    return str(error) if isinstance(error, LLMError) else f"{type(error).__name__}: {error}"


STEPS = Labels(
    {
        "mapa": "mapa del artículo",
        "datos": "plan de comprobación de datos",
        "reparacion": "reparación de código",
        "recita": "reubicación de citas",
        "defensa": "defensa de una afirmación",
        "defensa_datos": "defensa de las comprobaciones de datos",
        "defensa_menores": "defensa de los problemas menores",
        "defensa_recalculos": "defensa de los recálculos",
        "defensa_texto": "defensa de los problemas del texto",
        "sintesis": "síntesis",
        "coleccion": "resumen de la colección",
    },
    {
        "mapa": "paper map",
        "datos": "data check plan",
        "reparacion": "code repair",
        "recita": "quote relocation",
        "defensa": "defence of a claim",
        "defensa_datos": "defence of the data checks",
        "defensa_menores": "defence of the minor issues",
        "defensa_recalculos": "defence of the recalculations",
        "defensa_texto": "defence of the text issues",
        "sintesis": "synthesis",
        "coleccion": "collection summary",
    },
)


def step_name(task: str) -> str:
    """A task id, which keys recordings and requests, as the reader should see it."""
    if task in STEPS:
        return STEPS[task]
    head, _, number = task.rpartition("_")
    if head == "afirmacion" and number.isdigit():
        return t(f"comprobación de la afirmación {number}", f"check of claim {number}")
    return task
