import pytest
from app.tools.registry import ToolRegistry

def test_allowlisted_tool_runs():
    result=ToolRegistry().call("text.word_count",{"text":"one two three"})
    assert result["result"]["words"]==3

def test_unknown_tool_rejected():
    with pytest.raises(ValueError): ToolRegistry().call("system.shell",{"text":"ls"})

def test_extra_arguments_rejected():
    with pytest.raises(ValueError): ToolRegistry().call("text.word_count",{"text":"hi","unsafe":True})
