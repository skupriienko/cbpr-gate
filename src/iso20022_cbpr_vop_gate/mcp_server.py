"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for SWIFT CBPR+ & EPC SEPA VoP Gate."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, BinaryIO

from .iban import validate_iban, validate_uetr
from .models import CBPR_VOP_RULES
from .validator import CbprIso20022Validator
from .vop import match_payee_name

MCP_PROTOCOL_VERSION = "2026-07-28"
MAX_MESSAGE_BYTES = 4 * 1024 * 1024  # 4 MiB stdio frame guard
SERVER_NAME = "iso20022-cbpr-vop-gate"
SERVER_VERSION = "1.0.0"

_TOOLS: list[dict[str, Any]] = [
    {
        "name": "cbpr_validate_iban",
        "description": "Validate an IBAN against ISO 13616 country length and mod-97-10 checksum.",
        "inputSchema": {
            "type": "object",
            "properties": {"iban": {"type": "string", "description": "IBAN string."}},
            "required": ["iban"],
        },
    },
    {
        "name": "cbpr_validate_uetr",
        "description": "Validate a SWIFT gpi UETR as RFC 4122 UUIDv4.",
        "inputSchema": {
            "type": "object",
            "properties": {"uetr": {"type": "string", "description": "UETR UUIDv4 string."}},
            "required": ["uetr"],
        },
    },
    {
        "name": "epc_vop_match_name",
        "description": "Score EPC SEPA Verification-of-Payee name similarity (MATCH/CLOSE_MATCH/NO_MATCH).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "submitted": {"type": "string"},
                "registered": {"type": "string"},
            },
            "required": ["submitted", "registered"],
        },
    },
    {
        "name": "cbpr_audit_iso20022_xml",
        "description": "Audit SWIFT CBPR+ pacs.008/pain.001 XML for structured addresses, UETR, BIC, and IBAN.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml_text": {"type": "string"},
                "xml_path": {"type": "string"},
                "strict_structured": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "cbpr_inspect_iso20022_xml",
        "description": "Inspect ISO 20022 message type, MsgId, UETRs, and IBANs.",
        "inputSchema": {
            "type": "object",
            "properties": {"xml_text": {"type": "string"}, "xml_path": {"type": "string"}},
        },
    },
    {
        "name": "cbpr_list_rules",
        "description": "List deterministic SWIFT CBPR+ and EPC SEPA VoP validation rules.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
        "isError": is_error,
    }


def _load_xml_bytes(arguments: dict[str, Any]) -> bytes:
    xml_path = arguments.get("xml_path")
    xml_text = arguments.get("xml_text")
    if isinstance(xml_path, str) and xml_path.strip():
        path = Path(xml_path)
        if not path.is_file():
            raise FileNotFoundError(f"XML file not found: {xml_path}")
        data = path.read_bytes()
    elif isinstance(xml_text, str):
        data = xml_text.encode("utf-8")
    else:
        raise ValueError("Provide either 'xml_path' or 'xml_text'.")
    if len(data) > MAX_MESSAGE_BYTES:
        raise ValueError(f"XML payload exceeds {MAX_MESSAGE_BYTES} byte limit.")
    return data


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    validator = CbprIso20022Validator()

    if name == "cbpr_validate_iban":
        iban = arguments.get("iban")
        if not isinstance(iban, str):
            return _tool_text_result({"error": "'iban' must be a string."}, is_error=True)
        res = validate_iban(iban)
        return _tool_text_result(res.to_dict(), is_error=not res.valid)

    if name == "cbpr_validate_uetr":
        uetr = arguments.get("uetr")
        if not isinstance(uetr, str):
            return _tool_text_result({"error": "'uetr' must be a string."}, is_error=True)
        ok = validate_uetr(uetr)
        return _tool_text_result({"uetr": uetr.strip().lower(), "valid": ok}, is_error=not ok)

    if name == "epc_vop_match_name":
        sub = arguments.get("submitted")
        reg = arguments.get("registered")
        if not isinstance(sub, str) or not isinstance(reg, str):
            return _tool_text_result({"error": "'submitted' and 'registered' must be strings."}, is_error=True)
        vop_res = match_payee_name(sub, reg)
        return _tool_text_result(vop_res.to_dict())

    if name == "cbpr_audit_iso20022_xml":
        try:
            payload = _load_xml_bytes(arguments)
        except (FileNotFoundError, ValueError) as exc:
            return _tool_text_result({"error": str(exc)}, is_error=True)
        strict = bool(arguments.get("strict_structured", False))
        report = validator.validate_xml_bytes(payload, strict_structured=strict)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "cbpr_inspect_iso20022_xml":
        try:
            payload = _load_xml_bytes(arguments)
        except (FileNotFoundError, ValueError) as exc:
            return _tool_text_result({"error": str(exc)}, is_error=True)
        summary = validator.inspect_xml_bytes(payload)
        return _tool_text_result(summary, is_error=not bool(summary.get("valid_xml", False)))

    if name == "cbpr_list_rules":
        return _tool_text_result({"rule_count": len(CBPR_VOP_RULES), "rules": CBPR_VOP_RULES})

    return _tool_text_result({"error": f"Unknown tool: {name}"}, is_error=True)


