import math
import re
from dataclasses import dataclass, field
from typing import Any

from basis.lang import Labels
from basis.review.dossier import Citation, ClaimReview, Dossier, Finding

SUMMARY_WORDS = 150
_SENTENCE_END = re.compile(r"[.!?…](?=\s|$)")

ROLES = Labels(
    {"apoya": "a favor", "contradice": "en contra", "contexto": "contexto"},
    {"apoya": "for", "contradice": "against", "contexto": "context"},
)
MATCH = Labels(
    {
        "exacta": "cita exacta",
        "normalizada": "cita exacta (tipografía normalizada)",
        "aproximada": "cita casi literal",
        "reubicada": "cita localizada en otro bloque",
    },
    {
        "exacta": "exact quote",
        "normalizada": "exact quote (typography normalized)",
        "aproximada": "near-verbatim quote",
        "reubicada": "quote found in another block",
    },
)
FINDING_STATUS = Labels(
    {
        "confirmado": "confirmado tras revisión",
        "incierto": "sin confirmar: se pregunta a los autores",
        "descartado": "descartado por el defensor",
        "sin_revisar": "sin revisión adversarial",
    },
    {
        "confirmado": "confirmed after review",
        "incierto": "unconfirmed: put to the authors as a question",
        "descartado": "dismissed by the defender",
        "sin_revisar": "no adversarial review",
    },
)
CLAIM_ROLES = Labels(
    {"central": "afirmación central", "secundaria": "afirmación secundaria"},
    {"central": "central claim", "secundaria": "secondary claim"},
)
CATEGORIES = Labels(
    {"problema_documentado": "Problema documentado", "informacion_faltante": "Información faltante"},
    {"problema_documentado": "Documented problem", "informacion_faltante": "Missing information"},
)
CATEGORY_TITLES = Labels(
    {"problema_documentado": "Problemas documentados", "informacion_faltante": "Información faltante"},
    {"problema_documentado": "Documented problems", "informacion_faltante": "Missing information"},
)
STAT_KINDS = Labels(
    {
        "intervalo": "intervalo de confianza",
        "p_desde_ic": "valor p desde el intervalo",
        "porcentaje": "porcentaje",
    },
    {
        "intervalo": "confidence interval",
        "p_desde_ic": "p value from the interval",
        "porcentaje": "percentage",
    },
)
SEVERITIES = Labels({"menor": "menor", "mayor": "mayor"}, {"menor": "minor", "mayor": "major"})
SHARED_BASIS = Labels(
    {
        "archivo_identico": "archivo idéntico",
        "recurso_comun": "recurso con el mismo nombre",
        "lectura_del_modelo": "inferido por el modelo",
    },
    {
        "archivo_identico": "identical file",
        "recurso_comun": "resource with the same name",
        "lectura_del_modelo": "inferred by the model",
    },
)


def limit_words(text: str, limit: int = SUMMARY_WORDS) -> str:
    words = text.split()
    if len(words) <= limit:
        return " ".join(words)
    clipped = " ".join(words[:limit])
    ends = [m.end() for m in _SENTENCE_END.finditer(clipped)]
    if ends and ends[-1] > len(clipped) * 0.6:
        return clipped[: ends[-1]]
    return clipped.rstrip(",;:") + "…"


def where(citation: Citation) -> str:
    return f"{citation.location} · {citation.source}"


@dataclass(frozen=True)
class Recorded:
    """What the review that a replay repeats cost and took, as far as its recording says."""

    cost: float | None = None
    seconds: float | None = None
    papers: dict[str, tuple[float | None, float | None]] = field(
        default_factory=dict[str, tuple[float | None, float | None]]
    )

    @classmethod
    def read(cls, original: dict[str, Any]) -> "Recorded":
        rows = original.get("articulos")
        papers = {
            str(name): (_figure(row.get("coste_usd")), _figure(row.get("segundos")))
            for name, row in (rows.items() if isinstance(rows, dict) else ())  # pyright: ignore[reportUnknownVariableType]
            if isinstance(row, dict)
        }
        return cls(_figure(original.get("coste_usd")), _figure(original.get("segundos")), papers)


def _figure(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def money(value: float) -> str:
    return f"${value:.4f}" if value < 1 else f"${value:.2f}"


def duration(seconds: float) -> str:
    whole = math.floor(seconds + 0.5)
    if whole < 60:
        return f"{whole} s"
    return f"{whole // 60} min {whole % 60:02d} s"


def decisive(dossier: Dossier) -> list[tuple[ClaimReview, Finding | None]]:
    claims = {c.id: c for c in dossier.claims}
    out: list[tuple[ClaimReview, Finding | None]] = []
    for key in dossier.recommendation_basis:
        if claim := claims.get(key):
            open_ = [f for f in claim.findings if f.status != "descartado"]
            top = min(
                open_,
                key=lambda f: (
                    f.category != "problema_documentado",
                    f.severity != "mayor",
                    f.status != "confirmado",
                ),
                default=None,
            )
            out.append((claim, top))
    return out


def question_groups(dossier: Dossier) -> list[tuple[ClaimReview | None, list[str]]]:
    """Every question once, under the claim that raised it; the rest go last, under no claim."""
    seen: set[str] = set()
    groups: list[tuple[ClaimReview | None, list[str]]] = []
    for claim in dossier.claims:
        own = [q for q in dict.fromkeys(q.strip() for q in claim.questions) if q and q not in seen]
        seen.update(own)
        if own:
            groups.append((claim, own))
    rest = [q for q in dict.fromkeys(q.strip() for q in dossier.questions) if q and q not in seen]
    if rest:
        groups.append((None, rest))
    return groups
