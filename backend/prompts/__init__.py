"""
Prompt package.

Each module exposes a single `build_*_prompt(text: str) -> str` function that
turns the user's raw concept into the instruction string sent to the LLM.
Keeping prompts isolated makes them easy to tweak without touching graph logic.
"""

from .eli5 import build_eli5_prompt
from .feynman import build_feynman_prompt
from .mindmap import build_mindmap_prompt
from .socratic import build_socratic_prompt
from .socratic_continue import build_socratic_continue_prompt
from .rap import build_rap_prompt

__all__ = [
    "build_eli5_prompt",
    "build_feynman_prompt",
    "build_mindmap_prompt",
    "build_socratic_prompt",
    "build_socratic_continue_prompt",
    "build_rap_prompt",
    "PROMPT_BUILDERS",
]

# Convenience lookup used by the graph nodes / router.
PROMPT_BUILDERS = {
    "eli5": build_eli5_prompt,
    "mindmap": build_mindmap_prompt,
    "socratic": build_socratic_prompt,
    "rap": build_rap_prompt,
}
