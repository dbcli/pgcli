from collections.abc import Callable
import json
import os
from typing import Any, TypeVar, overload

T = TypeVar("T")

root = os.path.dirname(__file__)
literal_file = os.path.join(root, "pgliterals.json")

with open(literal_file) as f:
    literals = json.load(f)


@overload
def get_literals(literal_type: str) -> tuple[str, ...]: ...


@overload
def get_literals(literal_type: str, type_: Callable[..., T]) -> T: ...


def get_literals(literal_type: str, type_: Callable[..., Any] = tuple) -> Any:
    # Where `literal_type` is one of 'keywords', 'functions', 'datatypes',
    # returns a tuple of literal values of that type.

    return type_(literals[literal_type])
