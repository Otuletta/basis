import ast
import math
import operator
import re
from collections.abc import Callable
from typing import Any, NamedTuple

from basis.lang import t

_MINUS = chr(0x2212)
_TIMES = chr(0x00D7)
_MIDDLE_DOT = chr(0x00B7)
_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_SUPERSCRIPT_RUN = re.compile("[⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+")
_POWER = r"10\s*\^\s*\(?\s*([-+]?\s*\d+)\s*\)?"
_TIMES_POWER = rf"[xX*{_TIMES}⋅]\s*(?:{_POWER}|10\s*(-\s*\d+))"
# A middle dot is also a decimal point (1·10-1·92 is a range), so it multiplies only before an explicit power.
_SCIENTIFIC = re.compile(rf"(\d)\s*(?:{_TIMES_POWER}|{_MIDDLE_DOT}\s*{_POWER})")
_BARE_POWER = re.compile(r"(?<![\w.,])10\^\(?([-+]?\d+)\)?")
_NUMBER = re.compile(r"(?<![A-Za-z\d.,^_])(?<![A-Za-z]-)[-+]?(?:\d+(?:[.,]\d+)*|\.\d+)(?:[eE][-+]?\d+)?")
_GROUPED = re.compile(r"(?<![\d.,])\d{1,3}(?:[ \u00a0\u2009\u202f]\d{3})+(?:[.,]\d+)?(?![\d]|[.,]\d)")
_BOUND = re.compile(r"([<>≤≥])=?\s*$")
_PERCENT = re.compile(r"\s?(?:%|percent|per cent|por ciento)", re.I)
_LABEL = re.compile(
    r"\b(?:figs?|figures?|figuras?|tables?|tablas?|panels?|sections?|secci[oó]n|eq|equations?|refs?|chr|"
    r"chromosomes?|cromosomas?)\.?\s*$",
    re.I,
)
_EMPTY = {"", "nan", "none", "null", "na", "n/a"}
_OUT_OF = re.compile(
    r"\d\s*(?:/|\b(?:de|of|out of|entre|sobre)\s+(?:(?:los|las|un total de|a total of)\s+)?)\s*$",
    re.I,
)
_NEAR = 1.0 - 1e-6
_RANGE = re.compile(
    r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(%)?\s*(?:[-\u2013\u2014]|\bto\b|\ba\b|\bal\b|\bhasta\b)\s*"
    r"(\d+(?:[.,]\d+)?)\s*(%|percent|per cent|por ciento)?",
    re.I,
)
_BINARY: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
}


class Figure(NamedTuple):
    value: float
    step: float
    percent: bool
    bound: str = ""


def _clean(text: str) -> str:
    text = _SUPERSCRIPT_RUN.sub(lambda m: "^" + m.group(0).translate(_SUPERSCRIPTS), text)
    text = text.replace(_MINUS, "-")
    text = _SCIENTIFIC.sub(
        lambda m: f"{m.group(1)}e{(m.group(2) or m.group(3) or m.group(4)).replace(' ', '')}", text
    )
    text = _BARE_POWER.sub(r"1e\1", text)
    text = text.replace(_MIDDLE_DOT, ".")
    return re.sub(r"(?<![\w.)])([-+])\s+(?=\d)", r"\1", text)


def _readings(raw: str) -> list[tuple[float, float]]:
    """Every value the printed figure can stand for, the usual reading first: 1,234 may be a thousand or a
    decimal comma, 12.345 a decimal or a Spanish thousand."""
    mantissa, _, exponent = raw.lower().partition("e")
    sign = mantissa[0] if mantissa.startswith(("-", "+")) else ""
    digits = mantissa.lstrip("-+")
    if "," in digits and "." in digits:
        if digits.rfind(",") > digits.rfind("."):
            options = [digits.replace(".", "").replace(",", ".")]
        else:
            options = [digits.replace(",", "")]
    elif re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", digits):
        options = [digits.replace(",", "")] + ([digits.replace(",", ".")] if digits.count(",") == 1 else [])
    elif re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", digits):
        options = ([digits] if digits.count(".") == 1 else []) + [digits.replace(".", "")]
    else:
        options = [digits.replace(",", ".")]
    found: list[tuple[float, float]] = []
    for option in options:
        try:
            value = float(sign + option + ("e" + exponent if exponent else ""))
        except ValueError:
            continue
        decimals = len(option.split(".", 1)[1]) if "." in option else 0
        if math.isfinite(value):
            found.append((value, 10.0 ** (int(exponent or 0) - decimals)))
    return found


