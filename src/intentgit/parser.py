from __future__ import annotations

import ast
import re
from pathlib import Path

from .model import Call, Evidence, Intent, Rule


class IntentSyntaxError(ValueError):
    pass


_HEADER = re.compile(r"^intent\s+([A-Za-z][A-Za-z0-9_.-]*)\s*\{\s*$")
_CALL = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)$")


def _strip_comment(line: str) -> str:
    in_string = False
    escaped = False
    out: list[str] = []
    for ch in line:
        if escaped:
            out.append(ch)
            escaped = False
        elif ch == "\\" and in_string:
            out.append(ch)
            escaped = True
        elif ch == '"':
            in_string = not in_string
            out.append(ch)
        elif ch == "#" and not in_string:
            break
        else:
            out.append(ch)
    return "".join(out).strip()


def _string_literal(value: str, path: Path, line: int) -> str:
    try:
        parsed = ast.literal_eval(value)
    except (SyntaxError, ValueError) as exc:
        raise IntentSyntaxError(f"{path}:{line}: expected a quoted string") from exc
    if not isinstance(parsed, str):
        raise IntentSyntaxError(f"{path}:{line}: expected a string")
    return parsed


def _string_list(value: str, path: Path, line: int) -> list[str]:
    try:
        parsed = ast.literal_eval(value)
    except (SyntaxError, ValueError) as exc:
        raise IntentSyntaxError(f"{path}:{line}: expected a list of strings") from exc
    if not isinstance(parsed, list) or not all(isinstance(x, str) for x in parsed):
        raise IntentSyntaxError(f"{path}:{line}: expected a list of strings")
    return parsed


def _parse_call(value: str, path: Path, line: int) -> Call:
    match = _CALL.match(value.strip())
    if not match:
        raise IntentSyntaxError(f"{path}:{line}: expected function-style predicate")
    name, raw_args = match.groups()
    try:
        args = ast.literal_eval(f"({raw_args},)") if raw_args.strip() else ()
    except (SyntaxError, ValueError) as exc:
        raise IntentSyntaxError(f"{path}:{line}: predicate arguments must be literals") from exc
    if not isinstance(args, tuple) or not all(isinstance(x, str) for x in args):
        raise IntentSyntaxError(f"{path}:{line}: predicate arguments must be strings")
    return Call(name=name, args=args)


def parse_intent(path: Path) -> Intent:
    lines = path.read_text(encoding="utf-8").splitlines()
    meaningful = [(i + 1, _strip_comment(line)) for i, line in enumerate(lines)]
    meaningful = [(n, line) for n, line in meaningful if line]
    if not meaningful:
        raise IntentSyntaxError(f"{path}: empty intent file")

    first_line, header = meaningful[0]
    match = _HEADER.match(header)
    if not match:
        raise IntentSyntaxError(f"{path}:{first_line}: expected 'intent ID {{'")
    intent = Intent(intent_id=match.group(1), source=path)

    closed = False
    for line_no, line in meaningful[1:]:
        if line == "}":
            closed = True
            break
        if not line.endswith(";"):
            raise IntentSyntaxError(f"{path}:{line_no}: statements must end with ';'")
        statement = line[:-1].strip()
        if statement.startswith("summary "):
            intent.summary = _string_literal(statement[len("summary "):], path, line_no)
        elif statement.startswith("owns "):
            intent.owns.extend(_string_list(statement[len("owns "):], path, line_no))
        elif statement.startswith("requires "):
            intent.rules.append(Rule("requires", _parse_call(statement[len("requires "):], path, line_no), line_no))
        elif statement.startswith("forbids "):
            intent.rules.append(Rule("forbids", _parse_call(statement[len("forbids "):], path, line_no), line_no))
        elif statement.startswith("evidence "):
            intent.evidence.append(Evidence(_parse_call(statement[len("evidence "):], path, line_no), line_no))
        elif statement.startswith("meta "):
            remainder = statement[len("meta "):]
            if "=" not in remainder:
                raise IntentSyntaxError(f"{path}:{line_no}: meta requires key = \"value\"")
            key, value = remainder.split("=", 1)
            key = key.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", key):
                raise IntentSyntaxError(f"{path}:{line_no}: invalid metadata key")
            intent.metadata[key] = _string_literal(value.strip(), path, line_no)
        else:
            raise IntentSyntaxError(f"{path}:{line_no}: unknown statement")

    if not closed:
        raise IntentSyntaxError(f"{path}: missing closing '}}'")
    if not intent.summary:
        raise IntentSyntaxError(f"{path}: summary is required")
    return intent
