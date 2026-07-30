"""
Pydantic v2 models for Genius Tutor.

Covers three things:
  1. The public request/response contract of POST /transform.
  2. The intermediate shapes the LLM is asked to produce (validated after JSON parsing).
  3. `json_to_mermaid`, which turns a validated mind map into Mermaid.js syntax.
"""

from typing import Any, Literal, Union

from pydantic import BaseModel, Field, field_validator

# Modes supported by the app. Kept as a Literal so FastAPI rejects unknown modes with 422.
Mode = Literal["eli5", "mindmap", "socratic", "rap"]

MAX_WORDS = 500


# --------------------------------------------------------------------------- #
# Request / response contract
# --------------------------------------------------------------------------- #
class TransformRequest(BaseModel):
    """Body of POST /transform."""

    text: str = Field(..., min_length=1, description="The concept to transform (max 500 words).")
    mode: Mode = Field(..., description="Which learning format to generate.")

    @field_validator("text")
    @classmethod
    def _not_blank_and_within_limit(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("text must not be empty")
        word_count = len(stripped.split())
        if word_count > MAX_WORDS:
            raise ValueError(f"text must be at most {MAX_WORDS} words (got {word_count})")
        return stripped


class TransformResponse(BaseModel):
    """Successful response of POST /transform."""

    mode: Mode
    data: dict[str, Any]
    fallback_used: bool = False


class ErrorResponse(BaseModel):
    """Error response shape used when nothing at all could be produced."""

    error: str = "Failed to generate transformation. Please try again."
    fallback_used: bool = True


# --------------------------------------------------------------------------- #
# Per-mode payloads (also used to validate parsed LLM output)
# --------------------------------------------------------------------------- #
class Eli5Data(BaseModel):
    """Final `data` payload for mode=eli5."""

    explanation: str
    analogy: str


class MindMapBranch(BaseModel):
    """One branch of a mind map: a subtopic and its bullet points."""

    title: str
    children: list[str] = Field(default_factory=list)


class MindMapData(BaseModel):
    """Raw mind map structure produced by the LLM, before Mermaid conversion."""

    root: str
    branches: list[MindMapBranch] = Field(default_factory=list)


class MindMapResponseData(BaseModel):
    """Final `data` payload for mode=mindmap."""

    mermaid_code: str


class DialogueMessage(BaseModel):
    """A single turn in the Socratic dialogue."""

    role: Literal["teacher", "student"]
    content: str


class SocraticData(BaseModel):
    """Final `data` payload for mode=socratic."""

    dialogue: list[DialogueMessage]


class RapVerse(BaseModel):
    """A single verse of the rap battle."""

    speaker: str
    lyrics: str


class RapData(BaseModel):
    """Final `data` payload for mode=rap."""

    verses: list[RapVerse]


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _sanitize_node(label: str) -> str:
    """
    Flatten a label so it cannot break Mermaid parsing.

    Mermaid's mindmap dialect is newline/indentation sensitive and treats a few
    bracket characters as node-shape syntax, so we strip them out.
    """
    cleaned = " ".join(str(label).split())
    for char in "()[]{}":
        cleaned = cleaned.replace(char, "")
    return cleaned.strip() or "…"


def json_to_mermaid(data: Union[MindMapData, dict]) -> str:
    """
    Convert a validated mind map into Mermaid.js `mindmap` syntax.

    Accepts either a `MindMapData` instance or a plain dict of the same shape.
    """
    if isinstance(data, dict):
        data = MindMapData.model_validate(data)

    lines = ["mindmap", f"  root(({_sanitize_node(data.root)}))"]
    for branch in data.branches:
        lines.append(f"    {_sanitize_node(branch.title)}")
        for child in branch.children:
            lines.append(f"      {_sanitize_node(child)}")
    return "\n".join(lines)