def _figure(raw: str) -> tuple[float, float] | None:
    readings = _readings(raw)
    return readings[0] if readings else None


def parse_numbers(text: str, every_reading: bool = True, wholes: bool = True) -> list[Figure]:
    """The figures printed in a text. With every_reading, an ambiguous figure such as 1,234 or 12 345 is
    given in each of its readings, so a correct value is never refused for a separator convention. Without
    wholes, the total of a count such as "5 of 22" or "5/22" is left out."""
    cleaned = _clean(text)
    found: list[Figure] = []
    for match in _NUMBER.finditer(cleaned):
        before = cleaned[max(0, match.start() - 24) : match.start()]
        if _LABEL.search(before[-16:]) or (not wholes and _OUT_OF.search(before)):
            continue
        readings = _readings(match.group(0))
        percent = _PERCENT.match(cleaned, match.end()) is not None
        bound = _BOUND.search(cleaned, max(0, match.start() - 4), match.start())
        for value, step in readings if every_reading else readings[:1]:
            found.append(Figure(value, step, percent, bound.group(1) if bound else ""))
    if every_reading:
        for match in _GROUPED.finditer(cleaned):
            for value, step in _readings(re.sub(r"\s", "", match.group(0)))[:1]:
                percent = _PERCENT.match(cleaned, match.end()) is not None
                found.append(Figure(value, step, percent))
    return found


def _compile(expression: str) -> tuple[ast.Expression, list[tuple[ast.Constant, float]]]:
    clean = expression.replace("^", "**").replace(_TIMES, "*").replace(_MINUS, "-")
    tree = ast.parse(clean, mode="eval")
    lines = [line.encode() for line in clean.splitlines()]
    rounded: list[tuple[ast.Constant, float]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float) and node.end_col_offset:
            raw = lines[node.lineno - 1][node.col_offset : node.end_col_offset].decode()
            parsed = _figure(raw)
            if parsed is not None and "." in raw:
                rounded.append((node, parsed[1] / 2))
    return tree, rounded


