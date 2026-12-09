from basis.lang import Lang, speaking, t
from basis.render.common import (
    CATEGORIES,
    CATEGORY_TITLES,
    CLAIM_ROLES,
    FINDING_STATUS,
    MATCH,
    ROLES,
    SEVERITIES,
    SHARED_BASIS,
    STAT_KINDS,
    Recorded,
    decisive,
    duration,
    limit_words,
    money,
    question_groups,
    where,
)
from basis.review.collection import Collection
from basis.review.dossier import DATA_STATUS, Citation, ClaimReview, DataCheck, Dossier, Finding
from basis.sources import CITED_STATUS


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _quoted(text: str) -> str:
    return t(f"«{text}»", f"“{text}”")


def _quote(citation: Citation, prefix: str = "") -> str:
    status = MATCH.get(citation.status, citation.status)
    return f"{prefix}> {_quoted(citation.text)}  \n{prefix}> — *{where(citation)}* ({status})"


def _agrees(ok: bool | None, review: str) -> str:
    if ok is None:
        return "—"
    if ok:
        return t("sí", "yes")
    if review == "descartado":
        return t("no, explicado (ver defensor)", "no, explained (see defender)")
    return f"**no** ({FINDING_STATUS.get(review, review)})"


def _evidence(items: list[Citation]) -> list[str]:
    lines: list[str] = []
    for c in items:
        lines += [f"- **{ROLES.get(c.role, c.role).capitalize()}**", "", _quote(c, "  "), ""]
    return lines


def _findings(items: list[Finding]) -> list[str]:
    lines: list[str] = []
    for f in items:
        label = f"{CATEGORIES.get(f.category, f.category)}, {SEVERITIES.get(f.severity, f.severity)}"
        lines.append(f"- **{label}** ({FINDING_STATUS.get(f.status, f.status)}): {f.description}")
        if f.defense:
            lines.append(t(f"  - Defensor: {f.defense}", f"  - Defender: {f.defense}"))
        for c in f.evidence:
            lines += ["", _quote(c, "  "), ""]
    return lines


def _checks(items: list[tuple[int, DataCheck]]) -> list[str]:
    lines = [
        t(
            "**Comprobaciones con los datos de la carpeta** (sección 4)",
            "**Checks with the folder's data** (section 4)",
        ),
        "",
    ]
    for i, x in items:
        line = t(
            f"- Comprobación {i}: {x.goal} — reportado {x.reported}, recalculado {x.computed or '—'} · "
            f"{DATA_STATUS[x.status]}",
            f"- Check {i}: {x.goal} — reported {x.reported}, recalculated {x.computed or '—'} · "
            f"{DATA_STATUS[x.status]}",
        )
        if x.status == "discrepancia":
            line += f" · {FINDING_STATUS.get(x.review, x.review)}"
        lines.append(line)
    return [*lines, ""]


