# Module 6: FastAPI API Endpoints

## Overview

`app/main.py` exposes two HTTP endpoints that Retell calls via function-call hooks during a live phone session. Both are `POST` routes returning JSON.

---

## POST /dispatch

Called by Retell Agent 1 when the caller has finished describing their problem. Orchestrates the full intake flow and returns the first handyman to call.

### Step-by-step flow

1. **Extract intent** — calls `tokenrouter_client.extract_intent(transcript)` with the raw call transcript. Returns a dict with `trade`, `city`, and `description`.
2. **Generate briefing** — calls `tokenrouter_client.generate_briefing(trade, city, description)` to produce a short natural-language summary the handyman hears when they answer.
3. **Rank candidates** — calls `db.get_candidates(trade, city)` which queries the database for available handymen matching the trade and city, ordered by ranking score.
4. **404 guard** — if `get_candidates` returns an empty list, raises `HTTPException(404, "no_candidates")`. No job is created.
5. **Create job** — calls `db.create_job(...)` with all intake data plus the full list of `candidate_ids`. The job record stores the ranked list so `/next-candidate` can walk through it.
6. **Return top candidate** — responds with `job_id`, `handyman_name`, `handyman_phone`, and `briefing` for the first (highest-ranked) candidate.

### Request body (`DispatchRequest`)

| Field | Type | Description |
|---|---|---|
| `transcript` | `str` | Full transcript of the caller's problem description |
| `customer_call_id` | `str` | Retell call ID for the inbound session |
| `customer_phone` | `str` | Caller's E.164 phone number |

### Response body (`DispatchResponse`)

| Field | Type | Description |
|---|---|---|
| `job_id` | `int` | ID of the created job record |
| `handyman_name` | `str` | Display name of the top-ranked handyman |
| `handyman_phone` | `str` | E.164 phone number to dial |
| `briefing` | `str` | Short briefing the handyman hears on answer |

### 404 case

When `db.get_candidates(trade, city)` returns an empty list, the endpoint raises HTTP 404 with `detail: "no_candidates"`. Retell's Agent 1 should detect this and tell the caller no one is currently available in their area for that trade.

---

## POST /next-candidate

Called by Retell Agent 1 when a handyman call attempt fails (no answer, busy, declined). Advances the job's candidate pointer and returns the next handyman to try.

### Step-by-step flow

1. **Advance pointer** — calls `db.advance_candidate(job_id)` which increments the candidate index on the job and returns the next handyman dict, or `None` if the list is exhausted.
2. **Exhausted case** — if `advance_candidate` returns `None`, responds with `{ "exhausted": true }`. Retell knows to tell the caller no more handymen are available.
3. **Return next candidate** — fetches the job briefing via `db.get_job_briefing(job_id)` and responds with `handyman_name`, `handyman_phone`, and `briefing` for the next handyman.

### Request body (`NextCandidateRequest`)

| Field | Type | Description |
|---|---|---|
| `job_id` | `int` | Job ID returned by `/dispatch` |

### Response body (`NextCandidateResponse`)

All fields are optional; either `exhausted: true` is set or the handyman fields are populated.

| Field | Type | Description |
|---|---|---|
| `handyman_phone` | `str \| null` | Next handyman's E.164 phone number |
| `handyman_name` | `str \| null` | Next handyman's display name |
| `briefing` | `str \| null` | Same briefing text from job creation |
| `exhausted` | `bool \| null` | `true` when no more candidates remain |

---

## How Retell uses these endpoints

Retell's Agent 1 is configured with two function-call tools that map to these endpoints:

- **`dispatch_job`** — triggered at the end of the intake conversation. Agent 1 passes the call transcript and customer details. On success, Retell's outbound dialer uses the returned `handyman_phone` to place the first call.
- **`next_candidate`** — triggered when the handyman call attempt ends without acceptance. Agent 1 passes the `job_id` from the earlier dispatch. If `exhausted` is true, Agent 1 reads a "no availability" message to the caller.

This design keeps the routing logic entirely in Python and out of Retell's LLM prompt, making it easy to adjust ranking and fallback behavior without touching the voice agent configuration.
