from unittest.mock import MagicMock, patch
from app.tokenrouter_client import extract_intent, generate_briefing, _keyword_fallback


def make_response(text: str) -> MagicMock:
    r = MagicMock()
    r.output_text = text
    return r


def test_extract_intent_parses_clean_json():
    with patch("app.tokenrouter_client.tr_client") as mock_client:
        mock_client.responses.create.return_value = make_response(
            '{"trade": "plumber", "city": "SF", "description": "leaky sink"}'
        )
        result = extract_intent("my sink is leaking in SF")
    assert result == {"trade": "plumber", "city": "SF", "description": "leaky sink"}


def test_extract_intent_strips_code_fences():
    with patch("app.tokenrouter_client.tr_client") as mock_client:
        mock_client.responses.create.return_value = make_response(
            '```json\n{"trade": "electrician", "city": "SF", "description": "outlet"}\n```'
        )
        result = extract_intent("my outlet is broken")
    assert result["trade"] == "electrician"


def test_extract_intent_falls_back_on_api_error():
    with patch("app.tokenrouter_client.tr_client") as mock_client:
        mock_client.responses.create.side_effect = Exception("network error")
        result = extract_intent("my pipe is leaking in SF")
    assert result["trade"] == "plumber"
    assert result["city"] == "SF"


def test_extract_intent_falls_back_on_bad_json():
    with patch("app.tokenrouter_client.tr_client") as mock_client:
        mock_client.responses.create.return_value = make_response("not valid json")
        result = extract_intent("my outlet sparks constantly")
    assert result["trade"] == "electrician"


def test_keyword_fallback_plumber():
    assert _keyword_fallback("my pipe is leaking badly")["trade"] == "plumber"
    assert _keyword_fallback("sink is draining slow")["trade"] == "plumber"
    assert _keyword_fallback("toilet keeps running")["trade"] == "plumber"


def test_keyword_fallback_electrician():
    assert _keyword_fallback("outlet stopped working")["trade"] == "electrician"
    assert _keyword_fallback("wiring issue in kitchen")["trade"] == "electrician"
    assert _keyword_fallback("breaker keeps tripping")["trade"] == "electrician"


def test_keyword_fallback_hvac():
    assert _keyword_fallback("furnace not turning on")["trade"] == "hvac"
    assert _keyword_fallback("cooling system broken")["trade"] == "hvac"


def test_keyword_fallback_defaults_to_plumber():
    assert _keyword_fallback("i need some help around the house")["trade"] == "plumber"


def test_generate_briefing_returns_text():
    with patch("app.tokenrouter_client.tr_client") as mock_client:
        mock_client.responses.create.return_value = make_response(
            "Leaky kitchen sink in SF needs urgent repair."
        )
        result = generate_briefing("plumber", "SF", "leaky kitchen sink")
    assert result == "Leaky kitchen sink in SF needs urgent repair."


def test_generate_briefing_falls_back_on_error():
    with patch("app.tokenrouter_client.tr_client") as mock_client:
        mock_client.responses.create.side_effect = Exception("timeout")
        result = generate_briefing("plumber", "SF", "leaky pipe under the sink")
    assert result == "plumber job in SF: leaky pipe under the sink"