def _claim(claim: ClaimReview, checks: list[tuple[int, DataCheck]]) -> list[str]:
    lines = [
        f"### {claim.id}. {claim.statement}",
        "",
        t(
            f"**Veredicto:** {claim.verdict_label} · **Confianza:** {claim.confidence_label} · ",
            f"**Verdict:** {claim.verdict_label} · **Confidence:** {claim.confidence_label} · ",
        )
        + CLAIM_ROLES[claim.role].capitalize(),
        "",
    ]
    if claim.confidence_reason:
        lines += [f"*{claim.confidence_reason}*", ""]
    lines += [claim.rationale, ""]
    if claim.evidence:
        lines += [t("**Evidencia verificada**", "**Verified evidence**"), "", *_evidence(claim.evidence)]
    else:
        lines += [
            t(
                "**Evidencia verificada:** ninguna cita pudo comprobarse literalmente en la carpeta.",
                "**Verified evidence:** no quote could be matched verbatim in the folder.",
            ),
            "",
        ]
    if claim.recalculations:
        lines += [
            t("**Recálculos**", "**Recalculations**"),
            "",
            t(
                "| Qué | Expresión | Resultado | Reportado | ¿Coincide? |",
                "| What | Expression | Result | Reported | Matches? |",
            ),
            "|---|---|---|---|---|",
        ]
        for r in claim.recalculations:
            computed = f"{r.computed:.6g}" if r.computed is not None else t("no calculable", "not computable")
            lines.append(
                f"| {_cell(r.description)} | `{_cell(r.expression)}` | {computed} | {_cell(r.reported)} "
                f"| {_agrees(r.matches, r.review)} |"
            )
        lines.append("")
        defended = [r for r in claim.recalculations if r.defense]
        lines += [
            t(
                f"- Defensor sobre «{r.description}»: {r.defense}",
                f"- Defender on “{r.description}”: {r.defense}",
            )
            for r in defended
        ]
        if defended:
            lines.append("")
    if checks:
        lines += _checks(checks)
    kept = [f for f in claim.findings if f.status != "descartado"]
    if kept:
        lines += [t("**Hallazgos**", "**Findings**"), "", *_findings(kept), ""]
    if withdrawn := len(claim.findings) - len(kept):
        lines += [
            t(
                f"*Sospechas retiradas por el defensor: {withdrawn} (en los anexos).*",
                f"*Suspicions withdrawn by the defender: {withdrawn} (see the appendices).*",
            ),
            "",
        ]
    if claim.alternative_readings:
        lines += [t("**Lecturas alternativas consideradas**", "**Alternative readings considered**"), ""]
        lines += [f"- {r}" for r in claim.alternative_readings]
        lines.append("")
    if claim.defense:
        lines += [
            t(f"**Revisión del defensor:** {claim.defense}", f"**Defender's review:** {claim.defense}"),
            "",
        ]
    if claim.dropped_citations:
        lines += [
            t(
                f"*Citas propuestas que no se pudieron verificar y se descartaron: {claim.dropped_citations}.*",
                f"*Proposed quotes that could not be verified and were dropped: {claim.dropped_citations}.*",
            ),
            "",
        ]
    return lines


def dossier_markdown(d: Dossier, recorded: Recorded | None = None) -> str:
    """recorded is given when the dossier comes from a replay, which calls no model and costs nothing."""
    with speaking(Lang(d.language)):
        return _dossier(d, recorded)


def _run_lines(d: Dossier, recorded: Recorded | None) -> list[str]:
    run = d.run
    lines = [
        t(
            f"- Proveedor: {run.provider} · modelos: {', '.join(run.models) or '—'}",
            f"- Provider: {run.provider} · models: {', '.join(run.models) or '—'}",
        )
    ]
    if recorded is None:
        return [
            *lines,
            t(
                f"- Llamadas: {run.calls} · tokens de entrada: {run.input_tokens:,} · en caché: "
                f"{run.cached_tokens:,} · de salida: {run.output_tokens:,}",
                f"- Calls: {run.calls} · input tokens: {run.input_tokens:,} · cached: {run.cached_tokens:,} "
                f"· output: {run.output_tokens:,}",
            ),
            t(
                f"- Coste: {money(run.cost_usd)} · tiempo: {duration(run.seconds)}",
                f"- Cost: {money(run.cost_usd)} · time: {duration(run.seconds)}",
            ),
        ]
    lines.append(
        t(
            f"- Repetición de una revisión grabada: {run.calls} respuestas grabadas, sin llamar a ningún modelo "
            f"ni coste · tiempo: {duration(run.seconds)}",
            f"- Replay of a recorded review: {run.calls} recorded replies, without calling any model and at no "
            f"cost · time: {duration(run.seconds)}",
        )
    )
    cost, seconds = recorded.papers.get(d.folder, (None, None))
    if cost is not None and seconds is not None:
        lines.append(
            t(
                f"- La revisión grabada de este artículo costó {money(cost)} y tardó {duration(seconds)}",
                f"- The recorded review of this paper cost {money(cost)} and took {duration(seconds)}",
            )
        )
    elif recorded.cost is not None and recorded.seconds is not None:
        lines.append(
            t(
                f"- La revisión grabada completa costó {money(recorded.cost)} y tardó "
                f"{duration(recorded.seconds)}",
                f"- The whole recorded review cost {money(recorded.cost)} and took {duration(recorded.seconds)}",
            )
        )
    return lines


