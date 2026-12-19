"""EPC SEPA Verification-of-Payee (VoP) deterministic name-match engine."""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any

_LEGAL_SUFFIXES = frozenset(
    {
        "gmbh",
        "ag",
        "kg",
        "ohg",
        "ug",
        "mbh",
        "ltd",
        "limited",
        "plc",
        "llp",
        "inc",
        "corp",
        "llc",
        "sa",
        "sas",
        "sarl",
        "srl",
        "spa",
        "bv",
        "nv",
        "ab",
        "oy",
        "as",
        "aps",
    }
)
_PUNCT_RE = re.compile(r"[^a-z0-9\s]+")


class VopOutcome(StrEnum):
    """EPC SEPA Verification-of-Payee match classification."""

    MATCH = "MATCH"
    CLOSE_MATCH = "CLOSE_MATCH"
    NO_MATCH = "NO_MATCH"


@dataclass(slots=True)
class VopMatchResult:
    """Result of EPC SEPA VoP payee name comparison."""

    submitted_name: str
    registered_name: str
    normalized_submitted: str
    normalized_registered: str
    score: float
    outcome: VopOutcome

    def to_dict(self) -> dict[str, Any]:
        """Serialize VoP match result to dictionary."""
        data = asdict(self)
        data["outcome"] = self.outcome.value
        return data


def normalize_party_name(name: str) -> str:
    """Fold diacritics, strip punctuation, and remove trailing legal-form suffixes."""
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = _PUNCT_RE.sub(" ", ascii_only.lower()).strip()
    tokens = [tok for tok in cleaned.split() if tok not in _LEGAL_SUFFIXES]
    return " ".join(tokens)


def match_payee_name(submitted: str, registered: str) -> VopMatchResult:
    """Score submitted vs. registered payee name according to EPC SEPA VoP thresholds."""
    norm_sub = normalize_party_name(submitted)
    norm_reg = normalize_party_name(registered)

    if not norm_sub or not norm_reg:
        score = 0.0
    elif norm_sub == norm_reg:
        score = 1.0
    else:
        seq_ratio = difflib.SequenceMatcher(None, norm_sub, norm_reg).ratio()
        sub_tokens = set(norm_sub.split())
        reg_tokens = set(norm_reg.split())
        union = sub_tokens | reg_tokens
        jaccard = len(sub_tokens & reg_tokens) / len(union) if union else 0.0
        score = round(0.65 * seq_ratio + 0.35 * jaccard, 4)

    if score >= 0.92:
        outcome = VopOutcome.MATCH
    elif score >= 0.72:
        outcome = VopOutcome.CLOSE_MATCH
    else:
        outcome = VopOutcome.NO_MATCH

    return VopMatchResult(
        submitted_name=submitted,
        registered_name=registered,
        normalized_submitted=norm_sub,
        normalized_registered=norm_reg,
        score=score,
        outcome=outcome,
    )
