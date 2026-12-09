import copy
from functools import cache
from typing import Any

from pydantic import BaseModel

from basis.lang import Lang, current

_DROP = {
    "title",
    "default",
    "examples",
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "pattern",
    "format",
    "minItems",
    "maxItems",
    "uniqueItems",
    "discriminator",
}


def _resolve(node: Any, defs: dict[str, Any] | None, depth: int = 0) -> Any:
    """Strict-mode schema; with defs=None every $ref stays a reference instead of being inlined."""
    if depth > 12:
        raise ValueError("Esquema demasiado profundo o recursivo")
    if isinstance(node, list):
        return [_resolve(item, defs, depth) for item in node]  # pyright: ignore[reportUnknownVariableType]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        if defs is None:
            return {"$ref": node["$ref"]}
        target = copy.deepcopy(defs[str(node["$ref"]).rsplit("/", 1)[-1]])
        extra = {k: v for k, v in node.items() if k == "description"}
        return _resolve({**target, **extra}, defs, depth + 1)
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key == "properties" and isinstance(value, dict):
            out[key] = {name: _resolve(field, defs, depth + 1) for name, field in value.items()}
            continue
        if key in _DROP:
            continue
        if key == "const":
            out["enum"] = [value]
            continue
        out[key] = value if key == "description" else _resolve(value, defs, depth + 1)
    if out.get("type") == "object":
        properties: dict[str, Any] = out.setdefault("properties", {})
        out["required"] = list(properties)
        out["additionalProperties"] = False
    if "allOf" in out and len(out["allOf"]) == 1:
        merged = {**out.pop("allOf")[0], **out}
        return {"$ref": merged["$ref"]} if defs is None and "$ref" in merged else merged
    return out


def _speak(node: Any, lang: Lang) -> Any:
    """The descriptions ask for the language the review is written in."""
    if lang is Lang.ES:
        return node
    if isinstance(node, list):
        return [_speak(item, lang) for item in node]  # pyright: ignore[reportUnknownVariableType]
    if isinstance(node, dict):
        return {
            key: value.replace("en español", "en inglés")
            if key == "description" and isinstance(value, str)
            else _speak(value, lang)
            for key, value in node.items()  # pyright: ignore[reportUnknownVariableType]
        }
    return node


def strict_schema(model: type[BaseModel], lang: Lang | None = None) -> dict[str, Any]:
    return _strict(model, lang or current())


@cache
def _strict(model: type[BaseModel], lang: Lang) -> dict[str, Any]:
    raw = model.model_json_schema()
    defs: dict[str, Any] = raw.pop("$defs", {})
    return _speak(_resolve(raw, defs), lang)


def family_schema(
    models: tuple[type[BaseModel], ...], refs: bool = False, lang: Lang | None = None
) -> dict[str, Any]:
    """One output format for every call that shares a cached prefix: a different format restarts the cache.

    refs keeps shared sub-schemas under $defs: Anthropic compiles a much smaller grammar that way.
    """
    return _family(models, refs, lang or current())


@cache
def _family(models: tuple[type[BaseModel], ...], refs: bool, lang: Lang) -> dict[str, Any]:
    defs: dict[str, Any] = {}
    branches: list[dict[str, Any]] = []
    for model in models:
        if not refs:
            branches.append({**_strict(model, Lang.ES), "description": f"Formato {model.__name__}"})
            continue
        raw = model.model_json_schema()
        for name, sub in raw.pop("$defs", {}).items():
            strict = _resolve(sub, None)
            if defs.setdefault(name, strict) != strict:
                raise ValueError(f"Dos modelos distintos se llaman {name}")
        branches.append({**_resolve(raw, None), "description": f"Formato {model.__name__}"})
    schema: dict[str, Any] = {
        "type": "object",
        "properties": {"respuesta": {"anyOf": branches}},
        "required": ["respuesta"],
        "additionalProperties": False,
    }
    if defs:
        schema["$defs"] = defs
    return _speak(schema, lang)
