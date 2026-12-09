"""What the review screens read: the collection, each paper's claims and quotes, and each dossier."""

import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium

from basis.ingest.pdf import PDFIUM_LOCK
from basis.lang import Lang, current, speaking, t
from basis.render.common import limit_words, question_groups
from basis.review.collection import Collection, paper_codes, was_read
from basis.review.dossier import (
    CONFIDENCES,
    RECOMMENDATIONS,
    VERDICTS,
    Citation,
    ClaimReview,
    Dossier,
    Finding,
    ReportingEntry,
)
from basis.sources import CITED_STATUS
from basis.web.how import how
from basis.web.view import (
    INPUT,
    ROLES,
    citations,
    missing_by_code,
    read_review,
    review_view,
    sentence,
    short_name,
    withdrawn,
)

_TOPIC = re.compile(r"^\d+[_\- ]+[^\W\d_][^\W_]*[_\- ]+(?:1[89]|20)\d\d[_\- ]+(.+)$")
_LONGEST = 260
Key = tuple[str, str, int | None]


def _key(c: Citation) -> Key:
    return (c.source, c.text, c.page)


def _unique(value: object) -> list[Citation]:
    seen: dict[Key, Citation] = {}
    for c in citations(value):
        seen.setdefault(_key(c), c)
    return list(seen.values())


def _open(findings: list[Finding]) -> list[Finding]:
    """The findings the adversarial review did not dismiss, documented, major and confirmed ones first."""
    return sorted(
        (f for f in findings if f.status != "descartado"),
        key=lambda f: (f.category != "problema_documentado", f.severity != "mayor", f.status != "confirmado"),
    )


def _top(findings: list[Finding]) -> Finding | None:
    return next(iter(_open(findings)), None)


def _finding(f: Finding) -> dict[str, Any]:
    return {
        "text": f.description,
        "status": f.status,
        "category": f.category,
        "severity": f.severity,
        "confirmed": f.status == "confirmado",
        "major": f.severity == "mayor",
        "missing": f.category == "informacion_faltante",
        "defense": f.defense or "",
    }


def _entry(r: ReportingEntry) -> dict[str, Any]:
    return {
        "category": r.category,
        "topic": r.topic,
        "description": r.description,
        "status": r.status,
        "defense": r.defense or "",
    }


def _observation(f: Finding | None) -> dict[str, Any] | None:
    if f is None:
        return None
    return {
        "text": f.description,
        "confirmed": f.status == "confirmado",
        "major": f.severity == "mayor",
        "missing": f.category == "informacion_faltante",
    }


def _main_file(d: Dossier) -> str | None:
    used = Counter(c.citation.file for c in d.claims if c.citation.file)
    return used.most_common(1)[0][0] if used else None


def _failed(d: Dossier) -> bool:
    return not d.claims and bool(d.errors)


def _hidden(d: Dossier) -> list[dict[str, Any]]:
    files = {c.source.split(":")[0]: c.file for c in citations(d) if c.file}
    return [
        {"file": files.get(n.document, n.document), "page": n.page, "reason": n.reason, "text": n.text}
        for n in d.integrity
    ]


def _issues(d: Dossier) -> list[str]:
    """What went wrong while reviewing a paper that was still read, and hidden text found in its files."""
    hidden = [
        t(
            f"Texto oculto ({h['reason']}) en {h['file']}, página {h['page']}.",
            f"Hidden text ({h['reason']}) in {h['file']}, page {h['page']}.",
        )
        for h in _hidden(d)
    ]
    return hidden + ([] if _failed(d) else [sentence(e) for e in d.errors])


