"""Socratic prompt: ask the model for a JSON array of teacher/student messages."""

SOCRATIC_TEMPLATE = (
    "Create a Socratic dialogue between a teacher and a student exploring the given "
    "concept. The teacher guides the student to the answer by asking questions. "
    "Output ONLY a valid JSON array of message objects: "
    '[{{"role": "teacher", "content": "..."}}, {{"role": "student", "content": "..."}}]. '
    "Maximum 6 messages. Make sure the JSON is valid, no extra text.\n\n"
    "Concept: {text}\n\n"
    "JSON:"
)


def build_socratic_prompt(text: str) -> str:
    """Return the Socratic dialogue instruction string for `text`."""
    return SOCRATIC_TEMPLATE.format(text=text.strip())
