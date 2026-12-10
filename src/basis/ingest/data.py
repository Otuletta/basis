import codecs
import csv
import io
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from basis.lang import t

STATISTICAL = {".dta", ".sav", ".zsav", ".por"}
SPREADSHEETS = {".xlsx", ".xlsm", ".xls", ".ods"}
TABULAR = {".csv", ".tsv", ".tab", ".rda", ".rdata", ".rds", ".json", *SPREADSHEETS, *STATISTICAL}
DELIMITED_TEXT = {".txt", ".dat"}
_SMALL_ROWS = 40
_SMALL_COLS = 14
_MAX_COLUMNS = 40
_PROFILE_LIMIT = 3500
_LABEL_LIMIT = 80
_CODES_LIMIT = 160
_LOAD_LIMIT = 100_000_000
_PACKED_LIMIT = 30_000_000
_R_DOWNLOAD_LIMIT = 10_000_000
_PACKED = {".xlsx", ".xlsm", ".ods", ".rda", ".rdata", ".rds", ".zsav"}
_R_DATA = {".rda", ".rdata", ".rds"}
_BOMS = ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16"))


@dataclass
class Table:
    source: str
    frame: pd.DataFrame
    notes: list[str] = field(default_factory=list[str])
    labels: dict[str, str] = field(default_factory=dict[str, str])
    codes: dict[str, str] = field(default_factory=dict[str, str])


def cell(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value).strip()


def _header(raw: pd.DataFrame) -> int:
    counts = raw.head(30).notna().sum(axis=1).tolist()
    if not counts:
        return -1
    widest = max(counts)
    for row, count in enumerate(counts[:15]):
        if count < 0.5 * widest or count == 0:
            continue
        values = [v for v in raw.iloc[row].tolist() if cell(v)]
        textual = sum(isinstance(v, str) and not _is_number(v) for v in values)
        return row if textual >= 0.6 * len(values) else -1
    return -1


def _is_number(text: str) -> bool:
    try:
        float(text.replace(",", ""))
    except ValueError:
        return False
    return True


def _columns(values: list[Any]) -> list[str]:
    names: list[str] = []
    seen: dict[str, int] = {}
    for index, value in enumerate(values):
        name = cell(value) or f"col_{index + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}.{seen[name]}"
        else:
            seen[name] = 0
        names.append(name)
    return names


def _shape(raw: pd.DataFrame, source: str, comma: bool = False) -> Table:
    raw = raw.dropna(how="all").dropna(axis=1, how="all")
    header = _header(raw)
    notes = [" ".join(cell(v) for v in raw.iloc[r].tolist() if cell(v)) for r in range(max(header, 0))]
    if header < 0:
        frame = raw.reset_index(drop=True)
        frame.columns = [f"col_{i + 1}" for i in range(frame.shape[1])]
        for i in range(frame.shape[1]):
            frame.isetitem(i, _numeric(frame.iloc[:, i], comma))
        return Table(source=source, frame=frame, notes=notes)
    frame = raw.iloc[header + 1 :].reset_index(drop=True)
    frame.columns = _columns(raw.iloc[header].tolist())
    for i in range(frame.shape[1]):
        frame.isetitem(i, _numeric(frame.iloc[:, i], comma))
    return Table(source=source, frame=frame, notes=notes)


def _numeric(column: Any, comma: bool = False) -> Any:
    try:
        return pd.to_numeric(column)
    except (ValueError, TypeError):
        pass
    if comma:
        try:
            return pd.to_numeric(column.str.replace(",", ".", regex=False))
        except (ValueError, TypeError, AttributeError):
            pass
    return column


def _sniff(sample: str, suffix: str) -> str:
    try:
        return csv.Sniffer().sniff(sample[:65536], delimiters=",;\t|").delimiter
    except csv.Error:
        return "\t" if suffix in {".tsv", ".tab", *DELIMITED_TEXT} else ","