def _dossier(d: Dossier, recorded: Recorded | None = None) -> str:
    lines = [
        f"# {d.title}",
        "",
        t(
            f"**Carpeta:** `{d.folder}` · **Campo:** {d.field} · **Diseño:** {d.design}",
            f"**Folder:** `{d.folder}` · **Field:** {d.field} · **Design:** {d.design}",
        ),
        "",
        t(
            f"**Recomendación:** {d.recommendation_label} · **Confianza:** {d.confidence_label}",
            f"**Recommendation:** {d.recommendation_label} · **Confidence:** {d.confidence_label}",
        ),
        "",
        t(
            "*Cómo leerlo. Cada cita se encontró en el archivo y la página indicados (páginas del archivo PDF) "
            "y se copia de su capa de texto, con los guiones de final de línea; la etiqueta que la acompaña dice "
            "si coincide palabra por palabra, y el código tras la página, como A:4.6, señala el bloque de texto. "
            "Cada sospecha que acusa a los autores pasa a un segundo modelo, el defensor, que busca una "
            "explicación inocente: «confirmado tras revisión» significa que la sospecha se sostuvo, «sin "
            "confirmar» que quedó como pregunta para los autores, y «sin revisión adversarial» marca lo que no "
            "acusa a nadie, como la información que falta. El defensor solo ve fragmentos del texto alrededor de "
            "las citas: cuando dice que algo no aparece en estos fragmentos, se refiere a ellos, no a la carpeta "
            "entera. `basis auditar` vuelve a comprobar todas las citas "
            "sin llamar a ningún modelo.*",
            "*How to read it. Every quote was found in the file and on the page shown (pages of the PDF file) "
            "and is copied from its text layer, line-break hyphens included; its label says whether it matches "
            "word for word, and the code after the page, such as A:4.6, marks the block of text. Every "
            "suspicion that accuses the authors goes to a second model, the defender, which looks for an "
            "innocent explanation: “confirmed after review” means the suspicion held, “unconfirmed” that it "
            "became a question for the authors, and “no adversarial review” marks what accuses no one, such as "
            "missing information. The defender sees only excerpts of the text around the quotes: when it says "
            "something does not appear in these fragments, it means those excerpts, not the whole folder. "
            "`basis audit` checks every quote again without calling any model.*",
        ),
        "",
        t("## 1. Resumen", "## 1. Summary"),
        "",
        limit_words(d.summary),
        "",
        t("## 2. Afirmaciones principales", "## 2. Main claims"),
        "",
    ]
    for c in d.claims:
        lines += [
            f"{c.number}. **{c.statement}** — {c.verdict_label} · {CLAIM_ROLES[c.role]}",
            "",
            _quote(c.citation, "   "),
            "",
        ]
    if not d.claims:
        lines += [
            t(
                "No se pudieron extraer afirmaciones verificables.",
                "No verifiable claims could be extracted.",
            ),
            "",
        ]

    lines += [t("## 3. Verificación de la evidencia", "## 3. Evidence check"), ""]
    numbered = list(enumerate(d.data_checks, start=1))
    for c in d.claims:
        lines += _claim(c, [(i, x) for i, x in numbered if x.claim == c.number])

    lines += [t("## 4. Datos y código", "## 4. Data and code"), ""]
    if d.cited:
        lines += [
            t("**Recursos citados fuera de la carpeta**", "**Cited resources outside the folder**"),
            "",
            t(
                "Lo obtenido se cita bajo `descargas/`; basis lo guarda en su caché, nunca en la carpeta del "
                "artículo.",
                "What was fetched is cited under `descargas/` (downloads); basis keeps it in its own cache, never "
                "in the paper's folder.",
            ),
            "",
            t(
                "| Recurso | Fuente | Citado en | Estado | Detalle |",
                "| Resource | Source | Cited in | Status | Detail |",
            ),
            "|---|---|---|---|---|",
        ]
        for r in d.cited:
            status = CITED_STATUS[r.status]
            lines.append(
                f"| {_cell(r.reference)} | {r.source} | {r.cited_at} | {status} | {_cell(r.note or '—')} |"
            )
        lines.append("")
    if d.data_checks:
        lines += [
            t(
                "| Afirmación | Comprobación | Reportado | Recalculado | Estado | Revisión |",
                "| Claim | Check | Reported | Recalculated | Status | Review |",
            ),
            "|---|---|---|---|---|---|",
        ]
        for check in d.data_checks:
            claim = f"A{check.claim}" if check.claim else "General"
            lines.append(
                f"| {claim} | {_cell(check.goal)} | {_cell(check.reported)} | {_cell(check.computed or '—')} "
                f"| {DATA_STATUS[check.status]} | {FINDING_STATUS.get(check.review, check.review)} |"
            )
        lines.append("")
        for i, check in enumerate(d.data_checks, start=1):
            lines += [
                t(
                    f"<details><summary>Comprobación {i}: {check.goal}</summary>",
                    f"<details><summary>Check {i}: {check.goal}</summary>",
                ),
                "",
            ]
            lines += [t("Valor reportado:", "Reported value:"), "", _quote(check.reported_citation), ""]
            if check.error:
                lines += [
                    t(f"Error al ejecutar: `{_cell(check.error)}`", f"Run error: `{_cell(check.error)}`"),
                    "",
                ]
            if check.note:
                lines += [t(f"Nota: {check.note}", f"Note: {check.note}"), ""]
            if check.defense:
                lines += [t(f"Defensor: {check.defense}", f"Defender: {check.defense}"), ""]
            lines += ["```python", check.code, "```", "", "</details>", ""]
    else:
        lines += [
            t(
                "No se ejecutaron comprobaciones con los datos de la carpeta.",
                "No checks were run on the folder's data.",
            ),
            "",
        ]
    if d.not_checkable:
        lines += [
            t(
                "**No comprobable con los archivos disponibles**",
                "**Not checkable with the available files**",
            ),
            "",
        ]
        lines += [f"- {item}" for item in d.not_checkable]
        lines.append("")
    if d.stat_checks:
        lines += [
            t(
                "**Coherencia estadística (comprobación automática sin modelo)**",
                "**Statistical consistency (automatic check, no model)**",
            ),
            "",
            t(
                "| Tipo | Dónde | Reportado | Recalculado | Coherente |",
                "| Type | Where | Reported | Recalculated | Consistent |",
            ),
            "|---|---|---|---|---|",
        ]
        for s in d.stat_checks:
            lines.append(
                f"| {STAT_KINDS.get(s.kind, s.kind)} | {where(s.citation)} | {_cell(s.reported)} "
                f"| {_cell(s.recomputed)} | {_agrees(s.consistent, s.review)} |"
            )
        lines.append("")
        defended = [s for s in d.stat_checks if s.defense]
        lines += [
            t(
                f"- Defensor sobre «{s.reported}» ({where(s.citation)}): {s.defense}",
                f"- Defender on “{s.reported}” ({where(s.citation)}): {s.defense}",
            )
            for s in defended
        ]
        if defended:
            lines.append("")

    lines += [t("## 5. Lagunas de reporte", "## 5. Reporting gaps"), ""]
    for category, title in CATEGORY_TITLES.items():
        entries = [r for r in d.reporting if r.category == category]
        lines += [f"### {title}", ""]
        under_claims = any(
            f.category == category and f.status != "descartado" for c in d.claims for f in c.findings
        )
        if not entries and under_claims:
            lines += [
                t(
                    "Ninguno aparte de los que figuran en cada afirmación (sección 3).",
                    "None beyond those listed under each claim (section 3).",
                )
                if category == "problema_documentado"
                else t(
                    "Nada aparte de lo que figura en cada afirmación (sección 3).",
                    "Nothing beyond what is listed under each claim (section 3).",
                ),
                "",
            ]
        elif not entries:
            lines += [
                t("Ninguno detectado.", "None found.")
                if category == "problema_documentado"
                else t("Nada relevante.", "Nothing relevant."),
                "",
            ]
        for r in entries:
            lines.append(f"- **{r.topic}:** {r.description}")
            for c in r.evidence:
                lines += ["", _quote(c, "  "), ""]
        lines.append("")

    lines += [t("## 6. Preguntas para los autores", "## 6. Questions for the authors"), ""]
    groups = question_groups(d)
    number = 0
    for claim, asked in groups:
        if claim:
            lines += [t(f"**Sobre {claim.id}**", f"**On {claim.id}**"), ""]
        else:
            lines += [t("**Sobre el artículo en general**", "**On the paper as a whole**"), ""]
        for q in asked:
            number += 1
            lines.append(f"{number}. {q}")
        lines.append("")
    if not groups:
        lines += [t("Ninguna.", "None."), ""]

    lines += [
        t("## 7. Recomendación", "## 7. Recommendation"),
        "",
        t(
            f"**{d.recommendation_label}** · confianza {d.confidence_label}",
            f"**{d.recommendation_label}** · confidence {d.confidence_label}",
        ),
        "",
        d.rationale,
        "",
    ]
    if basis := decisive(d):
        lines += [t("**Lo que decide la recomendación**", "**What decides the recommendation**"), ""]
        for claim, finding in basis:
            head = f"- **{claim.id}** ({CLAIM_ROLES[claim.role]}, {claim.verdict_label})"
            if finding:
                status = FINDING_STATUS.get(finding.status, finding.status)
                severity = SEVERITIES.get(finding.severity, finding.severity)
                head += f": {finding.description} *({severity}, {status})*"
            lines.append(head)
        lines.append("")
    if d.strengths:
        lines += [t("**Fortalezas**", "**Strengths**"), "", *[f"- {s}" for s in d.strengths], ""]
    if d.weaknesses:
        lines += [t("**Debilidades**", "**Weaknesses**"), "", *[f"- {s}" for s in d.weaknesses], ""]

    lines += [t("## Anexos", "## Appendices"), ""]
    if d.unconfirmed:
        lines += [
            t("### Hallazgos que el defensor no confirmó", "### Findings the defender did not confirm"),
            "",
        ]
        for r in d.unconfirmed:
            lines.append(f"- **{r.topic}** ({FINDING_STATUS.get(r.status, r.status)}): {r.description}")
            if r.defense:
                lines.append(t(f"  - Defensor: {r.defense}", f"  - Defender: {r.defense}"))
        lines.append("")
    withdrawn = [(c, f) for c in d.claims for f in c.findings if f.status == "descartado"]
    if withdrawn:
        lines += [
            t("### Sospechas retiradas por el defensor", "### Suspicions withdrawn by the defender"),
            "",
        ]
        for c, f in withdrawn:
            label = f"{CATEGORIES.get(f.category, f.category)}, {SEVERITIES.get(f.severity, f.severity)}"
            lines.append(f"- **{c.id}** · {label}: {f.description}")
            if f.defense:
                lines.append(t(f"  - Defensor: {f.defense}", f"  - Defender: {f.defense}"))
        lines.append("")
    if d.corrections:
        lines += [t("### Correcciones incluidas en la carpeta", "### Corrections included in the folder"), ""]
        for corr in d.corrections:
            lines += [f"- {corr.effect}", "", _quote(corr.citation, "  "), ""]
    if d.integrity:
        lines += [t("### Integridad del documento", "### Document integrity"), ""]
        for note in d.integrity:
            lines.append(
                t(
                    f"- Documento {note.document}, página {note.page}: texto oculto ({note.reason}): "
                    f"{_quoted(note.text)}",
                    f"- Document {note.document}, page {note.page}: hidden text ({note.reason}): "
                    f"{_quoted(note.text)}",
                )
            )
        lines.append("")
    run = d.run
    lines += [
        t("### Trazabilidad y ejecución", "### Traceability and run"),
        "",
        t(
            "- Citas propuestas por los modelos en toda la revisión que no se encontraron literalmente y se "
            f"descartaron: {d.dropped_citations}",
            "- Quotes proposed by the models across the whole review that were not found verbatim and were "
            f"dropped: {d.dropped_citations}",
        ),
        *_run_lines(d, recorded),
    ]
    lines += [t(f"- Nota: {n}", f"- Note: {n}") for n in run.notes]
    lines.append("")
    if d.files:
        lines += [
            t("### Archivos analizados", "### Files analysed"),
            "",
            t("| Archivo | SHA-256 |", "| File | SHA-256 |"),
            "|---|---|",
        ]
        lines += [f"| {f.path} | `{f.sha256[:16]}…` |" for f in d.files]
        lines.append("")
    if d.errors:
        lines += [t("### Incidencias", "### Issues"), "", *[f"- {e}" for e in d.errors], ""]
    return "\n".join(lines).rstrip() + "\n"