class _Pages:
    """Quotes that can be cut out of their PDF page, and the size of each page they sit on."""

    def __init__(self, sources: Path) -> None:
        self.sources = sources.resolve()
        self.info: dict[str, dict[str, Any]] = {}
        self.made: list[dict[str, Any]] = []

    def cite(self, c: Citation | None, folder: str) -> dict[str, Any] | None:
        if c is None:
            return None
        out: dict[str, Any] = {
            "text": c.text,
            "where": c.location,
            "role": ROLES.get(c.role, "contexto"),
            "file": c.file,
            "page": c.page,
        }
        if c.file and c.file.lower().endswith(".pdf") and c.page and c.boxes:
            key = f"{folder}/{c.file}#{c.page}"
            out["img"] = key
            out["boxes"] = [
                [round(b.x0, 1), round(b.top, 1), round(b.x1, 1), round(b.bottom, 1)] for b in c.boxes
            ]
            self.info.setdefault(key, {"folder": folder, "file": c.file, "page": c.page})
            self.made.append(out)
        return out

    def measure(self) -> dict[str, dict[str, Any]]:
        by_file: dict[tuple[str, str], list[str]] = {}
        for key, p in self.info.items():
            by_file.setdefault((p["folder"], p["file"]), []).append(key)
        sized: dict[str, dict[str, Any]] = {}
        for (folder, file), keys in by_file.items():
            path = (self.sources / folder / file).resolve()
            if not path.is_relative_to(self.sources) or not path.is_file():
                continue
            with PDFIUM_LOCK:
                try:
                    pdf = pdfium.PdfDocument(str(path))
                except pdfium.PdfiumError:
                    continue
                try:
                    for key in keys:
                        p = self.info[key]
                        if 1 <= p["page"] <= len(pdf):
                            w, h = pdf[p["page"] - 1].get_size()
                            sized[key] = {**p, "w": round(w, 1), "h": round(h, 1)}
                finally:
                    pdf.close()
        for out in self.made:
            if out["img"] not in sized:
                del out["img"], out["boxes"]
        return sized


def _quotes(d: Dossier) -> list[dict[str, Any]]:
    """Every literal quote of a paper once, with the claims or sections it belongs to."""
    found: dict[Key, dict[str, Any]] = {}

    def add(value: object, owner: str, only_new: bool = False) -> None:
        for c in citations(value):
            if only_new and _key(c) in found:
                continue
            text = c.text if len(c.text) <= _LONGEST else c.text[: _LONGEST - 3].rstrip() + "…"
            entry = found.setdefault(
                _key(c), {"t": text, "d": c.location, "r": ROLES.get(c.role, c.role), "de": []}
            )
            if owner not in entry["de"]:
                entry["de"].append(owner)

    for claim in d.claims:
        add(claim, claim.id)
    add(d.data_checks, "datos")
    add(d.stat_checks, "estadistica")
    add(d.reporting, "reporte")
    add(d.unconfirmed, "reporte")
    add(d.corrections, "correcciones")
    add(d, "otros", only_new=True)
    return list(found.values())


def _claim_card(c: ClaimReview) -> dict[str, Any]:
    f = c.findings
    top = _top(f)
    return {
        "id": c.id,
        "texto": c.statement,
        "veredicto": c.verdict,
        "confianza": c.confidence,
        "tipo": c.kind,
        "citas": len(_unique(c)),
        "recalculos": len(c.recalculations),
        "preguntas": len(c.questions),
        "hallazgos": {
            "confirmado": sum(x.status == "confirmado" for x in f),
            "incierto": sum(x.status == "incierto" for x in f),
            "descartado": sum(x.status == "descartado" for x in f),
            "faltante": sum(x.category == "informacion_faltante" for x in f),
            "mayor": sum(x.severity == "mayor" and x.status != "descartado" for x in f),
        },
        "abiertos": sum(x.status != "descartado" for x in f),
        "motivo": c.rationale,
        "cita": {"texto": c.citation.text, "donde": c.citation.location},
        "duda": top.description if top else None,
        "observacion": _observation(top),
        "observaciones": [_observation(x) for x in _open(f)],
    }


