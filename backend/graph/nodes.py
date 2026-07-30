"""
The four mode nodes of the graph, plus the JSON-extraction helpers they share.

Every node follows the same contract:
  1. Build the prompt.
  2. Call Hugging Face (async).
  3. Parse + validate the output into the mode's final `data` shape.
  4. On success set `final_response`; on ANY exception fall back to the cached
     payload, set `fallback_used=True`, and record the error message.

Nodes therefore never raise — a request always ends with a usable response.
"""

import json
import logging
import re
from typing import Any, Callable

from models.schemas import (
    Eli5Data,
    MindMapData,
    RapData,
    SocraticData,
    json_to_mermaid,
)
from prompts import (
    build_eli5_prompt,
    build_mindmap_prompt,
    build_rap_prompt,
    build_socratic_prompt,
)
from utils.fallback import get_fallback, is_demo_mode
from utils.huggingface import query_huggingface

from .state import TutorState

logger = logging.getLogger(__name__)

# Non-greedy-free patterns: grab from the first opening brace/bracket to the last
# matching one, so nested structures survive. DOTALL lets them span newlines.
_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)
_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)

# Strip ```json fences some instruct models wrap their output in.
_CODE_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


def _strip_code_fences(text: str) -> str:
    """Remove leading/trailing markdown code fences from a model completion."""
    return _CODE_FENCE_RE.sub("", text.strip()).strip()


def parse_json_output(raw: str, expect: str = "object") -> Any:
    """
    Parse `raw` as JSON, tolerating the chatter instruct models add around it.

    Tries a direct `json.loads` first, then falls back to regex-extracting the
    outermost object (`{...}`) or array (`[...]`). Raises ValueError if neither
    strategy yields valid JSON.
    """
    cleaned = _strip_code_fences(raw)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    patterns = (
        [_JSON_ARRAY_RE, _JSON_OBJECT_RE] if expect == "array" else [_JSON_OBJECT_RE, _JSON_ARRAY_RE]
    )
    for pattern in patterns:
        match = pattern.search(cleaned)
        if not match:
            continue
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            continue

    raise ValueError("Model output did not contain valid JSON.")


def _fallback_state(mode: str, input_text: str, reason: str) -> dict:
    """Build the state update that swaps in the cached payload for `mode`."""
    logger.warning("[%s] falling back to cached response: %s", mode, reason)
    return {
        "parsed_output": None,
        "final_response": {
            "mode": mode,
            "data": get_fallback(mode, input_text),
            "fallback_used": True,
        },
        "error": reason,
        "fallback_used": True,
    }


def _demo_state(mode: str, input_text: str) -> dict:
    """Build the state update used when DEMO_MODE short-circuits the LLM call."""
    logger.info("[%s] DEMO_MODE is on — returning cached response.", mode)
    return {
        "final_response": {
            "mode": mode,
            "data": get_fallback(mode, input_text),
            "fallback_used": True,
        },
        "error": None,
        "fallback_used": True,
    }


async def _run_mode(
    state: TutorState,
    mode: str,
    build_prompt: Callable[[str], str],
    transform: Callable[[str], dict],
    *,
    max_new_tokens: int = 300,
) -> dict:
    """
    Shared body of all four nodes.

    `transform` receives the raw completion and returns the final `data` dict;
    anything it raises is treated as a parse failure and triggers the fallback.
    """
    input_text = state["input_text"]

    if is_demo_mode():
        return _demo_state(mode, input_text)

    try:
        prompt = build_prompt(input_text)
        raw = await query_huggingface(prompt, max_new_tokens=max_new_tokens)
    except Exception as exc:  # network, auth, timeout, bad body…
        return _fallback_state(mode, input_text, f"LLM call failed: {exc}")

    try:
        data = transform(raw)
    except Exception as exc:  # invalid JSON, schema mismatch, empty structure…
        update = _fallback_state(mode, input_text, f"Could not parse LLM output: {exc}")
        update["raw_llm_output"] = raw
        return update

    return {
        "raw_llm_output": raw,
        "parsed_output": data,
        "final_response": {"mode": mode, "data": data, "fallback_used": False},
        "error": None,
        "fallback_used": False,
    }


# --------------------------------------------------------------------------- #
# ELI5
# --------------------------------------------------------------------------- #
_ANALOGY_HINTS = ("imagine", "like ", "just like", "think of", "it's as if", "as if")