def collection_markdown(c: Collection, total: float | None = None, recorded: Recorded | None = None) -> str:
    """total is the run's unrounded cost; recorded is given when the collection comes from a replay."""
    with speaking(Lang(c.language)):
        return _collection(c, total, recorded)


def _total(c: Collection, total: float | None, recorded: Recorded | None) -> str:
    if recorded is None:
        spent = sum(p.cost_usd for p in c.papers) + c.cost_usd if total is None else total
        return t(f"*Coste total: {money(spent)}.*", f"*Total cost: {money(spent)}.*")
    if recorded.cost is None:
        return t(
            "*Repetición de una revisión grabada: no llamó a ningún modelo ni costó nada.*",
            "*Replay of a recorded review: it called no model and cost nothing.*",
        )
    return t(
        f"*Coste total de la revisión grabada: {money(recorded.cost)}. Esta repetición no llamó a ningún modelo "
        "ni costó nada.*",
        f"*Total cost of the recorded review: {money(recorded.cost)}. This replay called no model and cost "
        "nothing.*",
    )


def _collection(c: Collection, total: float | None = None, recorded: Recorded | None = None) -> str:
    lines = [
        t("# Resumen de la colección", "# Collection summary"),
        "",
        c.overview,
        "",
        t(
            "| Artículo | Afirmaciones | Veredictos | Comprobaciones con datos (coinciden / no coinciden, "
            "confirmado / no coinciden, sin confirmar / no se pudieron ejecutar) | Recomendación | Confianza |",
            "| Paper | Claims | Verdicts | Data checks (match / mismatch, confirmed / mismatch, unconfirmed / "
            "could not run) | Recommendation | Confidence |",
        ),
        "|---|---|---|---|---|---|",
    ]
    for p in c.papers:
        verdicts = "; ".join(f"{label}: {n}" for label, n in p.verdicts.items()) or "—"
        lines.append(
            f"| {p.code} · {_cell(p.title)} | {p.claims} | {verdicts} | "
            f"{p.data_verified} / {p.data_failed} / {p.data_open} / {p.data_not_run} | {p.recommendation_label} | "
            f"{p.confidence_label} |"
        )
    lines += ["", t("## Conflictos entre artículos", "## Conflicts between papers"), ""]
    if c.conflicts:
        for conflict in c.conflicts:
            claims = ", ".join(conflict.claims) or ", ".join(conflict.papers)
            lines.append(f"- **{claims}:** {conflict.description}")
    else:
        lines.append(
            t(
                "No se encontraron afirmaciones contradictorias entre los artículos.",
                "No contradictory claims were found between the papers.",
            )
        )
    lines += ["", t("## Datos y recursos compartidos", "## Shared data and resources"), ""]
    if c.shared:
        for s in c.shared:
            lines.append(
                f"- **{s.resource}** ({', '.join(s.papers)}; {SHARED_BASIS.get(s.basis, s.basis)}): {s.note}"
            )
    else:
        lines.append(
            t(
                "Ningún artículo comparte archivos ni recursos con otro.",
                "No paper shares files or resources.",
            )
        )
    lines += ["", t("## Evidencia adicional necesaria", "## Further evidence needed"), ""]
    lines += [f"- {item}" for item in c.further_evidence] or [t("Nada adicional.", "Nothing further.")]
    lines += ["", _total(c, total, recorded)]
    if c.errors:
        lines += ["", t("## Incidencias", "## Issues"), "", *[f"- {e}" for e in c.errors]]
    return "\n".join(lines).rstrip() + "\n"