def _paper_card(
    d: Dossier, code: str, missing: str | None, quotes: int, receipt: dict[str, Any]
) -> dict[str, Any]:
    statuses = [x.status for x in d.data_checks]
    mismatches = [x.review for x in d.data_checks if x.status == "discrepancia"]
    topic = _TOPIC.match(d.paper_id)
    return {
        "codigo": code,
        "id": d.paper_id,
        "corto": short_name(d.folder, d.title),
        "tema": topic.group(1).replace("_", " ").strip() if topic else d.field,
        "titulo": d.title,
        "campo": d.field,
        "diseno": d.design,
        "resumen": limit_words(d.summary),
        "recomendacion": d.recommendation,
        "recomendacion_label": d.recommendation_label,
        "confianza": d.confidence,
        "motivo": d.rationale,
        "coste": d.run.cost_usd,
        "segundos": d.run.seconds,
        "citas": quotes,
        "archivos": len(d.files),
        "hecho": how(
            receipt,
            d.folder,
            seconds=d.run.seconds,
            cost=d.run.cost_usd,
            quotes=quotes,
            files=len(d.files),
            fallback_models=d.run.models,
        ),
        "datos": {
            "ok": statuses.count("verificado"),
            "fallo": mismatches.count("confirmado"),
            "duda": sum(review in ("incierto", "sin_revisar") for review in mismatches),
            "descartada": mismatches.count("descartado"),
            "no": statuses.count("no_ejecutable"),
        },
        "estadistica": {"total": len(d.stat_checks), "coherentes": sum(s.consistent for s in d.stat_checks)},
        "preguntas": len(d.questions),
        "descartadas": d.dropped_citations,
        "recursos": d.resources,
        "falta": missing,
        "fallido": _failed(d),
        "errores": [sentence(e) for e in d.errors],
        "incidencias": _issues(d),
        "afirmaciones": [_claim_card(c) for c in d.claims],
    }


def _models(dossiers: list[Dossier], receipt: dict[str, Any]) -> list[str]:
    used = list(dict.fromkeys(m for d in dossiers for m in d.run.models))
    listed = [m for m in (receipt.get("modelos") or {}).values() if isinstance(m, str)]
    return [m for m in listed if m in used] + [m for m in used if m not in listed]