def _walk(node: ast.AST, shift: dict[int, float]) -> float:
    if isinstance(node, ast.Expression):
        return _walk(node.body, shift)
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        if isinstance(node.value, bool):
            raise ValueError("valor lógico no permitido")
        return float(node.value) + shift.get(id(node), 0.0)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _walk(node.left, shift), _walk(node.right, shift)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponente demasiado grande")
        return _BINARY[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        value = _walk(node.operand, shift)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS:
        if node.keywords:
            raise ValueError("argumentos con nombre no permitidos")
        args: list[Any] = [_walk(a, shift) for a in node.args]
        if node.func.id == "round" and len(args) == 2 and float(args[1]).is_integer():
            args[1] = int(args[1])
        return float(_FUNCTIONS[node.func.id](*args))
    raise ValueError(f"expresión no permitida: {ast.dump(node)[:80]}")


def evaluate_rounded(expression: str) -> tuple[float, float]:
    """Value of the expression and how far it can move when its decimal inputs are rounded figures."""
    tree, rounded = _compile(expression)
    value = _walk(tree, {})
    spread = 0.0
    for node, half in rounded:
        moves = []
        for delta in (half, -half):
            try:
                moves.append(abs(_walk(tree, {id(node): delta}) - value))
            except (ValueError, ZeroDivisionError, OverflowError):
                continue
        spread += max(moves, default=0.0)
    return value, spread


def _agrees(computed: float, figure: Figure, spread: float, signed: bool, units: float) -> bool:
    scales = (1.0, 100.0) if figure.percent else (1.0,)
    for scale in scales:
        candidate = computed * scale
        a, b = (candidate, figure.value) if signed else (abs(candidate), abs(figure.value))
        if abs(a - b) <= figure.step * units + spread * scale + 1e-9 * max(1.0, abs(figure.value)):
            return True
    return False


def _bounded(computed: float, figure: Figure, spread: float, units: float) -> bool | None:
    """Whether the value meets the bound printed before the figure. None when reading a value up to 1 as a
    fraction or as a percentage gives different answers, or when a negative value meets a positive upper
    bound: a p value or a proportion cannot be negative, so the value is probably something else."""
    upper = figure.bound in ("<", "≤")
    if upper and computed < 0 < figure.value:
        return None

    def meets(scale: float) -> bool:
        value = computed * scale
        slack = figure.step * units + spread * scale + 1e-9 * max(1.0, abs(figure.value))
        return value <= figure.value + slack if upper else value >= figure.value - slack

    if figure.percent and abs(computed) <= 1:
        readings = {meets(1.0), meets(100.0)}
        return readings.pop() if len(readings) == 1 else None
    return meets(1.0)


def _match(computed: float, figures: list[Figure], spread: float = 0.0, units: float = 0.5) -> str | None:
    """A bound settles the value only when the text prints nothing but bounds; next to other figures the
    value may belong to one of those, so meeting the bound is "dudosa"."""
    values = [f for f in figures if not f.bound]
    if any(_agrees(computed, f, spread, signed=True, units=units) for f in values):
        return "exacta"
    if any(_agrees(computed, f, spread, signed=False, units=units) for f in values):
        return "magnitud"
    met = [_bounded(computed, f, spread, units) for f in figures if f.bound]
    if True in met and None not in met and not values:
        return "cota"
    return "dudosa" if True in met or None in met else None


def _within(computed: float, reported: str, spread: float = 0.0) -> bool:
    """Whether the value falls inside a printed range such as 53-63%, when the text prints nothing but
    ranges: next to other figures the range may be an interval around one of them."""
    cleaned = _clean(reported)
    spans = list(_RANGE.finditer(cleaned))
    rest = cleaned
    for span in reversed(spans):
        rest = rest[: span.start()] + " " + rest[span.end() :]
    if not spans or parse_numbers(rest):
        return False
    for span in spans:
        low, high = _figure(span.group(1)), _figure(span.group(3))
        if low is None or high is None or low[0] > high[0]:
            continue
        scales = (1.0, 100.0) if span.group(2) or span.group(4) else (1.0,)
        for scale in scales:
            value = computed * scale
            slack = max(low[1], high[1]) * 0.5 + spread * scale + 1e-9 * max(1.0, abs(high[0]))
            if low[0] - slack <= value <= high[0] + slack:
                return True
    return False


def matches(computed: float, reported: str, spread: float = 0.0, expression: str = "") -> bool | None:
    """True when the computed value rounds to a figure printed in the reported text.

    None when there is nothing to compare with: no figure at all, a text that only repeats the
    expression's own inputs, as when a difference is worked out from the two values the authors give, or a
    text that prints only ranges and the value falls inside one without matching its ends.
    """
    figures = parse_numbers(reported)
    if not figures or not math.isfinite(computed):
        return None
    found = _match(computed, figures, spread)
    if found == "dudosa":
        return None
    if found is not None:
        return True
    if _within(computed, reported, spread):
        return None
    inputs = {f.value for f in parse_numbers(expression)}
    return None if any(f.value in inputs for f in figures) else False


class Comparison(NamedTuple):
    ok: bool | None
    note: str
    retry: bool = False


def _leaves(value: object, out: list[object]) -> None:
    if isinstance(value, str):
        figures = parse_numbers(value, every_reading=False)
        out.extend([f.value / 100 if f.percent else f.value for f in figures] if figures else [value])
    elif isinstance(value, list | tuple):
        for item in value:
            _leaves(item, out)
    elif isinstance(value, dict):
        for item in value.values():
            _leaves(item, out)
    elif isinstance(value, int | float) and not isinstance(value, bool):
        out.append(float(value))
    else:
        out.append(value)


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


_MAX_VALUES = 5
_MAX_TEXT = 120


def _no_rows() -> str:
    return t(
        "suele indicar un filtro que no encontró filas.",
        "this usually means a filter that matched no rows.",
    )


def _near_note() -> str:
    return t(
        "La diferencia es menor que una unidad de la última cifra publicada: puede deberse al redondeo "
        "o a una versión ligeramente distinta de los datos.",
        "The difference is smaller than one unit of the last published digit: it may come from rounding "
        "or from a slightly different version of the data.",
    )


def _sign_note() -> str:
    return t(
        "Coincide en valor absoluto; el signo depende del sentido en que se calcula la diferencia.",
        "Matches in absolute value; the sign depends on the direction in which the difference is taken.",
    )


def compare(value: object, reported: str) -> Comparison:
    """Compare a sandbox result with the reported figure; ok is None when the two cannot be compared."""
    if isinstance(value, str) and len(value) > _MAX_TEXT:
        return Comparison(
            None,
            t(
                "el código devolvió un texto largo o una tabla, no una cifra.",
                "the code returned a long text or a table, not a figure.",
            ),
            retry=True,
        )
    leaves: list[object] = []
    _leaves(value, leaves)
    if len(leaves) > _MAX_VALUES:
        return Comparison(
            None,
            t(
                "el código devolvió una tabla o una lista larga, no una cifra.",
                "the code returned a table or a long list, not a figure.",
            ),
            retry=True,
        )
    if any(isinstance(x, bool) for x in leaves):
        return Comparison(
            None,
            t(
                "el código devolvió verdadero o falso, no una cifra.",
                "the code returned true or false, not a figure.",
            ),
            retry=True,
        )
    if not leaves or any(x is None or (isinstance(x, str) and x.strip().lower() in _EMPTY) for x in leaves):
        return Comparison(
            None,
            t(
                f"el código devolvió un valor vacío o nulo; {_no_rows()}",
                f"the code returned an empty or null value; {_no_rows()}",
            ),
            retry=True,
        )
    if any(isinstance(x, float) and not math.isfinite(x) for x in leaves):
        return Comparison(
            None,
            t(
                f"el código devolvió NaN o infinito; {_no_rows()}",
                f"the code returned NaN or infinity; {_no_rows()}",
            ),
            retry=True,
        )
    numbers = [x for x in leaves if isinstance(x, float)]
    words = [x for x in leaves if isinstance(x, str)]
    if len(numbers) < len(leaves):
        if numbers or len(words) < len(leaves):
            return Comparison(
                None,
                t(
                    "el código devolvió una mezcla de texto y cifras.",
                    "the code returned a mix of text and figures.",
                ),
                retry=True,
            )
        tokens = _tokens(" ".join(words))
        if tokens and tokens <= _tokens(reported):
            return Comparison(True, "")
        return Comparison(
            None,
            t(
                "el resultado es texto y no coincide literalmente con lo reportado.",
                "the result is text and does not literally match what was reported.",
            ),
        )
    figures = parse_numbers(reported)
    if not figures:
        return Comparison(
            None,
            t(
                "la cifra reportada no contiene un número con el que comparar.",
                "the reported figure contains no number to compare with.",
            ),
        )
    if all(x == 0.0 for x in numbers) and all(f.value != 0.0 and f.bound not in ("<", "≤") for f in figures):
        return Comparison(
            None,
            t(
                f"el código devolvió 0 y la cifra publicada no es 0; {_no_rows()}",
                f"the code returned 0 and the published figure is not 0; {_no_rows()}",
            ),
            retry=True,
        )
    found = [_match(x, figures) for x in numbers]
    if "dudosa" in found:
        return Comparison(
            None,
            t(
                "el valor solo cumple una cota («<» o «>») y puede corresponder a otra cifra del texto "
                "o leerse de otro modo.",
                'the value only meets a bound ("<" or ">") and may belong to another figure in the text '
                "or be read another way.",
            ),
        )
    if any(f is None for f in found) and all(_within(x, reported) for x in numbers):
        return Comparison(
            None,
            t(
                "el valor cae dentro del intervalo publicado, no en uno de sus extremos.",
                "the value falls inside the printed range, not on one of its ends.",
            ),
        )
    if any(f is None for f in found):
        near = all(_match(x, figures, units=_NEAR) in ("exacta", "magnitud", "cota") for x in numbers)
        return Comparison(False, _near_note() if near else "")
    counted = parse_numbers(reported, wholes=False)
    if len(counted) < len(figures) and any(_match(x, counted) is None for x in numbers):
        return Comparison(
            None,
            t(
                "el resultado solo coincide con el total de un recuento («de N» o «/N»), no con la cifra "
                "contada.",
                'the result only matches the total of a count ("of N" or "/N"), not the counted figure.',
            ),
        )
    return Comparison(True, _sign_note() if "magnitud" in found else "")
