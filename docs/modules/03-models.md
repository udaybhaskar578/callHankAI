# Module 3: Pydantic Models

## Overview

The callHankAI system uses four Pydantic models to define the API contracts between Retell (the voice AI platform) and the FastAPI backend. These models ensure type safety and validation for request/response payloads.

## Models

### DispatchRequest

**Purpose:** Represents the incoming request from Retell after a customer confirms their service request.

**When Used:** Retell sends this after the call has captured the customer's intent, phone number, and the raw transcript.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `transcript` | str | Full transcript of the customer's request (e.g., "sink is leaking") |
| `customer_call_id` | str | Unique call tracking ID from Retell (e.g., "call_abc") |
| `customer_phone` | str | Customer's phone number in E.164 format (e.g., "+14155550199") |

**Example:**
```python
DispatchRequest(
    transcript="sink is leaking in the kitchen",
    customer_call_id="call_xyz123",
    customer_phone="+14155550199"
)
```

### DispatchResponse

**Purpose:** Represents the FastAPI response sent back to Retell to trigger a warm transfer to the selected handyman.

**When Used:** FastAPI returns this after matching the customer's request to the best available handyman and generating a briefing.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `job_id` | int | Database job ID created for this dispatch request |
| `handyman_phone` | str | Selected handyman's phone number (Retell uses this for warm transfer) |
| `handyman_name` | str | Selected handyman's name (for Retell to announce) |
| `briefing` | str | AI-generated briefing describing the job for the handyman |

**Example:**
```python
DispatchResponse(
    job_id=42,
    handyman_phone="+14155550101",
    handyman_name="Mike",
    briefing="Leaky sink in kitchen, customer is on the line, ready for transfer."
)
```

### NextCandidateRequest

**Purpose:** Represents a request for the next candidate in the fallback chain when a warm transfer fails.

**When Used:** Retell sends this if the warm transfer to the current handyman fails (e.g., no answer, reject).

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `job_id` | int | The job ID returned in the original DispatchResponse |

**Example:**
```python
NextCandidateRequest(job_id=42)
```

### NextCandidateResponse

**Purpose:** Represents either the next handyman candidate or a signal that the candidate list is exhausted.

**When Used:** FastAPI responds to NextCandidateRequest with either the next candidate or `exhausted=True` to end the call.

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `handyman_phone` | Optional[str] | Next handyman's phone (None if exhausted) |
| `handyman_name` | Optional[str] | Next handyman's name (None if exhausted) |
| `briefing` | Optional[str] | Job briefing for next handyman (None if exhausted) |
| `exhausted` | Optional[bool] | True if no more candidates available; None if a candidate is provided |

**Examples:**

With a next candidate:
```python
NextCandidateResponse(
    handyman_phone="+14155550101",
    handyman_name="Mike",
    briefing="Leak in SF."
)
```

Exhausted (no more candidates):
```python
NextCandidateResponse(exhausted=True)
```

## API Flow

1. **Customer calls Retell** → captures intent/transcript
2. **Retell sends DispatchRequest** → FastAPI receives customer intent
3. **FastAPI queries database** → finds best matching handymen
4. **FastAPI sends DispatchResponse** → Retell triggers warm transfer to first candidate
5. **Transfer succeeds OR fails:**
   - **Success:** Call ends, job marked assigned
   - **Failure:** Retell sends NextCandidateRequest
6. **FastAPI sends NextCandidateResponse** → either next candidate or exhausted
7. **Repeat steps 5-6** until a handyman accepts or list is exhausted
8. **If exhausted:** Retell ends call with apology

## Implementation Details

- All models inherit from `pydantic.BaseModel` for automatic validation
- `NextCandidateResponse` uses `Optional` fields to allow partial payloads (e.g., only `exhausted=True`)
- Phone numbers follow E.164 format (international standard with + prefix)
- The `job_id` field links requests/responses to the database job record

## Testing

Four unit tests validate the models:

- `test_dispatch_request_parses`: Verifies DispatchRequest accepts transcript, call_id, phone
- `test_dispatch_response_parses`: Verifies DispatchResponse accepts job_id and handyman details
- `test_next_candidate_response_exhausted`: Verifies NextCandidateResponse with `exhausted=True` only
- `test_next_candidate_response_with_handyman`: Verifies NextCandidateResponse with next candidate details

Run tests:
```bash
venv/bin/python -m pytest tests/test_models.py -v
```
