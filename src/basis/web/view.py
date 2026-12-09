import json
import re
from collections.abc import Collection as Codes
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel

from basis.lang import t
from basis.review.collection import Collection, paper_code, paper_codes, was_read
from basis.review.dossier import Citation, ClaimReview, Dossier, Finding

ROLES = {"apoya": "a favor", "contradice": "en contra", "contexto": "contexto"}
_AUTHOR_YEAR = re.compile(r"^\d+[_\- ]+([^\W\d_][\w'\u2019\-]*)[_\- ]+((?:1[89]|20)\d\d)(?:[_\- ]|$)")
_PAPER = r"(?:art[ií]culo|article|paper|art\.)"
_CODED = re.compile(rf"^(?:{_PAPER}\s*)?(\d+)\s*[:.)\-\u2013\u2014]\s*(.+)$", re.S | re.I)
_TAGGED = re.compile(rf"^(.+?)[\s,;]*\({_PAPER}\s*(\d+)\)\s*\.?$", re.S | re.I)
INPUT = "entrada"


class Quote(BaseModel):
    text: str
    where: str
    role: str
    file: str | None
    page: int | None
    boxes: list[list[float]]


class Issue(BaseModel):
    text: str
    confirmed: bool
    major: bool


class ClaimView(BaseModel):
    id: str
    statement: str
    verdict: str
    verdict_label: str
    confidence_label: str
    central: bool
    rationale: str
    major: int
    issue: Issue | None
    quote: Quote
    evidence: list[Quote]
    quotes: int


class DataView(BaseModel):
    goal: str
    status: str
    status_label: str
    reported: str
    computed: str | None


class Withdrawn(BaseModel):
    kind: Literal["hallazgo", "recalculo", "dato", "estadistica", "reporte"]
    claim: str | None
    text: str
    reported: str | None = None
    computed: str | None = None
    defense: str


class PaperView(BaseModel):
    key: str
    code: str
    name: str
    title: str
    field: str
    recommendation: str
    recommendation_label: str
    confidence_label: str
    rationale: str
    claims: list[ClaimView]
    data: list[DataView]
    stats: tuple[int, int]
    questions: list[str]
    withdrawn: int
    missing: str | None
    errors: list[str]
    quotes: int
    cost: float
    seconds: float
    pages: bool


class Link(BaseModel):
    papers: list[str]
    tension: bool
    resource: str
    text: str
    note: str


class ReviewView(BaseModel):
    id: str
    started: str
    seconds: float
    cost: float
    overview: str
    links: list[Link]
    missing: list[str]
    papers: list[PaperView]


def short_name(folder: str, title: str) -> str:
    """A short name: "Meigs 2008" from a coded folder, the folder if it reads as words, or the title."""
    if match := _AUTHOR_YEAR.match(folder):
        return f"{match.group(1)} {match.group(2)}"
    words = [w for w in re.split(r"[_\-\s]+", re.sub(r"^\d+[_\-\s]+", "", folder)) if w]
    readable = len(words) >= 2 and all(w.isalpha() for w in words) and len(" ".join(words)) <= 48
    return " ".join(words) if readable else title or folder


def _key(c: Citation) -> tuple[str, str, int | None]:
    return (c.source, c.text, c.page)


def citations(value: object) -> list[Citation]:
    found: list[Citation] = []
    if isinstance(value, Citation):
        found.append(value)
    elif isinstance(value, BaseModel):
        for name in type(value).model_fields:
            found.extend(citations(getattr(value, name)))
    elif isinstance(value, list | tuple):
        for item in value:  # pyright: ignore[reportUnknownVariableType]
            found.extend(citations(item))
    return found


def _unique(items: list[Citation]) -> list[Citation]:
    seen: dict[tuple[str, str, int | None], Citation] = {}
    for c in items:
        seen.setdefault(_key(c), c)
    return list(seen.values())


