from pathlib import Path

from intentgit.cache import Cache
from intentgit.checks import check_intents
from intentgit.parser import parse_intent


def test_incremental_cache(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/app.py").write_text("idempotency_key = 'x'\n")
    spec = tmp_path / "X.intent"
    spec.write_text('''intent PAY-1 {\n summary "Avoid duplicates";\n requires contains("src/app.py", "idempotency_key");\n}\n''')
    intent = parse_intent(spec)
    cache = Cache(tmp_path / "cache.sqlite3")
    try:
        first = check_intents(tmp_path, [intent], cache)
        second = check_intents(tmp_path, [intent], cache)
    finally:
        cache.close()
    assert first.passed and first.evaluated == 1 and first.cache_hits == 0
    assert second.passed and second.evaluated == 0 and second.cache_hits == 1
