#1. Main thing to understand here is 'state', in langchain we are managing by ourselve but if you notice here, langgraph manages that state(context)
import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from guardrails import GuardrailError
from pipeline import run_research_pipeline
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


@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/research")
def research(req: ResearchRequest):
    try:
        return run_research_pipeline(req.topic)
    except GuardrailError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        # provider errors can embed keys or request URLs, so only the log gets the details
        logger.exception("Research pipeline failed for topic %r", req.topic)
        raise HTTPException(status_code=502, detail="Research pipeline failed. Please try again.")





