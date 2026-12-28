# cbpr-gate — Architecture

## 1. Architectural Overview

`cbpr-gate` (`v1.0.2`) is a zero-runtime-dependency, offline pre-settlement validation gate for **SWIFT CBPR+ ISO 20022** (`pacs.008`, `pain.001`) messages and **EPC Verification-of-Payee (VoP)** matching. Built solely on Python 3.11+ standard library modules (`dependencies = []`), it validates structured/hybrid postal addresses (SR2025 baseline), **UETR UUIDv4** identifiers, **ISO 13616 IBAN mod-97** checksums, and VoP fuzzy name matching before payments reach settlement rails.

The package ships a typed public Python API (`src/cbpr_gate/__init__.py`, 17 exported symbols), a deterministic CLI (`cbpr-gate`), and a stdio JSON-RPC 2.0 MCP server (`cbpr-gate-mcp`).

## 2. Validation Pipeline Diagram

```text
+-----------------------------------------------------------------------------+
|                        cbpr-gate (Python 3.11+ stdlib)                      |
|                                                                             |
|  ISO 20022 pacs.008 / pain.001 XML  |  IBAN String  |  VoP Name Pair        |
|                                     |                                       |
|                                     v                                       |
|  [license_guard.py]  Local license/entitlement verification                 |
|                                     |                                       |
|                                     v                                       |
|  [models.py]         Typed dataclasses for messages, rules & findings       |
|                                     |                                       |
|         +---------------------------+---------------------------+           |
|         v                           v                           v           |
|  [validator.py]              [iban.py]                   [vop.py]           |
|  CBPR+ structured/hybrid     ISO 13616 IBAN              EPC Verification   |
|  postal address rules        mod-97 checksum &           of Payee (VoP)     |
|  + UETR UUIDv4 validation    format normalization        name matching      |
|         |                           |                           |           |
|         +---------------------------+---------------------------+           |
|                                     v                                       |
|  Deterministic JSON Validation Report + Rule IDs + Stable Exit Code         |
|                                     |                                       |
|         +---------------------------+---------------------------+           |
|         v                                                       v           |
|  [cli.py]  inspect | iban | vop | rules | selftest |     [mcp_server.py]    |
|            version                                        stdio JSON-RPC    |
+-----------------------------------------------------------------------------+
```

## 3. Source Module Map (`src/cbpr_gate/`)

| Module | Primary Responsibility | Key Contracts / Guarantees |
| :--- | :--- | :--- |
| `__init__.py` | Public Python SDK (17 exported symbols) | Typed (`py.typed`), clean public API |
| `models.py` | Dataclasses for findings, rule metadata, and reports | JSON-serializable structured outputs |
| `validator.py` | CBPR+ `pacs.008`/`pain.001` message validator | Checks structured/hybrid postal addresses & UETR UUIDv4 |
| `iban.py` | ISO 13616 IBAN normalization & mod-97 checker | Pure deterministic string/math validation |
| `vop.py` | EPC Verification-of-Payee (VoP) matching | Deterministic match classification (`match`/`close`/`no_match`) |
| `license_guard.py` | Commercial/Apache dual-license guard | Verified locally with zero network egress |
| `cli.py` | CLI entrypoint (`cbpr-gate`) | `inspect`, `iban`, `vop`, `rules`, `selftest`, `version` |
| `mcp_server.py` | Stdio JSON-RPC 2.0 MCP server (`cbpr-gate-mcp`) | Bounded stdio framing; no stdout log leakage |

## 4. Core Standards & Validation Rules

1. **CBPR+ Structured & Hybrid Addresses (SR2025)**: Checks mandatory `TwnNm` (Town Name) and `Ctry` (Country) elements when validating structured or hybrid postal addresses.
2. **UETR UUIDv4 Verification**: Ensures Unique End-to-End Transaction References conform strictly to RFC 9562 / UUIDv4 format before FINplus dispatch.
3. **ISO 13616 IBAN mod-97 Check**: Normalizes whitespace/case and runs deterministic mod-97 arithmetic to catch account-number typos offline.
4. **EPC Verification-of-Payee (VoP)**: Compares instructed payee names against account-holder records using deterministic normalization and fuzzy matching rules.

## 5. Core Design Invariants

