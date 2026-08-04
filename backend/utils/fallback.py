"""
Fallback / demo cache.

Loads the pre-generated responses in `fallbacks/*.json` once at startup and
hands them back whenever the live AI call fails — or, when DEMO_MODE=true, for
every request, so a live demo never waits on (or is embarrassed by) the model.

`input_text` is accepted by `get_fallback` for future per-input caches; today
the cache is keyed by mode only, and the same demo payload is returned for any
input. That is deliberate: the fallback must never itself fail.
"""

import copy
import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

FALLBACKS_DIR = Path(__file__).resolve().parent.parent / "fallbacks"
SUPPORTED_MODES = ("eli5", "mindmap", "socratic", "rap", "feynman")

# The canonical demo concept these cached responses were generated from.
DEMO_INPUT = (
    "Blockchain sharding is a scaling solution that splits the network into smaller "
    "partitions called shards, each processing its own transactions and smart contracts, "
    "parallel to the main chain."
)

# Last-resort payloads used only if a fallbacks/*.json file is missing or corrupt.
_HARDCODED_FALLBACKS: dict[str, dict[str, Any]] = {
    "eli5": {
        "explanation": (
            "Imagine a giant pizza that's too big for one oven. If you slice it into smaller "
            "pieces and put each in its own oven, they all cook at the same time. Blockchain "
            "sharding does the same thing: it breaks the big blockchain into smaller 'shards' "
            "so they can all process transactions simultaneously, making everything faster."
        ),
        "analogy": "A giant pizza sliced into smaller pieces, each cooked in its own oven.",
    },
    "mindmap": {
        "mermaid_code": (
            "mindmap\n  root((Blockchain Sharding))\n    What is it?\n"
            "      Splits blockchain into shards\n      Each shard processes separately\n"
            "    Benefits\n      Faster transactions\n      More scalability\n"
            "      Parallel processing\n    Challenges\n      Cross-shard communication\n"
            "      Security concerns\n    Real-world example\n      Ethereum 2.0"
        )
    },
    "socratic": {
        "dialogue": [
            {"role": "socrates", "content": "You tell me that sharding makes a blockchain faster. But a single shard confirms a transaction no more quickly than the old chain did. So what exactly has improved?"},
            {"role": "theaetetus", "content": "Throughput, not latency. Many shards work in parallel, so the network handles more transactions per second even though any one transaction waits about as long as before."},
            {"role": "socrates", "content": "Then why not simply enlarge each block? The chain stays whole, the design stays simple, and throughput rises all the same."},
            {"role": "theaetetus", "content": "Because bigger blocks push the cost of participation onto every node, until only well-funded operators can afford to verify. Sharding lets a node validate one shard rather than the whole world."},
            {"role": "socrates", "content": "You are right, and I spoke too quickly. I was measuring throughput and ignoring who is left able to verify — which is the very thing that makes the chain trustworthy."},
            {"role": "theaetetus", "content": "Though I should concede something in return: each shard is guarded by a fraction of the total stake, so an attacker needs far less to overwhelm one shard than the old chain."},
            {"role": "socrates", "content": "Then the design must borrow security back from the whole. If validators are shuffled unpredictably between shards, an attacker cannot camp where they intend to strike."},
            {"role": "theaetetus", "content": "Which moves much of the difficulty into the shuffling and into cross-shard communication. We have not abolished the trade-off, Socrates — we have exchanged a limit we understood for a complexity we understand less."},
        ]
    },
    "feynman": {
        "score": 68,
        "correct_points": [
            "You correctly identified that sharding splits the blockchain into smaller pieces.",
            "You mentioned that it improves scalability.",
        ],
        "gaps": [
            "You didn't explain how cross-shard communication works.",
            "You didn't mention the security trade-off (fewer nodes per shard).",
        ],
        "follow_up_question": (
            "If each shard has fewer nodes, how might an attacker try to exploit that, "
            "and what can the system do to protect itself?"
        ),
    },
    "rap": {
        "verses": [
            {"speaker": "Pro Sharding", "lyrics": "Yo, listen up, I'm here to slay / Sharding's the future, it's paving the way / Split the chain into pieces, that's the master plan / Parallel processing, that's a billion transactions, man!"},
            {"speaker": "Anti Sharding", "lyrics": "Hold up, hold up, you're moving too fast / Security's the issue, it's not built to last / Fewer nodes per shard, that's a hacker's delight / One 51% attack and you're out of the fight!"},
            {"speaker": "Pro Sharding", "lyrics": "Beacon chain coordinates, that's the solution, see? / Cross-shard communication brings integrity / Ethereum 2.0 is proof in the making / Sharding's not a dream, it's a reality we're baking!"},
            {"speaker": "Anti Sharding", "lyrics": "Complexity is killer, it's a nightmare to code / Smart contract bugs, your funds might explode / Keep it simple, that's the OG creed / Single chain, safe and sound, that's all we need!"},
        ]
    },
}

# Populated by load_fallbacks() at startup.
_CACHE: dict[str, dict[str, Any]] = {}


def load_fallbacks() -> dict[str, dict[str, Any]]:
    """
    Read every `fallbacks/<mode>.json` into memory.

    A missing or malformed file is logged and replaced with the hardcoded copy,
    so the demo path stays alive no matter what.
    """
    global _CACHE
    cache: dict[str, dict[str, Any]] = {}

    for mode in SUPPORTED_MODES:
        path = FALLBACKS_DIR / f"{mode}.json"
        try:
            with path.open("r", encoding="utf-8") as handle:
                cache[mode] = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not load fallback file %s (%s); using built-in copy.", path, exc)
            cache[mode] = copy.deepcopy(_HARDCODED_FALLBACKS[mode])

    _CACHE = cache
    logger.info("Loaded %d fallback payloads from %s", len(_CACHE), FALLBACKS_DIR)
    return _CACHE


def is_demo_mode() -> bool:
    """True when DEMO_MODE is set to a truthy value in the environment."""
    return (os.getenv("DEMO_MODE") or "false").strip().lower() in {"1", "true", "yes", "on"}


def get_fallback(mode: str, input_text: Optional[str] = None) -> dict[str, Any]:
    """
    Return the cached `data` payload for `mode`.

    `input_text` is currently unused (the cache is mode-keyed) but is part of the
    signature so a per-input cache can be dropped in without touching callers.
    A deep copy is returned so callers can mutate the result safely.
    """
    del input_text  # reserved for a future per-input cache

    if not _CACHE:
        load_fallbacks()

    payload = _CACHE.get(mode)
    if payload is None:
        payload = _HARDCODED_FALLBACKS.get(mode)
    if payload is None:
        logger.error("No fallback available for mode %r", mode)
        return {}

    return copy.deepcopy(payload)
