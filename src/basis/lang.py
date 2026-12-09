"""The language basis writes in. Instructions to the model stay in Spanish; what people read follows this."""

import contextlib
import locale
import os
import re
from collections.abc import Generator, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from enum import StrEnum

LANG_ENV = "BASIS_IDIOMA"


class Lang(StrEnum):
    ES = "es"
    EN = "en"


_NAMES = {
    "es": Lang.ES,
    "spa": Lang.ES,
    "spanish": Lang.ES,
    "español": Lang.ES,
    "espanol": Lang.ES,
    "en": Lang.EN,
    "eng": Lang.EN,
    "english": Lang.EN,
    "inglés": Lang.EN,
    "ingles": Lang.EN,
}
_chosen: ContextVar[Lang | None] = ContextVar("basis_lang", default=None)


def parse(value: object) -> Lang | None:
    """es, en, English_United States, es_DO.UTF-8, en-US… or None."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    return _NAMES.get(text) or _NAMES.get(re.split(r"[_\-.@ ]", text, maxsplit=1)[0])


def from_system() -> Lang | None:
    for name in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        if found := parse(os.environ.get(name, "").split(":")[0]):
            return found
    with contextlib.suppress(ValueError, TypeError):
        return parse(locale.getlocale()[0])
    return None


def configured() -> Lang | None:
    return parse(os.environ.get(LANG_ENV, ""))


def default() -> Lang:
    return configured() or from_system() or Lang.EN


def from_header(value: str | None) -> Lang | None:
    """The first of Spanish or English in an Accept-Language header, by preference."""
    ranked: list[tuple[float, int, Lang]] = []
    for order, part in enumerate((value or "").split(",")):
        tag, _, params = part.strip().partition(";")
        weight = re.search(r"q\s*=\s*([0-9.]+)", params)
        try:
            q = float(weight.group(1)) if weight else 1.0
        except ValueError:
            continue
        if (found := parse(tag)) and q > 0:
            ranked.append((-q, order, found))
    return min(ranked)[2] if ranked else None


def current() -> Lang:
    return _chosen.get() or default()


@contextmanager
def speaking(lang: Lang) -> Generator[None]:
    token = _chosen.set(lang)
    try:
        yield
    finally:
        _chosen.reset(token)


def t(es: str, en: str) -> str:
    return en if current() is Lang.EN else es


class Labels(Mapping[str, str]):
    """Names for fixed keys, in the language of the moment."""

    def __init__(self, es: Mapping[str, str], en: Mapping[str, str]) -> None:
        if es.keys() != en.keys():
            raise ValueError("Each label needs both languages.")
        self.es = dict(es)
        self.en = dict(en)

    def __getitem__(self, key: str) -> str:
        return (self.en if current() is Lang.EN else self.es)[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.es)

    def __len__(self) -> int:
        return len(self.es)
