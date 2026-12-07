"""Mutation tests verifying CBPR+ ISO 20022 defects flip validation from PASS to FAIL."""

from __future__ import annotations

import pytest
from conftest import VALID_PACS008_XML

from iso20022_cbpr_vop_gate import CbprIso20022Validator


@pytest.mark.parametrize(
    ("target", "replacement", "expected_code"),
    [
        ("FIToFICstmrCdtTrf", "UnknownRootMsg", "UNSUPPORTED_ISO20022_MSG"),
        ("<MsgId>MSG-2026-CBPR-001</MsgId>", "<MsgId></MsgId>", "MISSING_MSG_ID"),
        ("eb9a5c8e-2f1a-4b7d-9e3c-1234567890ab", "not-a-uuidv4", "INVALID_UETR_UUIDV4"),
        ("DE89370400440532013000", "DE89370400440532013099", "INVALID_IBAN_MOD97"),
        ("DEUTDEFFXXX", "BADBIC", "INVALID_BIC_FORMAT"),
        (
            "<TwnNm>Frankfurt am Main</TwnNm>",
            "<AdrLine>Frankfurt</AdrLine>",
            "UNSTRUCTURED_ADDRESS_FORBIDDEN",
        ),
    ],
)
def test_mutation_cbpr_defects_caught(target: str, replacement: str, expected_code: str) -> None:
    mutated = VALID_PACS008_XML.replace(target, replacement)
    report = CbprIso20022Validator().validate_xml_bytes(mutated.encode("utf-8"))
    assert report.valid is False
    assert any(issue.code == expected_code for issue in report.issues)


def test_mutation_hybrid_address_strict_vs_warning() -> None:
    hybrid = VALID_PACS008_XML.replace(
        "<TwnNm>Frankfurt am Main</TwnNm>",
        "<AdrLine>Legacy Line 1</AdrLine><TwnNm>Frankfurt am Main</TwnNm>",
        1,
    )
    validator = CbprIso20022Validator()
    warn_rep = validator.validate_xml_bytes(hybrid.encode("utf-8"), strict_structured=False)
    assert warn_rep.valid is True
    assert warn_rep.warning_count >= 1

    strict_rep = validator.validate_xml_bytes(hybrid.encode("utf-8"), strict_structured=True)
    assert strict_rep.valid is False
    assert any(i.code == "HYBRID_ADDRESS_DETECTED" for i in strict_rep.issues)
