from dataclasses import dataclass
from typing import Tuple, Union, Any

@dataclass(frozen=True)
class Var:
    name: str
    def __repr__(self): return self.name

Term = Union[str, Var]

@dataclass(frozen=True)
class Not:
    part: Any

@dataclass(frozen=True)
class Atom:
    pred: str
    args: Tuple[Term, ...]

@dataclass(frozen=True)
class And:
    parts: Tuple[Any, ...]

@dataclass(frozen=True)
class Rule:
    head: Atom
    body: Any