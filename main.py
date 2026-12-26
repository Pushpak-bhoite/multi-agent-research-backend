#1. Main thing to understand here is 'state', in langchain we are managing by ourselve but if you notice here, langgraph manages that state(context)
import logging
import os
from uuid import UUID
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from guardrails import GuardrailError
from pipeline import ThreadNotFoundError, resume_research, start_research
load_dotenv()
logger = logging.getLogger(__name__)
app = FastAPI(title="Multi-Agent Research API")
# strip so "a.com, b.com" does not produce an origin with a leading space that never matches
CORS_ORIGIN = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGIN", "").split(",") if o.strip()]
logger.info("CORS allowed origins: %s", CORS_ORIGIN)
# browser blocks the frontend's requests without this
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGIN,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ResearchRequest(BaseModel):
    topic: str


class ReviewRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=2000)


@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/research")
def research(req: ResearchRequest):
    try:
        return start_research(req.topic)
    except GuardrailError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        # provider errors can embed keys or request URLs, so only the log gets the details
        logger.exception("Research pipeline failed for topic %r", req.topic)
        raise HTTPException(status_code=502, detail="Research pipeline failed. Please try again.")

# paused runs live in InMemorySaver, so this only works on the same worker process that started them
@app.post("/api/research/{thread_id}/review")
def review(thread_id: UUID, req: ReviewRequest):
    try:
        return resume_research(str(thread_id), req.answer)
    except ThreadNotFoundError:
        raise HTTPException(status_code=404, detail="This research run is not awaiting review (it may have expired). Start a new one.")
    except Exception:
        logger.exception("Research resume failed for thread %s", thread_id)
        raise HTTPException(status_code=502, detail="Research pipeline failed. Please try again.")





