import asyncio
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ValidationError
from pydantic_core import from_json
from rapidfuzz import fuzz

from basis.anchor import BLOCK_ID, Anchor, EvidenceGate
from basis.checks.numbers import Comparison, compare, evaluate_rounded, matches
from basis.checks.sandbox import RunResult, Workspace
from basis.checks.stats import scan
from basis.ingest.folder import Loaded, file_sha256
from basis.lang import current, t
from basis.llm.client import LLM
from basis.llm.types import Image, LLMError, Part, Request, Tier, reason
from basis.review import prompts
from basis.review.context import Overflow, excerpt, page_image, render_folder
from basis.review.dossier import (
    CONFIDENCES,
    DATA_STATUS,
    RECOMMENDATIONS,
    VERDICTS,
    Citation,
    ClaimReview,
    Confidence,
    CorrectionEntry,
    DataCheck,
    Dossier,
    FileRecord,
    Finding,
    FindingStatus,
    IntegrityNote,
    Recalculation,
    ReportingEntry,
    RunStats,
    StatResult,
    provisional,
)
from basis.review.schemas import (
    ClaimCheck,
    ClaimDraft,
    DataPlan,
    DataTask,
    Defense,
    DefenseBatch,
    Evidence,
    Issue,
    PaperMap,
    RequoteList,
    Synthesis,
)
from basis.sources import BlockKind, CodeFile, DataFile
from basis.text import normalize


def _answer_key(value: str) -> str:
    return re.sub(r"\W", "", value).upper()


@dataclass
class _Charge:
    key: str
    text: str
    evidence: list[Citation]
    checks: str
    apply: Callable[[Defense, list[ClaimReview]], None]


type _Contest = tuple[list[Finding], Defense | LLMError]


_MAX_CLAIMS = 7
_MIN_CLAIMS = 3


def written_claims(text: str) -> tuple[list[ClaimDraft], bool]:
    """The claims the map's stream has finished writing, and whether their list is closed."""
    try:
        data: object = from_json(text, allow_partial="trailing-strings")
    except ValueError:
        return [], False
    if isinstance(data, dict) and isinstance(cast(dict[str, Any], data).get("respuesta"), dict):
        data = cast(dict[str, Any], data)["respuesta"]
    if not isinstance(data, dict):
        return [], False
    body = cast(dict[str, Any], data)
    raw: object = body.get("claims")
    if not isinstance(raw, list):
        return [], False
    closed = list(body)[-1] != "claims"
    items = cast(list[object], raw)
    drafts: list[ClaimDraft] = []
    for item in items if closed else items[:-1]:
        try:
            drafts.append(ClaimDraft.model_validate(item))
        except ValidationError:
            return drafts, False
    return drafts, closed


def _usable(draft: ClaimDraft) -> bool:
    return bool(draft.statement.strip() and draft.quote.strip())


def _completeness(paper_map: PaperMap) -> tuple[int, bool]:
    return sum(_usable(c) for c in paper_map.claims), bool(paper_map.summary.strip())


def _same_claim(a: ClaimDraft, b: ClaimDraft) -> bool:
    if a.source == b.source and fuzz.partial_ratio(normalize(a.quote), normalize(b.quote)) >= 90:
        return True
    return fuzz.ratio(normalize(a.statement), normalize(b.statement)) >= 90


def _more_lines(count: int) -> str:
    if count == 1:
        return t("[… 1 línea más sin mostrar]", "[… 1 more line not shown]")
    return t(f"[… {count} líneas más sin mostrar]", f"[… {count} more lines not shown]")


def data_profiles(files: list[DataFile]) -> str:
    joined = "\n\n".join(d.profile for d in files if not d.error)
    if len(joined) <= _PROFILE_LIMIT:
        return joined
    return (
        joined[:_PROFILE_LIMIT]
        + "\n"
        + t("[… perfiles recortados por longitud]", "[… profiles cut for length]")
    )


def code_listing(files: list[CodeFile], data_paths: list[str]) -> str:
    """Numbered code within a size budget; files that mention one of the data files go first."""
    names = {path.rsplit("/", 1)[-1] for path in data_paths}
    ranked = sorted(files, key=lambda f: not any(n in line for line in f.lines for n in names))
    out = ""
    left = _CODE_BUDGET
    skipped: list[str] = []
    for file in ranked:
        if left <= 0:
            skipped.append(file.path)
            continue
        numbered: list[str] = []
        for i, line in enumerate(file.lines[:_CODE_LINES]):
            shown = line if len(line) <= _CODE_WIDTH else line[:_CODE_WIDTH] + " …"
            text = f"{i + 1:>4}  {shown}"
            left -= len(text) + 1
            if left < 0:
                break
            numbered.append(text)
        if unshown := len(file.lines) - len(numbered):
            numbered.append(_more_lines(unshown))
        out += f"\nCódigo {file.path} ({file.language}):\n" + "\n".join(numbered) + "\n"
    if skipped:
        more = f" y {len(skipped) - _CODE_NAMES} más" if len(skipped) > _CODE_NAMES else ""
        out += f"\nArchivos de código omitidos por longitud: {', '.join(skipped[:_CODE_NAMES])}{more}\n"
    return out


class _ClaimList:
    """Hands each claim over as soon as the map's stream finishes writing it, before the map ends.

    If the stream is retried, the new attempt's claims are handed over only once its list is closed,
    skipping those already sent. Empty claims are never handed over, and a list that closes with fewer
    than three stays open, because the map will be asked for again.
    """

    def __init__(self) -> None:
        self.queue: asyncio.Queue[ClaimDraft | None] = asyncio.Queue()
        self.streamed = False
        self._sent: list[ClaimDraft] = []
        self._length = 0
        self._restarted = False
        self._closed = False

    def watch(self, text: str) -> None:
        self.streamed = True
        self._restarted = self._restarted or len(text) < self._length
        self._length = len(text)
        drafts, closed = written_claims(text)
        drafts = [d for d in drafts if _usable(d)]
        if closed or not self._restarted:
            self._push(drafts, closed and len(drafts) >= _MIN_CLAIMS)

    def settle(self, claims: list[ClaimDraft]) -> None:
        self._push([c for c in claims if _usable(c)], True)

    def _push(self, drafts: list[ClaimDraft], closed: bool) -> None:
        if self._closed:
            return
        if self._restarted:
            fresh = [d for d in drafts if not any(_same_claim(d, s) for s in self._sent)]
        else:
            fresh = drafts[len(self._sent) :]
        for draft in fresh[: _MAX_CLAIMS - len(self._sent)]:
            self._sent.append(draft)
            self.queue.put_nowait(draft)
        if closed or len(self._sent) >= _MAX_CLAIMS:
            self._closed = True
            self.queue.put_nowait(None)


TASK_LIMIT = 6
_OUTCOME: dict[str, FindingStatus] = {"se_mantiene": "confirmado", "se_descarta": "descartado"}
_RANK = {"contradicha": 0, "no_evaluable": 1, "verificada": 2}
_CLAIM_ID = re.compile(r"\bA\d+\b")
_LINES = re.compile(r"#L(\d+)(?:-L(\d+))?")
_PROFILE_LIMIT = 40_000
_EXCERPT_LIMIT = 14_000
_CODE_LINES = 400
_CODE_BUDGET = 60_000
_CODE_WIDTH = 300
_CODE_NAMES = 40
# The four formats together exceed Anthropic's grammar size limit, so two pairs share the folder cache.
_PAIR_MAP = (PaperMap, ClaimCheck)
_PAIR_DATA = (DataPlan, Synthesis)
_FAMILIES: dict[type, tuple[type[BaseModel], ...]] = {
    PaperMap: _PAIR_MAP,
    ClaimCheck: _PAIR_MAP,
    DataPlan: _PAIR_DATA,
    Synthesis: _PAIR_DATA,
}


