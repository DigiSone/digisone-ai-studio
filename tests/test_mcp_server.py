import json

from app.mcp_server import dispatch
from app.tools.registry import ToolRegistry


def test_mcp_initialize_and_tools_list():
    registry = ToolRegistry()
    initialized, state = dispatch(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-03-26"}},
        registry, False,
    )
    assert state is False
    assert initialized["result"]["capabilities"]["tools"]["listChanged"] is False
    listed, state = dispatch(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        registry, True,
    )
    assert {item["name"] for item in listed["result"]["tools"]} == {
        "text.word_count", "text.character_count"
    }


def test_mcp_tools_call_uses_allow_list():
    result, _ = dispatch(
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "text.word_count", "arguments": {"text": "hello world"}}},
        ToolRegistry(), True,
    )
    assert json.loads(result["result"]["content"][0]["text"]) == {"words": 2}
    assert result["result"]["isError"] is False


def test_mcp_rejects_unlisted_tool_without_execution():
    result, _ = dispatch(
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "system.shell", "arguments": {"text": "whoami"}}},
        ToolRegistry(), True,
    )
    assert result["result"]["isError"] is True


def test_mcp_requires_initialization():
    import pytest
    from app.mcp_server import MCPProtocolError
    with pytest.raises(MCPProtocolError):
        dispatch(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            ToolRegistry(), False,
        )