def _encoding(path: Path) -> str:
    """UTF-8 unless a BOM says otherwise or the start of the file is not UTF-8, as in an Excel CSV saved on
    Windows, which is then read as cp1252."""
    with path.open("rb") as handle:
        start = handle.read(1 << 20)
    marked = next((name for bom, name in _BOMS if start.startswith(bom)), None)
    if marked:
        return marked
    try:
        codecs.getincrementaldecoder("utf-8")().decode(start, final=False)
    except UnicodeDecodeError:
        return "cp1252"
    return "utf-8"


def _sample(path: Path) -> str:
    with path.open(encoding=_encoding(path), errors="replace") as handle:
        return handle.read(65536)


def _delimiter(path: Path) -> str:
    return _sniff(_sample(path), path.suffix.lower())


def oversized(path: Path, downloaded: bool = False) -> str | None:
    """Why a table file is too large to load whole into memory, if it is."""
    size = path.stat().st_size
    suffix = path.suffix.lower()
    # The R reader is pure Python, about 2 MB a second, so files fetched from a citation get less room.
    if downloaded and suffix in _R_DATA:
        limit = _R_DOWNLOAD_LIMIT
    else:
        limit = _PACKED_LIMIT if suffix in _PACKED else _LOAD_LIMIT
    if size <= limit:
        return None
    taken, allowed = math.ceil(size / 1e6), round(limit / 1e6)
    return t(
        f"ocupa {taken} MB y no se cargó porque supera el límite de {allowed} MB",
        f"it takes {taken} MB and was not loaded because it exceeds the {allowed} MB limit",
    )


def looks_tabular(path: Path) -> bool:
    """Plain text whose lines split into the same number of fields."""
    sample = _sample(path)
    lines = [line for line in sample.splitlines()[:60] if line.strip() and not line.startswith(("#", "!"))]
    if len(lines) < 5:
        return False
    for delimiter in "\t,;|":
        counts = Counter(line.count(delimiter) for line in lines)
        per_line, often = counts.most_common(1)[0]
        if often >= 0.9 * len(lines) and (per_line >= 2 or (delimiter == "\t" and per_line >= 1)):
            return True
    return False


def _ragged(text: str, sep: str) -> pd.DataFrame:
    """Rows of uneven length, such as a title line above the table, padded to the widest row."""
    width = max((len(row) for row in csv.reader(io.StringIO(text), delimiter=sep)), default=1)
    return pd.read_csv(io.StringIO(text), sep=sep, header=None, dtype=object, names=list(range(width)))


def _statistical(path: Path, rel: str, suffix: str) -> Table:
    """Stata and SPSS files keep their numeric codes, so means and tests can be redone; the variable and
    value labels travel alongside to say what each column and code means."""
    import pyreadstat

    read = {".dta": pyreadstat.read_dta, ".por": pyreadstat.read_por}.get(suffix, pyreadstat.read_sav)
    frame, meta = read(str(path))
    labels = {str(k): str(v) for k, v in (meta.column_names_to_labels or {}).items() if v}
    sets = meta.value_labels or {}
    codes = {
        str(column): ", ".join(f"{cell(code)}={text}" for code, text in sets[name].items())
        for column, name in (meta.variable_to_label or {}).items()
        if sets.get(name)
    }
    return Table(source=rel, frame=pd.DataFrame(frame), labels=labels, codes=codes)


def load_tables(path: Path, rel: str) -> list[Table]:
    suffix = path.suffix.lower()
    if suffix in STATISTICAL:
        return [_statistical(path, rel, suffix)]
    if suffix in DELIMITED_TEXT:
        lines = path.read_text(encoding=_encoding(path), errors="replace").splitlines()
        body = "\n".join(line for line in lines if not line.startswith(("#", "!")))
        sep = _sniff(body, suffix)
        try:
            raw = pd.read_csv(io.StringIO(body), sep=sep, header=None, dtype=object)
        except pd.errors.ParserError:
            raw = _ragged(body, sep)
        return [_shape(raw, rel, sep == ";")]
    if suffix in {".csv", ".tsv", ".tab"}:
        sep, encoding = _delimiter(path), _encoding(path)
        try:
            raw = pd.read_csv(
                path, sep=sep, header=None, dtype=object, encoding=encoding, encoding_errors="replace"
            )
        except pd.errors.ParserError:
            raw = _ragged(path.read_text(encoding=encoding, errors="replace"), sep)
        return [_shape(raw, rel, sep == ";")]
    if suffix in SPREADSHEETS:
        sheets = pd.read_excel(path, sheet_name=None, header=None, engine="calamine")
        return [_shape(raw, f"{rel}!{name}") for name, raw in sheets.items()]
    if suffix in {".rda", ".rdata", ".rds"}:
        import rdata

        converted = rdata.read_rds(path) if suffix == ".rds" else rdata.read_rda(path)
        objects = converted if isinstance(converted, dict) else {path.stem: converted}
        tables: list[Table] = []
        for name, value in objects.items():
            if isinstance(value, pd.DataFrame):
                frame = (
                    value.reset_index(names="row_name")
                    if not value.index.equals(pd.RangeIndex(len(value)))
                    else value
                )
                tables.append(Table(source=f"{rel}!{name}", frame=frame.reset_index(drop=True)))
        return tables
    if suffix == ".json":
        return [Table(source=rel, frame=pd.read_json(path))]
    return []


