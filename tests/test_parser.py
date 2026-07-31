from pathlib import Path

from intentgit.parser import parse_intent


def test_parse(tmp_path: Path):
    path = tmp_path / "A.intent"
    path.write_text('''intent PAY-1 {\n summary "Avoid duplicates";\n owns ["src/pay.py"];\n requires contains("src/pay.py", "key");\n evidence test("tests/test_pay.py");\n}\n''')
    intent = parse_intent(path)
    assert intent.intent_id == "PAY-1"
    assert intent.summary == "Avoid duplicates"
    assert intent.rules[0].call.name == "contains"
