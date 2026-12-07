# SWIFT CBPR+ ISO 20022 & EPC SEPA VoP Gate (`iso20022-cbpr-vop-gate`)

[![OSS License](https://img.shields.io/static/v1?label=OSS%20License&message=Apache-2.0&color=blue)](LICENSE)
[![Commercial License](https://img.shields.io/static/v1?label=Commercial&message=Enterprise&color=purple)](LICENSE-COMMERCIAL.md)
[![Python](https://img.shields.io/static/v1?label=Python&message=3.11%2B&color=blue)](pyproject.toml)

Zero-dependency pre-flight validator for **SWIFT CBPR+ ISO 20022** (`pacs.008` / `pain.001`) **Structured Addresses**, **UETR UUIDv4**, **IBAN Mod-97-10**, and **EPC SEPA Verification-of-Payee (VoP)** name matching.

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library (`dependencies = []`).
- **SWIFT CBPR+ Structured Address Gate**: Enforces `TownNm` + `Ctry` (ISO 3166-1 alpha-2), rejects unstructured `AdrLine`-only addresses (November 2026 CBPR+ mandate), and flags hybrid `AdrLine` + structured fields when `strict_structured=True`.
- **UETR & BIC Validation**: Validates SWIFT `UETR` as RFC 4122 UUIDv4 (`^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`) and ISO 9362 `BICFI`/`BIC`.
- **IBAN ISO 13616 Mod-97-10**: Verifies country-specific IBAN lengths and mod-97-10 checksum `== 1`.
- **EPC SEPA VoP Name-Match Engine**: Normalizes legal suffixes (`GmbH`, `Ltd`, `SAS`, `BV`, `SA`, `Inc`, diacritics, punctuation) and computes deterministic similarity (`MATCH` >= 0.92, `CLOSE_MATCH` >= 0.72, `NO_MATCH` < 0.72).
- **CLI & MCP 2026-07-28 Stdio Server**: 6 domain tools + 4 MiB frame guard.

## Quickstart

```bash
iso20022-cbpr-vop-gate selftest --json
iso20022-cbpr-vop-gate audit path/to/pacs008.xml --json
iso20022-cbpr-vop-gate iban DE89370400440532013000 --json
iso20022-cbpr-vop-gate vop --submitted "ACME GmbH" --registered "Acme GMBH" --json
iso20022-cbpr-vop-gate-mcp
```
