# `cbpr-gate`

![Version](https://img.shields.io/badge/version-1.0.1-blue)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

**SWIFT CBPR+ ISO 20022 & EPC VoP Gate** — Stop cross-border wire repairs and SEPA Verification-of-Payee failures before settlement. Validates CBPR+ pacs.008/pain.001 structured addresses, UETR UUIDv4, IBAN mod-97, and EPC VoP matching.

## The Problem: CBPR+ Wire Repairs & VoP Blocks

Banks and payment fintechs incur costly manual wire repairs and instant-payment blocks when SWIFT CBPR+ pacs.008/pain.001 messages lack structured addresses, valid UETR UUIDv4 identifiers, mod-97 IBANs, or EPC Verification-of-Payee name matches.

## Quickstart

Install editable or from source in Python 3.11+:

```bash
pip install -e .
cbpr-gate selftest --json
python examples/quickstart.py
```

Key capabilities:

- **Zero Runtime Python Dependencies:** Runs on Python `>=3.11` standard library.
- **Deterministic Validation:** Repeatable pass/fail outputs suited for CI/CD gates and pre-flight audits.
- **MCP Server (`cbpr-gate-mcp`):** Exposes deterministic validation tools over stdio MCP.

## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md) for the full technical specification, schema rules, and exit codes.

- `src/cbpr_gate/__init__.py`: Public Python API (17 exported symbols).
- `src/cbpr_gate/cli.py`: CLI entrypoint supporting `inspect, iban, vop, rules, selftest, version` subcommands.
- `src/cbpr_gate/mcp_server.py`: Stdio MCP server entrypoint (`cbpr-gate-mcp`).
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites.

## Competitive Comparison Matrix


| Dimension | **`cbpr-gate`** | Ad-Hoc Scripts | Commercial SaaS | General Frameworks |
| :--- | :---: | :---: | :---: | :---: |
| Local-First / Offline | Yes | Yes | No | Partial |
| Deterministic Exit Codes | Yes | Inconsistent | Via API | Custom |
| Structured JSON / SARIF | Yes | Ad-hoc | Yes | Custom |
| Zero Mandatory Egress | Yes | Yes | Vendor-hosted | Yes |

See [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) for full profiles and citations.

## When NOT to Use

- **Not a SWIFT Alliance / SEPA Gateway:** Validates ISO 20022 messages and VoP rules locally; it does not transmit payments over SWIFT FINplus or TIPS.
- **Not a Sanctions/AML Screener:** Checks structural ISO 20022, IBAN, UETR, and VoP rules rather than OFAC/EU sanctions lists.
- **Not a Live Bank Directory:** Validates BIC/IBAN format and VoP fuzzy matching offline.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
