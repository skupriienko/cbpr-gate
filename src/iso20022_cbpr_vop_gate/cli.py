"""CLI entrypoint for iso20022-cbpr-vop-gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .iban import validate_iban, validate_uetr
from .license_guard import check_license
from .models import CBPR_VOP_RULES, ValidationReport
from .validator import CbprIso20022Validator
from .vop import VopOutcome, match_payee_name

VERSION = "1.0.0"

_SELFTEST_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08">
  <FIToFICstmrCdtTrf>
    <GrpHdr><MsgId>MSG-2026-0001</MsgId></GrpHdr>
    <CdtTrfTxInf>
      <PmtId><UETR>eb9a5c8e-2f1a-4b7d-9e3c-1234567890ab</UETR></PmtId>
      <Dbtr><Nm>Acme Logistics GmbH</Nm><PstlAdr><TwnNm>Frankfurt</TwnNm><Ctry>DE</Ctry></PstlAdr></Dbtr>
      <DbtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></DbtrAcct>
      <Cdtr><Nm>EuroParts SAS</Nm><PstlAdr><TwnNm>Lyon</TwnNm><Ctry>FR</Ctry></PstlAdr></Cdtr>
      <CdtrAcct><Id><IBAN>FR1420041010050500013M02606</IBAN></Id></CdtrAcct>
    </CdtTrfTxInf>
  </FIToFICstmrCdtTrf>
</Document>
"""


def _run_selftest() -> dict[str, Any]:
    iban_ok = validate_iban("DE89370400440532013000").valid and not validate_iban("DE89370400440532013099").valid
    uetr_ok = validate_uetr("eb9a5c8e-2f1a-4b7d-9e3c-1234567890ab") and not validate_uetr("not-a-uuid")
    vop_ok = (
        match_payee_name("Acme Logistics GmbH", "ACME LOGISTICS").outcome == VopOutcome.MATCH
        and match_payee_name("Alpha Corp", "Omega Holdings").outcome == VopOutcome.NO_MATCH
    )
    validator = CbprIso20022Validator()
    xml_ok = validator.validate_xml_bytes(_SELFTEST_XML.encode("utf-8")).valid
    bad_xml = _SELFTEST_XML.replace("<TwnNm>Frankfurt</TwnNm><Ctry>DE</Ctry>", "<AdrLine>Unstructured</AdrLine>")
    xml_fail = not validator.validate_xml_bytes(bad_xml.encode("utf-8")).valid
    all_ok = iban_ok and uetr_ok and vop_ok and xml_ok and xml_fail
    return {
        "ok": all_ok,
        "checks": {
            "iban_mod97": iban_ok,
            "uetr_uuidv4": uetr_ok,
            "epc_vop_match": vop_ok,
            "cbpr_xml_pass": xml_ok,
            "unstructured_addr_caught": xml_fail,
        },
        "version": VERSION,
    }


def _print_report(report: ValidationReport, *, as_json: bool) -> int:
    if as_json:
        print(report.to_json(indent=2))
    else:
        status = "PASS" if report.valid else "FAIL"
        print(
            f"[{status}] msg_type={report.message_type} msg_id={report.msg_id} "
            f"tx={report.transactions_checked} errors={report.error_count} ({report.elapsed_ms} ms)"
        )
        for issue in report.issues:
            print(f"  - {issue.severity.value} [{issue.code}] {issue.location}: {issue.message}")
    return 0 if report.valid else 1


def main(argv: list[str] | None = None) -> int:
    """Run the SWIFT CBPR+ & EPC SEPA VoP CLI."""
    parser = argparse.ArgumentParser(
        prog="iso20022-cbpr-vop-gate",
        description="SWIFT CBPR+ ISO 20022 & EPC SEPA VoP Pre-Flight Gate",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in ("audit", "validate"):
        p_cmd = sub.add_parser(cmd_name, help="Audit/validate a pacs.008 or pain.001 XML file")
        p_cmd.add_argument("xml_path", type=Path, help="Path to ISO 20022 XML file")
        p_cmd.add_argument("--strict-structured", action="store_true", help="Treat hybrid addresses as ERROR")
        p_cmd.add_argument("--json", action="store_true", help="Output JSON report")

    p_inspect = sub.add_parser("inspect", help="Inspect an ISO 20022 XML file")
    p_inspect.add_argument("xml_path", type=Path, help="Path to ISO 20022 XML file")
    p_inspect.add_argument("--json", action="store_true", help="Output JSON summary")

    p_iban = sub.add_parser("iban", help="Validate an IBAN (ISO 13616 mod-97-10)")
    p_iban.add_argument("iban", type=str, help="IBAN string")
    p_iban.add_argument("--json", action="store_true", help="Output JSON result")

    p_vop = sub.add_parser("vop", help="Run EPC SEPA Verification-of-Payee name match")
    p_vop.add_argument("--submitted", required=True, type=str, help="Submitted payee name")
    p_vop.add_argument("--registered", required=True, type=str, help="Registered account holder name")
    p_vop.add_argument("--json", action="store_true", help="Output JSON result")

    p_rules = sub.add_parser("rules", help="List CBPR+ & EPC VoP validation rules")
    p_rules.add_argument("--json", action="store_true", help="Output JSON rules catalog")

    p_selftest = sub.add_parser("selftest", help="Run built-in deterministic self-test")
    p_selftest.add_argument("--json", action="store_true", help="Output JSON self-test result")

    p_version = sub.add_parser("version", help="Show version and license status")
    p_version.add_argument("--json", action="store_true", help="Output JSON version info")

    args = parser.parse_args(argv)

    if args.command in ("audit", "validate"):
        report = CbprIso20022Validator().validate_xml_file(
            args.xml_path, strict_structured=bool(args.strict_structured)
        )
        return _print_report(report, as_json=bool(args.json))

    if args.command == "inspect":
        summary = CbprIso20022Validator().inspect_xml_bytes(args.xml_path.read_bytes())
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(f"valid_xml={summary.get('valid_xml')} msg_type={summary.get('message_type')}")
        return 0 if summary.get("valid_xml") else 1

    if args.command == "iban":
        res = validate_iban(args.iban)
        if args.json:
            print(json.dumps(res.to_dict(), indent=2))
        else:
            print(f"iban={res.iban} valid={res.valid} reason={res.reason}")
        return 0 if res.valid else 1

    if args.command == "vop":
        vop_res = match_payee_name(args.submitted, args.registered)
        if args.json:
            print(json.dumps(vop_res.to_dict(), indent=2))
        else:
            print(f"outcome={vop_res.outcome.value} score={vop_res.score}")
        return 0

    if args.command == "rules":
        if args.json:
            print(json.dumps({"rule_count": len(CBPR_VOP_RULES), "rules": CBPR_VOP_RULES}, indent=2))
        else:
            for rule in CBPR_VOP_RULES:
                print(f"  - [{rule['code']}] ({rule['ref']}, {rule['scope']}): {rule['description']}")
        return 0

    if args.command == "selftest":
        st = _run_selftest()
        if args.json:
            print(json.dumps(st, indent=2))
        else:
            print(f"selftest={'PASS' if st['ok'] else 'FAIL'} checks={st['checks']}")
        return 0 if st["ok"] else 1

    if args.command == "version":
        lic = check_license()
        payload = {"name": "iso20022-cbpr-vop-gate", "version": VERSION, "license": lic.to_dict()}
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"iso20022-cbpr-vop-gate {VERSION} ({lic.tier})")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
