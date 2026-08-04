"""
Pydantic v2 models for Genius Tutor.

Covers three things:
  1. The public request/response contract of POST /transform.
  2. The intermediate shapes the LLM is asked to produce (validated after JSON parsing).
  3. `json_to_mermaid`, which turns a validated mind map into Mermaid.js syntax.
"""

from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator

# Modes supported by the app. Kept as a Literal so FastAPI rejects unknown modes with 422.
Mode = Literal["eli5", "mindmap", "socratic", "rap", "feynman"]

MAX_WORDS = 500


# --------------------------------------------------------------------------- #
# Request / response contract
# --------------------------------------------------------------------------- #
class TransformRequest(BaseModel):
    """Body of POST /transform."""

    text: str = Field(..., min_length=1, description="The concept to transform (max 500 words).")
    mode: Mode = Field(..., description="Which learning format to generate.")
    user_explanation: Optional[str] = Field(
        None,
        description="For mode=feynman: the student's own explanation of `text` (max 500 words).",
    )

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

    @field_validator("user_explanation")
    @classmethod
    def _explanation_within_limit(cls, value: Optional[str]) -> Optional[str]:
        """
        Bound the explanation the same way as `text`.

        An empty explanation is left as None rather than rejected: the feynman
        node handles that case by serving the cached response, which keeps the
        endpoint's "never fail the caller" contract intact.
        """
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        word_count = len(stripped.split())
        if word_count > MAX_WORDS:
            raise ValueError(
                f"user_explanation must be at most {MAX_WORDS} words (got {word_count})"
            )
        return stripped


class DialogueTurn(BaseModel):
    """
    One turn as sent *back* by a client continuing a dialogue.

    Deliberately looser than `DialogueMessage`: the role is a plain string so an
    older client (or a hand-rolled curl) using the previous teacher/student
    vocabulary is normalised server-side rather than rejected with a 422.
    """

    role: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)


class ContinueRequest(BaseModel):
    """Body of POST /transform/continue."""

    concept: str = Field(..., min_length=1, description="The concept under discussion.")
    existing_dialogue: list[DialogueTurn] = Field(
        ..., min_length=1, description="The dialogue so far, oldest turn first."
    )

    @field_validator("concept")
    @classmethod
    def _not_blank_and_within_limit(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("concept must not be empty")
        word_count = len(stripped.split())
        if word_count > MAX_WORDS:
            raise ValueError(f"concept must be at most {MAX_WORDS} words (got {word_count})")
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

    role: Literal["socrates", "theaetetus"]
    content: str


class SocraticData(BaseModel):
    """Final `data` payload for mode=socratic."""

    dialogue: list[DialogueMessage]


class FeynmanResult(BaseModel):
    """Final `data` payload for mode=feynman — the grading of a student's explanation."""

    score: int = Field(..., ge=0, le=100)
    correct_points: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    follow_up_question: str

    @field_validator("score", mode="before")
    @classmethod
    def _coerce_score(cls, value: Any) -> int:
        """
        Accept the shapes models actually emit for a 0-100 score.

        Floats ("87.5"), stringified numbers, and "8/10"-style fractions all turn
        up; anything out of range is clamped rather than rejected, since a
        slightly odd score is far better than discarding a good critique.
        """
        if isinstance(value, str):
            cleaned = value.strip().replace("%", "")
            if "/" in cleaned:  # e.g. "8/10" or "85/100"
                numerator, _, denominator = cleaned.partition("/")
                try:
                    ratio = float(numerator) / float(denominator)
                except (ValueError, ZeroDivisionError):
                    raise ValueError(f"Unparseable score: {value!r}") from None
                return max(0, min(100, round(ratio * 100)))
            value = cleaned

        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"Unparseable score: {value!r}") from None

        # A model asked for 0-100 sometimes answers on a 0-1 or 0-10 scale.
        if 0 < number <= 1:
            number *= 100
        elif 1 < number <= 10 and float(number).is_integer():
            number *= 10

        return max(0, min(100, round(number)))

    @field_validator("correct_points", "gaps", mode="before")
    @classmethod
    def _coerce_list(cls, value: Any) -> list[str]:
        """Tolerate a bare string where a list of points was requested."""
        if value is None:
            return []
        if isinstance(value, str):
            stripped = value.strip()
            return [stripped] if stripped else []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        return [str(value)]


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
