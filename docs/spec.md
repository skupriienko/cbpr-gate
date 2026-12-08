# `cbpr-gate` Specification (v1.0.1)

## Overview

Stop cross-border wire repairs and SEPA Verification-of-Payee failures before settlement. Validates CBPR+ pacs.008/pain.001 structured addresses, UETR UUIDv4, IBAN mod-97, and EPC VoP matching.

## Problem Statement

Banks and payment fintechs incur costly manual wire repairs and instant-payment blocks when SWIFT CBPR+ pacs.008/pain.001 messages lack structured addresses, valid UETR UUIDv4 identifiers, mod-97 IBANs, or EPC Verification-of-Payee name matches.

## Public Python API (`cbpr_gate`)

- `CBPR_VOP_RULES`
- `CbprIso20022Validator`
- `IbanCheckResult`
- `LicenseStatus`
- `RuleSpec`
- `Severity`
- `ValidationIssue`
- `ValidationReport`
- `VopMatchResult`
- `VopOutcome`
- `check_license`
- `match_payee_name`
- `normalize_party_name`
- `require_pro_license`
- `validate_bic`
- `validate_iban`
- `validate_uetr`

## CLI Interface

Primary entrypoint: `cbpr-gate`

Subcommands:

- `inspect`
- `iban`
- `vop`
- `rules`
- `selftest`
- `version`

Exit codes:
- `0`: Validation passed or informational command succeeded.
- `1`: Validation failed (errors detected) or invalid arguments.

## MCP Server

Run `cbpr-gate-mcp` for stdio Model Context Protocol integration.

## Security & Determinism

- Zero `#![forbid(unsafe_code)]` violations across Python and Rust sources.
- Zero hardcoded credentials or secret tokens.
- Offline-first deterministic validation by default.