def _outcome(result: RunResult, reported: str) -> Comparison:
    if not result.ok:
        return Comparison(None, result.error)
    return compare(result.value, reported)


def _shown(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)[:200]


def _silent(_: str) -> None:
    return None


def _unwatched(_: str, __: dict[str, object]) -> None:
    return None


def _confirmed_major_in(claim: ClaimReview) -> bool:
    return any(
        f.category == "problema_documentado" and f.severity == "mayor" and f.status == "confirmado"
        for f in claim.findings
    )


def _ask(claim: ClaimReview, question: str) -> None:
    if question.strip() and question.strip() not in claim.questions:
        claim.questions.append(question.strip())


def _revise(claim: ClaimReview, verdict: str, note: str) -> None:
    """Changes the model's verdict and says why, marking the model's own reasoning as its first reading."""
    if verdict != claim.verdict:
        first = t("Primera lectura: ", "First reading: ")
        if not claim.rationale.startswith(first):
            claim.rationale = first + claim.rationale
        claim.rationale += note
    claim.verdict = verdict
    claim.verdict_label = VERDICTS[verdict]


def _listed(evidence: list[Citation]) -> str:
    return "\n".join(f"- [{c.source}] {c.text}" for c in evidence) or "- (sin citas)"


def _data_entry(finding: Finding) -> ReportingEntry:
    return ReportingEntry(
        category=finding.category,
        topic=t("Datos y código", "Data and code"),
        description=finding.description,
        evidence=finding.evidence,
        status=finding.status,
        defense=finding.defense,
    )


def run_stats(llm: LLM, paper: str, seconds: float) -> RunStats:
    calls = [c for c in llm.calls if c.paper == paper]
    return RunStats(
        provider=llm.provider.value,
        models=sorted({c.model for c in calls}),
        calls=len(calls),
        input_tokens=sum(c.usage.input + c.usage.cache_write for c in calls),
        cached_tokens=sum(c.usage.cache_read for c in calls),
        output_tokens=sum(c.usage.output for c in calls),
        cost_usd=round(sum(c.cost for c in calls), 4),
        seconds=round(seconds, 1),
        notes=list(llm.notes),
    )


def _narrow(target: Finding | ReportingEntry, defense: Defense) -> None:
    """Keeps only the part of an upheld finding that its defender could not explain away."""
    if target.status != "confirmado" or not defense.kept.strip():
        return
    target.description = defense.kept.strip()
    if isinstance(target, Finding) and defense.kept_severity == "menor":
        target.severity = "menor"


def _worse(a: str, b: str) -> str:
    return a if _RANK[a] <= _RANK[b] else b


def _milder(a: str, b: str) -> str:
    return a if _RANK[a] >= _RANK[b] else b


def _minor_left(defense: Defense) -> bool:
    return bool(defense.kept.strip()) and defense.kept_severity == "menor"


def _uphold(
    claim: ClaimReview,
    defense: Defense,
    description: str,
    evidence: list[Citation],
    note: str,
    cleared: bool = False,
) -> Literal["mayor", "menor"]:
    """A number the defender could not explain away becomes a confirmed problem of the claim. When the
    claim's own defender already cleared it, the two disagree, and the claim is not called contradicted."""
    fair = _milder(defense.fair_verdict, "no_evaluable") if cleared else defense.fair_verdict
    weakens = fair != "verificada" and not _minor_left(defense)
    if weakens and _worse(fair, claim.verdict) != claim.verdict:
        _revise(claim, fair, note)
    severity = "mayor" if weakens else "menor"
    kept = defense.kept.strip()
    claim.findings.append(
        Finding(
            category="problema_documentado",
            severity=severity,
            description=f"{description} {kept}" if kept else description,
            evidence=evidence,
            status="confirmado",
            defense=defense.reason,
        )
    )
    return severity


