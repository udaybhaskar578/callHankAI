import os
import json
from tokenrouter import Tokenrouter

tr_client = Tokenrouter(api_key=os.getenv("TOKENROUTER_API_KEY", ""))


def extract_intent(transcript: str) -> dict:
    try:
        response = tr_client.responses.create(
            model="auto:quality",
            instructions=(
                "Extract handyman service requests from a call transcript. "
                "Return ONLY valid JSON with keys: trade, city, description. "
                "trade must be one of: plumber, electrician, hvac. "
                "If unclear, use your best inference. No markdown, no commentary."
            ),
            input=f"Transcript:\n{transcript}",
            max_output_tokens=200,
            temperature=0.1,
        )
        raw = (response.output_text if hasattr(response, "output_text")
               else response.output[0].content[0].text).strip()
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(raw)
    except Exception:
        return _keyword_fallback(transcript)


def generate_briefing(trade: str, city: str, description: str) -> str:
    try:
        response = tr_client.responses.create(
            model="auto:speed",
            instructions="You brief handymen about incoming jobs in one concise sentence. No greetings, no filler.",
            input=f"Trade: {trade}\nLocation: {city}\nCustomer description: {description}",
            max_output_tokens=80,
            temperature=0.3,
        )
        return (response.output_text if hasattr(response, "output_text")
                else response.output[0].content[0].text).strip()
    except Exception:
        return f"{trade} job in {city}: {description[:100]}"


def _keyword_fallback(transcript: str) -> dict:
    t = transcript.lower()
    if any(w in t for w in ("plumb", "leak", "pipe", "drain", "sink", "toilet")):
        trade = "plumber"
    elif any(w in t for w in ("electric", "outlet", "wiring", "breaker", "circuit")):
        trade = "electrician"
    elif any(w in t for w in ("hvac", "heat", "ac ", "furnace", "cooling")):
        trade = "hvac"
    else:
        trade = "plumber"
    return {"trade": trade, "city": "SF", "description": transcript[:200]}
