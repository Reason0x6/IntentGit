from __future__ import annotations

import fnmatch
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

from .cache import Cache
from .hashutil import file_hash, stable_hash
from .model import Call, CheckResult, Diagnostic, Intent


class UnknownPredicate(ValueError):
    pass


def _resolve(root: Path, value: str) -> Path:
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"path escapes repository: {value}") from exc
    return candidate


def dependencies(root: Path, call: Call) -> list[Path]:
    if call.name in {"file_exists", "contains", "not_contains", "test"} and call.args:
        return [_resolve(root, call.args[0])]
    if call.name == "glob_exists" and call.args:
        return sorted(p for p in root.rglob("*") if p.is_file() and fnmatch.fnmatch(p.relative_to(root).as_posix(), call.args[0]))
    if call.name == "git_clean":
        return []
    raise UnknownPredicate(call.name)


def evaluate(root: Path, call: Call) -> tuple[bool, str]:
    if call.name == "file_exists" and len(call.args) == 1:
        path = _resolve(root, call.args[0])
        return path.is_file(), f"file must exist: {call.args[0]}"
    if call.name == "contains" and len(call.args) == 2:
        path = _resolve(root, call.args[0])
        ok = path.is_file() and call.args[1] in path.read_text(encoding="utf-8", errors="replace")
        return ok, f"{call.args[0]} must contain {call.args[1]!r}"
    if call.name == "not_contains" and len(call.args) == 2:
        path = _resolve(root, call.args[0])
        ok = path.is_file() and call.args[1] not in path.read_text(encoding="utf-8", errors="replace")
        return ok, f"{call.args[0]} must not contain {call.args[1]!r}"
    if call.name == "glob_exists" and len(call.args) == 1:
        matches = dependencies(root, call)
        return bool(matches), f"at least one file must match {call.args[0]!r}"
    if call.name == "test" and len(call.args) == 1:
        path = _resolve(root, call.args[0])
        return path.is_file(), f"evidence test file must exist: {call.args[0]}"
    if call.name == "git_clean" and len(call.args) == 0:
        result = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        return result.returncode == 0 and not result.stdout.strip(), "working tree must be clean"
    raise UnknownPredicate(f"{call.name}/{len(call.args)}")


def _dep_state(root: Path, call: Call) -> list[tuple[str, str]]:
    state: list[tuple[str, str]] = []
    for path in dependencies(root, call):
        rel = path.relative_to(root).as_posix()
        state.append((rel, file_hash(path) if path.is_file() else "<missing>"))
    if call.name == "git_clean":
        result = subprocess.run(["git", "status", "--porcelain"], cwd=root, text=True, stdout=subprocess.PIPE)
        state.append(("<git-status>", stable_hash(result.stdout)))
    return state


def _check_call(root: Path, intent: Intent, polarity: str, call: Call, line: int, cache: Cache) -> tuple[bool, list[Diagnostic], bool]:
    fingerprint = {
        "engine": 1,
        "intent": intent.intent_id,
        "polarity": polarity,
        "call": {"name": call.name, "args": call.args},
        "dependencies": _dep_state(root, call),
    }
    key = stable_hash(fingerprint)
    cached = cache.get(key)
    if cached is not None:
        passed, raw = cached
        diagnostics = [Diagnostic(**{**item, "cached": True}) for item in raw]
        return passed, diagnostics, True

    predicate_passed, description = evaluate(root, call)
    passed = predicate_passed if polarity == "requires" else not predicate_passed
    diagnostics: list[Diagnostic] = []
    if not passed:
        expectation = "required predicate failed" if polarity == "requires" else "forbidden predicate matched"
        diagnostics.append(Diagnostic(
            intent_id=intent.intent_id,
            severity="error",
            code="IG1001" if polarity == "requires" else "IG1002",
            message=f"{expectation}: {description}",
            source=str(intent.source.relative_to(root)),
            line=line,
        ))
    cache.put(key, passed, [asdict(d) for d in diagnostics])
    return passed, diagnostics, False


def check_intents(root: Path, intents: list[Intent], cache: Cache) -> CheckResult:
    diagnostics: list[Diagnostic] = []
    evaluated = 0
    hits = 0
    all_passed = True
    for intent in intents:
        for rule in intent.rules:
            passed, diags, cached = _check_call(root, intent, rule.polarity, rule.call, rule.line, cache)
            evaluated += int(not cached)
            hits += int(cached)
            all_passed = all_passed and passed
            diagnostics.extend(diags)
        for evidence in intent.evidence:
            passed, diags, cached = _check_call(root, intent, "requires", evidence.call, evidence.line, cache)
            evaluated += int(not cached)
            hits += int(cached)
            all_passed = all_passed and passed
            diagnostics.extend(diags)
    return CheckResult(all_passed, tuple(diagnostics), evaluated, hits)
