# callHankAI

A voice-routed handyman dispatch service. Customers call a Retell-hosted phone number, an AI agent collects their service request (trade and location), the backend finds the best available handyman, and they're connected via Retell's Agentic Warm Transfer—no human dispatcher needed.

## Architecture Flow

1. **Inbound call** — Customer calls Retell phone number
2. **Customer agent** — Retell AI collects service request (trade, location, description) via natural conversation
3. **Dispatch webhook** — Retell sends transcript to FastAPI `/dispatch` endpoint
4. **Intent extraction** — TokenRouter (`auto:quality` model) extracts structured {trade, city, description} from transcript
5. **Briefing generation** — TokenRouter (`auto:speed` model) generates concise handyman briefing
6. **Ranking & matching** — Backend queries PostgreSQL, ranks available handymen by trade, city, and rating
7. **Handyman agent** — Retell AI calls top candidate, plays briefing, waits for acceptance (press 1)
8. **Warm transfer** — Retell bridges accepted handyman with waiting customer via `/next-candidate` webhook
9. **Fallback loop** — If handyman declines or doesn't answer, system retries with next ranked candidate

## Tech Stack

- **Retell** — inbound phone number + AI voice agents (customer-facing and handyman briefing)
- **TokenRouter** — `auto:quality` for intent extraction, `auto:speed` for briefing generation
- **FastAPI (Python)** — backend at `/dispatch` and `/next-candidate` endpoints
- **PostgreSQL** — `handymen` and `jobs` tables
- **ngrok** — expose local FastAPI to Retell webhooks

## Prerequisites

- Python 3.11+
- PostgreSQL 12+
- ngrok (free tier)
- pip

## Setup

### 1. Clone and Install Dependencies

```bash
cd callHankAI
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in each value:

```bash
cp .env.example .env
```

Edit `.env` with the following:

```bash
RETELL_API_KEY=<your-api-key>                          # From app.retellai.com
RETELL_AGENT_ID_CUSTOMER=<agent-id>                   # Customer inbound agent ID
RETELL_AGENT_ID_HANDYMAN=<agent-id>                   # Handyman briefing agent ID
TOKENROUTER_API_KEY=<your-api-key>                     # From tokenrouter.io
DATABASE_URL=postgresql://localhost:5432/callhankai    # PostgreSQL connection
BASE_URL=https://abc123.ngrok-free.app                 # ngrok HTTPS URL (set after starting ngrok)
```

### 3. Set Up Database

Create the database, schema, and seed data:

```bash
createdb callhankai
psql callhankai -f sql/schema.sql
psql callhankai -f sql/seed.sql
```

**Important:** Edit `sql/seed.sql` and replace `'MIKE_REAL_NUMBER'` with the demo handyman's real phone number before running seed.

## Running Locally

### Terminal 1: Start FastAPI Server

```bash
uvicorn app.main:app --reload
```

The server runs on `http://localhost:8000`.

### Terminal 2: Expose with ngrok

```bash
ngrok http 8000
```

Copy the HTTPS URL (e.g. `https://abc123.ngrok-free.app`) and paste it into the `BASE_URL` environment variable in `.env`.

## Testing

### Unit Tests (No Real API Keys)

All unit tests use mocked API calls and database fixtures:

```bash
pytest -v
```

### Smoke Test (Live Server)

This test hits the live FastAPI server with real TokenRouter and database calls. Requires `TOKENROUTER_API_KEY` and `DATABASE_URL` to be set:

```bash
bash scripts/test_dispatch.sh
```

## Database Schema

### `handymen` Table

| Column | Type | Description |
|---|---|---|
| `id` | SERIAL | Primary key |
| `name` | TEXT | Handyman name |
| `phone` | TEXT | Phone number for outbound calls |
| `trade` | TEXT | Service type: `plumber`, `electrician`, `hvac` |
| `city` | TEXT | Service city |
| `is_available` | BOOLEAN | Availability flag (default: true) |
| `rating` | NUMERIC(2,1) | Star rating (0.0–5.0) |
| `review_count` | INT | Number of reviews |

### `jobs` Table

| Column | Type | Description |
|---|---|---|
| `id` | SERIAL | Primary key |
| `customer_phone` | TEXT | Customer's phone number |
| `customer_call_id` | TEXT | Retell call ID for bridging |
| `raw_transcript` | TEXT | Raw transcript from customer agent |
| `trade` | TEXT | Extracted trade (from TokenRouter) |
| `city` | TEXT | Extracted city (from TokenRouter) |
| `description` | TEXT | Extracted description (from TokenRouter) |
| `briefing` | TEXT | Generated briefing (from TokenRouter) |
| `candidate_ids` | INT[] | Ranked list of handyman IDs |
| `current_index` | INT | Current position in candidate list |
| `status` | TEXT | Job status: `searching`, `connected`, `failed` |
| `created_at` | TIMESTAMP | Creation timestamp |

## API Endpoints

### `POST /dispatch`

Webhook from Retell when customer call ends. Extracts intent, generates briefing, ranks handymen, and initiates first handyman call.

**Request body:**
```json
{
  "customer_phone": "+1234567890",
  "customer_call_id": "call_abc123",
  "raw_transcript": "Hi, I need a plumber in San Francisco. My sink is leaking."
}
```

**Response:**
```json
{
  "job_id": 42,
  "trade": "plumber",
  "city": "san francisco",
  "briefing": "Customer has a leaking sink...",
  "status": "dispatching"
}
```

### `POST /next-candidate`

Webhook from Retell when handyman accepts/declines. If accepted, bridges to customer. If declined, tries next candidate.

**Request body:**
```json
{
  "job_id": 42,
  "accepted": false,
  "agent_id": "agent_xyz"
}
```

**Response:**
```json
{
  "status": "trying_next",
  "next_handyman_name": "Mike"
}
```

## Seed Data

The seed includes four handymen for testing:

| Name | Trade | City | Status | Rating | Phone |
|---|---|---|---|---|---|
| Sarah | plumber | SF | available | 4.9⭐ | `+15555550100` (fake, unroutable) |
| Mike | plumber | SF | available | 4.8⭐ | `MIKE_REAL_NUMBER` (replace with demo handyman) |
| Tom | plumber | SF | unavailable | 4.7⭐ | `+15555550102` (fake) |
| Raj | electrician | SF | available | 4.7⭐ | `+15555550103` (fake) |

The system demonstrates fallback: Sarah (top-rated) is called first and her unroutable number fails fast, then Mike (next best) receives the handyman briefing.

## Project Structure

```
callHankAI/
├── app/
│   ├── __init__.py
│   └── main.py                  # FastAPI app: /dispatch, /next-candidate
├── sql/
│   ├── schema.sql               # Database schema
│   └── seed.sql                 # Test data
├── tests/
│   ├── conftest.py              # Test fixtures
│   ├── test_dispatch.py         # /dispatch endpoint tests
│   └── test_next_candidate.py   # /next-candidate endpoint tests
├── scripts/
│   └── test_dispatch.sh         # Curl smoke test
├── .env.example                 # Environment template
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## Notes

This is a hackathon prototype. The focus is on end-to-end voice routing with minimal overhead—no sophisticated load balancing, no database replication, no call analytics.

The demo relies on fallback: Sarah's unroutable number intentionally fails after ~2 seconds, triggering the next candidate (Mike). This shows the system handles real-world handyman unavailability gracefully.
