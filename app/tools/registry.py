from typing import Any
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class TextArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=20000)

class ToolRegistry:
    """Small explicit allow-list. Never resolves arbitrary Python functions by user input."""
    def __init__(self):
        self._tools = {
            "text.word_count": {
                "description": "Count whitespace-separated words in text.",
                "schema": {"type": "object", "properties": {"text": {"type": "string", "minLength": 1, "maxLength": 20000}}, "required": ["text"], "additionalProperties": False},
                "handler": self._word_count,
            },
            "text.character_count": {
                "description": "Count characters in text.",
                "schema": {"type": "object", "properties": {"text": {"type": "string", "minLength": 1, "maxLength": 20000}}, "required": ["text"], "additionalProperties": False},
                "handler": self._character_count,
            },
        }

    def list_tools(self) -> list[dict[str, Any]]:
        return [{"name": name, "description": item["description"], "inputSchema": item["schema"]} for name, item in self._tools.items()]

    def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            raise ValueError(f"Tool is not allow-listed: {name}")
        try:
            validated = TextArguments.model_validate(arguments)
        except ValidationError as exc:
            raise ValueError("Invalid tool arguments") from exc
        return {"tool": name, "result": tool["handler"](validated.text)}

    @staticmethod
    def _word_count(text: str) -> dict[str, int]:
        return {"words": len(text.split())}

    @staticmethod
    def _character_count(text: str) -> dict[str, int]:
        return {"characters": len(text), "characters_without_spaces": len("".join(text.split()))}
