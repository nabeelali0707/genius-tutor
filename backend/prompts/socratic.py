"""Socratic prompt: a rigorous debate between Socrates and Theaetetus."""


def build_socratic_prompt(concept: str) -> str:
    return f"""You are simulating a deep, intellectual dialogue between two brilliant minds: Socrates (the relentless questioner) and Theaetetus (a sharp, honest student). They are exploring the following concept:

CONCEPT: {concept}

RULES:
- The dialogue is a genuine exchange of ideas, not a teacher-pupil lecture. Both speakers actively reason, challenge, and sometimes change their minds.
- If one speaker presents a flawed argument, the other points it out respectfully, and the first speaker **admits the error** and revises their thinking. E.g., "You're right. I hadn't considered that. Let me rephrase…"
- The tone is curious, rigorous, and warm—like two philosophers who love truth more than being right.
- Each message should be 2-4 sentences of substantive reasoning, not just questions or one-liners.
- Produce exactly 8 messages (4 from Socrates, 4 from Theaetetus, alternating), starting with Socrates.

OUTPUT: A JSON array of message objects. Do not include any text outside the JSON.
Format:
[
  {{"role": "socrates", "content": "..."}},
  {{"role": "theaetetus", "content": "..."}},
  ...
]
"""
