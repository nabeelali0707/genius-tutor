"""Rap battle prompt: ask the model for a JSON array of verses from two personas."""

RAP_TEMPLATE = (
    "Write a rap battle between two characters, 'Pro Sharding' and 'Anti Sharding', "
    "debating the given concept. Each character gets 4 bars. Output ONLY a valid JSON "
    'array of verse objects: [{{"speaker": "Pro Sharding", "lyrics": "..."}}, '
    '{{"speaker": "Anti Sharding", "lyrics": "..."}}, ...]. '
    "The lyrics should rhyme and be educational. Make sure the JSON is valid, no extra text.\n\n"
    "Concept: {text}\n\n"
    "JSON:"
)


def build_rap_prompt(text: str) -> str:
    """Return the rap battle instruction string for `text`."""
    return RAP_TEMPLATE.format(text=text.strip())