1. **Zero Runtime Dependencies**: `pyproject.toml` declares `dependencies = []` — runs purely on Python 3.11+ stdlib.
2. **Zero Mandatory Egress**: Payment instructions, IBANs, and payee names never leave the local machine or CI runner.
3. **Deterministic Exit Codes**: Identical XML/IBAN/VoP inputs yield identical rule findings and exit codes.
4. **Strict Typing & Security Linting**: Configured with `mypy --strict`, `ruff` (including `S` bandit rules), and `mutmut` on `src/cbpr_gate`.

## 6. AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Potential Effect | S | O | D | RPN | Mitigation & Control |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Unstructured address missing `TwnNm`/`Ctry` | SWIFT FINplus NAK / manual wire repair | 8 | 3 | 1 | 24 | `validator.py` enforces SR2025 structured/hybrid address checks |
| F2 | Invalid or non-v4 UETR | Payment tracking breaks across correspondents | 7 | 3 | 1 | 21 | Strict UUIDv4 check in `validator.py` |
| F3 | Transposed IBAN digit | Misrouted payment or settlement reject | 9 | 3 | 1 | 27 | `iban.py` runs ISO 13616 mod-97 checksum before dispatch |
| F4 | VoP payee-name mismatch | Blocked SEPA instant payment | 7 | 4 | 2 | 56 | `vop.py` flags mismatch/close-match deterministically |
| F5 | Malformed XML input | Unhandled exception in payment pipeline | 6 | 3 | 1 | 18 | Safe stdlib XML handling with typed findings |
| F6 | Mistaking validator for sanctions screener | Unscreened payment sent to restricted party | 10 | 2 | 2 | 40 | Explicit non-goal under `When NOT to Use` |

## 7. CLI & MCP Integration Surface

- **Message Inspection**: `cbpr-gate inspect <message.xml>` checks CBPR+ `pacs.008`/`pain.001` structure and addresses.
- **Standalone Checks**: `cbpr-gate iban <iban>` and `cbpr-gate vop` validate IBANs and payee names in isolation.
- **Self-Test & Rule Catalog**: `cbpr-gate selftest --json` and `cbpr-gate rules` verify installation health and inspect active rules.
- **MCP Integration**: `cbpr-gate-mcp` exposes deterministic validation tools over stdio JSON-RPC 2.0 for fintech/ops agents.

## 8. Verification & Quality Gates

- **Test Suite**: `pytest -v --strict-markers`
- **Lint & Security**: `ruff check` (`E`, `F`, `W`, `I`, `UP`, `B`, `SIM`, `S`)
- **Strict Typing**: `mypy --strict`
- **Mutation Testing**: `mutmut` targeting `src/cbpr_gate`
- **Runnable Example**: `python examples/quickstart.py`
- **Related Docs**: `docs/spec.md`, `docs/COMPETITIVE_RESEARCH.md`

## 9. Scope Boundaries

`cbpr-gate` is a **local pre-settlement validator**. It is not a SWIFT Alliance or SEPA TIPS gateway, not an OFAC/EU sanctions/AML screener, and not a live bank directory lookup service.

*Verified for `cbpr-gate` `v1.0.2` (`Apache-2.0`).*

## 10. Operational Runbook & CI Exit Codes

- **Exit `0`**: All CBPR+ `pacs.008`/`pain.001` address, UETR UUIDv4, IBAN mod-97, and EPC VoP checks passed.
- **Exit `1`**: One or more validation rules failed; inspect JSON output for exact rule code and remediation hint.
- **CI Integration**: Run `cbpr-gate inspect message.xml` before forwarding payment batches to SWIFT FINplus or SEPA gateways.
- **Health Check**: Run `cbpr-gate selftest --json` in container startup probes or release smoke tests.

## 11. Glossary

- **CBPR+**: SWIFT Cross-Border Payments and Reporting Plus usage guidelines for ISO 20022.
- **EPC VoP**: European Payments Council Verification-of-Payee scheme for SEPA instant payments.
- **IBAN**: International Bank Account Number validated via ISO 13616 mod-97 arithmetic.
- **SR2025**: SWIFT Standards Release 2025 introducing hybrid postal addresses (`TwnNm` + `Ctry`).
- **UETR**: Unique End-to-End Transaction Reference formatted as UUIDv4.
