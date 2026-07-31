def create_payment(invoice_id: str, idempotency_key: str) -> dict[str, str]:
    """Create a payment using a caller-provided idempotency key."""
    return {"invoice_id": invoice_id, "idempotency_key": idempotency_key}