def _collection(
    collection: Collection,
    dossiers: list[Dossier],
    receipt: dict[str, Any],
    quotes: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    code_of = paper_codes(dossiers)
    coded, loose = missing_by_code(collection.further_evidence, set(code_of.values()))
    papers = []
    for d in dossiers:
        code = code_of[d.paper_id]
        papers.append(_paper_card(d, code, coded.get(code), len(quotes[code]), receipt))
    codes = {p["codigo"] for p in papers}

    def among(items: list[str]) -> list[str]:
        return sorted({x for x in items if x in codes})

    return {
        "coleccion": {
            "resumen": collection.overview if sum(map(was_read, dossiers)) > 1 else "",
            "segundos": float(receipt.get("segundos", collection.seconds)),
            "coste": float(receipt.get("coste_usd", collection.cost_usd)),
            "hecho": how(
                receipt,
                None,
                seconds=float(receipt.get("segundos", collection.seconds)),
                cost=float(receipt.get("coste_usd", collection.cost_usd)),
                quotes=sum(map(len, quotes.values())),
                files=sum(len(d.files) for d in dossiers),
                fallback_models=_models(dossiers, receipt),
            ),
            "afirmaciones": sum(len(d.claims) for d in dossiers),
            "falta": loose,
            "errores": [sentence(e) for e in collection.errors],
        },
        "etiquetas": {
            "veredicto": dict(VERDICTS),
            "recomendacion": dict(RECOMMENDATIONS),
            "confianza": dict(CONFIDENCES),
        },
        "articulos": papers,
        "conflictos": [
            {"articulos": among(c.papers), "afirmaciones": c.claims, "texto": c.description}
            for c in collection.conflicts
            if len(among(c.papers)) > 1
        ],
        "compartidos": [
            {"articulos": among(s.papers), "recurso": s.resource, "nota": s.note, "base": s.basis}
            for s in collection.shared
            if len(among(s.papers)) > 1
        ],
    }


def _dossiers(
    review_id: str, collection: Collection, dossiers: list[Dossier], receipt: dict[str, Any], sources: Path
) -> dict[str, Any]:
    view = review_view(review_id, dossiers, collection, receipt, sources).model_dump(mode="json")
    pages = _Pages(sources)
    for paper, d in zip(view["papers"], dossiers, strict=True):
        folder = d.folder
        for claim, raw in zip(paper["claims"], d.claims, strict=True):
            claim["kind"] = raw.kind
            claim["confidence"] = raw.confidence
            claim["confidence_reason"] = raw.confidence_reason
            claim["issue"] = _observation(_top(raw.findings))
            claim["findings"] = [_finding(f) for f in _open(raw.findings)]
            claim["recalcs"] = [
                {
                    "description": r.description,
                    "expression": r.expression,
                    "computed": None if r.computed is None else f"{r.computed:.6g}",
                    "reported": r.reported,
                    "matches": r.matches,
                    "review": r.review,
                    "defense": r.defense or "",
                }
                for r in raw.recalculations
            ]
            claim["alternatives"] = raw.alternative_readings
            claim["defense"] = raw.defense or ""
            claim["quote"] = pages.cite(raw.citation, folder)
            claim["evidence"] = [pages.cite(e, folder) for e in raw.evidence]
        paper.update(
            main=_main_file(d),
            failed=_failed(d),
            asks=[{"claim": c.id if c else None, "questions": qs} for c, qs in question_groups(d)],
            summary=limit_words(d.summary),
            design=d.design,
            confidence=d.confidence,
            data=[
                {
                    "goal": x.goal,
                    "status": x.status,
                    "status_label": x.status_label,
                    "review": x.review,
                    "reported": x.reported,
                    "computed": x.computed,
                    "claim": x.claim,
                    "note": x.note or "",
                    "error": x.error or "",
                    "defense": x.defense or "",
                    "severity": x.severity,
                    "code": x.code,
                    "where": pages.cite(x.reported_citation, folder),
                }
                for x in d.data_checks
            ],
            stats=[
                {
                    "kind": s.kind,
                    "reported": s.reported,
                    "recomputed": s.recomputed,
                    "consistent": s.consistent,
                    "review": s.review,
                    "note": s.note,
                    "defense": s.defense or "",
                    "where": pages.cite(s.citation, folder),
                }
                for s in d.stat_checks
            ],
            not_checkable=d.not_checkable,
            reporting=[_entry(r) for r in d.reporting],
            unconfirmed=[_entry(r) for r in d.unconfirmed if r.status != "descartado"],
            dismissed=[w.model_dump(mode="json") for w in withdrawn(d)],
            basis=[c for c in dict.fromkeys(d.recommendation_basis) if c in {x.id for x in d.claims}],
            resources=d.resources,
            cited=[
                {
                    "source": r.source,
                    "reference": r.reference,
                    "cited_at": r.cited_at,
                    "status": r.status,
                    "status_label": CITED_STATUS[r.status],
                    "note": r.note,
                    "files": len(r.files),
                }
                for r in d.cited
            ],
            integrity=_hidden(d),
            corrections=[
                {"effect": c.effect, "where": pages.cite(c.citation, folder)} for c in d.corrections
            ],
            strengths=d.strengths,
            weaknesses=d.weaknesses,
            how=how(
                receipt,
                d.folder,
                seconds=d.run.seconds,
                cost=d.run.cost_usd,
                quotes=paper["quotes"],
                files=len(d.files),
                fallback_models=d.run.models,
            ),
        )
    view["pageInfo"] = pages.measure()
    return view


@lru_cache(maxsize=8)
def _build(review_id: str, folder: Path, stamp: tuple[float, ...], language: Lang) -> dict[str, Any]:
    del stamp
    with speaking(language):
        return _assemble(review_id, folder)


def _assemble(review_id: str, folder: Path) -> dict[str, Any]:
    collection, dossiers, receipt = read_review(folder)
    receipt = {"proveedor": dossiers[0].run.provider if dossiers else "", **receipt}
    codes = paper_codes(dossiers)
    quotes = {codes[d.paper_id]: _quotes(d) for d in dossiers}
    out = _collection(collection, dossiers, receipt, quotes)
    out["citas"] = quotes
    out["dossier"] = _dossiers(review_id, collection, dossiers, receipt, folder / INPUT)
    return out


def screens(review_id: str, folder: Path) -> dict[str, Any]:
    """Everything the collection, paper and dossier screens show for one saved review."""
    files = [folder / "coleccion.json", folder / "ejecucion.json", *folder.glob("*/dossier.json")]
    stamp = tuple(sorted(p.stat().st_mtime for p in files if p.is_file()))
    return _build(review_id, folder, stamp, current())
