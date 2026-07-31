from src.payments import create_payment


def test_idempotency_key_is_preserved():
    assert create_payment("INV-1", "KEY-1")["idempotency_key"] == "KEY-1"
