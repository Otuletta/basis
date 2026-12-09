import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from itertools import product

from scipy import stats

from basis.lang import t
from basis.sources import Block, BlockKind, Document
from basis.text import unify

_Z95 = 1.959964
_P_RAW = r"((?:\d*[.,]?\d+\s*x\s*)?10\s*\^?\s*\(?\s*-\s*\d+\s*\)?|\d*[.,]?\d+(?:e-?\d+)?)"
_P = r"\bp\s*(?:value)?\s*([=<>≤≥])\s*" + _P_RAW
_NUM = r"(?<![\d.,])(-?(?:\d*\.\d+|\d+(?!,\d)))"
_INT = r"(?<![\d.,])(\d{1,3}(?:,\d{3})+|\d+)(?!\d|[.,]\d)"
_CI = r"(?:95\s*(?:%|percent|per cent)\s*(?:ci|confidence intervals?|ic)|(?:ci|ic)\s*95\s*%)"
_SEP = r"\s*(?:to|a\b|,|-)\s*"
_ESTIMATE = re.compile(
    _NUM
    + r"[^0-9]{0,30}?"
    + _CI
    + r"[^0-9-]{0,12}?"
    + _NUM
    + _SEP
    + _NUM
    + r"[)\]]?(?:[^0-9]{0,12}?"
    + _P
    + ")?",
    re.I,
)
_RATIO_WORD = re.compile(
    r"(?:odds|hazard|risk|rate) ratios?|relative risks?(?!\s+reduction)|(?-i:\b(?:a?ORs?|a?HRs?|I?RRs?)\b)",
    re.I,
)
_DIFFERENCE_WORD = re.compile(r"\bdifferences?\b|\bdiferencias?\b", re.I)
_SKEWED_BEFORE = re.compile(r"(?:median|percent(?:age)?|relative|%)\s*$", re.I)
_SKEWED_AFTER = re.compile(r"\s+(?:in\s+medians|de\s+(?:las\s+)?medianas|porcentual|relativa)\b", re.I)
_JOINED = re.compile(r"[\s,;]*(?:and|or|vs\.?|versus|y|o|frente a)?[\s,;]*", re.I)
_OTHER_P = re.compile(
    r"[\s,;(]*(?:(?:for|de|para)\s+(?:la\s+)?)?(?:non-?inferiority|no[\s-]?inferioridad|equivalence|equivalencia|"
    r"superiority|superioridad|interaction|interacci[oó]n|heterogeneity|heterogeneidad|trend|tendencia|"
    r"bonferroni|holm|fdr|false discovery|tukey|[sš]id[aá]k|benjamini|corrected|adjusted|corregid|ajustad)",
    re.I,
)
_SENTENCE_END = re.compile(r"\.\s+(?=[A-Z(])")
_SHOWN = r"(\d+(?:\.\d+)?)"
_PERCENT = re.compile(
    _INT + r"\s*(?:/|\bof\b)\s*" + _INT + r"(?:\s+[a-z][a-z-]*){0,3}\s*\(\s*" + _SHOWN + r"\s*%\s*\)", re.I
)
_PERCENT_AFTER = re.compile(
    _INT + r"\s*\(\s*" + _SHOWN + r"\s*%\s*\)\s*of\s*(?:(?:these|the|all)\s*)?" + _INT, re.I
)
_T = re.compile(r"\bt\s*\(\s*(\d+\.?\d*)\s*\)\s*=\s*" + _NUM + r"\s*[,;]?\s*" + _P, re.I)
_T_DF = re.compile(r"\bt\s*=\s*" + _NUM + r"\s*[,;]\s*df\s*=\s*(\d+\.?\d*)\s*[,;]?\s*" + _P, re.I)
_F = re.compile(r"\bf\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)\s*=\s*" + _NUM + r"\s*[,;]?\s*" + _P, re.I)
_CHI = re.compile(
    r"(?:χ2|χ\^2|chi2|chi-squared?|chi squared?)\s*\(\s*(\d+)[^)]*\)\s*=\s*" + _NUM + r"\s*[,;]?\s*" + _P,
    re.I,
)
_Z = re.compile(r"\bz\s*=\s*" + _NUM + r"\s*[,;]?\s*" + _P, re.I)
_R = re.compile(r"\br\s*\(\s*(\d+)\s*\)\s*=\s*" + _NUM + r"\s*[,;]?\s*" + _P, re.I)
_ONE_TAILED = re.compile(r"one[- ]tailed|one[- ]sided|unilateral|una cola", re.I)


