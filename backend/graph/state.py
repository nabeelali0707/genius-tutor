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
    # Non-empty only when continuing an existing Socratic dialogue; its presence
    # is what routes the run to `socratic_continue_node` instead of `socratic_node`.
    existing_dialogue: Optional[list[dict]]
    # Set only for mode=feynman: the student's own explanation, which is what
    # `feynman_node` grades against `input_text`.
    user_explanation: Optional[str]
    feynman_result: Optional[dict]
    raw_llm_output: Optional[str]
    parsed_output: Optional[Union[dict, list, str]]
    final_response: Optional[dict]
    error: Optional[str]
    fallback_used: bool


def build_initial_state(
    input_text: str,
    mode: str,
    existing_dialogue: Optional[list[dict]] = None,
    user_explanation: Optional[str] = None,
) -> TutorState:
    """Create a fully-populated starting state for a request."""
    return TutorState(
        input_text=input_text,
        mode=mode,
        existing_dialogue=list(existing_dialogue or []),
        user_explanation=user_explanation,
        feynman_result=None,
        raw_llm_output=None,
        parsed_output=None,
        final_response=None,
        error=None,
        fallback_used=False,
    )
