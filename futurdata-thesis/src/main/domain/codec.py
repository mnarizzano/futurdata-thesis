"""Pure in-memory mapping, not a file repository or a legacy format adapter."""

from __future__ import annotations

import copy
from dataclasses import fields, is_dataclass
from enum import Enum
from types import UnionType
from typing import Union, get_args, get_origin, get_type_hints


def encode(value):
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {item.name: encode(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, list):
        return [encode(item) for item in value]
    if isinstance(value, dict):
        return {key: encode(item) for key, item in value.items()}
    return copy.deepcopy(value)


def decode(expected, value):
    origin, args = get_origin(expected), get_args(expected)
    if origin in (Union, UnionType):
        if value is None and type(None) in args:
            return None
        candidates = [item for item in args if item is not type(None)]
        if len(candidates) != 1:
            raise ValueError("Unsupported ambiguous field")
        return decode(candidates[0], value)
    if origin is list:
        if not isinstance(value, list):
            raise ValueError("Expected array")
        return [decode(args[0], item) for item in value]
    if expected is dict or origin is dict:
        if not isinstance(value, dict):
            raise ValueError("Expected object")
        if args:
            return {
                decode(args[0], key): decode(args[1], item)
                for key, item in value.items()
            }
        return copy.deepcopy(value)
    if isinstance(expected, type) and issubclass(expected, Enum):
        return expected(value)
    if is_dataclass(expected):
        if not isinstance(value, dict):
            raise ValueError("Expected object")
        definitions = {item.name for item in fields(expected)}
        unknown = set(value) - definitions
        if unknown:
            raise ValueError(
                f"Unknown fields for {expected.__name__}: {sorted(unknown)}"
            )
        hints = get_type_hints(expected)
        return expected(
            **{key: decode(hints[key], item) for key, item in value.items()}
        )
    if expected is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Expected number")
    elif expected is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Expected integer")
    elif expected is not type(None) and not isinstance(value, expected):
        raise ValueError(f"Expected {expected.__name__}")
    return copy.deepcopy(value)
