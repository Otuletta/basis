import hashlib
import re
from collections import Counter, defaultdict
from typing import Literal

from pydantic import BaseModel

from basis.lang import current, t
from basis.llm.client import LLM
from basis.llm.types import LLMError, Request, Tier
from basis.review import prompts
from basis.review.dossier import Dossier, Language
from basis.review.schemas import CollectionView

_CODE = re.compile(r"^(\d+)")
_WORD = re.compile(r"[^\W_]+")
_GENERIC = """
the of and for in on with from by de la el los las y del en con por para et al
study studies data dataset datasets estudio estudios datos conjunto conjuntos
table tables tabla tablas figure figures figura figuras supplementary supplemental supplement
suplementaria suplementarias suplementario suplementarios material materials materiales
appendix apéndice anexo file files archivo archivos xlsx xls csv tsv txt pdf zip json
code código repository repositorio database base metadata metadatos methods métodos
cohort cohorte cohortes sample samples muestra muestras patients pacientes controls controles
participants participantes subjects sujetos individuals individuos article artículo paper
reference referencia ref github zenodo figshare synapse dryad pubmed central
"""
_STOP = frozenset(_GENERIC.split())
_TECHNIQUES = """
dna rna adn arn cdna mrna mirna snp snps cnv pcr qpcr gwas wgs wes ngs sage rnaseq elisa facs hplc
mri irm fmri pet ct tc eeg ecg bmi imc auc roc fdr doi url csv pdf xlsx txt gbm hiv vih
nih nci nia nhlbi cdc who oms fda ema geo sra ena pdb
"""
_COMMON_ACRONYMS = frozenset(_TECHNIQUES.split())
_EMPTY_FILE = hashlib.sha256(b"").hexdigest()


class PaperRow(BaseModel):
    code: str
    paper_id: str
    title: str
    recommendation_label: str
    confidence_label: str
    verdicts: dict[str, int]
    claims: int
    data_verified: int
    data_failed: int
    data_open: int = 0
    data_not_run: int
    cost_usd: float
    seconds: float


class ConflictEntry(BaseModel):
    papers: list[str]
    claims: list[str]
    description: str


class SharedEntry(BaseModel):
    papers: list[str]
    resource: str
    note: str
    basis: Literal["archivo_identico", "recurso_comun", "lectura_del_modelo"]


class Collection(BaseModel):
    overview: str
    papers: list[PaperRow]
    conflicts: list[ConflictEntry]
    shared: list[SharedEntry]
    further_evidence: list[str]
    cost_usd: float
    seconds: float
    errors: list[str]
    language: Language = "es"


def paper_code(paper_id: str) -> str:
    match = _CODE.match(paper_id)
    return match.group(1) if match else paper_id


def paper_codes(dossiers: list[Dossier]) -> dict[str, str]:
    """Each paper's short code; papers whose numbers would collide keep their whole folder name."""
    counts = Counter(paper_code(d.paper_id) for d in dossiers)
    return {
        d.paper_id: paper_code(d.paper_id) if counts[paper_code(d.paper_id)] == 1 else d.paper_id
        for d in dossiers
    }


def _row(d: Dossier, code: str) -> PaperRow:
    verdicts: dict[str, int] = defaultdict(int)
    for claim in d.claims:
        verdicts[claim.verdict_label] += 1
    status = [c.status for c in d.data_checks]
    mismatches = [c.review for c in d.data_checks if c.status == "discrepancia"]
    return PaperRow(
        code=code,
        paper_id=d.paper_id,
        title=d.title,
        recommendation_label=d.recommendation_label,
        confidence_label=d.confidence_label,
        verdicts=dict(verdicts),
        claims=len(d.claims),
        data_verified=status.count("verificado"),
        data_failed=mismatches.count("confirmado"),
        data_open=sum(review in ("incierto", "sin_revisar") for review in mismatches),
        data_not_run=status.count("no_ejecutable"),
        cost_usd=d.run.cost_usd,
        seconds=d.run.seconds,
    )


def _tokens(name: str) -> frozenset[str]:
    """The name's distinctive words, short acronyms such as UK among them."""
    return frozenset(
        w.lower()
        for w in _WORD.findall(name)
        if w.lower() not in _STOP and (len(w) > 2 or (len(w) == 2 and w.isalpha() and w.isupper()))
    )


def _acronyms(name: str) -> frozenset[str]:
    """Acronyms that name one resource, such as ROSMAP; SNP or RNA name a technique two papers can share
    without sharing any data, and two GEO or PDB entries are different resources."""
    return frozenset(
        w.lower()
        for w in _WORD.findall(name)
        if w.isalpha() and w.isupper() and len(w) > 2 and w.lower() not in _COMMON_ACRONYMS
    )


def _same_resource(
    a: tuple[frozenset[str], frozenset[str]], b: tuple[frozenset[str], frozenset[str]]
) -> bool:
    """Equal names, a name of two or more words inside the other, or a shared acronym such as ROSMAP. Shared
    words alone are not enough: UK Biobank and China Kadoorie Biobank are different resources, and so are
    two Gene Expression Omnibus series."""
    (words_a, caps_a), (words_b, caps_b) = a, b
    smaller, larger = sorted((words_a, words_b), key=len)
    return (
        words_a == words_b
        or (len(smaller) >= 2 and smaller <= larger)
        or bool(words_a & words_b & caps_a & caps_b)
    )


