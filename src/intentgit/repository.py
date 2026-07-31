from __future__ import annotations

import subprocess
from pathlib import Path


class RepositoryError(RuntimeError):
    pass


def git_root(start: Path | None = None) -> Path:
    cwd = start or Path.cwd()
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RepositoryError("not inside a Git repository")
    return Path(result.stdout.strip()).resolve()


def ensure_layout(root: Path) -> None:
    (root / ".intent" / "intents").mkdir(parents=True, exist_ok=True)
    (root / ".intent" / "cache").mkdir(parents=True, exist_ok=True)
    config = root / ".intent" / "config.toml"
    if not config.exists():
        config.write_text(
            "version = 1\nintent_dir = \".intent/intents\"\ncache_db = \".intent/cache/checks.sqlite3\"\n",
            encoding="utf-8",
        )
    gitignore = root / ".intent" / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("cache/\n", encoding="utf-8")


def intent_files(root: Path) -> list[Path]:
    return sorted((root / ".intent" / "intents").glob("*.intent"))
