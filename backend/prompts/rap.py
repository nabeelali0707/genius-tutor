"""Rap battle prompt: ask the model for a JSON array of verses from two personas."""

RAP_TEMPLATE = (
    "Write a rap battle between two characters about the given concept.\n"
    "Pick the matchup this way:\n"
    "- If the concept has a genuine two-sided debate among experts (a technology "
    "trade-off, a design choice, a policy question), the characters take opposing "
    "sides of that real debate.\n"
    "- If the concept is established science or settled fact, there is NO opposing "
    "side. Instead, the two characters compete over which part of the mechanism "
    "deserves the most credit, each boasting about their own role.\n"
    "Never write a character who denies established evidence, and never put a myth, "
    "conspiracy or debunked claim in a character's mouth — not even to knock it down.\n"
    "Everything both characters rap must be factually true.\n"
    "Invent two short character names (1-3 words) naming the positions or parts they "
    "stand for, not real people. Use the same two names for every verse.\n"
    "Each character gets 4 bars, alternating.\n"
    "Separate the bars inside each verse with ' / '.\n"
    "Output ONLY a valid JSON array of verse objects:\n"
    '[{{"speaker": "<first name>", "lyrics": "bar one / bar two / bar three / bar four"}}, '
    '{{"speaker": "<second name>", "lyrics": "..."}}, ...]\n'
    "The lyrics should rhyme and be educational. Make sure the JSON is valid, no extra text.\n\n"
    "Concept: {text}\n\n"
    "JSON:"
)


def build_rap_prompt(text: str) -> str:
    """Return the rap battle instruction string for `text`."""
    return RAP_TEMPLATE.format(text=text.strip())