def handle_jsonrpc(request: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single MCP JSON-RPC 2.0 request dict and return response dict (or None for notifications)."""
    req_id = request.get("id")
    method = request.get("method")
    if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Invalid Request: expected jsonrpc='2.0' and string method.")

    params = request.get("params")
    if params is None:
        params_dict: dict[str, Any] = {}
    elif isinstance(params, dict):
        params_dict = params
    else:
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected JSON object.")

    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": _TOOLS})

    if method == "tools/call":
        tool_name = params_dict.get("name")
        arguments = params_dict.get("arguments", {})
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tools/call params: expected 'name' and 'arguments' object.")
        if tool_name not in {t["name"] for t in _TOOLS}:
            return _tool_text_error_or_not_found(req_id, tool_name)
        return _jsonrpc_result(req_id, _dispatch_tool(tool_name, arguments))

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def _tool_text_error_or_not_found(req_id: Any, tool_name: str) -> dict[str, Any]:
    return _jsonrpc_error(req_id, -32601, f"Tool not found: {tool_name}")


def handle_raw_line(raw_line: bytes) -> bytes | None:
    """Process a single raw UTF-8 JSON-RPC line with strict 4 MiB guard."""
    if len(raw_line) > MAX_MESSAGE_BYTES:
        err = _jsonrpc_error(None, -32600, f"Message exceeds maximum allowed size of {MAX_MESSAGE_BYTES} bytes.")
        return (json.dumps(err) + "\n").encode("utf-8")

    stripped = raw_line.strip()
    if not stripped:
        return None

    try:
        parsed = json.loads(stripped.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        err = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
        return (json.dumps(err) + "\n").encode("utf-8")

    if not isinstance(parsed, dict):
        err = _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object.")
        return (json.dumps(err) + "\n").encode("utf-8")

    resp = handle_jsonrpc(parsed)
    if resp is None:
        return None
    return (json.dumps(resp) + "\n").encode("utf-8")


def serve_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Run the MCP stdio JSON-RPC 2.0 loop until EOF."""
    in_stream = stdin or sys.stdin.buffer
    out_stream = stdout or sys.stdout.buffer

    while True:
        raw_line = in_stream.readline(MAX_MESSAGE_BYTES + 1)
        if not raw_line:
            break
        if len(raw_line) > MAX_MESSAGE_BYTES and not raw_line.endswith(b"\n"):
            while True:
                chunk = in_stream.read(65536)
                if not chunk or b"\n" in chunk:
                    break
        response_bytes = handle_raw_line(raw_line)
        if response_bytes is not None:
            out_stream.write(response_bytes)
            out_stream.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for iso20022-cbpr-vop-gate-mcp."""
    _ = argv
    return serve_stdio()


if __name__ == "__main__":
    sys.exit(main())
