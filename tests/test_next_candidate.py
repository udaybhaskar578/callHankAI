from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)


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


def test_next_candidate_returns_exhausted_when_no_more():
    with patch("app.db.advance_candidate", return_value=None):
        response = client.post("/next-candidate", json={"job_id": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["exhausted"] is True
    assert body.get("handyman_name") is None


def test_next_candidate_does_not_call_briefing_when_exhausted():
    with patch("app.db.advance_candidate", return_value=None), \
         patch("app.db.get_job_briefing") as mock_briefing:

        client.post("/next-candidate", json={"job_id": 1})

    mock_briefing.assert_not_called()
