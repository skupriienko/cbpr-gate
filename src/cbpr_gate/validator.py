"""Deterministic SWIFT CBPR+ ISO 20022 pacs.008/pain.001 Structured Address & VoP validator."""

from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .iban import validate_bic, validate_iban, validate_uetr
from .models import Severity, ValidationIssue, ValidationReport

_XXE_RE = re.compile(r"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_CTRY_RE = re.compile(r"^[A-Z]{2}$")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find_child(elem: ET.Element, *names: str) -> ET.Element | None:
    target = set(names)
    for child in elem:
        if _local(child.tag) in target:
            return child
    return None


def _find_text(elem: ET.Element, *names: str) -> str:
    child = _find_child(elem, *names)
    if child is not None and child.text:
        return child.text.strip()
    return ""


def _find_descendant_text(elem: ET.Element, *names: str) -> str:
    target = set(names)
    for node in elem.iter():
        if _local(node.tag) in target and node.text and node.text.strip():
            return node.text.strip()
    return ""


class CbprIso20022Validator:
    """Stateless pre-flight validator for SWIFT CBPR+ pacs.008 & pain.001 XML."""

    def validate_xml_file(self, path: Path | str, *, strict_structured: bool = False) -> ValidationReport:
        """Validate a SWIFT CBPR+ ISO 20022 XML file from disk."""
        return self.validate_xml_bytes(Path(path).read_bytes(), strict_structured=strict_structured)

    def validate_xml_bytes(self, payload: bytes, *, strict_structured: bool = False) -> ValidationReport:
        """Validate a SWIFT CBPR+ ISO 20022 XML payload in memory."""
        t0 = time.perf_counter()
        issues: list[ValidationIssue] = []

        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            return ValidationReport(
                valid=False,
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="INVALID_UTF8_XML",
                        location="message.xml",
                        message=f"ISO 20022 XML must be valid UTF-8: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        if _XXE_RE.search(text):
            return ValidationReport(
                valid=False,
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="XXE_CONSTRUCT_FORBIDDEN",
                        location="message.xml",
                        message="XML DOCTYPE/ENTITY declarations are forbidden (CWE-611).",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        try:
            root = ET.fromstring(text)  # noqa: S314  # nosec B314
        except ET.ParseError as exc:
            return ValidationReport(
                valid=False,
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="MALFORMED_XML",
                        location="message.xml",
                        message=f"Failed to parse ISO 20022 XML: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        msg_type: str | None = None
        if _find_child(root, "FIToFICstmrCdtTrf") is not None or _local(root.tag) == "FIToFICstmrCdtTrf":
            msg_type = "pacs.008"
        elif _find_child(root, "CstmrCdtTrfInitn") is not None or _local(root.tag) == "CstmrCdtTrfInitn":
            msg_type = "pain.001"
        else:
            issues.append(
                ValidationIssue(
                    code="UNSUPPORTED_ISO20022_MSG",
                    location="Document",
                    message="Document must contain FIToFICstmrCdtTrf (pacs.008) or CstmrCdtTrfInitn (pain.001).",
                )
            )

        msg_id = _find_descendant_text(root, "MsgId") or None
        if not msg_id:
            issues.append(
                ValidationIssue(
                    code="MISSING_MSG_ID",
                    location="GrpHdr/MsgId",
                    message="Group Header is missing mandatory <MsgId>.",
                )
            )

        # Validate UETR UUIDv4
        uetr_nodes = [n for n in root.iter() if _local(n.tag) == "UETR"]
        for idx, node in enumerate(uetr_nodes):
            uval = (node.text or "").strip()
            if not validate_uetr(uval):
                issues.append(
                    ValidationIssue(
                        code="INVALID_UETR_UUIDV4",
                        location=f"UETR[{idx}]",
                        value=uval,
                        message=f"Invalid SWIFT UETR '{uval}' (expected RFC 4122 UUIDv4).",
                    )
                )

        # Validate BICs
        for idx, node in enumerate(n for n in root.iter() if _local(n.tag) in {"BICFI", "BIC", "AnyBIC"}):
            bval = (node.text or "").strip()
            if bval and not validate_bic(bval):
                issues.append(
                    ValidationIssue(
                        code="INVALID_BIC_FORMAT",
                        location=f"BIC[{idx}]",
                        value=bval,
                        message=f"Invalid ISO 9362 BIC '{bval}'.",
                    )
                )

        # Validate IBANs
        for idx, node in enumerate(n for n in root.iter() if _local(n.tag) == "IBAN"):
            ival = (node.text or "").strip()
            res = validate_iban(ival)
            if not res.valid:
                issues.append(
                    ValidationIssue(
                        code="INVALID_IBAN_MOD97",
                        location=f"IBAN[{idx}]",
                        value=ival,
                        message=res.reason,
                    )
                )

        # Validate Structured Postal Addresses (CBPR+ Nov 2026)
        adr_nodes = [n for n in root.iter() if _local(n.tag) == "PstlAdr"]
        for idx, adr in enumerate(adr_nodes):
            town = _find_text(adr, "TwnNm")
            ctry = _find_text(adr, "Ctry").upper()
            adr_lines = [c for c in adr if _local(c.tag) == "AdrLine" and (c.text or "").strip()]

            if not town or not _CTRY_RE.match(ctry):
                issues.append(
                    ValidationIssue(
                        code="UNSTRUCTURED_ADDRESS_FORBIDDEN",
                        location=f"PstlAdr[{idx}]",
                        message="CBPR+ PstlAdr requires structured <TwnNm> and 2-letter ISO <Ctry>.",
                    )
                )
            elif adr_lines:
                issues.append(
                    ValidationIssue(
                        code="HYBRID_ADDRESS_DETECTED",
                        severity=Severity.ERROR if strict_structured else Severity.WARNING,
                        location=f"PstlAdr[{idx}]",
                        message="Hybrid PstlAdr combines <AdrLine> with structured <TwnNm>/<Ctry>.",
                    )
                )

        tx_count = sum(1 for n in root.iter() if _local(n.tag) in {"CdtTrfTxInf"})
        if tx_count == 0:
            issues.append(
                ValidationIssue(
                    code="NO_TRANSACTIONS",
                    location="Document",
                    message="ISO 20022 message contains zero CdtTrfTxInf transactions.",
                )
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        error_count = sum(1 for i in issues if i.severity == Severity.ERROR)
        warning_count = sum(1 for i in issues if i.severity == Severity.WARNING)

        return ValidationReport(
            valid=error_count == 0,
            message_type=msg_type,
            msg_id=msg_id,
            transactions_checked=tx_count,
            error_count=error_count,
            warning_count=warning_count,
            issues=issues,
            elapsed_ms=elapsed_ms,
        )

    def inspect_xml_bytes(self, payload: bytes) -> dict[str, Any]:
        """Inspect ISO 20022 message and return structural summary."""
        report = self.validate_xml_bytes(payload)
        try:
            root = ET.fromstring(payload.decode("utf-8"))  # noqa: S314  # nosec B314
        except Exception:
            return {"valid_xml": False, "error_count": report.error_count}

        ibans = [(n.text or "").strip() for n in root.iter() if _local(n.tag) == "IBAN" and (n.text or "").strip()]
        uetrs = [(n.text or "").strip() for n in root.iter() if _local(n.tag) == "UETR" and (n.text or "").strip()]
        return {
            "valid_xml": True,
            "valid": report.valid,
            "message_type": report.message_type,
            "msg_id": report.msg_id,
            "transactions_checked": report.transactions_checked,
            "ibans": ibans,
            "uetrs": uetrs,
            "error_count": report.error_count,
            "warning_count": report.warning_count,
        }