def _legend(table: Table, name: str) -> str:
    label, codes = table.labels.get(name), table.codes.get(name)
    text = f" «{label[:_LABEL_LIMIT]}»" if label else ""
    return text + (f" [códigos: {codes[:_CODES_LIMIT]}]" if codes else "")


def _column_summary(name: str, series: Any, legend: str = "") -> str:
    filled: Any = series.dropna()
    missing = len(series) - len(filled)
    gap = f", {missing} vacías" if missing else ""
    if len(filled) and pd.api.types.is_numeric_dtype(filled):
        numbers: Any = filled.astype(float)
        return (
            f"- {name}{legend} (número{gap}): min {cell(numbers.min())}, max {cell(numbers.max())}, "
            f"media {cell(numbers.mean())}"
        )
    values = filled.astype(str)
    unique = values.nunique()
    examples = ", ".join(f'"{v[:40]}"' for v in values.drop_duplicates().head(4))
    return f"- {name}{legend} (texto, {unique} distintos{gap}): {examples}"


def _csv(frame: pd.DataFrame) -> str:
    buffer = io.StringIO()
    frame.map(cell).to_csv(buffer, index=False, lineterminator="\n")
    return buffer.getvalue().strip()


def profile(table: Table, same_as: str | None = None) -> str:
    frame = table.frame
    rows, cols = frame.shape
    lines = [f"{table.source}: {rows} filas x {cols} columnas"]
    if table.notes:
        lines.append("Notas: " + " / ".join(n[:300] for n in table.notes if n))
    if same_as and rows > _SMALL_ROWS:
        lines.append(f"Mismas columnas que {same_as}. Primeras filas (CSV):")
        lines.append(_csv(frame.iloc[:3, :_MAX_COLUMNS]))
        return "\n".join(lines)
    if rows <= _SMALL_ROWS and cols <= _SMALL_COLS:
        described = [f"- {n}{_legend(table, str(n))}" for n in frame.columns if _legend(table, str(n))]
        if described:
            lines += ["Columnas:", *described]
        lines.append("Contenido completo (CSV):")
        lines.append(_csv(frame))
        return "\n".join(lines)
    lines.append("Columnas:")
    lines.extend(
        _column_summary(str(name), frame.iloc[:, i], _legend(table, str(name)))
        for i, name in enumerate(frame.columns[:_MAX_COLUMNS])
    )
    if cols > _MAX_COLUMNS:
        lines.append(f"- … y {cols - _MAX_COLUMNS} columnas más")
    lines.append("Primeras filas (CSV):")
    lines.append(_csv(frame.iloc[:5, :_MAX_COLUMNS]))
    text = "\n".join(lines)
    return text if len(text) <= _PROFILE_LIMIT else text[:_PROFILE_LIMIT] + "\n…"


def profile_all(tables: list[Table]) -> str:
    seen: dict[tuple[str, ...], str] = {}
    parts: list[str] = []
    for table in tables:
        columns = tuple(str(c) for c in table.frame.columns)
        parts.append(profile(table, seen.get(columns)))
        seen.setdefault(columns, table.source)
    return "\n\n".join(parts)
