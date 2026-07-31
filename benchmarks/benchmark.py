#!/usr/bin/env python3
"""Create a temporary repository and compare cold versus warm intent checks."""
from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path


def run(root: Path, source_root: Path) -> float:
    start = time.perf_counter()
    subprocess.run(
        ["python3", "-m", "intentgit.cli", "check"],
        cwd=root,
        env={"PYTHONPATH": str(source_root / "src")},
        stdout=subprocess.DEVNULL,
        check=True,
    )
    return (time.perf_counter() - start) * 1000


def main() -> None:
    project = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / "src").mkdir()
        (root / ".intent/intents").mkdir(parents=True)
        for i in range(500):
            (root / f"src/module_{i}.py").write_text(f"VALUE_{i} = {i}\n", encoding="utf-8")
            (root / f".intent/intents/I-{i}.intent").write_text(
                f'intent I-{i} {{\n summary "Protect module {i}";\n requires contains("src/module_{i}.py", "VALUE_{i}");\n}}\n',
                encoding="utf-8",
            )
        cold = run(root, project)
        warm = run(root, project)
        print(f"500 intents: cold={cold:.1f}ms warm={warm:.1f}ms speedup={cold / warm:.2f}x")


if __name__ == "__main__":
    main()
