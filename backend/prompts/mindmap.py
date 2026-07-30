"""Mind map prompt: ask the model for strict JSON that we later render to Mermaid."""

MINDMAP_TEMPLATE = (
    "Convert the following concept into a mind map. Output ONLY a valid JSON object "
    'with the following structure: {{"root": "Main Topic", "branches": '
    '[{{"title": "Subtopic", "children": ["Point 1", "Point 2"]}}]}}. '
    "Make sure the JSON is valid, no extra text.\n\n"
    "Concept: {text}\n\n"
    "JSON:"
)


def build_mindmap_prompt(text: str) -> str:
    """Return the mind map instruction string for `text`."""
    return MINDMAP_TEMPLATE.format(text=text.strip())
