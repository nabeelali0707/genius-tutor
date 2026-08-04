"""
Genius Tutor — FastAPI entrypoint.

Exposes two endpoints:
  POST /transform  — run a concept through the LangGraph state machine.
  GET  /health     — liveness probe.

On startup it loads `.env` and warms the fallback cache so the demo path is
instant. Run with:  uvicorn main:app --reload
"""

import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Load .env before importing anything that reads os.getenv at import time.
load_dotenv()

from graph.router import tutor_graph  # noqa: E402
from graph.state import build_initial_state  # noqa: E402
from models.schemas import ContinueRequest, TransformRequest  # noqa: E402
from utils.fallback import get_fallback, is_demo_mode, load_fallbacks  # noqa: E402
from utils.huggingface import close_client, is_configured  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("genius_tutor")

GENERIC_ERROR = "Failed to generate transformation. Please try again."


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm the fallback cache on startup; close the HTTP client on shutdown."""
    load_fallbacks()
    logger.info(
        "Genius Tutor ready — DEMO_MODE=%s, HF configured=%s",
        is_demo_mode(),
        is_configured(),
    )
    if not is_demo_mode() and not is_configured():
        logger.warning(
            "HF_API_KEY is missing or a placeholder — every request will use the fallback cache."
        )
    yield
    await close_client()
    logger.info("Genius Tutor shut down.")


app = FastAPI(
    title="Genius Tutor API",
    description="Transforms a complex concept into ELI5, mind map, Socratic dialogue, or rap battle.",
    version="1.0.0",
    lifespan=lifespan,
)

# Wide-open CORS: this is a hackathon/dev backend served to a separate SPA origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    """Liveness probe."""
    return {"status": "ok"}


@app.post("/transform")
async def transform(request: TransformRequest) -> JSONResponse:
    """
    Transform `request.text` into the learning format named by `request.mode`.

    The graph nodes already swallow their own failures and substitute cached
    data, so this handler only needs to guard against the graph itself blowing
    up — in which case it returns the cached payload directly, and only emits
    the error envelope if even that is unavailable.
    """
    state = build_initial_state(
        request.text, request.mode, user_explanation=request.user_explanation
    )

    try:
        result = await tutor_graph.ainvoke(state)
        final = result.get("final_response")
    except Exception:  # graph-level failure — should not happen, but never 500 the demo
        logger.exception("Graph execution failed for mode=%s", request.mode)
        final = None

    if not final or not final.get("data"):
        data = get_fallback(request.mode, request.text)
        if not data:
            return JSONResponse(
                status_code=200,
                content={"error": GENERIC_ERROR, "fallback_used": True},
            )
        final = {"mode": request.mode, "data": data, "fallback_used": True}

    if final.get("fallback_used"):
        logger.info("mode=%s served from fallback cache", request.mode)

    return JSONResponse(status_code=200, content=final)


@app.post("/transform/continue")
async def transform_continue(request: ContinueRequest) -> JSONResponse:
    """
    Extend an in-progress Socratic dialogue with a few more exchanges.

    The body carries the concept and every turn so far; a non-empty
    `existing_dialogue` is what routes the graph to `socratic_continue_node`.
    The response is the same envelope as /transform, with `data.dialogue`
    holding the *full* conversation (existing turns plus the new ones), so the
    client can replace its state wholesale.

    Like /transform this never fails the caller: if the model or the parser
    falls over, the dialogue comes back unchanged with `fallback_used: true`.
    """
    existing = [turn.model_dump() for turn in request.existing_dialogue]
    state = build_initial_state(request.concept, "socratic", existing_dialogue=existing)

    try:
        result = await tutor_graph.ainvoke(state)
        final = result.get("final_response")
    except Exception:  # graph-level failure — should not happen
        logger.exception("Graph execution failed while continuing a dialogue")
        final = None

    if not final or not final.get("data"):
        # Hand back what the client already had rather than dropping the thread.
        final = {
            "mode": "socratic",
            "data": {"dialogue": existing},
            "fallback_used": True,
        }

    if final.get("fallback_used"):
        logger.info("mode=socratic continuation could not be generated")

    return JSONResponse(status_code=200, content=final)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
