"""
Graph assembly.

    START -> router_node -> [eli5_node | mindmap_node | socratic_node
                             | socratic_continue_node | rap_node] -> END

`router_node` is a pass-through that normalises `state["mode"]`; the actual
branching is done by `route_by_mode`, a conditional edge that LangGraph calls
right after it. Socratic runs split on `existing_dialogue`: empty means generate
a fresh debate, non-empty means extend the one the user is already reading.
The compiled graph is created once at import time and reused.
"""

import logging

from langgraph.graph import END, START, StateGraph

from .nodes import (
    eli5_node,
    feynman_node,
    mindmap_node,
    rap_node,
    socratic_continue_node,
    socratic_node,
)
from .state import TutorState

logger = logging.getLogger(__name__)

VALID_MODES = ("eli5", "mindmap", "socratic", "rap", "feynman")
DEFAULT_MODE = "eli5"


async def router_node(state: TutorState) -> dict:
    """Normalise the requested mode, defaulting to ELI5 if it is unrecognised."""
    mode = (state.get("mode") or "").strip().lower()
    if mode not in VALID_MODES:
        logger.warning("Unknown mode %r; defaulting to %s.", state.get("mode"), DEFAULT_MODE)
        mode = DEFAULT_MODE
    return {"mode": mode}


def route_by_mode(state: TutorState) -> str:
    """Conditional edge: return the name of the node that handles this request."""
    mode = (state.get("mode") or DEFAULT_MODE).strip().lower()
    if mode not in VALID_MODES:
        mode = DEFAULT_MODE

    # A Socratic request carrying prior turns is a "continue the debate" press.
    if mode == "socratic" and state.get("existing_dialogue"):
        return "socratic_continue_node"

    return f"{mode}_node"


def build_graph() -> StateGraph:
    """Wire up (but do not compile) the Genius Tutor state machine."""
    graph = StateGraph(TutorState)

    graph.add_node("router_node", router_node)
    graph.add_node("eli5_node", eli5_node)
    graph.add_node("mindmap_node", mindmap_node)
    graph.add_node("socratic_node", socratic_node)
    graph.add_node("socratic_continue_node", socratic_continue_node)
    graph.add_node("rap_node", rap_node)
    graph.add_node("feynman_node", feynman_node)

    graph.add_edge(START, "router_node")
    graph.add_conditional_edges(
        "router_node",
        route_by_mode,
        {
            "eli5_node": "eli5_node",
            "mindmap_node": "mindmap_node",
            "socratic_node": "socratic_node",
            "socratic_continue_node": "socratic_continue_node",
            "rap_node": "rap_node",
            "feynman_node": "feynman_node",
        },
    )
    for node in (
        "eli5_node",
        "mindmap_node",
        "socratic_node",
        "socratic_continue_node",
        "rap_node",
        "feynman_node",
    ):
        graph.add_edge(node, END)

    return graph


# Compiled once at import; `tutor_graph.ainvoke(state)` runs a request.
tutor_graph = build_graph().compile()

__all__ = ["build_graph", "route_by_mode", "router_node", "tutor_graph"]