def _quote(c: Citation) -> Quote:
    pdf = bool(c.file and c.file.lower().endswith(".pdf") and c.page)
    return Quote(
        text=c.text,
        where=c.location,
        role=ROLES.get(c.role, "contexto"),
        file=c.file if pdf else None,
        page=c.page if pdf else None,
        boxes=[[round(b.x0, 1), round(b.top, 1), round(b.x1, 1), round(b.bottom, 1)] for b in c.boxes]
        if pdf
        else [],
    )


def _issue(findings: list[Finding]) -> Issue | None:
    open_ = [f for f in findings if f.status != "descartado"]
    if not open_:
        return None
    top = min(
        open_,
        key=lambda f: (f.category != "problema_documentado", f.severity != "mayor", f.status != "confirmado"),
    )
    return Issue(text=top.description, confirmed=top.status == "confirmado", major=top.severity == "mayor")


def _claim(c: ClaimReview) -> ClaimView:
    everything = _unique(citations(c))
    own = _key(c.citation)
    return ClaimView(
        id=c.id,
        statement=c.statement,
        verdict=c.verdict,
        verdict_label=c.verdict_label,
        confidence_label=c.confidence_label,
        central=c.role == "central",
        rationale=c.rationale,
        major=sum(f.severity == "mayor" and f.status != "descartado" for f in c.findings),
        issue=_issue(c.findings),
        quote=_quote(c.citation),
        evidence=[_quote(q) for q in everything if _key(q) != own and q.role != "afirmacion"],
        quotes=len(everything),
    )


def withdrawn(d: Dossier) -> list[Withdrawn]:
    """Every suspicion the adversarial review dismissed, with the defender's reasons."""
    out: list[Withdrawn] = []
    for c in d.claims:
        out += [
            Withdrawn(kind="hallazgo", claim=c.id, text=f.description, defense=f.defense or c.defense or "")
            for f in c.findings
            if f.status == "descartado"
        ]
        out += [
            Withdrawn(
                kind="recalculo",
                claim=c.id,
                text=r.description,
                reported=r.reported,
                computed=r.expression if r.computed is None else f"{r.expression} = {r.computed:.6g}",
                defense=r.defense or "",
            )
            for r in c.recalculations
            if r.review == "descartado"
        ]
    ids = {c.number: c.id for c in d.claims}
    out += [
        Withdrawn(
            kind="dato",
            claim=ids.get(x.claim),
            text=x.goal,
            reported=x.reported,
            computed=x.computed,
            defense=x.defense or "",
        )
        for x in d.data_checks
        if x.review == "descartado"
    ]
    out += [
        Withdrawn(
            kind="estadistica",
            claim=None,
            text=s.note,
            reported=s.reported,
            computed=s.recomputed,
            defense=s.defense or "",
        )
        for s in d.stat_checks
        if s.review == "descartado"
    ]
    out += [
        Withdrawn(kind="reporte", claim=None, text=f"{r.topic}: {r.description}", defense=r.defense or "")
        for r in [*d.reporting, *d.unconfirmed]
        if r.status == "descartado"
    ]
    return out


def _coded(item: str) -> tuple[str, str] | None:
    if match := _CODED.match(item):
        return match.group(1), match.group(2)
    if match := _TAGGED.match(item):
        return match.group(2), match.group(1)
    return None


def sentence(text: str) -> str:
    text = text.strip().rstrip(",;:")
    return text[:1].upper() + text[1:] + ("" if text.endswith((".", "!", "?", "…")) else ".")


def missing_by_code(further: list[str], codes: Codes[str]) -> tuple[dict[str, str], list[str]]:
    """The further evidence each paper needs, by code ("01: …", "Artículo 01: …", "… (art. 01)."), and
    whatever names no single paper of the review."""
    coded: dict[str, list[str]] = {}
    loose: list[str] = []
    for item in further:
        found = _coded(item.strip())
        if found and found[0] in codes and found[1].strip():
            coded.setdefault(found[0], []).append(sentence(found[1]))
        else:
            loose.append(item)
    return {code: " ".join(items) for code, items in coded.items()}, loose


