from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from app import db
from app import tokenrouter_client
from app.models import (
    DispatchRequest, DispatchResponse,
    NextCandidateRequest, NextCandidateResponse,
)

app = FastAPI()


@app.post("/dispatch", response_model=DispatchResponse)
def dispatch(req: DispatchRequest):
    intent = tokenrouter_client.extract_intent(req.transcript)
    trade = intent.get("trade", "plumber")
    city = intent.get("city", "SF")
    description = intent.get("description", req.transcript[:200])

    briefing = tokenrouter_client.generate_briefing(trade, city, description)

    candidates = db.get_candidates(trade, city)
    if not candidates:
        raise HTTPException(status_code=404, detail="no_candidates")

    candidate_ids = [c["id"] for c in candidates]
    job_id = db.create_job(
        customer_phone=req.customer_phone,
        customer_call_id=req.customer_call_id,
        raw_transcript=req.transcript,
        trade=trade,
        city=city,
        description=description,
        briefing=briefing,
        candidate_ids=candidate_ids,
    )

    top = candidates[0]
    return DispatchResponse(
        job_id=job_id,
        handyman_phone=top["phone"],
        handyman_name=top["name"],
        briefing=briefing,
    )


@app.post("/next-candidate", response_model=NextCandidateResponse)
def next_candidate(req: NextCandidateRequest):
    handyman = db.advance_candidate(req.job_id)
    if handyman is None:
        return NextCandidateResponse(exhausted=True)
    briefing = db.get_job_briefing(req.job_id)
    return NextCandidateResponse(
        handyman_phone=handyman["phone"],
        handyman_name=handyman["name"],
        briefing=briefing,
    )
