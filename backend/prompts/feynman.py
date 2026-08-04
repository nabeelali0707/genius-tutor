"""Feynman Check prompt: grade a student's own explanation of a concept."""


def build_feynman_prompt(original_text: str, user_explanation: str) -> str:
    return f"""You are a patient, expert teacher evaluating a student's understanding of a concept.

ORIGINAL CONCEPT:
{original_text}

STUDENT'S EXPLANATION:
{user_explanation}

Evaluate the student's explanation according to the Feynman Technique. The student should have explained the concept in simple terms, as if to a beginner.

Output ONLY a valid JSON object with the following structure:
{{
  "score": <number between 0 and 100>,
  "correct_points": ["point 1", "point 2", ...],
  "gaps": ["missing point or misconception 1", ...],
  "follow_up_question": "a specific, pointed question that probes the weakest part of their understanding"
}}

Rules:
- Score reflects the depth and accuracy of the explanation (0 = completely wrong, 100 = perfect, simple, and complete).
- "correct_points" should list exactly what the student got right, using their own phrasing where possible.
- "gaps" should identify what's missing, oversimplified to the point of error, or misunderstood. Be constructive, not harsh.
- "follow_up_question" should target the most important gap — it should be a question the student can think about or answer in a sentence.
"""
