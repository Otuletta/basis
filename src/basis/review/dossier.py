from typing import Literal

from pydantic import BaseModel, Field

from basis.lang import Labels, current
from basis.sources import Box, CitedResource

VERDICTS = Labels(
    {
        "verificada": "Verificada (Verified)",
        "contradicha": "Contradicha (Contradicted)",
        "no_evaluable": "No evaluable (Cannot be assessed)",
    },
    {"verificada": "Verified", "contradicha": "Contradicted", "no_evaluable": "Cannot be assessed"},
)
RECOMMENDATIONS = Labels(
    {
        "aceptar": "Aceptar (Accept)",
        "revision_menor": "Revisión menor (Minor revision)",
        "revision_mayor": "Revisión mayor (Major revision)",
        "rechazar": "Rechazar (Reject)",
    },
    {
        "aceptar": "Accept",
        "revision_menor": "Minor revision",
        "revision_mayor": "Major revision",
        "rechazar": "Reject",
    },
)
CONFIDENCES = Labels(
    {"alta": "Alta (High)", "media": "Media (Medium)", "baja": "Baja (Low)"},
    {"alta": "High", "media": "Medium", "baja": "Low"},
)
DATA_STATUS = Labels(
    {
        "verificado": "Verificado (Verified)",
        "discrepancia": "No coincide (Does not match)",
        "no_ejecutable": "No se pudo ejecutar (Could not run)",
    },
    {"verificado": "Verified", "discrepancia": "Does not match", "no_ejecutable": "Could not run"},
)
Language = Literal["es", "en"]

Confidence = Literal["alta", "media", "baja"]
FindingStatus = Literal["confirmado", "incierto", "descartado", "sin_revisar"]


class Citation(BaseModel):
    source: str
    location: str
    file: str | None = None
    text: str
    role: str
    status: str
    page: int | None = None
    boxes: list[Box] = Field(default_factory=list[Box])


class Recalculation(BaseModel):
    description: str
    expression: str
    computed: float | None
    reported: str
    matches: bool | None
    inputs: list[Citation]
    review: FindingStatus = "sin_revisar"
    defense: str | None = None


class Finding(BaseModel):
    category: str
    severity: str
    description: str
    evidence: list[Citation]
    status: FindingStatus = "sin_revisar"
    defense: str | None = None


class ClaimReview(BaseModel):
    id: str
    number: int
    statement: str
    kind: str
    role: Literal["central", "secundaria"] = "central"
    citation: Citation
    verdict: str
    verdict_label: str
    confidence: Confidence
    confidence_label: str
    confidence_reason: str
    rationale: str
    evidence: list[Citation]
    recalculations: list[Recalculation]
    findings: list[Finding]
    alternative_readings: list[str]
    questions: list[str]
    defense: str | None = None
    dropped_citations: int = 0


class DataCheck(BaseModel):
    claim: int
    goal: str
    status: Literal["verificado", "discrepancia", "no_ejecutable"]
    status_label: str
    reported: str
    reported_citation: Citation
    computed: str | None
    code: str
    error: str | None = None
    note: str | None = None
    review: FindingStatus = "sin_revisar"
    defense: str | None = None
    severity: Literal["menor", "mayor"] | None = None


class StatResult(BaseModel):
    kind: str
    citation: Citation
    reported: str
    recomputed: str
    consistent: bool
    note: str
    review: FindingStatus = "sin_revisar"
    defense: str | None = None


class ReportingEntry(BaseModel):
    category: str
    topic: str
    description: str
    evidence: list[Citation]
    status: FindingStatus = "sin_revisar"
    defense: str | None = None


class CorrectionEntry(BaseModel):
    citation: Citation
    effect: str


class IntegrityNote(BaseModel):
    document: str
    page: int
    reason: str
    text: str


class FileRecord(BaseModel):
    path: str
    sha256: str


class RunStats(BaseModel):
    provider: str
    models: list[str]
    calls: int
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    cost_usd: float
    seconds: float
    notes: list[str] = Field(default_factory=list[str])


class Dossier(BaseModel):
    paper_id: str
    folder: str
    title: str
    field: str
    design: str
    summary: str
    claims: list[ClaimReview]
    data_checks: list[DataCheck]
    not_checkable: list[str]
    stat_checks: list[StatResult]
    reporting: list[ReportingEntry]
    unconfirmed: list[ReportingEntry] = Field(default_factory=list[ReportingEntry])
    corrections: list[CorrectionEntry]
    integrity: list[IntegrityNote]
    questions: list[str]
    recommendation: str
    recommendation_label: str
    recommendation_basis: list[str] = Field(default_factory=list[str])
    confidence: Confidence
    confidence_label: str
    rationale: str
    strengths: list[str]
    weaknesses: list[str]
    resources: list[str]
    files: list[FileRecord]
    dropped_citations: int
    errors: list[str]
    run: RunStats
    cited: list[CitedResource] = Field(default_factory=list[CitedResource])
    language: Language = "es"


def provisional(
    paper_id: str,
    folder: str,
    title: str,
    summary: str,
    rationale: str,
    errors: list[str],
    run: RunStats,
    stat_checks: list[StatResult] | None = None,
    integrity: list[IntegrityNote] | None = None,
    files: list[FileRecord] | None = None,
    dropped_citations: int = 0,
    cited: list[CitedResource] | None = None,
) -> Dossier:
    """The dossier of a review that could not finish: a cautious major revision with low confidence."""
    return Dossier(
        paper_id=paper_id,
        folder=folder,
        title=title,
        field="",
        design="",
        summary=summary,
        claims=[],
        data_checks=[],
        not_checkable=[],
        stat_checks=stat_checks or [],
        reporting=[],
        corrections=[],
        integrity=integrity or [],
        questions=[],
        recommendation="revision_mayor",
        recommendation_label=RECOMMENDATIONS["revision_mayor"],
        confidence="baja",
        confidence_label=CONFIDENCES["baja"],
        rationale=rationale,
        strengths=[],
        weaknesses=[],
        resources=[],
        files=files or [],
        dropped_citations=dropped_citations,
        errors=errors,
        run=run,
        cited=cited or [],
        language=current().value,
    )