def paper_view(
    d: Dossier, missing: str | None = None, pages: bool = False, code: str | None = None
) -> PaperView:
    return PaperView(
        key=d.folder,
        code=code or paper_code(d.paper_id),
        name=short_name(d.folder, d.title),
        title=d.title,
        field=d.field,
        recommendation=d.recommendation,
        recommendation_label=d.recommendation_label,
        confidence_label=d.confidence_label,
        rationale=d.rationale,
        claims=[_claim(c) for c in d.claims],
        data=[
            DataView(
                goal=x.goal,
                status=x.status,
                status_label=x.status_label,
                reported=x.reported,
                computed=x.computed,
            )
            for x in d.data_checks
        ],
        stats=(sum(s.consistent for s in d.stat_checks), len(d.stat_checks)),
        questions=d.questions,
        withdrawn=len(withdrawn(d)),
        missing=missing,
        errors=d.errors,
        quotes=len(_unique(citations(d))),
        cost=d.run.cost_usd,
        seconds=d.run.seconds,
        pages=pages,
    )


def _links(c: Collection, keys: dict[str, str]) -> list[Link]:
    links: list[Link] = []
    for x in c.conflicts:
        papers = [keys[p] for p in x.papers if p in keys]
        if len(papers) > 1:
            listed = ", ".join(x.claims)
            note = t(f"Afirmaciones {listed}.", f"Claims {listed}.") if x.claims else ""
            links.append(Link(papers=papers, tension=True, resource="", text=x.description, note=note))
    for s in c.shared:
        papers = [keys[p] for p in s.papers if p in keys]
        if len(papers) > 1:
            inferred = s.basis == "lectura_del_modelo"
            note = (
                t(
                    "Relación deducida al leer los dossiers, no una cita literal.",
                    "Relationship inferred from reading the dossiers, not a literal quotation.",
                )
                if inferred
                else ""
            )
            text = "" if s.basis == "recurso_comun" else s.note
            links.append(Link(papers=papers, tension=False, resource=s.resource, text=text, note=note))
    return links


def review_view(
    review_id: str,
    dossiers: list[Dossier],
    collection: Collection | None,
    receipt: dict[str, Any] | None = None,
    sources: Path | None = None,
) -> ReviewView:
    codes = paper_codes(dossiers)
    coded, loose = missing_by_code(collection.further_evidence if collection else [], set(codes.values()))
    keys = {codes[d.paper_id]: d.folder for d in dossiers}
    receipt = receipt or {}
    papers = [
        paper_view(
            d,
            coded.get(codes[d.paper_id]),
            bool(sources and (sources / d.folder).is_dir()),
            codes[d.paper_id],
        )
        for d in dossiers
    ]
    return ReviewView(
        id=review_id,
        started=str(receipt.get("inicio_utc", "")),
        seconds=float(receipt.get("segundos", collection.seconds if collection else 0.0)),
        cost=float(receipt.get("coste_usd", collection.cost_usd if collection else 0.0)),
        overview=collection.overview if collection and sum(map(was_read, dossiers)) > 1 else "",
        links=_links(collection, keys) if collection else [],
        missing=loose,
        papers=papers,
    )


def is_review(folder: Path) -> bool:
    return (folder / "coleccion.json").is_file()


def read_receipt(folder: Path) -> dict[str, Any]:
    try:
        receipt = json.loads((folder / "ejecucion.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return cast("dict[str, Any]", receipt) if isinstance(receipt, dict) else {}


def read_review(folder: Path) -> tuple[Collection, list[Dossier], dict[str, Any]]:
    collection = Collection.model_validate_json((folder / "coleccion.json").read_text(encoding="utf-8"))
    found = {
        p.parent.name: Dossier.model_validate_json(p.read_text(encoding="utf-8"))
        for p in folder.glob("*/dossier.json")
        if p.parent.name != INPUT
    }
    order = [row.paper_id for row in collection.papers]
    dossiers = sorted(found.values(), key=lambda d: order.index(d.paper_id) if d.paper_id in order else 99)
    return collection, dossiers, read_receipt(folder)
