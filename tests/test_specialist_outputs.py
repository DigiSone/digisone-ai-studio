import json
import pytest

from app.agents.outputs import normalize_specialist_output
from app.agents.specialists import build_specialist_prompt


def test_specialist_prompt_requires_machine_readable_output():
    prompt = build_specialist_prompt("seo-engine", "Improve organic traffic")
    assert "valid JSON object" in prompt
    assert "verification_required" in prompt


def test_normalizer_accepts_valid_structured_output():
    source = {
        "summary": "SEO plan",
        "deliverable": "Map search intent to landing pages.",
        "assumptions": ["Analytics access is available."],
        "verification_required": ["Validate search volumes."],
        "next_steps": ["Review keyword clusters."],
    }
    result = normalize_specialist_output(json.dumps(source))
    assert result["structured"] is True
    assert result["summary"] == "SEO plan"
    assert result["verification_required"] == ["Validate search volumes."]


def test_normalizer_preserves_plain_text_without_inventing_facts():
    result = normalize_specialist_output("A plain specialist response.")
    assert result["structured"] is False
    assert result["deliverable"] == "A plain specialist response."
    assert result["verification_required"]


def test_normalizer_rejects_invalid_structured_fields_safely():
    result = normalize_specialist_output('{"summary": "", "deliverable": "x"}')
    assert result["structured"] is False
    assert result["raw_output"].startswith("{")