def shared_resources(dossiers: list[Dossier]) -> list[SharedEntry]:
    out: list[SharedEntry] = []
    codes = paper_codes(dossiers)
    by_hash: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for d in dossiers:
        for f in d.files:
            if f.sha256 != _EMPTY_FILE:
                by_hash[f.sha256].append((codes[d.paper_id], f.path))
    for entries in by_hash.values():
        papers = sorted({p for p, _ in entries})
        if len(papers) > 1:
            names = ", ".join(sorted({path for _, path in entries}))
            out.append(
                SharedEntry(
                    papers=papers,
                    resource=names,
                    note=t(
                        "El mismo archivo (idéntico byte a byte) aparece en varias carpetas.",
                        "The same file (byte for byte) appears in several folders.",
                    ),
                    basis="archivo_identico",
                )
            )
    named = [(codes[d.paper_id], r, (_tokens(r), _acronyms(r))) for d in dossiers for r in d.resources]
    named = [n for n in named if n[2][0]]
    parent = list(range(len(named)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, (_, _, name_a) in enumerate(named):
        for j in range(i + 1, len(named)):
            if _same_resource(name_a, named[j][2]):
                parent[root(j)] = root(i)
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(named)):
        groups[root(i)].append(i)
    for members in groups.values():
        papers = sorted({named[i][0] for i in members})
        if len(papers) > 1:
            label = min((named[i][1] for i in members), key=len)
            out.append(
                SharedEntry(
                    papers=papers,
                    resource=label,
                    note=t("Varios artículos nombran este recurso.", "Several papers name this resource."),
                    basis="recurso_comun",
                )
            )
    return out


def _brief(d: Dossier, code: str) -> str:
    lines = [f"## Artículo {code}: {d.title} ({d.design})", f"Recomendación: {d.recommendation}"]
    lines += [f"- {code}-{c.id} [{c.verdict}] {c.statement}" for c in d.claims]
    if d.resources:
        lines.append("Recursos: " + "; ".join(d.resources))
    if d.weaknesses:
        lines.append("Debilidades: " + "; ".join(d.weaknesses[:4]))
    if d.questions:
        lines.append("Preguntas abiertas: " + "; ".join(d.questions[:4]))
    return "\n".join(lines)


def was_read(d: Dossier) -> bool:
    return bool(d.claims or not d.errors)


def _plain(n: int) -> str:
    if n == 0:
        return t("No se pudo revisar ningún artículo.", "No paper could be reviewed.")
    if n == 1:
        return t("Se revisó un artículo.", "One paper was reviewed.")
    return t(f"Se revisaron {n} artículos.", f"{n} papers were reviewed.")


async def build_collection(dossiers: list[Dossier], llm: LLM) -> Collection:
    codes = paper_codes(dossiers)
    rows = [_row(d, codes[d.paper_id]) for d in dossiers]
    shared = shared_resources(dossiers)
    errors: list[str] = []
    conflicts: list[ConflictEntry] = []
    further: list[str] = []
    read = [d for d in dossiers if was_read(d)]
    overview = _plain(len(read))
    known_papers = {codes[d.paper_id] for d in read}
    known_claims = {f"{codes[d.paper_id]}-{c.id}" for d in dossiers for c in d.claims}
    cost = 0.0
    seconds = 0.0
    if len(read) > 1:
        papers = "\n\n".join(_brief(d, codes[d.paper_id]) for d in read)
        request = Request(
            "coleccion",
            Tier.MID,
            prompts.system(),
            [],
            [prompts.COLLECTION.format(papers=papers)],
            CollectionView,
            8_000,
        )
        before = len(llm.calls)
        try:
            view = await llm.ask(request, "coleccion")
            overview = view.overview
            further = view.further_evidence
            for conflict in view.conflicts:
                claims = [c for c in conflict.claims if c in known_claims]
                involved = sorted(
                    {c.rsplit("-", 1)[0] for c in claims} | (set(conflict.papers) & known_papers)
                )
                if len(involved) > 1:
                    conflicts.append(
                        ConflictEntry(papers=involved, claims=claims, description=conflict.description)
                    )
            listed = {(tuple(s.papers), s.resource.lower()) for s in shared}
            for item in view.shared_data:
                papers_ok = sorted(set(item.papers) & known_papers)
                if len(papers_ok) > 1 and (tuple(papers_ok), item.resource.lower()) not in listed:
                    shared.append(
                        SharedEntry(
                            papers=papers_ok,
                            resource=item.resource,
                            note=item.note,
                            basis="lectura_del_modelo",
                        )
                    )
        except LLMError as error:
            errors.append(t(f"Resumen de colección: {error}", f"Collection summary: {error}"))
        calls = llm.calls[before:]
        cost = sum(c.cost for c in calls)
        seconds = sum(c.seconds for c in calls)
    return Collection(
        overview=overview,
        papers=rows,
        conflicts=conflicts,
        shared=shared,
        further_evidence=further,
        cost_usd=round(cost, 4),
        seconds=round(seconds, 1),
        errors=errors,
        language=current().value,
    )
