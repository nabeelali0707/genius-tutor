"""
The shared state object threaded through the LangGraph run.

Every node reads from and writes to this TypedDict. `final_response` is what the
/transform endpoint ultimately returns to the client.
"""

from typing import Optional, TypedDict, Union


class TutorState(TypedDict, total=False):
    """State for one transformation request."""

    input_text: str
    mode: str
    raw_llm_output: Optional[str]
    parsed_output: Optional[Union[dict, list, str]]
    final_response: Optional[dict]
    error: Optional[str]
    fallback_used: bool


def build_initial_state(input_text: str, mode: str) -> TutorState:
    """Create a fully-populated starting state for a request."""
    return TutorState(
        input_text=input_text,
        mode=mode,
        raw_llm_output=None,
        parsed_output=None,
        final_response=None,
        error=None,
        fallback_used=False,
    )
