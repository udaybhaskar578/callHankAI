from app.models import DispatchRequest, DispatchResponse, NextCandidateRequest, NextCandidateResponse

def test_dispatch_request_parses():
    req = DispatchRequest(
        transcript="sink is leaking",
        customer_call_id="call_abc",
        customer_phone="+14155550199",
    )
    assert req.transcript == "sink is leaking"

def test_dispatch_response_parses():
    resp = DispatchResponse(
        job_id=1,
        handyman_phone="+14155550101",
        handyman_name="Mike",
        briefing="Leaky sink in SF.",
    )
    assert resp.job_id == 1

def test_next_candidate_response_exhausted():
    resp = NextCandidateResponse(exhausted=True)
    assert resp.exhausted is True
    assert resp.handyman_phone is None

def test_next_candidate_response_with_handyman():
    resp = NextCandidateResponse(
        handyman_phone="+14155550101",
        handyman_name="Mike",
        briefing="Leak in SF.",
    )
    assert resp.exhausted is None
    assert resp.handyman_name == "Mike"
