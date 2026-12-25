"""Minimal MCP stdio server exposing only the built-in, allow-listed tools.

Transport: newline-delimited JSON-RPC over stdin/stdout.
No arbitrary Python, shell, filesystem, or network tools are exposed.
"""
import json
import sys
from typing import Any

from app.tools.registry import ToolRegistry

SUPPORTED_PROTOCOLS = {"2025-03-26", "2025-06-18", "2025-11-25"}
SERVER_INFO = {"name": "digisone-ai-studio", "version": "0.1.0"}


class MCPProtocolError(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message


def dispatch(message: dict[str, Any], registry: ToolRegistry, initialized: bool) -> tuple[dict | None, bool]:
    if not isinstance(message, dict):
        raise MCPProtocolError(-32600, "Invalid Request")
    method = message.get("method")
    request_id = message.get("id")
    params = message.get("params") or {}
    if not isinstance(method, str) or not isinstance(params, dict):
        raise MCPProtocolError(-32600, "Invalid Request")

    # Notifications do not receive JSON-RPC responses.
    if method == "notifications/initialized":
        return None, True

    if method == "initialize":
        requested = params.get("protocolVersion")
        protocol = requested if requested in SUPPORTED_PROTOCOLS else "2025-03-26"
        return ({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": protocol,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
                "instructions": "Only the explicitly listed built-in text tools are available.",
            },
        }, initialized)

    if method == "ping":
        return ({"jsonrpc": "2.0", "id": request_id, "result": {}}, initialized)

    if not initialized:
        raise MCPProtocolError(-32002, "Server not initialized")

    if method == "tools/list":
        return ({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {"tools": registry.list_tools()},
        }, initialized)

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(name, str) or not isinstance(arguments, dict):
            raise MCPProtocolError(-32602, "Invalid tool call parameters")
        try:
            result = registry.call(name, arguments)
        except ValueError:
            return ({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": "Tool call rejected by the allow-list or input schema."}],
                    "isError": True,
                },
            }, initialized)
        return ({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(result["result"], ensure_ascii=False)}],
                "isError": False,
            },
        }, initialized)

    if request_id is None:
        return None, initialized
    raise MCPProtocolError(-32601, "Method not found")


def serve():
    registry = ToolRegistry()
    initialized = False
    for line in sys.stdin:
        if len(line) > 65536:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request exceeds 64 KiB limit"},
            }
        else:
            try:
                message = json.loads(line)
                response, initialized = dispatch(message, registry, initialized)
            except json.JSONDecodeError:
                response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "Parse error"},
                }
            except MCPProtocolError as exc:
                response = {
                    "jsonrpc": "2.0",
                    "id": message.get("id") if isinstance(message, dict) else None,
                    "error": {"code": exc.code, "message": exc.message},
                }
            except Exception:
                response = {
                    "jsonrpc": "2.0",
                    "id": message.get("id") if isinstance(message, dict) else None,
                    "error": {"code": -32603, "message": "Internal error"},
                }
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    serve()
