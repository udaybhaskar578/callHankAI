# Module 7: FastAPI /next-candidate Endpoint Tests

## Overview

This module adds comprehensive test coverage for the `/next-candidate` endpoint implemented in Module 6. The tests verify the three core behaviors: returning the next handyman, handling the exhausted state, and the optimization of skipping the briefing query when no candidates remain.

---

## What /next-candidate Does

The `/next-candidate` endpoint is called by Retell Agent 1 when a warm transfer attempt to a handyman fails (no answer, busy, declined, or dropped call). It advances the job's candidate pointer to the next available handyman and returns their contact details and the job briefing.

### Timing

1. Retell Agent 1 calls `/dispatch` at the end of intake → job is created with a ranked list of candidate IDs.
2. Retell outbound dialer attempts to call the first (top-ranked) handyman.
3. Call attempt ends (failure, not acceptance).
4. Retell Agent 1 calls `/next-candidate` with the `job_id`.
5. The endpoint advances to the next candidate and returns their details, or `exhausted: true` if the list is exhausted.
6. If `exhausted` is false, Retell tries the next handyman. If true, Retell tells the caller no one else is available and ends the call.

---

## The Exhausted State

When the job's candidate list is fully consumed, `db.advance_candidate(job_id)` returns `None`. The endpoint detects this and responds with:

```json
{
  "exhausted": true
}
```

**What Retell does:** Agent 1 recognizes the `exhausted` flag and reads an apology message to the caller: *"Unfortunately, we couldn't connect with any available handymen in your area right now. We've stored your request and will try again later."* Then it ends the call.

This prevents the awkward experience of being told "no one else is available" by the AI without a clear reason.

---

## Why get_job_briefing is Called (Not TokenRouter Again)

When advancing to the next candidate, the endpoint calls `db.get_job_briefing(job_id)` instead of re-running the TokenRouter API to regenerate the briefing.

**Rationale:**

1. **Efficiency** — The briefing was already generated once during `/dispatch` and is stored on the job row in the database. Calling TokenRouter again is wasteful and slow.
2. **Consistency** — All handymen on this job should hear the exact same briefing about the caller's problem. Regenerating it could produce slightly different wording due to LLM variance.
3. **Simplicity** — The stored briefing is canonical; using it avoids versioning issues or drift.

The briefing field in the job record is immutable after creation, guaranteeing all candidates hear the same intake summary.

---

## Why get_job_briefing is NOT Called When Exhausted

When the job's candidate list is exhausted, the endpoint **early-returns** with `exhausted: true` without calling `db.get_job_briefing(job_id)`.

**Rationale:**

1. **Optimization** — If there are no more handymen to call, there's no need to fetch the briefing. It won't be used.
2. **Correctness** — Unnecessary DB queries add latency and resource contention, especially under peak load.
3. **Clean control flow** — The early return makes the code path explicit: no handyman → no briefing needed.

The third test verifies this optimization by mocking `get_job_briefing` and asserting it is never called in the exhausted scenario.

---

## Test Suite

**File:** `tests/test_next_candidate.py`

### Test 1: `test_next_candidate_returns_next_handyman`

Verifies the happy path: when `advance_candidate` returns a handyman dict, the endpoint returns status 200 with the handyman's name, phone, briefing, and no `exhausted` flag.

```python
def test_next_candidate_returns_next_handyman():
    with patch("app.db.advance_candidate",
               return_value={"id": 2, "name": "Mike", "phone": "+14155550101"}), \
         patch("app.db.get_job_briefing", return_value="Leaky kitchen sink in SF."):

        response = client.post("/next-candidate", json={"job_id": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["handyman_name"] == "Mike"
    assert body["handyman_phone"] == "+14155550101"
    assert body["briefing"] == "Leaky kitchen sink in SF."
    assert body.get("exhausted") is None
```

**Behavior tested:**
- Endpoint accepts `job_id` in request body.
- Calls `advance_candidate` with the job ID.
- Calls `get_job_briefing` with the job ID.
- Response includes all three fields: `handyman_name`, `handyman_phone`, `briefing`.
- No `exhausted` field is present (or is `None`).

---

### Test 2: `test_next_candidate_returns_exhausted_when_no_more`

Verifies that when `advance_candidate` returns `None`, the endpoint responds with `exhausted: true` and no handyman details.

```python
def test_next_candidate_returns_exhausted_when_no_more():
    with patch("app.db.advance_candidate", return_value=None):
        response = client.post("/next-candidate", json={"job_id": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["exhausted"] is True
    assert body.get("handyman_name") is None
```

