#!/usr/bin/env python3
"""stdio MCP 客户端包装：调用 ltspice-local 的 7 个工具。

用法:
  python mcp_ltspice_client.py <tool_name> [json_args]

示例:
  python mcp_ltspice_client.py ltspice_local_status
  python mcp_ltspice_client.py ltspice_local_validate '{"path": "foo.asc"}'
  python mcp_ltspice_client.py ltspice_local_run '{"path": "foo.asc"}'
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SERVER = Path(__file__).resolve().parent / "ltspice_local_mcp.py"
PYTHON = sys.executable


def _rpc(tool: str, args: dict | None = None) -> dict:
    lines = [
        json.dumps({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "mcp-client", "version": "1.0"}},
        }),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": tool, "arguments": args or {}}}),
    ]
    proc = subprocess.run(
        [PYTHON, str(SERVER)], input="\n".join(lines) + "\n",
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=600, cwd=str(SERVER.parent),
    )
    out = proc.stdout
    # 注意：该 server 的 respond() 用字面 "\\n" 结尾（非真实换行），
    # 整个 stdout 是单行拼接。不能用 splitlines()，改用顶层括号扫描提取 JSON 对象。
    last = None
    depth = 0
    start = -1
    in_str = False
    esc = False
    for idx, ch in enumerate(out):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = idx
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start >= 0:
                try:
                    last = json.loads(out[start:idx + 1])
                except json.JSONDecodeError:
                    last = None
                start = -1
    if last is None:
        return {"error": f"no json response; stderr={proc.stderr[-2000:]}"}
    return last


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    resp = _rpc(tool, args)
    if "error" in resp and resp["error"] is not None:
        print(json.dumps({"error": resp["error"]}, ensure_ascii=False))
        return 1
    result = resp.get("result", {})
    content = result.get("content", [])
    text_parts = []
    for item in content:
        if isinstance(item, dict):
            if item.get("type") == "text":
                text_parts.append(item.get("text", ""))
            else:
                text_parts.append(json.dumps(item, ensure_ascii=False))
        else:
            text_parts.append(str(item))
    joined = "\n".join(text_parts)
    try:
        parsed = json.loads(joined)
        print(json.dumps(parsed, ensure_ascii=False, indent=1))
    except json.JSONDecodeError:
        print(joined)
    if result.get("isError"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
