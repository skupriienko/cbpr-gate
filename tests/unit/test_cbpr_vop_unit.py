"""Unit tests for IBAN mod-97, UETR UUIDv4, BIC, EPC VoP, license_guard, and CBPR+ XML."""

from __future__ import annotations

import hashlib
import hmac

from conftest import VALID_PACS008_XML

from iso20022_cbpr_vop_gate import (
    CbprIso20022Validator,
    VopOutcome,
    check_license,
    match_payee_name,
    require_pro_license,
    validate_bic,
    validate_iban,
    validate_uetr,
)


def test_iban_bic_uetr_validation() -> None:
    assert validate_iban("DE89 3704 0044 0532 0130 00").valid is True
    assert validate_iban("FR1420041010050500013M02606").valid is True
    assert validate_iban("DE89370400440532013099").valid is False
    assert validate_iban("DE893704004405320130").valid is False  # wrong DE length

    assert validate_uetr("eb9a5c8e-2f1a-4b7d-9e3c-1234567890ab") is True
    assert validate_uetr("eb9a5c8e-2f1a-1b7d-9e3c-1234567890ab") is False  # v1 not v4
    assert validate_bic("DEUTDEFFXXX") is True
    assert validate_bic("BNPAFRPP") is True
    assert validate_bic("BAD") is False


def test_epc_vop_name_matching() -> None:
    res_exact = match_payee_name("Müller & Söhne GmbH", "Muller & Sohne")
    assert res_exact.outcome == VopOutcome.MATCH

    res_close = match_payee_name("Acme Logistics", "Acme Logistics Group")
    assert res_close.outcome == VopOutcome.CLOSE_MATCH

    res_no = match_payee_name("Alpha Trading", "Omega Energy")
    assert res_no.outcome == VopOutcome.NO_MATCH


def test_valid_pacs008_passes_and_inspects() -> None:
    validator = CbprIso20022Validator()
    report = validator.validate_xml_bytes(VALID_PACS008_XML.encode("utf-8"))
    assert report.valid is True
    assert report.message_type == "pacs.008"
    assert report.transactions_checked == 1

    summary = validator.inspect_xml_bytes(VALID_PACS008_XML.encode("utf-8"))
    assert summary["valid"] is True
    assert len(summary["ibans"]) == 2


def test_license_guard_enforcement() -> None:
    assert check_license(enforce=False).valid is True
    assert check_license(token="", enforce=True).valid is False

    secret = "cbpr-test-secret"
    payload = "bank:sepa-vop"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    status = require_pro_license(token=f"{payload}.{sig}", signing_secret=secret, enforce=True)
    assert status.valid is True
    assert status.tier == "commercial_enterprise"
