"""ELI5 prompt: ask the model for a single simple paragraph with an analogy."""

ELI5_TEMPLATE = (
    "Explain the following concept to a 5-year-old in a single paragraph. "
    "Use very simple words and a fun, everyday analogy. Keep it under 100 words.\n\n"
    "Concept: {text}\n\n"
    "Explanation:"
)


def build_eli5_prompt(text: str) -> str:
    """Return the ELI5 instruction string for `text`."""
    return ELI5_TEMPLATE.format(text=text.strip())
