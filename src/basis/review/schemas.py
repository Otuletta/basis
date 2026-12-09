from typing import Literal

from pydantic import BaseModel, Field

Verdict = Literal["verificada", "contradicha", "no_evaluable"]
Category = Literal["problema_documentado", "informacion_faltante"]
Severity = Literal["menor", "mayor"]
Role = Literal["apoya", "contradice", "contexto"]


class Evidence(BaseModel):
    source: str = Field(
        description="Dónde está: ID de bloque como A:5.12; datos como data/x.csv o data/x.xlsx!Hoja; "
        "código como code/x.py#L10"
    )
    quote: str = Field(description="Copia literal de la fuente, en su idioma original, de 5 a 40 palabras")
    role: Role


class ClaimDraft(BaseModel):
    statement: str = Field(description="La afirmación en una frase, en español")
    source: str = Field(description="ID del bloque donde los autores la afirman")
    quote: str = Field(description="Copia literal de esa frase de los autores")
    kind: Literal["causal", "asociativa", "descriptiva", "predictiva", "metodologica"]
    role: Literal["central", "secundaria"] = Field(
        description="central: un resultado o una conclusión que el resumen presenta como principal, "
        "aunque sea interpretativa; secundaria: un subgrupo, un análisis secundario o una interpretación "
        "que el resumen no presenta como principal"
    )
    evidence_hint: str = Field(description="Qué evidencia ofrece el paper: tablas, figuras, análisis, datos")
    figure_pages: list[int] = Field(
        description="Páginas del documento A con figuras necesarias para evaluarla"
    )


class ReportingItem(BaseModel):
    category: Category
    topic: str = Field(description="Tema breve: tamaño muestral, aleatorización, cegamiento, datos, código…")
    description: str
    evidence: list[Evidence] = Field(
        description="Obligatoria para problema_documentado; vacía si falta información"
    )


class CorrectionNote(BaseModel):
    source: str
    quote: str
    effect: str = Field(description="Qué cambia la corrección y a qué afirmaciones afecta")


class PaperMap(BaseModel):
    title: str
    field: str
    design: str = Field(description="Diseño del estudio en pocas palabras")
    claims: list[ClaimDraft] = Field(
        description="Entre 3 y 7 afirmaciones principales, de mayor a menor peso"
    )
    summary: str = Field(description="Resumen en español de 150 palabras como máximo")
    reporting: list[ReportingItem]
    corrections: list[CorrectionNote]
    resources: list[str] = Field(
        description="Cohortes, bases de datos, muestras o repositorios usados, por nombre"
    )


class Recalc(BaseModel):
    description: str
    expression: str = Field(description="Aritmética solo con números literales, por ejemplo (84-70)/70*100")
    reported: str = Field(description="Valor reportado por los autores, tal como aparece")
    inputs: list[Evidence]


class Issue(BaseModel):
    category: Category
    severity: Severity
    description: str
    evidence: list[Evidence]


class ClaimCheck(BaseModel):
    evidence: list[Evidence]
    recalculations: list[Recalc]
    alternative_readings: list[str] = Field(description="Lecturas benignas consideradas antes de criticar")
    issues: list[Issue]
    rationale: str = Field(description="Justificación breve en español")
    verdict: Verdict
    questions: list[str] = Field(description="Preguntas concretas para los autores")


class DataTask(BaseModel):
    claim: int = Field(description="Número de la afirmación que comprueba, o 0 si es general")
    goal: str
    reported: str = Field(
        description="La única cifra reportada que el código recalcula, tal como aparece, en sus unidades"
    )
    reported_source: str
    reported_quote: str
    code: str = Field(description="Python que lee los archivos e imprime un JSON con la clave 'valor'")


class DataPlan(BaseModel):
    tasks: list[DataTask]
    issues: list[Issue] = Field(
        description="Problemas en datos o código que contradigan los métodos, con cita"
    )
    not_checkable: list[str] = Field(
        description="Comprobaciones imposibles con los archivos disponibles y por qué"
    )


class Requote(BaseModel):
    index: int
    source: str
    quote: str = Field(
        description="Copia literal exacta del fragmento, o cadena vacía si ninguna frase la expresa"
    )


class RequoteList(BaseModel):
    items: list[Requote]


class Defense(BaseModel):
    benign_readings: list[str] = Field(description="Hasta 3 lecturas benignas posibles, una frase cada una")
    evidence: list[Evidence]
    reason: str = Field(description="Decisión razonada en 2 a 4 frases")
    outcome: Literal["se_mantiene", "se_descarta", "incierto"]
    fair_verdict: Verdict = Field(description="Veredicto justo para la afirmación tras esta revisión")
    question: str = Field(description="Una pregunta para los autores que resolvería la duda")
    kept: str = Field(
        default="",
        description="Si se mantiene solo en parte: lo que se sostiene, reescrito sin lo que no; vacío si no",
    )
    kept_severity: Literal["mayor", "menor"] = Field(
        default="mayor", description="Gravedad de lo que se mantiene"
    )


class _HasId(BaseModel):
    id: str = Field(description="Identificador del hallazgo, por ejemplo H3")


class DefenseItem(Defense, _HasId):
    pass


class DefenseBatch(BaseModel):
    items: list[DefenseItem]


class Synthesis(BaseModel):
    strengths: list[str]
    weaknesses: list[str]
    rationale: str
    basis: list[str] = Field(
        description="Ids de las afirmaciones (A1, A2…) cuyos problemas deciden la recomendación"
    )
    recommendation: Literal["aceptar", "revision_menor", "revision_mayor", "rechazar"]


class Conflict(BaseModel):
    papers: list[str]
    description: str
    claims: list[str] = Field(description="Afirmaciones implicadas, como 01-A2")


class SharedData(BaseModel):
    papers: list[str]
    resource: str
    note: str


class CollectionView(BaseModel):
    overview: str
    conflicts: list[Conflict]
    shared_data: list[SharedData]
    further_evidence: list[str]
