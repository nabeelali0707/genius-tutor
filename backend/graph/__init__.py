"""LangGraph package: state definition, mode nodes, and the compiled graph."""

from .state import TutorState, build_initial_state

__all__ = ["TutorState", "build_initial_state", "get_graph"]


def get_graph():
    """
    Return the compiled graph.

    Imported lazily so that merely importing `graph` (e.g. for `TutorState`)
    doesn't pull in httpx/langgraph node wiring.
    """
    from .router import tutor_graph

    return tutor_graph
