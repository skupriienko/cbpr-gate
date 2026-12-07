"""Property-based tests for IBAN mod-97-10, UETR UUIDv4, and VoP symmetry."""

from __future__ import annotations

import uuid

from iso20022_cbpr_vop_gate import match_payee_name, validate_iban, validate_uetr


def test_property_iban_single_digit_error_detected() -> None:
    base = "DE89370400440532013000"
    assert validate_iban(base).valid is True
    for idx in range(2, len(base)):
        if not base[idx].isdigit():
            continue
        for d in "0123456789":
            if d == base[idx]:
                continue
            mutated = base[:idx] + d + base[idx + 1 :]
            assert validate_iban(mutated).valid is False


def test_property_uuid4_always_valid_uetr() -> None:
    for _ in range(50):
        assert validate_uetr(str(uuid.uuid4())) is True


def test_property_vop_match_symmetric_in_score() -> None:
    pairs = [
        ("Acme GmbH", "ACME"),
        ("Global Freight Ltd", "Global Freight Europe"),
        ("Alpha Bank", "Beta Insurance"),
    ]
    for a, b in pairs:
        r1 = match_payee_name(a, b)
        r2 = match_payee_name(b, a)
        assert r1.score == r2.score
        assert r1.outcome == r2.outcome
