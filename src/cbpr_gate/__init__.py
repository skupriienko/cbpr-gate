"""SWIFT CBPR+ ISO 20022 & EPC SEPA Verification-of-Payee (VoP) Pre-Flight Gate."""

from .iban import IbanCheckResult, validate_bic, validate_iban, validate_uetr
from .license_guard import LicenseStatus, check_license, require_pro_license
from .models import CBPR_VOP_RULES, RuleSpec, Severity, ValidationIssue, ValidationReport
from .validator import CbprIso20022Validator
from .vop import VopMatchResult, VopOutcome, match_payee_name, normalize_party_name

__all__ = [
    "CBPR_VOP_RULES",
    "CbprIso20022Validator",
    "IbanCheckResult",
    "LicenseStatus",
    "RuleSpec",
    "Severity",
    "ValidationIssue",
    "ValidationReport",
    "VopMatchResult",
    "VopOutcome",
    "check_license",
    "match_payee_name",
    "normalize_party_name",
    "require_pro_license",
    "validate_bic",
    "validate_iban",
    "validate_uetr",
]

__version__ = "1.0.1"
