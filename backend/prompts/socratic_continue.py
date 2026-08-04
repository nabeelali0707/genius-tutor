"""Continuation prompt: extend an existing Socrates/Theaetetus dialogue."""

# Only the tail of the conversation is replayed to the model. The full dialogue
# still goes back to the client — this cap just keeps the prompt (and the
# latency and token cost that follow from it) bounded after repeated presses of
# "Continue the debate".
MAX_HISTORY_MESSAGES = 12


def build_socratic_continue_prompt(concept: str, existing_dialogue: list[dict]) -> str:
    recent = existing_dialogue[-MAX_HISTORY_MESSAGES:]
    history = "\n".join(
        f"{msg['role'].capitalize()}: {msg['content']}" for msg in recent
    )

    # Naming the next speaker explicitly: left to infer it, the model often
    # repeats whoever just spoke, which puts two turns on the same side.
    last_role = (existing_dialogue[-1].get("role") or "").strip().lower()
    next_speaker = "Theaetetus" if last_role == "socrates" else "Socrates"

    return f"""The following is an ongoing intellectual dialogue about the concept: "{concept}".

EXISTING DIALOGUE:
{history}

Continue this conversation naturally from where it left off. The same rules apply:
- Both speakers (Socrates and Theaetetus) are rigorous, respectful, and willing to concede.
- Messages should be 2-4 sentences of deep reasoning.
- Produce exactly 6 more messages (3 exchanges), strictly alternating roles.
- {next_speaker} speaks next, so the first message MUST have "role": "{next_speaker.lower()}". Never let the same speaker take two turns in a row.

OUTPUT: A JSON array of new message objects only (not including the existing ones).
Format:
[
  {{"role": "socrates", "content": "..."}},
  {{"role": "theaetetus", "content": "..."}},
  ...
]
"""
