"""ISO 13616 IBAN Mod-97-10, ISO 9362 BIC, and SWIFT UETR UUIDv4 validators."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

_UETR_V4_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
_BIC_RE = re.compile(r"^[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}(?:[A-Z0-9]{3})?$")
_IBAN_BASIC_RE = re.compile(r"^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$")

# Canonical ISO 13616 IBAN lengths for SEPA & major CBPR+ jurisdictions
IBAN_COUNTRY_LENGTHS: dict[str, int] = {
    "AD": 24,
    "AE": 23,
    "AL": 28,
    "AT": 20,
    "AZ": 28,
    "BA": 20,
    "BE": 16,
    "BG": 22,
    "BH": 22,
    "BR": 29,
    "BY": 28,
    "CH": 21,
    "CR": 22,
    "CY": 28,
    "CZ": 24,
    "DE": 22,
    "DK": 18,
    "DO": 28,
    "EE": 20,
    "EG": 29,
    "ES": 24,
    "FI": 18,
    "FO": 18,
    "FR": 27,
    "GB": 22,
    "GE": 22,
    "GI": 23,
    "GL": 18,
    "GR": 27,
    "GT": 28,
    "HR": 21,
    "HU": 28,
    "IE": 22,
    "IL": 23,
    "IQ": 23,
    "IS": 26,
    "IT": 27,
    "JO": 30,
    "KW": 30,
    "KZ": 20,
    "LB": 28,
    "LC": 32,
    "LI": 21,
    "LT": 20,
    "LU": 20,
    "LV": 21,
    "MC": 27,
    "MD": 24,
    "ME": 22,
    "MK": 19,
    "MR": 27,
    "MT": 31,
    "MU": 30,
    "NL": 18,
    "NO": 15,
    "PK": 24,
    "PL": 28,
    "PS": 29,
    "PT": 25,
    "QA": 29,
    "RO": 24,
    "RS": 22,
    "SA": 24,
    "SE": 24,
    "SI": 19,
    "SK": 24,
    "SM": 27,
    "ST": 25,
    "SV": 28,
    "TL": 23,
    "TN": 24,
    "TR": 26,
    "UA": 29,
    "VA": 22,
    "VG": 24,
    "XK": 20,
}


@dataclass(slots=True)
class IbanCheckResult:
    """Result of ISO 13616 IBAN mod-97-10 validation."""

    iban: str
    valid: bool
    country_code: str | None
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize IBAN check result to dictionary."""
        return asdict(self)


def validate_iban(iban: str) -> IbanCheckResult:
    """Validate an IBAN using ISO 13616 country length and mod-97-10 checksum == 1."""
    cleaned = "".join(iban.split()).upper()
    if not _IBAN_BASIC_RE.match(cleaned):
        return IbanCheckResult(
            iban=cleaned,
            valid=False,
            country_code=cleaned[:2] if len(cleaned) >= 2 else None,
            reason="IBAN must start with 2 letters + 2 check digits followed by 11..30 alphanumeric chars.",
        )

    cc = cleaned[:2]
    expected_len = IBAN_COUNTRY_LENGTHS.get(cc)
    if expected_len is not None and len(cleaned) != expected_len:
        return IbanCheckResult(
            iban=cleaned,
            valid=False,
            country_code=cc,
            reason=f"IBAN for '{cc}' must be {expected_len} characters (got {len(cleaned)}).",
        )

    rearranged = cleaned[4:] + cleaned[:4]
    remainder = 0
    for ch in rearranged:
        if ch.isdigit():
            remainder = (remainder * 10 + (ord(ch) - 48)) % 97
        else:
            val = ord(ch) - 55
            remainder = (remainder * 100 + val) % 97

    if remainder != 1:
        return IbanCheckResult(
            iban=cleaned,
            valid=False,
            country_code=cc,
            reason=f"ISO 13616 mod-97-10 checksum failed (remainder={remainder}, expected 1).",
        )

    return IbanCheckResult(iban=cleaned, valid=True, country_code=cc, reason="Valid ISO 13616 IBAN.")


def validate_uetr(uetr: str) -> bool:
    """Validate a SWIFT UETR as an RFC 4122 UUIDv4."""
    return bool(_UETR_V4_RE.match(uetr.strip().lower()))


def validate_bic(bic: str) -> bool:
    """Validate an ISO 9362 BIC (8 or 11 characters)."""
    return bool(_BIC_RE.match(bic.strip().upper()))
