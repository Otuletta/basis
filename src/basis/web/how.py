"""How a review was made: every model call on a timeline, by stage, named after the models the run used."""

from typing import Any

from basis.lang import t
from basis.llm.types import ProviderName, Tier
from basis.render.common import Recorded

STAGES = (
    ("mapa", ("Mapa del artículo", "Map of the paper"), ("Mapa", "Map")),
    ("datos", ("Cotejo con los datos", "Check against the data"), ("Datos", "Data")),
    (
        "verificacion",
        ("Verificación de afirmaciones", "Claim verification"),
        ("Verificación", "Verification"),
    ),
    ("adversarial", ("Revisión adversarial", "Adversarial review"), ("Adversarial", "Adversarial")),
    ("dictamen", ("Dictamen", "Assessment"), ("Dictamen", "Assessment")),
    ("coleccion", ("Lectura conjunta", "Joint reading"), ("Conjunta", "Joint")),
    ("otras", ("Otras tareas", "Other tasks"), ("Otras", "Other")),
)
_TASKS = {
    "mapa": "mapa",
    "recita": "mapa",
    "datos": "datos",
    "reparacion": "datos",
    "sintesis": "dictamen",
    "coleccion": "coleccion",
}
_SAME_LANE = 0.05


def stage_of(task: str) -> str:
    if task.startswith("afirmacion"):
        return "verificacion"
    if task.startswith("defensa"):
        return "adversarial"
    return _TASKS.get(task, "otras")


def model_label(name: str) -> str:
    return name or t("Modelo sin nombre", "Unnamed model")


def _lanes(spans: list[tuple[float, float]]) -> list[int]:
    ends: list[float] = []
    lanes = []
    for start, end in spans:
        lane = next((k for k, e in enumerate(ends) if e <= start + _SAME_LANE), len(ends))
        if lane == len(ends):
            ends.append(end)
        ends[lane] = end
        lanes.append(lane)
    return lanes


def how(
    receipt: dict[str, Any],
    paper: str | None,
    *,
    seconds: float,
    cost: float,
    quotes: int,
    files: int,
    fallback_models: list[str],
) -> dict[str, Any]:
    """What the "Cómo se hizo" panel shows for the whole review (paper None) or for one paper's folder."""
    provider = str(receipt.get("proveedor") or "")
    calls: list[dict[str, Any]] = [
        c
        for c in receipt.get("detalle") or []
        if isinstance(c, dict) and (paper is None or c.get("articulo") == paper)
    ]
    calls.sort(key=lambda c: float(c.get("inicio", 0)) + float(c.get("espera", 0)))
    by_tier = receipt.get("modelos") or {}
    ranked = [by_tier[t.value] for t in Tier if isinstance(by_tier.get(t.value), str)]
    used = list(dict.fromkeys(str(c.get("modelo", "")) for c in calls)) or fallback_models
    models = [m for m in dict.fromkeys(ranked) if m in used] + [m for m in used if m not in ranked]
    tone = {m: k for k, m in enumerate(models)}
    reused = [c for c in calls if c.get("cache_local")]
    calls = [c for c in calls if not c.get("cache_local")]
    starts = [float(c.get("inicio", 0)) + float(c.get("espera", 0)) for c in calls]
    origin = min(starts) if calls and paper is not None else 0.0
    stages = []
    for key, name, short in STAGES:
        mine = [
            (c, s - origin)
            for c, s in zip(calls, starts, strict=True)
            if stage_of(str(c.get("tarea", ""))) == key
        ]
        cached = [c for c in reused if stage_of(str(c.get("tarea", ""))) == key]
        if not mine and not cached:
            continue
        spans = [(s, s + float(c.get("segundos", 0))) for c, s in mine]
        lanes = _lanes(spans)
        everyone = [c for c, _ in mine] + cached
        stages.append(
            {
                "nombre": t(*name),
                "corto": t(*short),
                "llamadas": len(mine) + len(cached),
                "cache": len(cached),
                "coste": round(sum(float(c.get("coste_usd", 0)) for c, _ in mine), 4),
                "inicio": round(min((s for s, _ in spans), default=0.0), 2),
                "fin": round(max((e for _, e in spans), default=0.0), 2),
                "modelos": sorted({tone[str(c.get("modelo", ""))] for c in everyone}),
                "pistas": max(lanes, default=0) + 1,
                "rayas": [
                    [
                        round(s, 2),
                        round(e, 2),
                        tone[str(c.get("modelo", ""))],
                        lane,
                        round(float(c.get("coste_usd", 0)), 5),
                    ]
                    for (c, _), (s, e), lane in zip(mine, spans, lanes, strict=True)
                ],
            }
        )
    count = {m: sum(str(c.get("modelo", "")) == m for c in [*calls, *reused]) for m in models}
    original = receipt.get("grabacion") if receipt.get("repite_una_grabacion") else None
    then = None
    if isinstance(original, dict):
        recorded = Recorded.read(original)  # pyright: ignore[reportUnknownArgumentType]
        cost_then, seconds_then = (
            (recorded.cost, recorded.seconds) if paper is None else recorded.papers.get(paper, (None, None))
        )
        then = {"inicio": original.get("inicio_utc", ""), "segundos": seconds_then, "coste": cost_then}
    return {
        "proveedor": provider,
        "inicio": receipt.get("inicio_utc", ""),
        "segundos": seconds,
        "coste": cost,
        "llamadas": len(calls) + len(reused) or None,
        "cache": len(reused),
        "citas": quotes,
        "archivos": files,
        "local": provider == ProviderName.LOCAL,
        "repeticion": bool(receipt.get("repite_una_grabacion")),
        "grabada": then,
        "modelos": [{"nombre": model_label(m), "llamadas": count[m] or None} for m in models],
        "duracion": max((st["fin"] for st in stages), default=0.0),
        "etapas": stages,
    }
