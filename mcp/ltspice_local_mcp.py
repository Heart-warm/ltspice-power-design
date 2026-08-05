#!/usr/bin/env python3
"""Dependency-free MCP server for safely running LTspice inside one workspace."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


WORKSPACE = Path(os.environ.get("LTSPICE_LOCAL_WORKSPACE", r"G:\\CodexPrj")).resolve()
LTSPICE = Path(os.environ.get("LTSPICE_LOCAL_EXECUTABLE", r"F:\\LTspice\\LTspice.exe"))
SOURCE_EXTENSIONS = {".asc", ".cir", ".net"}


class ToolError(Exception):
    pass


def workspace_file(value: str, allowed: set[str] | None = None, required: bool = True) -> Path:
    candidate = Path(value)
    path = (WORKSPACE / candidate if not candidate.is_absolute() else candidate).resolve()
    try:
        path.relative_to(WORKSPACE)
    except ValueError as exc:
        raise ToolError(f"Path must be inside workspace: {WORKSPACE}") from exc
    if allowed and path.suffix.lower() not in allowed:
        raise ToolError(f"Unsupported file type: {path.suffix}")
    if required and not path.is_file():
        raise ToolError(f"File not found: {path.relative_to(WORKSPACE)}")
    return path


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-16", "gbk", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ToolError(f"Cannot decode text file: {path.name}")


def relative(path: Path) -> str:
    return str(path.relative_to(WORKSPACE))


def directives(text: str, suffix: str) -> list[str]:
    if suffix == ".asc":
        return [match.group(1).strip() for match in re.finditer(r"^TEXT\s+\S+\s+\S+\s+\S+\s+\S+\s+!(\..+)$", text, re.M)]
    return [line.strip() for line in text.splitlines() if line.lstrip().startswith(".")]


def validate(path: Path) -> dict[str, Any]:
    text = read_text(path)
    items = directives(text, path.suffix.lower())
    analyses = [item for item in items if re.match(r"\.(tran|ac|dc|op|noise)\b", item, re.I)]
    issues: list[str] = []
    if not analyses:
        issues.append("No .tran, .ac, .dc, .op, or .noise directive found.")
    result: dict[str, Any] = {
        "file": relative(path),
        "valid_for_batch": not issues,
        "analysis_directives": analyses,
        "issues": issues,
        "non_ascii_count": sum(ord(char) > 127 for char in text),
    }
    if path.suffix.lower() == ".asc":
        result.update({
            "symbol_count": len(re.findall(r"^SYMBOL\s+", text, re.M)),
            "wire_count": len(re.findall(r"^WIRE\s+", text, re.M)),
        })
        if not text.startswith("Version 4"):
            result["issues"].append("Missing LTspice Version 4 header.")
            result["valid_for_batch"] = False
    return result


def parse_log(path: Path) -> dict[str, Any]:
    text = read_text(path)
    lines = text.splitlines()
    errors = [line.strip() for line in lines if re.search(r"\b(error|fatal|can't|cannot)\b", line, re.I)]
    warnings = [line.strip() for line in lines if re.search(r"\bwarning\b|iteration failed", line, re.I)]
    measures: dict[str, str] = {}
    for line in lines:
        match = re.match(r"^\s*([\w.()/-]+)\s*:\s*(.+?)\s*$", line)
        if match and match.group(1).lower() not in {"circuit", "files"}:
            measures[match.group(1)] = match.group(2)
    return {"log": relative(path), "line_count": len(lines), "errors": errors[:50], "warnings": warnings[:50], "measurements": measures}


def artifact_paths(source: Path) -> list[str]:
    extensions = {".raw", ".log", ".net", ".csv", ".md", ".bak"}
    return [relative(item) for item in sorted(source.parent.iterdir()) if item.is_file() and item.suffix.lower() in extensions and item.stem.lower() == source.stem.lower()]


def inspect_netlist(source: Path) -> dict[str, Any]:
    netlist = source if source.suffix.lower() == ".net" else source.with_suffix(".net")
    if not netlist.is_file():
        raise ToolError(f"Netlist not found: {relative(netlist)}")
    devices: list[dict[str, Any]] = []
    for line in read_text(netlist).splitlines():
        fields = line.split()
        if len(fields) >= 4 and not line.lstrip().startswith(("*", ".", ";")):
            devices.append({"reference": fields[0], "pins": fields[1:-1], "model_or_value": fields[-1]})
    return {"netlist": relative(netlist), "device_count": len(devices), "devices": devices}


def modify(arguments: dict[str, Any]) -> dict[str, Any]:
    path = workspace_file(str(arguments["path"]), SOURCE_EXTENSIONS)
    operation = str(arguments.get("operation", ""))
    original = read_text(path)
    updated = original
    if operation == "replace_literal":
        old, new = str(arguments.get("old", "")), str(arguments.get("new", ""))
        if not old or old not in original:
            raise ToolError("The requested literal was not found.")
        updated = original.replace(old, new, 1)
    elif operation == "set_directive":
        directive = str(arguments.get("directive", "")).strip()
        if not re.match(r"^\.(tran|ac|dc|op|noise)\b", directive, re.I):
            raise ToolError("Directive must begin with .tran, .ac, .dc, .op, or .noise.")
        name = directive.split(maxsplit=1)[0]
        if path.suffix.lower() == ".asc":
            updated, count = re.subn(rf"^(TEXT\s+\S+\s+\S+\s+\S+\s+\S+\s+!){re.escape(name)}\b.*$", rf"\g<1>{directive}", original, count=1, flags=re.M | re.I)
            if not count:
                updated = original.rstrip("\r\n") + f"\nTEXT 48 48 Left 2 !{directive}\n"
        else:
            updated, count = re.subn(rf"^\s*{re.escape(name)}\b.*$", directive, original, count=1, flags=re.M | re.I)
            if not count:
                updated = original.rstrip("\r\n") + f"\n{directive}\n"
    else:
        raise ToolError("operation must be replace_literal or set_directive.")
    backup = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, backup)
    path.write_text(updated, encoding="utf-8", newline="\\n")
    return {"file": relative(path), "backup": relative(backup), "operation": operation}


def run(source: Path, timeout: int) -> dict[str, Any]:
    gate = validate(source)
    if not gate["valid_for_batch"]:
        return {"simulation_pass": False, "started": False, "validation": gate}
    if not LTSPICE.is_file():
        raise ToolError(f"LTspice executable not found: {LTSPICE}")
    try:
        completed = subprocess.run([str(LTSPICE), "-b", str(source)], cwd=source.parent, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {"simulation_pass": False, "started": True, "timed_out": True, "timeout_seconds": timeout}
    log = source.with_suffix(".log")
    log_summary = parse_log(log) if log.is_file() else None
    passed = completed.returncode == 0 and log_summary is not None and not log_summary["errors"]
    return {"simulation_pass": passed, "started": True, "return_code": completed.returncode, "stdout": completed.stdout[-2000:], "stderr": completed.stderr[-2000:], "log": log_summary, "artifacts": artifact_paths(source)}


def report(source: Path, arguments: dict[str, Any]) -> dict[str, Any]:
    log = source.with_suffix(".log")
    summary = parse_log(log) if log.is_file() else {"errors": ["Log file not found."], "warnings": [], "measurements": {}}
    output = workspace_file(str(arguments.get("output", source.with_name(source.stem + "_report.md"))), {".md"}, required=False)
    title = str(arguments.get("title", f"LTspice report: {source.name}"))
    body = f"# {title}\n\n- Source: `{relative(source)}`\n- Errors: {len(summary['errors'])}\n- Warnings: {len(summary['warnings'])}\n\n## Measurements\n\n"
    body += "\n".join(f"- `{name}`: {value}" for name, value in summary["measurements"].items()) or "No measurements found."
    body += "\n\n## Limits\n\nSimulation results do not certify safety, thermal behavior, EMI, insulation, or production compliance.\n"
    output.write_text(body, encoding="utf-8", newline="\n")
    return {"report": relative(output), "log_review": summary}


TOOLS = [
    {"name": "ltspice_local_status", "description": "Check LTspice Local workspace and executable availability.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ltspice_local_validate", "description": "Validate a workspace .asc, .cir, or .net file.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "ltspice_local_modify", "description": "Safely replace one literal or simulation directive and create a backup.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}, "operation": {"type": "string", "enum": ["replace_literal", "set_directive"]}, "old": {"type": "string"}, "new": {"type": "string"}, "directive": {"type": "string"}}, "required": ["path", "operation"]}},
    {"name": "ltspice_local_run", "description": "Run a validated LTspice file in batch mode.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}, "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 600}}, "required": ["path"]}},
    {"name": "ltspice_local_read_log", "description": "Summarize LTspice errors, warnings, and measurements.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "ltspice_local_inspect_netlist", "description": "Inspect device references and pin nets from a netlist.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "ltspice_local_generate_report", "description": "Generate a Markdown simulation report from a source and its log.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}, "title": {"type": "string"}, "output": {"type": "string"}}, "required": ["path"]}},
]


def dispatch(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "ltspice_local_status":
        return {"workspace": str(WORKSPACE), "workspace_exists": WORKSPACE.is_dir(), "ltspice_executable": str(LTSPICE), "ltspice_available": LTSPICE.is_file(), "python": sys.executable}
    if name == "ltspice_local_validate":
        return validate(workspace_file(str(arguments["path"]), SOURCE_EXTENSIONS))
    if name == "ltspice_local_modify":
        return modify(arguments)
    if name == "ltspice_local_run":
        return run(workspace_file(str(arguments["path"]), SOURCE_EXTENSIONS), int(arguments.get("timeout_seconds", 120)))
    if name == "ltspice_local_read_log":
        source = workspace_file(str(arguments["path"]), SOURCE_EXTENSIONS | {".log"})
        return parse_log(source if source.suffix.lower() == ".log" else source.with_suffix(".log"))
    if name == "ltspice_local_inspect_netlist":
        return inspect_netlist(workspace_file(str(arguments["path"]), SOURCE_EXTENSIONS))
    if name == "ltspice_local_generate_report":
        return report(workspace_file(str(arguments["path"]), SOURCE_EXTENSIONS), arguments)
    raise ToolError(f"Unknown tool: {name}")


def respond(message_id: Any, result: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": message_id, "result": result}, ensure_ascii=False) + "\\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        try:
            request = json.loads(line)
            method = request.get("method")
            message_id = request.get("id")
            if method == "initialize":
                respond(message_id, {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "ltspice-local", "version": "0.1.0"}})
            elif method == "tools/list":
                respond(message_id, {"tools": TOOLS})
            elif method == "tools/call":
                params = request.get("params", {})
                try:
                    data = dispatch(params.get("name", ""), params.get("arguments", {}))
                    respond(message_id, {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}], "structuredContent": data, "isError": False})
                except (ToolError, KeyError, ValueError) as exc:
                    respond(message_id, {"content": [{"type": "text", "text": str(exc)}], "isError": True})
        except json.JSONDecodeError:
            continue


if __name__ == "__main__":
    main()