@dataclass(frozen=True)
class StatCheck:
    kind: str
    block_id: str
    quote: str
    reported: str
    recomputed: str
    consistent: bool
    note: str


def _half(raw: str) -> float:
    return 0.5 * 10.0 ** -(len(raw.split(".")[1]) if "." in raw else 0)


def _p_value(raw: str) -> tuple[float, float]:
    text = re.sub(r"[\s^()]", "", raw).lower().replace(",", ".")
    exponent = 0
    power = re.fullmatch(r"(?:(.+)x)?10-(\d+)", text)
    if power:
        text, exponent = power.group(1) or "1", -int(power.group(2))
    elif "e" in text:
        text, tail = text.split("e", 1)
        exponent = int(tail)
    decimals = len(text.split(".")[1]) if "." in text else 0
    return float(text) * 10.0**exponent, 0.5 * 10.0 ** (exponent - decimals)


def _p_fits(sign: str, raw: str, low: float, high: float, loose: bool) -> bool:
    """Whether some p between low and high is compatible with the reported p, at its printed precision."""
    value, half = _p_value(raw)
    if sign in "<≤":
        return low < value * (3 if loose else 1) + 1e-12
    if sign in ">≥":
        return high > value / (3 if loose else 1) - 1e-12
    if low - half - 1e-12 <= value <= high + half + 1e-12:
        return True
    if not loose:
        return False
    p = low if value < low else high
    if value == 0:
        return p < max(2 * half, 1e-3)
    same_side = (p < 0.05) == (value < 0.05) or abs(p - 0.05) < 0.01
    return (same_side and 1 / 3 <= p / value <= 3) or abs(p - value) < 0.02


def _span(low: float, high: float) -> str:
    a, b = f"{low:.2g}", f"{high:.2g}"
    return f"≈ {a}" if a == b else t(f"entre {a} y {b}", f"between {a} and {b}")


def _scale(log: bool) -> Callable[[float], float]:
    return math.log if log else float


def _off_center(points: list[tuple[float, float]], log: bool) -> float:
    """Smallest distance from estimate to centre, in half-widths, that the printed rounding allows."""
    f = _scale(log)
    ratios: list[float] = []
    for e, low, high in product(*[(v - h, v + h) for v, h in points]):
        if high <= low or (log and low <= 0):
            return 0.0
        ratios.append((f(e) - (f(low) + f(high)) / 2) / ((f(high) - f(low)) / 2))
    if min(ratios) <= 0 <= max(ratios):
        return 0.0
    return min(abs(r) for r in ratios)


def _wald(points: list[tuple[float, float]], log: bool) -> tuple[float, float]:
    f = _scale(log)
    (e, he), (low, hl), (high, hh) = points
    ends = [f(e - he), f(e + he)]
    near = 0.0 if ends[0] <= 0 <= ends[1] else min(abs(x) for x in ends)
    far = max(abs(x) for x in ends)
    narrow = (f(high - hh) - f(low + hl)) / (2 * _Z95)
    wide = (f(high + hh) - f(low - hl)) / (2 * _Z95)
    z_max = far / narrow if narrow > 0 else math.inf
    return float(2 * stats.norm.sf(z_max)), float(2 * stats.norm.sf(near / wide))


def _measure(text: str, at: int, start: int) -> tuple[bool, int] | None:
    """Whether the estimate just before `at` is a ratio (log scale), and where its name starts. The name must
    come after `start`, where the previous estimate ended, or it belongs to that one."""
    window = text[max(start, at - 200) : at]
    ends = [m.end() for m in _SENTENCE_END.finditer(window)]
    window = window[ends[-1] :] if ends else window
    window = window[window.rfind("|") + 1 :]
    offset = at - len(window)
    names = [(m.start(), m.end(), True) for m in _RATIO_WORD.finditer(window)]
    names += [(m.start(), m.end(), False) for m in _DIFFERENCE_WORD.finditer(window)]
    if not names:
        return None
    position, end, log = max(names)
    if not log and (_SKEWED_BEFORE.search(window, 0, position) or _SKEWED_AFTER.match(window, end)):
        return None
    return log, offset + position


