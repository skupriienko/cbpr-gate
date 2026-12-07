"""Data models and deterministic rule catalog for SWIFT CBPR+ & EPC SEPA VoP Gate."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any, TypedDict


class Severity(StrEnum):
    """Validation issue severity."""

    ERROR = "ERROR"
    WARNING = "WARNING"


@dataclass(slots=True)
class ValidationIssue:
    """A single deterministic CBPR+ / VoP validation finding."""

    code: str
    location: str
    message: str
    severity: Severity = Severity.ERROR
    value: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize issue to dictionary."""
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(slots=True)
class ValidationReport:
    """Complete pre-flight validation report for an ISO 20022 CBPR+ XML message."""

    valid: bool
    message_type: str | None = None
    msg_id: str | None = None
    transactions_checked: int = 0
    error_count: int = 0
    warning_count: int = 0
    issues: list[ValidationIssue] = field(default_factory=list)
    elapsed_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to dictionary."""
        return {
            "valid": self.valid,
            "message_type": self.message_type,
            "msg_id": self.msg_id,
            "transactions_checked": self.transactions_checked,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "issues": [issue.to_dict() for issue in self.issues],
            "elapsed_ms": self.elapsed_ms,
        }

    def to_json(self, indent: int | None = 2) -> str:
        """Serialize report to JSON."""
        return json.dumps(self.to_dict(), indent=indent)


class RuleSpec(TypedDict):
    """Metadata for a deterministic CBPR+ / EPC VoP validation rule."""

    code: str
    ref: str
    severity: str
    scope: str
    description: str


CBPR_VOP_RULES: list[RuleSpec] = [
    {
        "code": "XXE_CONSTRUCT_FORBIDDEN",
        "ref": "CWE-611",
        "severity": "ERROR",
        "scope": "XML Payload",
        "description": "XML payload must not contain DOCTYPE or ENTITY declarations.",
    },
    {
        "code": "UNSUPPORTED_ISO20022_MSG",
        "ref": "SWIFT CBPR+",
        "severity": "ERROR",
        "scope": "Document",
        "description": "Message must be pacs.008 (FIToFICstmrCdtTrf) or pain.001 (CstmrCdtTrfInitn).",
    },
    {
        "code": "INVALID_UETR_UUIDV4",
        "ref": "SWIFT gpi / CBPR+",
        "severity": "ERROR",
        "scope": "PmtId/UETR",
        "description": "UETR must be a valid RFC 4122 lowercase/hex UUIDv4.",
    },
    {
        "code": "UNSTRUCTURED_ADDRESS_FORBIDDEN",
        "ref": "CBPR+ Nov 2026",
        "severity": "ERROR",
        "scope": "PstlAdr",
        "description": "Postal address must contain structured TownNm and ISO-2 Ctry (no AdrLine-only).",
    },
    {
        "code": "HYBRID_ADDRESS_DETECTED",
        "ref": "CBPR+ Migration",
        "severity": "WARNING",
        "scope": "PstlAdr",
        "description": "Hybrid address (AdrLine combined with TownNm/Ctry) detected.",
    },
    {
        "code": "INVALID_IBAN_MOD97",
        "ref": "ISO 13616",
        "severity": "ERROR",
        "scope": "Acct/Id/IBAN",
        "description": "IBAN must match country length and satisfy ISO 13616 mod-97-10 checksum == 1.",
    },
    {
        "code": "INVALID_BIC_FORMAT",
        "ref": "ISO 9362",
        "severity": "ERROR",
        "scope": "FinInstnId/BICFI",
        "description": "BIC must be 8 or 11 alphanumeric characters matching ISO 9362.",
    },
    {
        "code": "VOP_NAME_NO_MATCH",
        "ref": "EPC SEPA VoP",
        "severity": "ERROR",
        "scope": "Payee Name",
        "description": "Verification-of-Payee name similarity below CLOSE_MATCH threshold.",
    },
]
