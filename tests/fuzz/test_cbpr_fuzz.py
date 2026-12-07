"""Fuzz tests for ISO 20022 XML parser, IBAN/VoP, and MCP 4 MiB stdio guard."""

from __future__ import annotations

import random

from iso20022_cbpr_vop_gate import CbprIso20022Validator, match_payee_name, validate_iban
from iso20022_cbpr_vop_gate.mcp_server import MAX_MESSAGE_BYTES, handle_raw_line


def test_fuzz_xml_and_iban_never_raise() -> None:
    validator = CbprIso20022Validator()
    rng = random.Random(20022)  # noqa: S311
    for size in (0, 1, 16, 128, 512):
        payload = bytes(rng.randrange(0, 256) for _ in range(size))
        report = validator.validate_xml_bytes(payload)
        assert report.valid is False

    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
    for _ in range(100):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 35)))
        assert isinstance(validate_iban(s).valid, bool)
        assert 0.0 <= match_payee_name(s, "ACME").score <= 1.0


def test_fuzz_mcp_4mib_guard_and_bad_json() -> None:
    oversized = b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"pad":"' + (b"x" * MAX_MESSAGE_BYTES) + b'"}}\n'
    resp = handle_raw_line(oversized)
    assert resp is not None
    assert b"-32600" in resp

    for bad in (b"{broken\n", b"\xff\xfe\n", b"[1,2]\n", b'{"jsonrpc":"1.0"}\n'):
        out = handle_raw_line(bad)
        assert out is not None
        assert b'"error"' in out
