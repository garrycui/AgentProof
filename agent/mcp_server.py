"""Serve one record's Toolbox to Claude Code over MCP (JSON-RPC on stdin/stdout).

Started by agent/claude_code.py: python -m agent.mcp_server <process> <handles json> <log file>
"""
import json
import sys

from agent.tools import Toolbox
from lab.erp import ERP


def handle(toolbox, request, log):
    method, params = request.get("method"), request.get("params") or {}
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}}, "serverInfo": {"name": "erp", "version": "1"}}
    if method == "tools/list":
        return {"tools": [{"name": s["name"], "description": s["description"],
                           "inputSchema": s["input_schema"]} for s in toolbox.specs]}
    if method == "tools/call":
        args = params.get("arguments") or {}
        output, is_error = toolbox.call(params["name"], args)
        log.write(json.dumps({"tool": params["name"], "input": args, "output": output,
                              "is_error": is_error}) + "\n")
        log.flush()
        return {"content": [{"type": "text", "text": json.dumps(output)}], "isError": is_error}
    return {}


def main():
    process, handles, log_path = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
    toolbox = Toolbox(ERP(), process, handles)
    with open(log_path, "a", encoding="utf-8") as log:
        for line in sys.stdin:
            request = json.loads(line)
            if "id" not in request:
                continue  # notification
            reply = {"jsonrpc": "2.0", "id": request["id"], "result": handle(toolbox, request, log)}
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