def _interval(block: Block, text: str, m: re.Match[str], measure: tuple[bool, int] | None) -> list[StatCheck]:
    if measure is None or "|" in m.group(0):
        return []
    log, begins = measure
    raws = [m.group(1), m.group(2), m.group(3)]
    est, low, high = (float(x) for x in raws)
    points = [(float(x), _half(x)) for x in raws]
    if not low < high or (log and (low <= 0 or est <= 0 or low - points[1][1] <= 0)):
        return []
    quote = text[begins : m.end()].strip()
    reported = t(f"{raws[0]} ({raws[1]} a {raws[2]})", f"{raws[0]} ({raws[1]} to {raws[2]})")
    (_, he), (_, hl), (_, hh) = points
    if est + he < low - hl or est - he > high + hh:
        note = t(
            "La estimación queda fuera de su propio intervalo de confianza, aun admitiendo el redondeo.",
            "The estimate lies outside its own confidence interval, even allowing for rounding.",
        )
        return [StatCheck("intervalo", block.id, quote, reported, "", False, note)]
    center = math.exp((math.log(low) + math.log(high)) / 2) if log else (low + high) / 2
    centered = _off_center(points, log) <= 0.6 or (log and high / low >= 50)
    where = (
        t("en escala logarítmica dentro de su intervalo", "on the log scale within its interval")
        if log
        else t("dentro de su intervalo", "within its interval")
    )
    note = (
        t(f"La estimación está centrada {where}.", f"The estimate is centered {where}.")
        if centered
        else t(
            f"La estimación no está centrada {where}, ni siquiera admitiendo el redondeo (¿errata?).",
            f"The estimate is not centered {where}, even allowing for rounding (a typo?).",
        )
    )
    out = [
        StatCheck(
            "intervalo",
            block.id,
            quote,
            reported,
            t(f"centro {center:.3g}", f"center {center:.3g}"),
            centered,
            note,
        )
    ]
    sign, p_raw = m.group(4), m.group(5)
    if sign and _OTHER_P.match(text, m.end()) is None:
        p_low, p_high = _wald(points, log)
        out.append(
            StatCheck(
                "p_desde_ic",
                block.id,
                quote,
                f"P {sign} {p_raw}",
                f"P {_span(p_low, p_high)}",
                _p_fits(sign, p_raw, p_low, p_high, loose=True),
                t(
                    "Valor p aproximado desde el intervalo de confianza (Wald), admitiendo el redondeo.",
                    "P value approximated from the confidence interval (Wald), allowing for rounding.",
                ),
            )
        )
    return out


def _intervals(block: Block, text: str) -> list[StatCheck]:
    out: list[StatCheck] = []
    start, previous = 0, None
    for m in _ESTIMATE.finditer(text):
        measure = _measure(text, m.start(), start)
        if measure is None and previous and _JOINED.fullmatch(text, start, m.start()):
            measure = previous
        out.extend(_interval(block, text, m, measure))
        start, previous = m.end(), measure
    return out


def _percent_matches(text: str) -> list[tuple[re.Match[str], str, str, str, bool]]:
    found = [
        (m, m.group(1), m.group(2), m.group(3), text[m.end(1) : m.start(2)].strip() == "/")
        for m in _PERCENT.finditer(text)
    ]
    found += [(m, m.group(1), m.group(3), m.group(2), False) for m in _PERCENT_AFTER.finditer(text)]
    return found


def _percent(block: Block, text: str) -> list[StatCheck]:
    out: list[StatCheck] = []
    for m, part_raw, whole_raw, shown, slash in _percent_matches(text):
        part, whole = int(part_raw.replace(",", "")), int(whole_raw.replace(",", ""))
        if whole == 0 or part > whole or (1900 <= part <= 2100 and 1900 <= whole <= 2100):
            continue
        decimals = len(shown.split(".")[1]) if "." in shown else 0
        unit, pct = 10.0**-decimals, float(shown)
        computed = 100 * part / whole
        readings = (computed, 100 * part / (part + whole)) if slash else (computed,)
        ok = any(abs(c - pct) <= unit / 2 + 1e-9 or pct <= c < pct + unit for c in readings)
        out.append(
            StatCheck(
                "porcentaje",
                block.id,
                m.group(0),
                f"{shown}%",
                f"{computed:.{max(decimals, 1)}f}%",
                ok,
                t(
                    "Porcentaje recalculado a partir del numerador y el denominador.",
                    "Percentage recalculated from the numerator and the denominator.",
                ),
            )
        )
    return out


