---
name: iso20022-cbpr-vop-gate
description: Zero-dependency SWIFT CBPR+ ISO 20022 pacs.008/pain.001 Structured Address (TownNm/Ctry/UETR UUIDv4), EPC SEPA Verification-of-Payee (VoP) Name-Match & IBAN Mod-97 Gate with CLI and MCP 2026-07-28 stdio server.
---

# `iso20022-cbpr-vop-gate`

Pre-flight validator for SWIFT CBPR+ `pacs.008` / `pain.001` XML (structured postal addresses, UETR UUIDv4, BIC, IBAN mod-97-10) and EPC SEPA Verification-of-Payee (VoP) name-match scoring (`MATCH` / `CLOSE_MATCH` / `NO_MATCH`).

## CLI Usage

```bash
iso20022-cbpr-vop-gate audit path/to/pacs008.xml --json
iso20022-cbpr-vop-gate inspect path/to/pacs008.xml --json
iso20022-cbpr-vop-gate iban DE89370400440532013000 --json
iso20022-cbpr-vop-gate vop --submitted "ACME GmbH" --registered "Acme GMBH" --json
iso20022-cbpr-vop-gate rules --json
iso20022-cbpr-vop-gate selftest --json
iso20022-cbpr-vop-gate version --json
```

## MCP Server (`2026-07-28` stdio JSON-RPC 2.0)

Start via `iso20022-cbpr-vop-gate-mcp` (4 MiB frame guard). Exposed tools:
- `cbpr_validate_iban`: Validate IBAN ISO 13616 mod-97-10 checksum and country length.
- `cbpr_validate_uetr`: Validate SWIFT UETR UUIDv4 format.
- `epc_vop_match_name`: Score EPC SEPA Verification-of-Payee name match (`MATCH`/`CLOSE_MATCH`/`NO_MATCH`).
- `cbpr_audit_iso20022_xml`: Audit `pacs.008` / `pain.001` XML for structured addresses, UETR, BIC, and IBAN.
- `cbpr_inspect_iso20022_xml`: Inspect message type, MsgId, UETR, party counts, and IBANs.
- `cbpr_list_rules`: List deterministic CBPR+ and EPC VoP validation rules.
