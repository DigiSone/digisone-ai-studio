import json
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class SpecialistDeliverable(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=1, max_length=2000)
    deliverable: str = Field(min_length=1, max_length=100000)
    assumptions: list[str] = Field(default_factory=list, max_length=50)
    verification_required: list[str] = Field(default_factory=list, max_length=50)
    next_steps: list[str] = Field(default_factory=list, max_length=50)


def normalize_specialist_output(output: str) -> dict:
    """Return a stable envelope while retaining the original model text."""
    try:
        parsed = json.loads(output)
        validated = SpecialistDeliverable.model_validate(parsed)
        return {
            "format": "digisone.specialist.v1",
            **validated.model_dump(),
            "raw_output": output,
            "structured": True,
        }
    except (json.JSONDecodeError, ValidationError, TypeError):
        text = output.strip()
        return {
            "format": "digisone.specialist.v1",
            "summary": "Specialist response received; structured fields were not supplied.",
            "deliverable": text,
            "assumptions": [],
            "verification_required": ["Review the response for completeness and factual accuracy."],
            "next_steps": [],
            "raw_output": output,
            "structured": False,
        }