def _test(
    kind: str,
    block: Block,
    m: re.Match[str],
    statistic: str,
    sign: str,
    p_raw: str,
    p_of: Callable[[float], float],
    one_tailed: bool,
    ceiling: float = math.inf,
) -> StatCheck:
    value, half = abs(float(statistic)), _half(statistic)
    p_low, p_high = p_of(min(value + half, ceiling)), p_of(max(0.0, value - half))
    ok = _p_fits(sign, p_raw, p_low, p_high, loose=False)
    tails = t("dos colas", "two-tailed")
    if one_tailed:
        tails = t(
            "dos colas o una cola, como indica el texto", "two-tailed or one-tailed, as the text states"
        )
        ok = ok or _p_fits(sign, p_raw, p_low / 2, p_high / 2, loose=False)
    return StatCheck(
        kind,
        block.id,
        m.group(0),
        f"P {sign} {p_raw}",
        f"P {_span(p_low, p_high)}",
        ok,
        t(
            f"Valor p recalculado a partir del estadístico {kind}, admitiendo su redondeo ({tails}).",
            f"P value recalculated from the {kind} statistic, allowing for its rounding ({tails}).",
        ),
    )


def _t_tail(x: float, df: float) -> float:
    return float(2 * stats.t.sf(x, df))


def _f_tail(x: float, d1: float, d2: float) -> float:
    return float(stats.f.sf(x, d1, d2))


def _chi_tail(x: float, df: float) -> float:
    return float(stats.chi2.sf(x, df))


def _z_tail(x: float) -> float:
    return float(2 * stats.norm.sf(x))


def _r_tail(x: float, df: float) -> float:
    return _t_tail(x * math.sqrt(df / (1 - x * x)), df)


def _plain(pattern: re.Pattern[str], text: str) -> list[re.Match[str]]:
    """Matches whose P is the plain one, not one for noninferiority, an interaction or a correction."""
    return [m for m in pattern.finditer(text) if _OTHER_P.match(text, m.end()) is None]


def _tests(block: Block, text: str, one: bool) -> list[StatCheck]:
    out: list[StatCheck] = []
    for m in _plain(_T, text):
        if (df := float(m.group(1))) > 0:
            out.append(_test("t", block, m, m.group(2), m.group(3), m.group(4), partial(_t_tail, df=df), one))
    for m in _plain(_T_DF, text):
        if (df := float(m.group(2))) > 0:
            out.append(_test("t", block, m, m.group(1), m.group(3), m.group(4), partial(_t_tail, df=df), one))
    for m in _plain(_F, text):
        d1, d2 = float(m.group(1)), float(m.group(2))
        if d1 > 0 and d2 > 0:
            tail = partial(_f_tail, d1=d1, d2=d2)
            out.append(_test("F", block, m, m.group(3), m.group(4), m.group(5), tail, False))
    for m in _plain(_CHI, text):
        if (df := float(m.group(1))) > 0:
            tail = partial(_chi_tail, df=df)
            out.append(_test("chi2", block, m, m.group(2), m.group(3), m.group(4), tail, False))
    for m in _plain(_Z, text):
        out.append(_test("z", block, m, m.group(1), m.group(2), m.group(3), _z_tail, one))
    for m in _plain(_R, text):
        df = float(m.group(1))
        if abs(float(m.group(2))) < 1 and df > 0:
            tail = partial(_r_tail, df=df)
            out.append(_test("r", block, m, m.group(2), m.group(3), m.group(4), tail, one, ceiling=1 - 1e-9))
    return out


def scan(documents: list[Document]) -> list[StatCheck]:
    found: list[StatCheck] = []
    for doc in documents:
        blocks = [b for b in doc.blocks if b.kind not in (BlockKind.REFERENCE, BlockKind.FURNITURE)]
        texts = [unify(b.text) for b in blocks]
        one = any(_ONE_TAILED.search(text) for text in texts)
        for block, text in zip(blocks, texts, strict=True):
            found.extend(_intervals(block, text))
            found.extend(_percent(block, text))
            found.extend(_tests(block, text, one))
    return found