class PaperReview:
    def __init__(
        self,
        loaded: Loaded,
        llm: LLM,
        notify: Callable[[str], None] | None = None,
        watch: Callable[[str, dict[str, object]], None] | None = None,
    ) -> None:
        self.notify: Callable[[str], None] = notify or _silent
        self.watch: Callable[[str, dict[str, object]], None] = watch or _unwatched
        self.loaded = loaded
        self.folder = loaded.folder
        self.llm = llm
        self.pid = self.folder.paper_id
        self.gate = EvidenceGate(self.folder.documents, loaded.tables, self.folder.code)
        self.shared: list[Part] = [render_folder(self.folder)]
        self.dropped = 0
        self.errors: list[str] = []
        self.questions: list[str] = []
        self.stats = scan(self.folder.documents)
        self.overflow = Overflow(self.folder)
        self._unverified: dict[int, str] = {}
        self._cleared: set[int] = set()

    def file_of(self, source: str) -> str | None:
        if "#" in source or "!" in source or not re.match(r"^[A-Z]\d*:", source):
            return source.split("#")[0].split("!")[0]
        doc = self.folder.document(source.split(":")[0])
        return self.folder.relative(doc.path) if doc else None

    def location(self, source: str, page: int | None) -> str:
        if "#fila=" in source:
            path, row = source.split("#fila=")
            return t(f"{path}, fila {row}", f"{path}, row {row}")
        if source.endswith("#encabezado"):
            return t(
                f"{source.removesuffix('#encabezado')}, encabezado",
                f"{source.removesuffix('#encabezado')}, header",
            )
        if match := _LINES.search(source):
            path = source.split("#")[0]
            if match.group(2):
                return t(
                    f"{path}, líneas {match.group(1)} a {match.group(2)}",
                    f"{path}, lines {match.group(1)} to {match.group(2)}",
                )
            return t(f"{path}, línea {match.group(1)}", f"{path}, line {match.group(1)}")
        name = self.file_of(source)
        if name is None:
            return source
        return t(f"{name}, página {page}", f"{name}, page {page}") if page else name

    def cite(self, source: str, quote: str, role: str) -> Citation | None:
        anchor: Anchor = self.gate.anchor(source, quote)
        if not anchor.ok or not anchor.blocks:
            self.dropped += 1
            return None
        first = anchor.blocks[0]
        return Citation(
            source=first,
            location=self.location(first, anchor.page),
            file=self.file_of(first),
            text=anchor.text,
            role=role,
            status=anchor.status.value,
            page=anchor.page,
            boxes=anchor.boxes,
        )

    def cite_all(self, evidence: list[Evidence]) -> tuple[list[Citation], int]:
        before = self.dropped
        cited = [c for e in evidence if (c := self.cite(e.source, e.quote, e.role))]
        unique: dict[tuple[str, str], Citation] = {}
        for c in cited:
            unique.setdefault((c.source, c.text), c)
        return list(unique.values()), self.dropped - before

    def request[T: Any](
        self,
        task: str,
        tier: Tier,
        prompt: list[Part],
        schema: type[T],
        shared: bool = True,
        max_tokens: int = 12_000,
    ) -> Request[Any]:
        family = _FAMILIES.get(schema, ()) if shared else ()
        heads_long_chain = task in ("mapa", "datos") or tier is Tier.TOP
        return Request(
            task,
            tier,
            prompts.system(),
            self.shared if shared else [],
            prompt,
            schema,
            max_tokens,
            family,
            priority=0 if heads_long_chain else 1,
        )

    def _stat_lines(self) -> str:
        if not self.stats:
            return "Ninguna."
        lines = []
        for s in self.stats[:25]:
            state = "coherente" if s.consistent else "INCOHERENTE"
            lines.append(
                f'- [{s.block_id}] "{s.quote}": reportado {s.reported}, recalculado {s.recomputed} → {state}'
            )
        return "\n".join(lines)

    def _images(self, pages: list[int]) -> list[Part]:
        paper = self.folder.document("A")
        out: list[Part] = []
        if paper is None or not paper.path.lower().endswith(".pdf"):
            return out
        for page in sorted(set(pages))[:2]:
            try:
                image: Image | None = page_image(paper.path, page)
            except Exception as error:
                self.errors.append(
                    t(
                        f"No se pudo preparar la imagen de la página {page}: {error}",
                        f"Could not prepare the image of page {page}: {error}",
                    )
                )
                continue
            if image is not None:
                out.append(image)
        return out

    def _candidates(self, source: str, quote: str) -> list[str]:
        target = normalize(quote)
        scored = [
            (fuzz.partial_ratio(target, normalize(b.text)), b.id)
            for d in self.folder.documents
            for b in d.blocks
            if b.kind not in (BlockKind.FURNITURE, BlockKind.REFERENCE) and len(b.text) >= 40
        ]
        best = [block_id for score, block_id in sorted(scored, reverse=True)[:2] if score >= 60]
        return list(dict.fromkeys([source, *best] if self.folder.find_block(source) else best))

    async def _anchor(self, position: int, draft: ClaimDraft) -> Citation | None:
        citation = self.cite(draft.source, draft.quote, "afirmacion")
        if citation:
            return citation
        blocks = self._candidates(draft.source, draft.quote)
        if blocks:
            item = (
                f'### {position}. {draft.statement}\nCita propuesta: [{draft.source}] "{draft.quote}"\n'
                f"Fragmento:\n{excerpt(self.folder, blocks, radius=0)}"
            )
            try:
                fixed = await self.llm.ask(
                    self.request(
                        "recita",
                        Tier.FAST,
                        [prompts.REQUOTE.format(items=item)],
                        RequoteList,
                        shared=False,
                        max_tokens=4_000,
                    ),
                    self.pid,
                )
                for answer in fixed.items:
                    if answer.index == position and answer.quote.strip():
                        citation = self.cite(answer.source, answer.quote, "afirmacion") or citation
            except LLMError as error:
                self.errors.append(t(f"Reubicación de citas: {error}", f"Relocating quotes: {error}"))
        if citation is None:
            self.errors.append(
                t(
                    f"Afirmación descartada por cita no verificable: {draft.statement[:120]}",
                    f"Claim dropped because its quote could not be verified: {draft.statement[:120]}",
                )
            )
        return citation

    async def _map(self, listed: _ClaimList) -> PaperMap:
        paper_map = await self._ask_map(prompts.paper_map(), listed)
        found, summarized = _completeness(paper_map)
        if found < _MIN_CLAIMS or not summarized:
            try:
                again = await self._ask_map(prompts.paper_map() + prompts.MAP_AGAIN, listed)
            except LLMError as error:
                self.errors.append(t(f"Segundo mapa: {error}", f"Second map: {error}"))
            else:
                if _completeness(again) > (found, summarized):
                    paper_map = again
        paper_map.claims = [c for c in paper_map.claims if _usable(c)]
        listed.settle(paper_map.claims)
        self.watch("titulo", {"titulo": paper_map.title})
        return paper_map

    async def _ask_map(self, prompt: str, listed: _ClaimList) -> PaperMap:
        request = self.request("mapa", Tier.MID, [prompt], PaperMap, max_tokens=16_000)
        request.progress = listed.watch
        return await self.llm.ask(request, self.pid)

    def _reporting_candidates(self, paper_map: PaperMap) -> list[ReportingEntry]:
        candidates: list[ReportingEntry] = []
        for item in paper_map.reporting:
            evidence, _ = self.cite_all(item.evidence)
            if item.category == "problema_documentado" and not evidence:
                continue
            candidates.append(
                ReportingEntry(
                    category=item.category, topic=item.topic, description=item.description, evidence=evidence
                )
            )
        return candidates

    async def _textual_stage(
        self, mapped: asyncio.Task[PaperMap], stat_results: list[StatResult]
    ) -> tuple[list[ReportingEntry], list[tuple[_Charge, Defense]]]:
        candidates = self._reporting_candidates(await mapped)
        charges = self._textual_charges(stat_results, candidates)
        return candidates, await self._defend_split(charges, "defensa_texto", size=3)

    def _claim_prompt(self, number: int, claim: ClaimDraft) -> list[Part]:
        extra = "Comprobaciones deterministas del sistema sobre el texto:\n" + self._stat_lines() + "\n"
        related = self.overflow.related(f"{claim.quote} {claim.statement} {claim.evidence_hint}")
        if related:
            extra += (
                "Fragmentos del material suplementario que no cupo completo arriba "
                f"y que parecen relacionados con esta afirmación:\n{related}\n"
            )
        text = prompts.CLAIM.format(
            number=number,
            statement=claim.statement,
            source=claim.source,
            quote=claim.quote,
            hint=claim.evidence_hint or "no indicada",
            extra=extra,
        )
        return [text, *self._images(claim.figure_pages)]

    async def _data(
        self, claims: list[ClaimDraft], defend: Callable[[tuple[int, int], _Charge], None]
    ) -> tuple[list[DataCheck], list[Finding], list[str]]:
        """Each charge goes to its defender as soon as it exists, without waiting for the other checks."""
        folder = self.folder
        if not folder.data and not folder.code:
            return (
                [],
                [],
                [
                    t(
                        "La carpeta no incluye datos ni código para recalcular resultados.",
                        "The folder includes no data or code to recalculate results.",
                    )
                ],
            )
        readable = [d for d in folder.data if not d.error]
        profiles = data_profiles(readable) or "Sin datos legibles."
        code = code_listing(folder.code, [d.path for d in folder.data])
        claim_list = "\n".join(f"{i + 1}. {c.statement}" for i, c in enumerate(claims))
        limit = TASK_LIMIT
        prompt = prompts.DATA.format(claims=claim_list, profiles=profiles, code=code, limit=limit)
        plan = await self.llm.ask(
            self.request("datos", Tier.MID, [prompt], DataPlan, max_tokens=16_000), self.pid
        )
        findings = [
            f
            for issue in plan.issues
            if (f := self._finding(issue)) and any(not BLOCK_ID.match(c.source) for c in f.evidence)
        ]
        code_findings = [f for f in findings if f.category == "problema_documentado"]
        tasks = [t for t in plan.tasks if "tabla(" in t.code or any(d.path in t.code for d in readable)]
        planned = tasks[:limit] if readable else []
        for j, finding in enumerate(code_findings):
            defend((1, j), self._code_charge(f"H{len(planned) + j + 1}", finding))
        if not planned:
            return [], findings, plan.not_checkable
        statements = {i: c.statement for i, c in enumerate(claims, start=1)}
        workspace = Workspace({d.path: folder.locate(d.path) for d in readable})

        async def checked(index: int, task: DataTask) -> DataCheck | None:
            check = await self._run_task(workspace, task, profiles)
            if check and check.status == "discrepancia":
                defend((0, index), self._data_charge(f"H{index + 1}", check, statements, code_findings))
            return check

        try:
            results = await asyncio.gather(
                *(checked(i, t) for i, t in enumerate(planned)), return_exceptions=True
            )
        finally:
            workspace.close()
        checks: list[DataCheck] = []
        for result in results:
            if isinstance(result, BaseException):
                self.errors.append(
                    t(f"Comprobación de datos: {reason(result)}", f"Data check: {reason(result)}")
                )
            elif result is not None:
                checks.append(result)
        return checks, findings, plan.not_checkable

    async def _run_task(self, workspace: Workspace, task: DataTask, profiles: str) -> DataCheck | None:
        reported = self.cite(task.reported_source, task.reported_quote, "contexto")
        if reported is None:
            return None
        code = task.code
        result = await workspace.run(code)
        outcome = _outcome(result, task.reported)
        if not result.ok or outcome.retry:
            repair = prompts.REPAIR.format(
                goal=task.goal,
                code=code,
                error=result.error if not result.ok else f"El código se ejecutó, pero {outcome.note}",
                profiles=profiles[:12_000],
            )
            try:
                fixed = await self.llm.ask(
                    self.request("reparacion", Tier.FAST, [repair], DataPlan, shared=False), self.pid
                )
                if fixed.tasks:
                    code = fixed.tasks[0].code
                    result = await workspace.run(code)
                    outcome = _outcome(result, task.reported)
            except LLMError as error:
                self.errors.append(t(f"Reparación de código: {error}", f"Code repair: {error}"))
        check = DataCheck(
            claim=task.claim,
            goal=task.goal,
            status="no_ejecutable",
            status_label=DATA_STATUS["no_ejecutable"],
            reported=task.reported,
            reported_citation=reported,
            computed=None,
            code=code,
        )
        if not result.ok:
            check.error = result.error
            return check
        check.computed = _shown(result.value)
        if outcome.ok is None:
            check.error = t(
                f"El código se ejecutó, pero el resultado no es comparable: {outcome.note}",
                f"The code ran, but the result cannot be compared: {outcome.note}",
            )
            return check
        check.status = "verificado" if outcome.ok else "discrepancia"
        check.status_label = DATA_STATUS[check.status]
        check.note = outcome.note or None
        return check

    def _finding(self, issue: Issue) -> Finding | None:
        evidence, _ = self.cite_all(issue.evidence)
        if issue.category == "problema_documentado" and not evidence:
            return None
        return Finding(
            category=issue.category, severity=issue.severity, description=issue.description, evidence=evidence
        )

    def _recalc(self, items: list[Any]) -> list[Recalculation]:
        out: list[Recalculation] = []
        for item in items:
            inputs, _ = self.cite_all(item.inputs)
            computed: float | None
            try:
                value, spread = evaluate_rounded(item.expression)
                # float() refuses complex results, such as a negative number raised to 0.5.
                computed = float(value)
                ok = matches(computed, item.reported, spread, item.expression)
            except (ValueError, ZeroDivisionError, OverflowError, SyntaxError, TypeError):
                computed, ok = None, None
            out.append(
                Recalculation(
                    description=item.description,
                    expression=item.expression,
                    computed=computed,
                    reported=item.reported,
                    matches=ok,
                    inputs=inputs,
                )
            )
        return out

    def _claim_review(
        self,
        number: int,
        draft: ClaimDraft,
        citation: Citation,
        check: ClaimCheck | LLMError,
    ) -> ClaimReview:
        review = ClaimReview(
            id=f"A{number}",
            number=number,
            statement=draft.statement,
            kind=draft.kind,
            role=draft.role,
            citation=citation,
            verdict="no_evaluable",
            verdict_label=VERDICTS["no_evaluable"],
            confidence="baja",
            confidence_label=CONFIDENCES["baja"],
            confidence_reason=t(
                "La verificación automática no pudo completarse.",
                "The automatic check could not be completed.",
            ),
            rationale=t(
                "No se obtuvo una evaluación válida del modelo para esta afirmación.",
                "The model gave no valid assessment of this claim.",
            ),
            evidence=[],
            recalculations=[],
            findings=[],
            alternative_readings=[],
            questions=[],
        )
        if isinstance(check, LLMError):
            self._unverified[number] = t(
                "La verificación automática no pudo completarse.",
                "The automatic check could not be completed.",
            )
            return review
        review.evidence, review.dropped_citations = self.cite_all(check.evidence)
        review.recalculations = self._recalc(check.recalculations)
        review.findings = [f for issue in check.issues if (f := self._finding(issue))]
        review.alternative_readings = check.alternative_readings
        review.questions = check.questions
        review.verdict = check.verdict
        review.rationale = check.rationale
        supporting = [c for c in review.evidence if c.role == "apoya"]
        if review.verdict == "verificada" and not supporting:
            _revise(
                review,
                "no_evaluable",
                t(
                    " (Las citas de apoyo propuestas no pudieron verificarse en la carpeta,"
                    " así que no se da por verificada.)",
                    " (The proposed supporting quotes could not be verified in the folder,"
                    " so the claim is not marked as verified.)",
                ),
            )
            self._unverified[number] = t(
                "Las citas de apoyo propuestas no pudieron verificarse en la carpeta.",
                "The proposed supporting quotes could not be verified in the folder.",
            )
        contradicted = any(c.role == "contradice" for c in review.evidence) or any(
            f.category == "problema_documentado" for f in review.findings
        )
        if review.verdict == "contradicha" and not contradicted:
            _revise(
                review,
                "no_evaluable",
                t(
                    " (No quedó evidencia verificable de la contradicción.)",
                    " (No verifiable evidence of the contradiction remained.)",
                ),
            )
            self._unverified[number] = t(
                "La contradicción propuesta no pudo verificarse en la carpeta.",
                "The proposed contradiction could not be verified in the folder.",
            )
        review.verdict_label = VERDICTS[review.verdict]
        return review

    def _confidence(self, claim: ClaimReview, data: list[DataCheck]) -> tuple[Confidence, str]:
        mine = [d for d in data if d.claim == claim.number]
        if claim.number in self._unverified:
            return "baja", self._unverified[claim.number]
        confirmed = any(
            f.category == "problema_documentado" and f.status == "confirmado" for f in claim.findings
        )
        doubtful = any(f.status == "incierto" for f in claim.findings)
        failed = any(d.status == "discrepancia" and d.review == "confirmado" for d in mine)
        if claim.verdict == "no_evaluable" and not (confirmed or doubtful or failed):
            return (
                "media",
                t(
                    "La carpeta no contiene lo necesario; la incertidumbre es del material, no del juicio.",
                    "The folder lacks what is needed; the uncertainty lies in the material, "
                    "not the judgement.",
                ),
            )
        if failed:
            level: Confidence = "alta" if claim.verdict == "contradicha" else "media"
            reason = t(
                "Los datos de la carpeta no reproducen una cifra publicada y la revisión adversarial lo "
                "confirmó.",
                "The folder's data do not reproduce a published figure, and the adversarial review "
                "confirmed it.",
            )
        elif any(d.status == "verificado" for d in mine):
            level = "alta"
            reason = t(
                "Una cifra de esta afirmación se recalculó con los datos de la carpeta y coincide.",
                "A figure of this claim was recalculated from the folder's data and matches.",
            )
        elif any(r.matches for r in claim.recalculations):
            level = "media"
            reason = t(
                "Las cifras citadas cuadran entre sí, pero ninguna se recalculó con datos.",
                "The quoted figures agree with each other, but none was recalculated from data.",
            )
        elif len(claim.evidence) >= 2:
            level = "media"
            reason = t(
                "Evidencia textual y de tablas verificada, sin recálculo con datos.",
                "Text and table evidence verified, with no recalculation from data.",
            )
        else:
            level = "baja"
            reason = t("Poca evidencia verificable.", "Little verifiable evidence.")
        open_ = ("incierto", "sin_revisar")
        data_gap = any(d.status == "discrepancia" and d.review in open_ for d in mine)
        if data_gap or any(r.matches is False and r.review in open_ for r in claim.recalculations):
            level = "baja" if level == "baja" else "media"
            reason = (
                t(
                    "Una comprobación con los datos de la carpeta da otra cifra y la carpeta no permite "
                    "saber por qué.",
                    "A check with the folder's data gives a different figure, and the folder cannot "
                    "settle why.",
                )
                if data_gap
                else t(
                    "Un recálculo con las cifras citadas no reproduce una cifra publicada y la diferencia "
                    "sigue sin explicar.",
                    "A recalculation from the quoted figures does not reproduce a published figure and the "
                    "difference remains unexplained.",
                )
            )
        if doubtful:
            level = "media" if level == "alta" else "baja"
            reason += t(" Hay dudas sin resolver.", " Open questions remain.")
        return level, reason

    async def _defend(
        self, claim_text: str, finding: str, evidence: list[Citation], checks: str, blocks: list[str]
    ) -> Defense | LLMError:
        prompt = prompts.DEFENSE.format(
            claim=claim_text,
            finding=finding,
            evidence=_listed(evidence),
            checks=checks or "Ninguna.",
            excerpt=self._context(blocks, radius=2),
        )
        request = self.request("defensa", Tier.TOP, [prompt], Defense, shared=False, max_tokens=8_000)
        try:
            return await self.llm.ask(request, self.pid)
        except LLMError as error:
            return error
        except Exception as error:
            return LLMError(f"{type(error).__name__}: {error}")

    def _context(self, blocks: list[str], radius: int) -> str:
        text = excerpt(self.folder, list(dict.fromkeys(blocks)), radius=radius)[:_EXCERPT_LIMIT]
        readme = self.folder.readme.strip()
        if readme:
            text = f"README de la carpeta:\n{readme[:3_000]}\n\n{text}"
        return text or "(sin fragmentos)"

    async def _defend_batch(
        self, charges: list[_Charge], task: str, tier: Tier = Tier.TOP
    ) -> list[tuple[_Charge, Defense]]:
        if not charges:
            return []
        items = [
            f"### {c.key}\nHallazgo: {c.text}\nEvidencia verificada:\n{_listed(c.evidence)}\n"
            f"{c.checks}".strip()
            for c in charges
        ]
        blocks = [e.source for c in charges for e in c.evidence if BLOCK_ID.match(e.source)]
        prompt = prompts.DEFENSE_BATCH.format(
            items="\n\n".join(items), excerpt=self._context(blocks, radius=1)
        )
        request = self.request(task, tier, [prompt], DefenseBatch, shared=False, max_tokens=12_000)
        try:
            batch = await self.llm.ask(request, self.pid)
        except Exception as error:
            self.errors.append(t(f"Defensa: {reason(error)}", f"Defence: {reason(error)}"))
            return []
        answers = {_answer_key(item.id): item for item in batch.items}
        pairs = [(c, answers[_answer_key(c.key)]) for c in charges if _answer_key(c.key) in answers]
        if len(pairs) < len(charges):
            missing = len(charges) - len(pairs)
            self.errors.append(
                t(
                    f"Defensa: el modelo no respondió a {missing} de {len(charges)} hallazgos",
                    f"Defence: the model did not answer {missing} of {len(charges)} findings",
                )
            )
        return pairs

    async def _defend_split(
        self, charges: list[_Charge], task: str, size: int
    ) -> list[tuple[_Charge, Defense]]:
        count = -(-len(charges) // size)
        groups = [charges[len(charges) * i // count : len(charges) * (i + 1) // count] for i in range(count)]
        answered = await asyncio.gather(*(self._defend_batch(group, task) for group in groups))
        return [pair for answers in answered for pair in answers]

    async def _contest(self, claim: ClaimReview) -> _Contest | None:
        serious = [
            f for f in claim.findings if f.category == "problema_documentado" and f.severity == "mayor"
        ]
        if claim.verdict != "contradicha" and not serious:
            return None
        text = "; ".join(f.description for f in serious) or claim.rationale
        cites = [c for f in serious for c in f.evidence] + [c for c in claim.evidence if c.role != "apoya"]
        calc = "\n".join(
            f"- {r.description}: {r.expression} = {r.computed} (reportado {r.reported})"
            for r in claim.recalculations
        )
        blocks = [claim.citation.source, *[c.source for c in cites]]
        return serious, await self._defend(claim.statement, text, cites, calc, blocks)

    def _data_charge(
        self, key: str, check: DataCheck, statements: dict[int, str], code_findings: list[Finding]
    ) -> _Charge:
        context = "\n".join(
            f"- Otro hallazgo del revisor sobre datos y código: {f.description}" for f in code_findings
        )
        claim = statements.get(check.claim)
        about = f"Afirmación {check.claim}: «{claim}». " if claim is not None else ""
        return _Charge(
            key=key,
            text=f"{about}Al recalcular «{check.goal}» con los datos de la carpeta se obtiene "
            f"{check.computed}, pero el artículo reporta {check.reported}. {check.note or ''}".strip(),
            evidence=[check.reported_citation, *[c for f in code_findings for c in f.evidence]],
            checks=f"Código ejecutado por el revisor:\n{check.code}\n{context}",
            apply=lambda d, claims: self._apply_data_defense(check, d, claims),
        )

    def _code_charge(self, key: str, finding: Finding) -> _Charge:
        cited = {c.file for c in finding.evidence}
        code = code_listing([f for f in self.folder.code if f.path in cited], [])
        profiles = data_profiles([d for d in self.folder.data if d.path in cited])
        shown = [part.strip() for part in (code, profiles) if part.strip()]
        return _Charge(
            key=key,
            text=finding.description,
            evidence=finding.evidence,
            checks="Archivos citados, tal como los vio el revisor:\n" + "\n\n".join(shown) if shown else "",
            apply=lambda d, _: self._apply_status(finding, d),
        )

    def _textual_charges(
        self, stat_results: list[StatResult], reporting: list[ReportingEntry]
    ) -> list[_Charge]:
        charges: list[_Charge] = []
        for result in stat_results:
            if not result.consistent:
                charges.append(
                    _Charge(
                        key=f"H{len(charges) + 1}",
                        text=f"Comprobación automática ({result.kind}): {result.note} Reportado "
                        f"{result.reported}; recalculado {result.recomputed or 'fuera del intervalo'}.",
                        evidence=[result.citation],
                        checks="",
                        apply=lambda d, _, result=result: self._apply_stat_defense(result, d),
                    )
                )
        for entry in reporting:
            if entry.category == "problema_documentado":
                charges.append(
                    _Charge(
                        key=f"H{len(charges) + 1}",
                        text=f"{entry.topic}: {entry.description}",
                        evidence=entry.evidence,
                        checks="",
                        apply=lambda d, _, entry=entry: self._apply_status(entry, d),
                    )
                )
        return charges

    def _recalc_charges(self, claim: ClaimReview) -> list[_Charge]:
        charges: list[_Charge] = []
        for recalc in claim.recalculations:
            if recalc.matches is False:
                charges.append(
                    _Charge(
                        key=f"H{len(charges) + 1}",
                        text=f"Afirmación {claim.number}: «{claim.statement}». Al recalcular "
                        f"«{recalc.description}» con las cifras citadas, {recalc.expression} da "
                        f"{recalc.computed:.6g}, pero el artículo reporta {recalc.reported}.",
                        evidence=recalc.inputs,
                        checks="",
                        apply=lambda d, _, recalc=recalc: self._apply_recalc_defense(claim, recalc, d),
                    )
                )
        return charges

    def _minor_charges(self, claim: ClaimReview) -> list[_Charge]:
        charges: list[_Charge] = []
        for finding in claim.findings:
            if finding.category == "problema_documentado" and finding.severity == "menor":
                charges.append(
                    _Charge(
                        key=f"H{len(charges) + 1}",
                        text=f"Afirmación {claim.number}: «{claim.statement}». {finding.description}",
                        evidence=finding.evidence,
                        checks="",
                        apply=lambda d, _, finding=finding: self._apply_minor(claim, finding, d),
                    )
                )
        return charges

    async def _claim_stage(
        self, listed: _ClaimList, kept: asyncio.Future[list[tuple[ClaimDraft, Citation]]]
    ) -> tuple[list[ClaimReview], list[_Contest | None], list[tuple[_Charge, Defense]]]:
        """Checks each claim as soon as it is anchored and hands the complete list over through `kept`.

        A map that did not stream left no cache behind, so its claims start staggered once all are known.
        """
        failures: dict[int, LLMError] = {}
        reviewed: list[int] = []
        anchored: list[tuple[ClaimDraft, Citation]] = []

        def announce() -> None:
            self.watch("afirmaciones", {"encontradas": len(anchored), "comprobadas": len(reviewed)})
            if anchored and kept.done() and len(reviewed) == len(anchored):
                self.notify(t("Revisión adversarial de los hallazgos", "Adversarial review of the findings"))

        async def review(
            number: int, draft: ClaimDraft, citation: Citation, pending: Awaitable[ClaimCheck | LLMError]
        ) -> tuple[ClaimReview, _Contest | None, list[tuple[_Charge, Defense]]]:
            try:
                check = await pending
                claim = self._claim_review(number, draft, citation, check)
            except Exception as error:
                check = LLMError(reason(error))
                claim = self._claim_review(number, draft, citation, check)
            if isinstance(check, LLMError):
                failures[number] = check
            reviewed.append(number)
            announce()
            contest, minor, recalcs = await asyncio.gather(
                self._contest(claim),
                self._defend_batch(self._minor_charges(claim), "defensa_menores", Tier.MID),
                self._defend_batch(self._recalc_charges(claim), "defensa_recalculos"),
            )
            return claim, contest, minor + recalcs

        def request(number: int, draft: ClaimDraft) -> Request[Any]:
            prompt = self._claim_prompt(number, draft)
            return self.request(f"afirmacion_{number}", Tier.MID, prompt, ClaimCheck)

        tasks: list[asyncio.Task[tuple[ClaimReview, _Contest | None, list[tuple[_Charge, Defense]]]]] = []
        async with asyncio.TaskGroup() as group:
            position = 0
            while (draft := await listed.queue.get()) is not None:
                citation = await self._anchor(position, draft)
                position += 1
                if citation is None:
                    continue
                anchored.append((draft, citation))
                announce()
                if listed.streamed:
                    number = len(anchored)
                    pending = self.llm.staggered([request(number, draft)], self.pid, warm=True)[0]
                    tasks.append(group.create_task(review(number, draft, citation, pending)))
            if not kept.done():
                kept.set_result(list(anchored))
            if not listed.streamed:
                requests = [request(i, d) for i, (d, _) in enumerate(anchored, start=1)]
                staggered = self.llm.staggered(requests, self.pid)
                tasks = [
                    group.create_task(review(i, draft, citation, pending))
                    for i, ((draft, citation), pending) in enumerate(
                        zip(anchored, staggered, strict=True), start=1
                    )
                ]
            announce()
        self.errors.extend(
            t(f"Afirmación {n}: {failures[n]}", f"Claim {n}: {failures[n]}") for n in sorted(failures)
        )
        results = [t.result() for t in tasks]
        return [c for c, _, _ in results], [c for _, c, _ in results], [p for _, _, m in results for p in m]

    async def _data_stage(
        self, drafts: list[ClaimDraft]
    ) -> tuple[list[DataCheck], list[Finding], list[str], list[tuple[_Charge, Defense]]]:
        started: list[tuple[tuple[int, int], asyncio.Task[list[tuple[_Charge, Defense]]]]] = []
        async with asyncio.TaskGroup() as group:

            def defend(order: tuple[int, int], charge: _Charge) -> None:
                started.append((order, group.create_task(self._defend_batch([charge], "defensa_datos"))))

            try:
                data, general, not_checkable = await self._data(drafts, defend)
            except Exception as error:
                self.errors.append(
                    t(f"Comprobación de datos: {reason(error)}", f"Data check: {reason(error)}")
                )
                for _, task in started:
                    task.cancel()
                return [], [], [], []
        answers = [pair for _, task in sorted(started, key=lambda s: s[0]) for pair in task.result()]
        return data, general, not_checkable, answers

    def _settle(
        self,
        claims: list[ClaimReview],
        contests: list[_Contest | None],
        *answered: list[tuple[_Charge, Defense]],
    ) -> None:
        for claim, contest in zip(claims, contests, strict=True):
            if contest is None:
                continue
            serious, defense = contest
            if isinstance(defense, Defense):
                self._apply_claim_defense(claim, defense, serious)
            else:
                self.errors.append(t(f"Defensa: {defense}", f"Defence: {defense}"))
                self._undefended(claim)
        for answers in answered:
            for charge, defense in answers:
                charge.apply(defense, claims)

    def _undefended(self, claim: ClaimReview) -> None:
        if claim.verdict == "contradicha":
            _revise(
                claim,
                "no_evaluable",
                t(
                    " (La revisión adversarial no pudo completarse; no se mantiene la contradicción.)",
                    " (The adversarial review could not be completed; the contradiction is not upheld.)",
                ),
            )
        self._unverified[claim.number] = t(
            "La revisión adversarial de esta afirmación no pudo completarse.",
            "The adversarial review of this claim could not be completed.",
        )

    def _apply_minor(self, claim: ClaimReview, finding: Finding, defense: Defense) -> None:
        finding.status = _OUTCOME.get(defense.outcome, "incierto")
        finding.defense = defense.reason
        _narrow(finding, defense)
        if finding.status == "incierto":
            _ask(claim, defense.question)

    def _apply_status(self, target: Finding | ReportingEntry, defense: Defense) -> None:
        target.status = _OUTCOME.get(defense.outcome, "incierto")
        target.defense = defense.reason
        _narrow(target, defense)
        if target.status == "incierto" and defense.question.strip():
            self.questions.append(defense.question.strip())

    def _apply_stat_defense(self, result: StatResult, defense: Defense) -> None:
        result.review = _OUTCOME.get(defense.outcome, "incierto")
        result.defense = defense.reason
        if result.review == "incierto" and defense.question.strip():
            self.questions.append(defense.question.strip())

    def _apply_data_defense(self, check: DataCheck, defense: Defense, claims: list[ClaimReview]) -> None:
        check.review = _OUTCOME.get(defense.outcome, "incierto")
        check.defense = defense.reason
        owner = next((c for c in claims if c.number == check.claim), None)
        if check.review == "descartado":
            return
        if owner is None:
            if check.review == "incierto" and defense.question.strip():
                self.questions.append(defense.question.strip())
            check.severity = "menor" if check.review == "confirmado" else None
            return
        if check.review == "incierto":
            _ask(owner, defense.question)
            return
        check.severity = _uphold(
            owner,
            defense,
            t(
                f"El recálculo con los datos de la carpeta da {check.computed}, no {check.reported}, "
                f"para «{check.goal}».",
                f"Recalculating from the folder's data gives {check.computed}, not {check.reported}, "
                f"for “{check.goal}”.",
            ),
            [check.reported_citation],
            t(
                " (Los datos de la carpeta no reproducen una cifra reportada.)",
                " (The folder's data do not reproduce a reported figure.)",
            ),
            cleared=owner.number in self._cleared,
        )

    def _apply_recalc_defense(self, claim: ClaimReview, recalc: Recalculation, defense: Defense) -> None:
        recalc.review = _OUTCOME.get(defense.outcome, "incierto")
        recalc.defense = defense.reason
        if recalc.review == "incierto":
            _ask(claim, defense.question)
        if recalc.review != "confirmado":
            return
        _uphold(
            claim,
            defense,
            t(
                f"Con las cifras citadas, {recalc.expression} da {recalc.computed:.6g}, "
                f"no {recalc.reported}, para «{recalc.description}».",
                f"With the quoted figures, {recalc.expression} gives {recalc.computed:.6g}, not "
                f"{recalc.reported}, for “{recalc.description}”.",
            ),
            recalc.inputs,
            t(
                " (Un recálculo con las cifras citadas no reproduce una cifra publicada.)",
                " (A recalculation from the quoted figures does not reproduce a published figure.)",
            ),
            cleared=claim.number in self._cleared,
        )

    def _apply_claim_defense(self, claim: ClaimReview, defense: Defense, serious: list[Finding]) -> None:
        claim.defense = defense.reason
        status = _OUTCOME.get(defense.outcome, "incierto")
        for f in serious:
            f.status = status
        if status == "confirmado" and defense.kept.strip() and serious:
            # The defender judged these findings together, so what survives of them is one finding.
            first, rest = serious[0], serious[1:]
            first.evidence = [c for f in serious for c in f.evidence]
            claim.findings = [f for f in claim.findings if not any(f is r for r in rest)]
            _narrow(first, defense)
        if status == "descartado":
            self._cleared.add(claim.number)
        if claim.verdict == "contradicha":
            if status == "confirmado":
                fair = defense.fair_verdict
                verdict = _milder(fair, "no_evaluable") if _minor_left(defense) else fair
                note = t(
                    " (Tras la revisión adversarial el problema se mantiene, pero no contradice la "
                    "afirmación.)",
                    " (After the adversarial review the problem stands, but it does not contradict the "
                    "claim.)",
                )
            elif status == "descartado" and defense.fair_verdict == "verificada":
                verdict = "verificada"
                note = t(
                    " (La revisión adversarial encontró una explicación que la carpeta respalda.)",
                    " (The adversarial review found an explanation that the folder supports.)",
                )
            else:
                verdict = "no_evaluable"
                note = t(
                    " (La revisión adversarial no pudo confirmar la contradicción.)",
                    " (The adversarial review could not confirm the contradiction.)",
                )
            if verdict == "verificada" and not any(c.role == "apoya" for c in claim.evidence):
                verdict = "no_evaluable"
                note = t(
                    " (La revisión adversarial descartó la contradicción, pero ninguna cita de apoyo pudo "
                    "verificarse.)",
                    " (The adversarial review cleared the contradiction, but no supporting quote could be "
                    "verified.)",
                )
            _revise(claim, verdict, note)
        if status == "incierto":
            _ask(claim, defense.question)
        claim.verdict_label = VERDICTS[claim.verdict]

    def _findings_text(
        self,
        claims: list[ClaimReview],
        data: list[DataCheck],
        general: list[Finding],
        reporting: list[ReportingEntry],
    ) -> str:
        lines: list[str] = []
        for c in claims:
            lines.append(f"{c.id} [{c.verdict}] ({c.role}) {c.statement}")
            for f in c.findings:
                if f.status != "descartado":
                    lines.append(f"   - {f.category}/{f.severity}/{f.status}: {f.description}")
            for r in c.recalculations:
                if r.matches is False and r.review in ("incierto", "sin_revisar"):
                    lines.append(f"   - recálculo sin explicar ({r.review}): {r.description}")
        for d in data:
            owner = f" (A{d.claim})" if d.claim else ""
            lines.append(f"Datos{owner}: {d.goal} → {d.status} (revisión: {d.review})")
        for f in general:
            if f.status != "descartado":
                lines.append(f"General {f.category}/{f.severity}/{f.status}: {f.description}")
        for r in reporting:
            lines.append(f"Reporte ({r.category}): {r.topic}: {r.description}")
        return "\n".join(lines)

    @staticmethod
    def _confirmed_major(claims: list[ClaimReview], data: list[DataCheck], general: list[Finding]) -> bool:
        return (
            any(f.status == "confirmado" and f.severity == "mayor" for c in claims for f in c.findings)
            or any(d.review == "confirmado" and d.severity == "mayor" for d in data)
            or any(f.status == "confirmado" and f.severity == "mayor" for f in general)
        )

    @staticmethod
    def _recommend(synthesis: Synthesis, claims: list[ClaimReview]) -> tuple[str, list[str], str]:
        choice = synthesis.recommendation
        known = {c.id for c in claims}
        basis = list(
            dict.fromkeys(i for item in synthesis.basis for i in _CLAIM_ID.findall(item) if i in known)
        )
        decisive = [c.id for c in claims if c.role == "central" and _confirmed_major_in(c)]
        note = ""
        if choice == "rechazar" and not decisive:
            choice = "revision_mayor"
            note = t(
                " (No se recomienda rechazar: ningún problema mayor confirmado"
                " afecta a una afirmación central.)",
                " (Rejection is not recommended: no confirmed major problem affects a central claim.)",
            )
        elif choice in ("aceptar", "revision_menor") and decisive:
            choice = "revision_mayor"
            basis = decisive
            if len(decisive) == 1:
                which = t(f"{decisive[0]}, afirmación central, tiene", f"{decisive[0]}, a central claim, has")
            else:
                which = t(
                    f"{', '.join(decisive[:-1])} y {decisive[-1]}, afirmaciones centrales, tienen",
                    f"{', '.join(decisive[:-1])} and {decisive[-1]}, central claims, have",
                )
            note = t(
                f" (La recomendación sube a revisión mayor: {which} un problema mayor confirmado.)",
                f" (The recommendation rises to major revision: {which} a confirmed major problem.)",
            )
        return choice, basis, note

    def _overall(self, claims: list[ClaimReview]) -> Confidence:
        if not claims:
            return "baja"
        weights = {"alta": 1.0, "media": 0.6, "baja": 0.3}
        score = sum(
            weights[c.confidence] * (0.5 if c.verdict == "no_evaluable" else 1.0) for c in claims
        ) / len(claims)
        return "alta" if score >= 0.75 else "media" if score >= 0.45 else "baja"

    def _files(self) -> list[FileRecord]:
        records = [
            FileRecord(path=self.folder.relative(d.path), sha256=file_sha256(Path(d.path)))
            for d in self.folder.documents
        ]
        records += [FileRecord(path=d.path, sha256=d.sha256) for d in self.folder.data]
        records += [FileRecord(path=c.path, sha256=c.sha256) for c in self.folder.code]
        return records

    def _integrity(self) -> list[IntegrityNote]:
        return [
            IntegrityNote(document=h.doc, page=h.page, reason=h.reason, text=h.text[:400])
            for d in self.folder.documents
            for h in d.hidden
        ]

    def _stat_results(self) -> list[StatResult]:
        out: list[StatResult] = []
        for s in self.stats:
            citation = self.cite(s.block_id, s.quote, "contexto")
            if citation:
                out.append(
                    StatResult(
                        kind=s.kind,
                        citation=citation,
                        reported=s.reported,
                        recomputed=s.recomputed,
                        consistent=s.consistent,
                        note=s.note,
                    )
                )
        return out

    async def _synthesis(
        self,
        claims: list[ClaimReview],
        data: list[DataCheck],
        general: list[Finding],
        reporting: list[ReportingEntry],
    ) -> Synthesis:
        if not claims:
            self.errors.append(
                t(
                    "Ninguna afirmación pudo anclarse a una cita literal del artículo.",
                    "No claim could be anchored to a literal quote from the paper.",
                )
            )
            return Synthesis(
                recommendation="revision_mayor",
                rationale=t(
                    "Sin afirmaciones comprobadas no hay dictamen; la recomendación es provisional y de baja "
                    "confianza.",
                    "With no checked claims there is no assessment; the recommendation is provisional and "
                    "low-confidence.",
                ),
                basis=[],
                strengths=[],
                weaknesses=[],
            )
        findings_text = self._findings_text(claims, data, general, reporting)
        try:
            self.notify(t("Redactando la recomendación", "Writing the recommendation"))
            return await self.llm.ask(
                self.request(
                    "sintesis", Tier.MID, [prompts.SYNTHESIS.format(findings=findings_text)], Synthesis
                ),
                self.pid,
            )
        except Exception as error:
            self.errors.append(t(f"Síntesis: {reason(error)}", f"Synthesis: {reason(error)}"))
            major = self._confirmed_major(claims, data, general)
            return Synthesis(
                recommendation="revision_mayor" if major else "revision_menor",
                rationale=t(
                    "Sin síntesis automática; la recomendación sale de los problemas confirmados.",
                    "No automatic synthesis; the recommendation follows from the confirmed problems.",
                ),
                basis=[],
                strengths=[],
                weaknesses=[],
            )

    def _fallback(self, error: Exception, seconds: float) -> Dossier:
        paper = self.folder.paper if any(d.role.value == "paper" for d in self.folder.documents) else None
        return provisional(
            paper_id=self.pid,
            folder=self.folder.root.name,
            title=paper.blocks[0].text[:200] if paper and paper.blocks else self.pid,
            summary=t(
                "No fue posible completar la revisión automática de este artículo.",
                "The automatic review of this paper could not be completed.",
            ),
            rationale=t(
                "El sistema no pudo evaluar las afirmaciones; la recomendación es provisional"
                " y de baja confianza.",
                "The system could not assess the claims; the recommendation is provisional "
                "and low-confidence.",
            ),
            errors=[*self.errors, reason(error)],
            run=run_stats(self.llm, self.pid, seconds),
            stat_checks=self._stat_results(),
            integrity=self._integrity(),
            files=self._files(),
            dropped_citations=self.dropped,
            cited=self.folder.cited,
        )

    async def run(self) -> Dossier:
        clock = time.perf_counter()
        try:
            return await self._run(clock)
        except Exception as error:
            while isinstance(error, ExceptionGroup) and error.exceptions:
                error = error.exceptions[0]
            return self._fallback(error, time.perf_counter() - clock)

    async def _run(self, clock: float) -> Dossier:
        self.notify(t("Mapeando el artículo", "Mapping the paper"))
        stat_results = self._stat_results()
        listed = _ClaimList()
        kept: asyncio.Future[list[tuple[ClaimDraft, Citation]]] = asyncio.get_running_loop().create_future()
        async with asyncio.TaskGroup() as group:
            mapped = group.create_task(self._map(listed))
            textual = group.create_task(self._textual_stage(mapped, stat_results))
            claim_stage = group.create_task(self._claim_stage(listed, kept))
            drafts = await kept
            self.notify(
                t(
                    f"Verificando {len(drafts)} afirmaciones y los datos",
                    f"Checking {len(drafts)} claims and the data",
                )
            )
            data_stage = group.create_task(self._data_stage([d for d, _ in drafts]))
        paper_map = mapped.result()
        reporting_candidates, textual_answers = textual.result()
        claims, contests, minor = claim_stage.result()
        if claims and all(c.role != "central" for c in claims):
            claims[0].role = "central"
        data, general, not_checkable, technical = data_stage.result()

        for check in data:
            if check.status == "verificado":
                owner = next((c for c in claims if c.number == check.claim), None)
                if owner and check.reported_citation.source not in {e.source for e in owner.evidence}:
                    owner.evidence.append(check.reported_citation.model_copy(update={"role": "apoya"}))
        self._settle(claims, contests, technical, textual_answers, minor)
        for claim in claims:
            claim.confidence, claim.confidence_reason = self._confidence(claim, data)
            claim.confidence_label = CONFIDENCES[claim.confidence]

        reporting = [
            entry
            for entry in reporting_candidates
            if entry.category == "informacion_faltante" or entry.status == "confirmado"
        ]
        covered = {c.source for e in reporting if e.category == "problema_documentado" for c in e.evidence}
        for result in stat_results:
            if result.review == "confirmado" and result.citation.source not in covered:
                reporting.append(
                    ReportingEntry(
                        category="problema_documentado",
                        topic=t("Coherencia estadística", "Statistical consistency"),
                        description=t(
                            f"{result.note} Reportado {result.reported}; recalculado "
                            f"{result.recomputed or 'fuera del intervalo'}.",
                            f"{result.note} Reported {result.reported}; recalculated "
                            f"{result.recomputed or 'outside the interval'}.",
                        ),
                        evidence=[result.citation],
                        status="confirmado",
                        defense=result.defense,
                    )
                )
        reporting += [
            _data_entry(f)
            for f in general
            if f.status == "confirmado" or f.category == "informacion_faltante"
        ]
        dismissed = [
            e
            for e in reporting_candidates
            if e.category == "problema_documentado" and e.status != "confirmado"
        ]
        dismissed += [
            _data_entry(f)
            for f in general
            if f.category == "problema_documentado" and f.status != "confirmado"
        ]
        corrections = [
            CorrectionEntry(citation=c, effect=note.effect)
            for note in paper_map.corrections
            if (c := self.cite(note.source, note.quote, "contexto"))
        ]

        synthesis = await self._synthesis(claims, data, general, reporting)
        recommendation, basis, note = self._recommend(synthesis, claims)
        asked = [q.strip() for c in claims for q in c.questions] + self.questions
        questions = list(dict.fromkeys(q for q in asked if q))
        overall = self._overall(claims)
        decided = any(c.role == "central" and _confirmed_major_in(c) for c in claims) or any(
            f.category == "problema_documentado" and f.severity == "mayor" and f.status == "confirmado"
            for f in general
        )
        if overall == "alta" and recommendation in ("revision_mayor", "rechazar") and not decided:
            overall = "media"
        return Dossier(
            paper_id=self.pid,
            folder=self.folder.root.name,
            title=paper_map.title,
            field=paper_map.field,
            design=paper_map.design,
            summary=paper_map.summary,
            claims=claims,
            data_checks=data,
            not_checkable=not_checkable,
            stat_checks=stat_results,
            reporting=reporting,
            unconfirmed=dismissed,
            corrections=corrections,
            integrity=self._integrity(),
            questions=questions,
            recommendation=recommendation,
            recommendation_label=RECOMMENDATIONS[recommendation],
            recommendation_basis=basis,
            confidence=overall,
            confidence_label=CONFIDENCES[overall],
            rationale=synthesis.rationale + note,
            strengths=synthesis.strengths,
            weaknesses=synthesis.weaknesses,
            resources=paper_map.resources,
            files=self._files(),
            dropped_citations=self.dropped,
            errors=self.errors,
            run=run_stats(self.llm, self.pid, time.perf_counter() - clock),
            cited=self.folder.cited,
            language=current().value,
        )