def _extract_analogy(explanation: str) -> str:
    """
    Pick the sentence that carries the analogy out of the ELI5 paragraph.

    The ELI5 prompt asks for one paragraph, but the API contract exposes the
    analogy separately, so we surface the most analogy-like sentence. Falls back
    to the first sentence when no hint word appears.
    """
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", explanation) if s.strip()]
    if not sentences:
        return explanation.strip()

    for sentence in sentences:
        lowered = sentence.lower()
        if any(hint in lowered for hint in _ANALOGY_HINTS):
            return sentence
    return sentences[0]


def _transform_eli5(raw: str) -> dict:
    """Turn the raw ELI5 completion into `{explanation, analogy}`."""
    explanation = _strip_code_fences(raw)
    # Some models echo a leading "Explanation:" label — drop it.
    explanation = re.sub(r"^explanation\s*:\s*", "", explanation, flags=re.IGNORECASE).strip()
    if not explanation:
        raise ValueError("Empty explanation.")

    # If the model returned JSON anyway, honour it.
    try:
        candidate = parse_json_output(explanation, expect="object")
        if isinstance(candidate, dict) and "explanation" in candidate:
            return Eli5Data(
                explanation=str(candidate["explanation"]),
                analogy=str(candidate.get("analogy") or _extract_analogy(str(candidate["explanation"]))),
            ).model_dump()
    except ValueError:
        pass

    return Eli5Data(
        explanation=explanation,
        analogy=_extract_analogy(explanation),
    ).model_dump()


async def eli5_node(state: TutorState) -> dict:
    """Generate a five-year-old-friendly explanation with an analogy."""
    return await _run_mode(state, "eli5", build_eli5_prompt, _transform_eli5, max_new_tokens=300)


# --------------------------------------------------------------------------- #
# Mind map
# --------------------------------------------------------------------------- #
def _transform_mindmap(raw: str) -> dict:
    """Parse the mind map JSON, validate it, and render it as Mermaid syntax."""
    parsed = parse_json_output(raw, expect="object")
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object for the mind map.")

    mindmap = MindMapData.model_validate(parsed)
    if not mindmap.branches:
        raise ValueError("Mind map has no branches.")

    return {"mermaid_code": json_to_mermaid(mindmap)}


async def mindmap_node(state: TutorState) -> dict:
    """Generate a Mermaid.js mind map of the concept."""
    return await _run_mode(
        state, "mindmap", build_mindmap_prompt, _transform_mindmap, max_new_tokens=400
    )


# --------------------------------------------------------------------------- #
# Socratic dialogue
# --------------------------------------------------------------------------- #
def _transform_socratic(raw: str) -> dict:
    """Parse and validate the teacher/student dialogue array."""
    parsed = parse_json_output(raw, expect="array")

    # Accept both a bare array and a {"dialogue": [...]} wrapper.
    if isinstance(parsed, dict):
        parsed = parsed.get("dialogue", parsed.get("messages"))
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("Expected a non-empty JSON array of dialogue messages.")

    dialogue = SocraticData.model_validate({"dialogue": parsed[:6]})
    return dialogue.model_dump()


async def socratic_node(state: TutorState) -> dict:
    """Generate a Socratic teacher/student dialogue about the concept."""
    return await _run_mode(
        state, "socratic", build_socratic_prompt, _transform_socratic, max_new_tokens=500
    )


# --------------------------------------------------------------------------- #
# Rap battle
# --------------------------------------------------------------------------- #
def _transform_rap(raw: str) -> dict:
    """Parse and validate the rap battle verse array."""
    parsed = parse_json_output(raw, expect="array")

    if isinstance(parsed, dict):
        parsed = parsed.get("verses", parsed.get("battle"))
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("Expected a non-empty JSON array of verses.")

    verses = RapData.model_validate({"verses": parsed})
    return verses.model_dump()


async def rap_node(state: TutorState) -> dict:
    """Generate a two-sided educational rap battle about the concept."""
    return await _run_mode(state, "rap", build_rap_prompt, _transform_rap, max_new_tokens=600)


NODES = {
    "eli5": eli5_node,
    "mindmap": mindmap_node,
    "socratic": socratic_node,
    "rap": rap_node,
}
