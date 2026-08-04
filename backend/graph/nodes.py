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
from typing import Any, Callable, Optional

from models.schemas import (
    Eli5Data,
    FeynmanResult,
    MindMapData,
    RapData,
    SocraticData,
    json_to_mermaid,
)
from prompts import (
    build_eli5_prompt,
    build_feynman_prompt,
    build_mindmap_prompt,
    build_rap_prompt,
    build_socratic_continue_prompt,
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


def _escape_control_chars_in_strings(text: str) -> str:
    """
    Escape raw control characters that appear *inside* JSON string literals.

    Models routinely lay verse or dialogue out over several lines, e.g.
    `{"lyrics": "first bar,\\nsecond bar"}` written with a literal newline —
    which `json.loads` rejects. Escaping only the characters inside strings
    repairs that without touching the surrounding structure.
    """
    escapes = {"\n": "\\n", "\r": "\\r", "\t": "\\t"}
    out: list[str] = []
    in_string = False
    after_backslash = False

    for char in text:
        if not in_string:
            if char == '"':
                in_string = True
            out.append(char)
            continue

        if after_backslash:  # already-escaped char passes through untouched
            out.append(char)
            after_backslash = False
        elif char == "\\":
            out.append(char)
            after_backslash = True
        elif char == '"':
            out.append(char)
            in_string = False
        else:
            out.append(escapes.get(char, char))

    return "".join(out)


def _close_truncated_json(text: str) -> Optional[str]:
    """
    Salvage a JSON structure that was cut off mid-way by the token limit.

    Walks the text tracking bracket depth (ignoring brackets inside strings),
    trims back to the last *completed* element, and appends the closers still
    outstanding. `[{a},{b},{tru` becomes `[{a},{b}]`. Returns None when the text
    is already balanced or nothing complete was found.
    """
    stack: list[str] = []
    in_string = False
    after_backslash = False
    last_complete: Optional[int] = None
    last_stack: list[str] = []

    for index, char in enumerate(text):
        if in_string:
            if after_backslash:
                after_backslash = False
            elif char == "\\":
                after_backslash = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char in "[{":
            stack.append(char)
        elif char in "]}":
            if not stack:
                return None
            stack.pop()
            if stack:  # completed an element nested inside the root container
                last_complete = index + 1
                # Only the containers still open at this point need closing —
                # using the final stack would double-close the trimmed tail.
                last_stack = list(stack)

    if not stack or last_complete is None:
        return None

    closers = "".join("]" if char == "[" else "}" for char in reversed(last_stack))
    return text[:last_complete] + closers


def parse_json_output(raw: str, expect: str = "object") -> Any:
    """
    Parse `raw` as JSON, tolerating the chatter instruct models add around it.

    Candidates are tried in order: the whole completion, the outermost object
    (`{...}`) or array (`[...]`) found in it, and finally everything from the
    first opening bracket onwards (which is all that survives when the model
    ran out of tokens before closing the structure). Each candidate is parsed
    directly, then retried with control characters escaped, then with a
    truncated tail repaired. Raises ValueError if nothing yields valid JSON.
    """
    cleaned = _strip_code_fences(raw)

    patterns = (
        [_JSON_ARRAY_RE, _JSON_OBJECT_RE] if expect == "array" else [_JSON_OBJECT_RE, _JSON_ARRAY_RE]
    )
    candidates = [cleaned]
    for pattern in patterns:
        match = pattern.search(cleaned)
        if match:
            candidates.append(match.group(0))

    # Truncated output has no closing bracket, so the patterns above miss it;
    # fall back to the text from the first opening bracket to the end.
    opener = min(
        (pos for pos in (cleaned.find("["), cleaned.find("{")) if pos != -1),
        default=-1,
    )
    if opener > 0:
        candidates.append(cleaned[opener:])

    wanted = list if expect == "array" else dict
    loose: Any = None  # parsed, but not the shape the caller asked for

    for candidate in candidates:
        escaped = _escape_control_chars_in_strings(candidate)
        attempts = [candidate, escaped]
        repaired = _close_truncated_json(escaped)
        if repaired:
            attempts.append(repaired)

        for attempt in attempts:
            try:
                parsed = json.loads(attempt)
            except json.JSONDecodeError:
                continue
            # A greedy `{...}` match can pull a single element out of a
            # truncated array, so prefer a candidate of the expected shape and
            # keep looking before settling for anything else.
            if isinstance(parsed, wanted):
                return parsed
            if loose is None:
                loose = parsed

    if loose is not None:
        return loose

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
# The dialogue is between Socrates and Theaetetus, but models reach for the
# teacher/student vocabulary of the older prompt (and for "human"/"assistant"),
# so map everything onto the two canonical speakers.
_ROLE_ALIASES = {
    "socrates": "socrates",
    "socratic": "socrates",
    "teacher": "socrates",
    "questioner": "socrates",
    "theaetetus": "theaetetus",
    "theatetus": "theaetetus",  # a common misspelling from the model
    "student": "theaetetus",
    "pupil": "theaetetus",
}

# 8 messages for the opening dialogue, 6 for each continuation.
INITIAL_DIALOGUE_MESSAGES = 8
CONTINUE_DIALOGUE_MESSAGES = 6


def _normalise_dialogue(messages: Any, limit: int, starts_with: str = "socrates") -> list[dict]:
    """
    Coerce raw model messages into validated `{role, content}` turns.

    Unknown roles are assigned by alternating from `starts_with`, so a model that
    invents its own speaker labels still produces a readable two-sided exchange.
    """
    if isinstance(messages, dict):
        messages = messages.get("dialogue") or messages.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("Expected a non-empty JSON array of dialogue messages.")

    other = "theaetetus" if starts_with == "socrates" else "socrates"
    turns: list[dict] = []

    for message in messages:
        if not isinstance(message, dict):
            continue
        content = str(message.get("content") or "").strip()
        if not content:
            continue
        role = _ROLE_ALIASES.get(str(message.get("role") or "").strip().lower())
        if role is None:
            role = starts_with if len(turns) % 2 == 0 else other
        turns.append({"role": role, "content": content})

    if not turns:
        raise ValueError("Dialogue contained no usable messages.")

    return SocraticData.model_validate({"dialogue": turns[:limit]}).model_dump()["dialogue"]


def _transform_socratic(raw: str) -> dict:
    """Parse and validate the opening Socrates/Theaetetus dialogue."""
    parsed = parse_json_output(raw, expect="array")
    return {"dialogue": _normalise_dialogue(parsed, INITIAL_DIALOGUE_MESSAGES)}


async def socratic_node(state: TutorState) -> dict:
    """Generate the opening Socrates/Theaetetus debate about the concept."""
    # 8 substantive messages need far more room than the old 6 one-liners did.
    return await _run_mode(
        state, "socratic", build_socratic_prompt, _transform_socratic, max_new_tokens=1500
    )


async def socratic_continue_node(state: TutorState) -> dict:
    """
    Extend an in-progress Socratic dialogue by another few exchanges.

    Unlike the other nodes this one already holds content the user is looking at,
    so a failure must not replace it. When generation or parsing fails the
    existing dialogue is returned untouched with `fallback_used=True`, and the UI
    reports that it could not be extended — splicing unrelated cached messages
    into a live debate would be worse than saying nothing new arrived.
    """
    input_text = state["input_text"]
    incoming = state.get("existing_dialogue") or []

    try:
        # Normalise what the client sent back: an older client may still be using
        # the teacher/student vocabulary, and those turns have to render on the
        # right sides alongside the new ones.
        existing = _normalise_dialogue(incoming, len(incoming))
    except ValueError:
        existing = []

    if not existing:
        # Nothing to continue from — fall back to generating a fresh dialogue.
        return await socratic_node(state)

    def _unchanged(reason: str) -> dict:
        logger.warning("[socratic:continue] %s", reason)
        return {
            "final_response": {
                "mode": "socratic",
                "data": {"dialogue": existing},
                "fallback_used": True,
            },
            "error": reason,
            "fallback_used": True,
        }

    if is_demo_mode():
        return _unchanged("DEMO_MODE is on — the dialogue cannot be extended.")

    try:
        prompt = build_socratic_continue_prompt(input_text, existing)
        raw = await query_huggingface(prompt, max_new_tokens=1100)
    except Exception as exc:  # network, auth, timeout, bad body…
        return _unchanged(f"LLM call failed: {exc}")

    try:
        parsed = parse_json_output(raw, expect="array")
        # Whoever spoke last, the other one opens the continuation.
        next_speaker = "socrates" if existing[-1].get("role") != "socrates" else "theaetetus"
        new_turns = _normalise_dialogue(parsed, CONTINUE_DIALOGUE_MESSAGES, starts_with=next_speaker)
    except Exception as exc:  # invalid JSON, schema mismatch, empty structure…
        update = _unchanged(f"Could not parse LLM output: {exc}")
        update["raw_llm_output"] = raw
        return update

    dialogue = existing + new_turns
    return {
        "raw_llm_output": raw,
        "parsed_output": new_turns,
        "existing_dialogue": dialogue,
        "final_response": {"mode": "socratic", "data": {"dialogue": dialogue}, "fallback_used": False},
        "error": None,
        "fallback_used": False,
    }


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
    # Two personas x 4 bars plus any preamble the model adds runs past 600.
    return await _run_mode(state, "rap", build_rap_prompt, _transform_rap, max_new_tokens=900)


# --------------------------------------------------------------------------- #
# Feynman Check
# --------------------------------------------------------------------------- #
def _transform_feynman(raw: str) -> dict:
    """Parse and validate the grading object."""
    parsed = parse_json_output(raw, expect="object")

    # Some models wrap the grading in an envelope; unwrap the obvious ones.
    if isinstance(parsed, dict) and "score" not in parsed:
        for key in ("feedback", "evaluation", "result", "assessment"):
            inner = parsed.get(key)
            if isinstance(inner, dict) and "score" in inner:
                parsed = inner
                break

    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object for the Feynman evaluation.")

    result = FeynmanResult.model_validate(parsed)
    if not result.follow_up_question.strip():
        raise ValueError("Evaluation is missing a follow-up question.")

    return result.model_dump()


async def feynman_node(state: TutorState) -> dict:
    """
    Grade the student's own explanation of the concept.

    Unlike the other nodes this one needs two inputs — the concept and the
    student's attempt at explaining it — so a missing explanation short-circuits
    straight to the cached response rather than asking the model to grade nothing.
    """
    input_text = (state.get("input_text") or "").strip()
    user_explanation = (state.get("user_explanation") or "").strip()

    def _cached(update: dict) -> dict:
        """Mirror the cached payload into `feynman_result` so state stays coherent."""
        update["feynman_result"] = update["final_response"]["data"]
        return update

    if not input_text or not user_explanation:
        return _cached(
            _fallback_state("feynman", input_text, "No explanation was submitted to evaluate.")
        )

    if is_demo_mode():
        return _cached(_demo_state("feynman", input_text))

    try:
        prompt = build_feynman_prompt(input_text, user_explanation)
        raw = await query_huggingface(prompt, max_new_tokens=700)
    except Exception as exc:  # network, auth, timeout, bad body…
        return _cached(_fallback_state("feynman", input_text, f"LLM call failed: {exc}"))

    try:
        data = _transform_feynman(raw)
    except Exception as exc:  # invalid JSON, schema mismatch, unusable score…
        update = _cached(
            _fallback_state("feynman", input_text, f"Could not parse LLM output: {exc}")
        )
        update["raw_llm_output"] = raw
        return update

    return {
        "raw_llm_output": raw,
        "parsed_output": data,
        "feynman_result": data,
        "final_response": {"mode": "feynman", "data": data, "fallback_used": False},
        "error": None,
        "fallback_used": False,
    }


NODES = {
    "eli5": eli5_node,
    "feynman": feynman_node,
    "mindmap": mindmap_node,
    "socratic": socratic_node,
    "socratic_continue": socratic_continue_node,
    "rap": rap_node,
}
