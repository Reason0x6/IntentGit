from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from . import __version__
from .cache import Cache
from .checks import UnknownPredicate, check_intents
from .parser import IntentSyntaxError, parse_intent
from .repository import RepositoryError, ensure_layout, git_root, intent_files


def _load(root: Path):
    return [parse_intent(path) for path in intent_files(root)]


def _commit_hash(root: Path) -> str | None:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return result.stdout.strip() if result.returncode == 0 else None


def cmd_init(args: argparse.Namespace) -> int:
    root = git_root()
    ensure_layout(root)
    print(f"Initialised IntentGit in {root / '.intent'}")
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    root = git_root()
    ensure_layout(root)
    path = root / ".intent" / "intents" / f"{args.intent_id}.intent"
    if path.exists():
        print(f"error: intent already exists: {path}", file=sys.stderr)
        return 2
    summary = args.summary or "Describe the desired outcome"
    path.write_text(
        f'''intent {args.intent_id} {{\n  summary "{summary.replace('\\', '\\\\').replace(chr(34), '\\"')}";\n  owns [];\n\n  # Deterministic predicates available in the PoC:\n  # requires file_exists("path");\n  # requires contains("path", "text");\n  # forbids contains("path", "text");\n  # requires glob_exists("tests/test_*.py");\n  # evidence test("tests/test_feature.py");\n}}\n''',
        encoding="utf-8",
    )
    print(path.relative_to(root))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = git_root()
    ensure_layout(root)
    intents = _load(root)
    if args.intent_ids:
        wanted = set(args.intent_ids)
        intents = [i for i in intents if i.intent_id in wanted]
        missing = wanted - {i.intent_id for i in intents}
        if missing:
            print(f"error: unknown intent(s): {', '.join(sorted(missing))}", file=sys.stderr)
            return 2
    cache = Cache(root / ".intent" / "cache" / "checks.sqlite3")
    try:
        result = check_intents(root, intents, cache)
        cache.record_run(_commit_hash(root), result.passed, result.evaluated, result.cache_hits)
    finally:
        cache.close()
    for diagnostic in result.diagnostics:
        suffix = " [cached]" if diagnostic.cached else ""
        print(f"{diagnostic.source}:{diagnostic.line}: {diagnostic.severity} {diagnostic.code}: {diagnostic.message}{suffix}")
    state = "PASS" if result.passed else "FAIL"
    print(f"Intent check {state}: {len(intents)} intent(s), {result.evaluated} evaluated, {result.cache_hits} cache hit(s)")
    return 0 if result.passed else 1


def cmd_status(args: argparse.Namespace) -> int:
    root = git_root()
    intents = _load(root)
    print(f"{len(intents)} intent(s)")
    for intent in intents:
        print(f"  {intent.intent_id:<20} {intent.summary}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    root = git_root()
    for intent in _load(root):
        if intent.intent_id == args.intent_id:
            print(f"intent {intent.intent_id}\nsummary: {intent.summary}")
            if intent.owns:
                print("owns:")
                for owned in intent.owns:
                    print(f"  - {owned}")
            print("checks:")
            for rule in intent.rules:
                print(f"  - {rule.polarity} {rule.call.name}{rule.call.args}")
            for evidence in intent.evidence:
                print(f"  - evidence {evidence.call.name}{evidence.call.args}")
            return 0
    print(f"error: unknown intent: {args.intent_id}", file=sys.stderr)
    return 2


def cmd_why(args: argparse.Namespace) -> int:
    root = git_root()
    target = Path(args.path).as_posix()
    matches = []
    for intent in _load(root):
        for owned in intent.owns:
            if target == owned or target.startswith(owned.rstrip("/") + "/"):
                matches.append(intent)
    if not matches:
        print(f"No intent claims ownership of {target}")
        return 1
    for intent in matches:
        print(f"{intent.intent_id}: {intent.summary}")
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    root = git_root()
    cache = Cache(root / ".intent" / "cache" / "checks.sqlite3")
    try:
        rows = cache.recent_runs(args.limit)
    finally:
        cache.close()
    for checked_at, commit_hash, passed, evaluated, hits in rows:
        print(f"{checked_at} {'PASS' if passed else 'FAIL'} {(commit_hash or '-')[:12]} evaluated={evaluated} cache_hits={hits}")
    return 0


def cmd_commit(args: argparse.Namespace) -> int:
    root = git_root()
    rc = cmd_check(argparse.Namespace(intent_ids=[]))
    if rc != 0:
        print("Commit aborted because intent checks failed.", file=sys.stderr)
        return rc
    command = ["git", "commit"]
    if args.message:
        command += ["-m", args.message]
    if args.intent_ids:
        command += ["-m", "\n".join(f"Intent: {intent_id}" for intent_id in args.intent_ids)]
    return subprocess.call(command, cwd=root)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="intent", description="Intent-oriented checks for Git repositories")
    parser.add_argument("--version", action="version", version=f"intent {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="initialise .intent metadata")
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("start", help="create an intent specification")
    p.add_argument("intent_id")
    p.add_argument("--summary")
    p.set_defaults(func=cmd_start)
    p = sub.add_parser("check", help="run deterministic incremental checks")
    p.add_argument("intent_ids", nargs="*")
    p.set_defaults(func=cmd_check)
    p = sub.add_parser("status", help="list declared intents")
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("show", help="show one intent")
    p.add_argument("intent_id")
    p.set_defaults(func=cmd_show)
    p = sub.add_parser("why", help="show intents owning a path")
    p.add_argument("path")
    p.set_defaults(func=cmd_why)
    p = sub.add_parser("log", help="show recent check runs")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=cmd_log)
    p = sub.add_parser("commit", help="check intents, then invoke git commit")
    p.add_argument("intent_ids", nargs="*")
    p.add_argument("-m", "--message")
    p.set_defaults(func=cmd_commit)
    return parser


def main() -> int:
    parser = build_parser()
    try:
        args = parser.parse_args()
        return int(args.func(args))
    except (RepositoryError, IntentSyntaxError, UnknownPredicate, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
