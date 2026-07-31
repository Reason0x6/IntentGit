from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Call:
    name: str
    args: tuple[str, ...]


@dataclass(frozen=True)
class Rule:
    polarity: str  # requires | forbids
    call: Call
    line: int


@dataclass(frozen=True)
class Evidence:
    call: Call
    line: int


@dataclass
class Intent:
    intent_id: str
    source: Path
    summary: str = ""
    owns: list[str] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Diagnostic:
    intent_id: str
    severity: str
    code: str
    message: str
    source: str
    line: int
    cached: bool = False


@dataclass(frozen=True)
class CheckResult:
    passed: bool
    diagnostics: tuple[Diagnostic, ...]
    evaluated: int
    cache_hits: int
