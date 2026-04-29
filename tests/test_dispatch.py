from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

DISPATCH_BODY = {
    "transcript": "Hi, my kitchen sink is leaking, I'm in San Francisco",
    "customer_call_id": "call_abc123",
    "customer_phone": "+14155550199",
}


def test_dispatch_happy_path():
    with patch("app.tokenrouter_client.extract_intent",
               return_value={"trade": "plumber", "city": "SF", "description": "leaky sink"}), \
         patch("app.tokenrouter_client.generate_briefing",
               return_value="Leaky kitchen sink in SF."), \
         patch("app.db.get_candidates",
               return_value=[{"id": 2, "name": "Mike", "phone": "+14155550101"}]), \
         patch("app.db.create_job", return_value=1):

        response = client.post("/dispatch", json=DISPATCH_BODY)

    assert response.status_code == 200
    body = response.json()
    assert body["job_id"] == 1
    assert body["handyman_name"] == "Mike"
    assert body["handyman_phone"] == "+14155550101"
    assert body["briefing"] == "Leaky kitchen sink in SF."


def test_dispatch_returns_404_when_no_candidates():
    with patch("app.tokenrouter_client.extract_intent",
               return_value={"trade": "hvac", "city": "NYC", "description": "broken ac"}), \
         patch("app.tokenrouter_client.generate_briefing", return_value="HVAC job."), \
         patch("app.db.get_candidates", return_value=[]):

        response = client.post("/dispatch", json=DISPATCH_BODY)

    assert response.status_code == 404


def test_dispatch_passes_extracted_trade_to_db():
    with patch("app.tokenrouter_client.extract_intent",
               return_value={"trade": "electrician", "city": "SF", "description": "broken outlet"}), \
         patch("app.tokenrouter_client.generate_briefing", return_value="Electrical issue."), \
         patch("app.db.get_candidates",
               return_value=[{"id": 4, "name": "Raj", "phone": "+15555550103"}]) as mock_cands, \
         patch("app.db.create_job", return_value=5) as mock_create:

        client.post("/dispatch", json=DISPATCH_BODY)

    mock_cands.assert_called_once_with("electrician", "SF")
    assert mock_create.call_args.kwargs["trade"] == "electrician"
    assert mock_create.call_args.kwargs["candidate_ids"] == [4]


def test_dispatch_stores_all_candidate_ids():
    candidates = [
        {"id": 1, "name": "Sarah", "phone": "+15555550100"},
        {"id": 2, "name": "Mike",  "phone": "+14155550101"},
    ]
    with patch("app.tokenrouter_client.extract_intent",
               return_value={"trade": "plumber", "city": "SF", "description": "leak"}), \
         patch("app.tokenrouter_client.generate_briefing", return_value="Leak in SF."), \
         patch("app.db.get_candidates", return_value=candidates), \
         patch("app.db.create_job", return_value=1) as mock_create:

        client.post("/dispatch", json=DISPATCH_BODY)

    assert mock_create.call_args.kwargs["candidate_ids"] == [1, 2]
