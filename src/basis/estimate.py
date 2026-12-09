"""What a review will cost and take, worked out before it starts from the size of each paper and the prices of
the provider in use, and corrected with this machine's own past reviews when there are any."""

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from basis.llm.catalog import models_for
from basis.llm.client import price
from basis.llm.types import ProviderName, Tier, Usage
from basis.review.context import render_folder
from basis.sources import PaperFolder

# Tokens per paper as intercept + slope x characters of folder text, fitted on a full review of the five
# starter papers (Anthropic, 7 Dec 2026), as (input, cache read, cache write, output).
_TOKENS: dict[tuple[str, Tier], tuple[tuple[float, ...], tuple[float, ...]]] = {
    ("base", Tier.MID): ((22473, 38537, 7918, 13647), (0.0911, 2.8445, 0.3803, 0.0290)),
    ("base", Tier.TOP): ((2215, 0, 1851, 1303), (0.1151, 0.0624, 0.0, 0.0498)),
    ("datos", Tier.MID): ((0, 0, 2913, 1681), (0.2010, 0.0, 0.4026, 0.0)),
}
_COLLECTION = (1353, 0, 258, 245)
# The token model above, priced with each catalog, against full reviews of the same five papers sent without
# any cache (9 Dec 2026): OpenAI cost $2.01 where the model said $3.39, Gemini $2.36 where it said $2.10.
_PROVIDER_FIT = {ProviderName.OPENAI: 0.593, ProviderName.GEMINI: 1.121}
_SECONDS = (46.7, 0.000111)
COLLECTION_SECONDS = 10.0
TYPICAL_CHARS = 42_000
_FACTOR = (0.5, 2.0)


@dataclass(frozen=True)
class Paper:
    chars: int
    data: bool


@dataclass(frozen=True)
class Estimate:
    cost: float
    seconds: float
    calibrated: bool


def describe(folder: PaperFolder) -> Paper:
    return Paper(chars=len(render_folder(folder)), data=bool(folder.data or folder.code))


def _usage(intercept: tuple[float, ...], slope: tuple[float, ...], chars: int) -> Usage:
    values = [max(0, round(a + b * chars)) for a, b in zip(intercept, slope, strict=True)]
    return Usage(input=values[0], cache_read=values[1], cache_write=values[2], output=values[3])


def _cost(provider: ProviderName, paper: Paper) -> float:
    models = models_for(provider)
    return _PROVIDER_FIT.get(provider, 1.0) * sum(
        price(models[tier], _usage(intercept, slope, paper.chars))
        for (stage, tier), (intercept, slope) in _TOKENS.items()
        if stage == "base" or paper.data
    )


def _seconds(paper: Paper) -> float:
    return _SECONDS[0] + _SECONDS[1] * paper.chars


def history(out: Path) -> list[dict[str, Any]]:
    """The receipts of earlier reviews saved under the output folder, replays left out."""
    paths = [out / "ejecucion.json", *out.glob("*/ejecucion.json")] if out.is_dir() else []
    receipts: list[dict[str, Any]] = []
    for path in paths:
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(receipt, dict) and not receipt.get("repite_una_grabacion"):
            receipts.append(receipt)
    return receipts


def _positive(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        return 0.0
    try:
        number = float(value)
    except ValueError:
        return 0.0
    return number if math.isfinite(number) and number > 0 else 0.0


def _factors(provider: ProviderName, past: list[Any]) -> tuple[float, float] | None:
    """How far this machine's real reviews with this provider ran from the model, on cost and on time. Only
    complete papers sent without any cache count; a review cut short would drag the estimate down."""
    cost = seconds = guessed_cost = guessed_seconds = 0.0
    middle = models_for(provider)[Tier.MID].name
    for receipt in past:
        if not isinstance(receipt, dict) or receipt.get("proveedor") != provider.value:
            continue
        models = receipt.get("modelos")
        if isinstance(models, dict) and models.get(Tier.MID.value, middle) != middle:
            continue
        rows = receipt.get("articulos")
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or row.get("sin_cache") is not True or row.get("completa") is False:
                continue
            chars, spent = _positive(row.get("caracteres")), _positive(row.get("coste_usd"))
            if not chars or not spent:
                continue
            paper = Paper(chars=int(chars), data=row.get("con_datos") is True)
            cost += spent
            seconds += _positive(row.get("segundos"))
            guessed_cost += _cost(provider, paper)
            guessed_seconds += _seconds(paper)
    if not guessed_cost:
        return None

    def bounded(value: float) -> float:
        return min(max(value, _FACTOR[0]), _FACTOR[1])

    return bounded(cost / guessed_cost), bounded(seconds / guessed_seconds if seconds else 1.0)


def estimate(
    provider: ProviderName, papers: list[Paper], parallel: int, past: list[dict[str, Any]] | None = None
) -> Estimate:
    """The whole run: papers go in waves of `parallel`, then the collection summary if there are several."""
    factors = _factors(provider, past or [])
    cost_factor, time_factor = factors or (1.0, 1.0)
    cost = sum(_cost(provider, p) for p in papers)
    width = max(1, parallel)
    waves = [papers[i : i + width] for i in range(0, len(papers), width)]
    seconds = sum(max(_seconds(p) for p in wave) for wave in waves)
    if len(papers) > 1:
        collection = tuple(len(papers) * v for v in _COLLECTION)
        mid = models_for(provider)[Tier.MID]
        cost += _PROVIDER_FIT.get(provider, 1.0) * price(mid, _usage(collection, (0, 0, 0, 0), 0))
        seconds += COLLECTION_SECONDS
    return Estimate(cost=cost * cost_factor, seconds=seconds * time_factor, calibrated=factors is not None)


def typical(provider: ProviderName, past: list[dict[str, Any]] | None = None) -> Estimate:
    """One paper of ordinary length, for when the papers are not on disk yet."""
    return estimate(provider, [Paper(chars=TYPICAL_CHARS, data=True)], 1, past)
