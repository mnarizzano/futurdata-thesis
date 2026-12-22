"""Formal JSON Schema generated from the single canonical dataclass contract."""

from dataclasses import fields, is_dataclass
from enum import Enum
from types import UnionType
from typing import Union, get_args, get_origin, get_type_hints

from ..domain import (
    Artifact,
    Instruction,
    Process,
    Quantity,
    SeparationTree,
    TreeConnection,
)
from ..domain.values import UNITS


def project_schema():
    definitions = {}

    def schema(kind):
        origin, args = get_origin(kind), get_args(kind)
        if origin in (Union, UnionType):
            return {"anyOf": [schema(item) for item in args]}
        if origin is list:
            return {"type": "array", "items": schema(args[0])}
        if kind is dict or origin is dict:
            return {
                "type": "object",
                "additionalProperties": schema(args[1]) if args else True,
            }
        if kind is type(None):
            return {"type": "null"}
        if isinstance(kind, type) and issubclass(kind, Enum):
            return {"type": "string", "enum": [item.value for item in kind]}
        if is_dataclass(kind):
            name = kind.__name__
            if name not in definitions:
                definitions[name] = {}
                hints = get_type_hints(kind)
                properties = {
                    field.name: schema(hints[field.name]) for field in fields(kind)
                }
                required = []
                if kind in (Artifact, Process, Instruction, TreeConnection):
                    required = ["id"]
                    properties["id"] = {"type": "string", "minLength": 1}
                if name == "PathwaySelection":
                    required = ["id", "name"]
                    properties["id"] = {"type": "string", "minLength": 1}
                    properties["name"] = {"type": "string", "minLength": 1}
                if kind is TreeConnection:
                    required += ["source", "target"]
                if kind is SeparationTree:
                    required = ["format", "schema_version"]
                    properties["format"] = {"const": "ariadne.separation-tree"}
                    properties["schema_version"] = {"const": "3.0"}
                if kind is Quantity:
                    properties["unit"] = {"enum": list(UNITS)}
                    for key in ("value", "uncertainty"):
                        properties[key] = {
                            "anyOf": [
                                {"type": "number", "minimum": 0},
                                {"type": "null"},
                            ]
                        }
                definitions[name] = {
                    "type": "object",
                    "properties": properties,
                    "additionalProperties": False,
                    "required": required,
                }
            return {"$ref": "#/$defs/" + name}
        return {
            "type": {str: "string", float: "number", int: "integer", bool: "boolean"}[
                kind
            ]
        }

    result = schema(SeparationTree)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://ariadne.local/schema/separation-tree-3.0.json",
        "title": "ARIADNE AND-OR separation tree 3.0",
        "$comment": "Schema validation is supplemented by domain value and graph validation.",
        **result,
        "$defs": definitions,
    }


def validate_project_payload(payload):
    from jsonschema import Draft202012Validator

    if (
        payload.get("format") != "ariadne.separation-tree"
        or payload.get("schema_version") != "3.0"
    ):
        raise ValueError("Unsupported project schema version")
    problem = next(Draft202012Validator(project_schema()).iter_errors(payload), None)
    if problem is not None:
        location = ".".join(str(item) for item in problem.absolute_path) or "project"
        raise ValueError(location + ": " + problem.message)