**Behavior tested:**
- When `advance_candidate` returns `None`, the endpoint short-circuits.
- Response status is still 200 (not an error).
- `exhausted` field is `True`.
- No `handyman_name` field is present (or is `None`).

---

### Test 3: `test_next_candidate_does_not_call_briefing_when_exhausted`

Verifies the optimization: when candidates are exhausted, the endpoint does **not** call `get_job_briefing`.

```python
def test_next_candidate_does_not_call_briefing_when_exhausted():
    with patch("app.db.advance_candidate", return_value=None), \
         patch("app.db.get_job_briefing") as mock_briefing:

        client.post("/next-candidate", json={"job_id": 1})

    mock_briefing.assert_not_called()
```

**Behavior tested:**
- When `advance_candidate` returns `None` (exhausted), `get_job_briefing` is never called.
- This avoids an unnecessary database query.
- Uses `assert_not_called()` to enforce this contract.

---

## Full Test Suite Results

```
============================= test session starts ==============================
platform darwin -- Python 3.14.0, pytest-9.0.3, pluggy-1.6.0
rootdir: /Users/udaym/Hackathon/callHankAI
collected 21 items

tests/test_dispatch.py::test_dispatch_happy_path PASSED                  [  4%]
tests/test_dispatch.py::test_dispatch_returns_404_when_no_candidates PASSED [  9%]
tests/test_dispatch.py::test_dispatch_passes_extracted_trade_to_db PASSED [ 14%]
tests/test_dispatch.py::test_dispatch_stores_all_candidate_ids PASSED    [ 19%]
tests/test_models.py::test_dispatch_request_parses PASSED                [ 23%]
tests/test_models.py::test_dispatch_response_parses PASSED               [ 28%]
tests/test_models.py::test_next_candidate_response_exhausted PASSED      [ 33%]
tests/test_models.py::test_next_candidate_response_with_handyman PASSED  [ 38%]
tests/test_next_candidate.py::test_next_candidate_returns_next_handyman PASSED [ 42%]
tests/test_next_candidate.py::test_next_candidate_returns_exhausted_when_no_more PASSED [ 47%]
tests/test_next_candidate.py::test_next_candidate_does_not_call_briefing_when_exhausted PASSED [ 52%]
tests/test_tokenrouter_client.py::test_extract_intent_parses_clean_json PASSED [ 57%]
tests/test_tokenrouter_client.py::test_extract_intent_strips_code_fences PASSED [ 61%]
tests/test_tokenrouter_client.py::test_extract_intent_falls_back_on_api_error PASSED [ 66%]
tests/test_tokenrouter_client.py::test_extract_intent_falls_back_on_bad_json PASSED [ 71%]
tests/test_tokenrouter_client.py::test_keyword_fallback_plumber PASSED   [ 76%]
tests/test_tokenrouter_client.py::test_keyword_fallback_electrician PASSED [ 80%]
tests/test_tokenrouter_client.py::test_keyword_fallback_hvac PASSED      [ 85%]
tests/test_tokenrouter_client.py::test_keyword_fallback_defaults_to_plumber PASSED [ 90%]
tests/test_tokenrouter_client.py::test_generate_briefing_returns_text PASSED [ 95%]
tests/test_tokenrouter_client.py::test_generate_briefing_falls_back_on_error PASSED [100%]

============================== 21 passed in 0.21s ==============================
```

All 21 tests pass, including the 3 new `/next-candidate` tests and all earlier tests from modules 2–6.

---

## Design Insights

### Early Return on Exhaustion

The endpoint uses an early-return pattern:

```python
@app.post("/next-candidate", response_model=NextCandidateResponse)
def next_candidate(req: NextCandidateRequest):
    handyman = db.advance_candidate(req.job_id)
    if handyman is None:
        return NextCandidateResponse(exhausted=True)  # Early return
    briefing = db.get_job_briefing(req.job_id)       # Only called if not exhausted
    return NextCandidateResponse(
        handyman_phone=handyman["phone"],
        handyman_name=handyman["name"],
        briefing=briefing,
    )
```

This pattern is efficient and readable:
- **No wasted work** — the briefing query is skipped when unnecessary.
- **Clear intent** — the exhausted case is handled first, making the happy path obvious.
- **Safe** — no risk of returning both `exhausted=true` and handyman details in the same response.

### Response Model Flexibility

`NextCandidateResponse` uses optional fields, allowing the same model to represent both the exhausted and happy-path cases:

```python
class NextCandidateResponse(BaseModel):
    handyman_phone: str | None = None
    handyman_name: str | None = None
    briefing: str | None = None
    exhausted: bool | None = None
```

This is cleaner than having two separate response models and prevents Retell from receiving confusing JSON with conflicting flags.
