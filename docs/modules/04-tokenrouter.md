# Module 4: TokenRouter Client

## Overview

`app/tokenrouter_client.py` wraps the TokenRouter SDK to provide two AI-powered helpers used by the dispatch pipeline: intent extraction from raw call transcripts, and briefing generation for outbound handyman calls.

---

## `extract_intent`

**What it does:** Takes a raw call transcript string and returns a structured dict with three keys:
- `trade` — one of `plumber`, `electrician`, or `hvac`
- `city` — the customer's city
- `description` — a summary of the problem

**Why `auto:quality`:** Intent extraction is the most semantically demanding call. Misclassifying the trade (e.g., routing an electrical job to a plumber) directly harms the user experience. The `auto:quality` routing hint tells TokenRouter to prefer higher-accuracy models over speed when the underlying models differ in capability.

---

## `generate_briefing`

**What it does:** Takes a resolved `trade`, `city`, and `description` and returns a single concise sentence briefing the handyman about the incoming job. This text is read aloud during the outbound call.

**Why `auto:speed`:** By the time briefing generation runs, the intent is already resolved and validated. The output is a short, low-stakes sentence. Latency matters more here since the caller is waiting on hold. The `auto:speed` routing hint lets TokenRouter pick a faster (often cheaper) model without sacrificing meaningful quality for this simpler task.

---

## Two-Fallback Strategy

The client is designed to degrade gracefully through two layers:

### Layer 1 — Code Fence Stripping

Some models wrap JSON output in markdown code fences (` ```json ... ``` `). The client strips these before attempting `json.loads()` using Python's `str.removeprefix` / `str.removesuffix` methods. This handles inconsistent model behavior across TokenRouter's underlying providers.

### Layer 2 — Keyword Matching (`_keyword_fallback`)

If either the API call fails (network error, auth failure, timeout) or the response cannot be parsed as valid JSON, the client falls back to `_keyword_fallback`. This function scans the transcript for domain keywords:

| Keywords | Resolved trade |
|---|---|
| plumb, leak, pipe, drain, sink, toilet | `plumber` |
| electric, outlet, wiring, breaker, circuit | `electrician` |
| hvac, heat, ac , furnace, cooling | `hvac` |
| (no match) | `plumber` (safe default) |

This ensures the dispatch pipeline always returns a usable intent even when AI is unavailable.

---

## Sponsor Story: Two TokenRouter Calls Per Dispatch

Every inbound call triggers exactly two TokenRouter API calls:

1. **`extract_intent`** — called on the raw transcript using `auto:quality`. This is the high-stakes routing decision that determines which trade pool to search.
2. **`generate_briefing`** — called once a candidate handyman is found, using `auto:speed`. This produces the spoken briefing for the outbound call.

The two calls have intentionally different routing trade-offs: the first prioritizes accuracy over cost and latency, the second prioritizes low latency over marginal quality gains. This demonstrates TokenRouter's value proposition — the same client can express different optimization preferences per request without changing the underlying model configuration in code.
