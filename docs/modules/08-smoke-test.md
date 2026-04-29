# Module 8: Integration Smoke Test

## Overview

The smoke test script (`scripts/test_dispatch.sh`) is a curl-based integration test for the callHankAI dispatcher API. It verifies end-to-end functionality of the live system by making real HTTP requests to the `/dispatch` and `/next-candidate` endpoints and validating the responses.

## When to Use

Use this script **after** the server is fully running with real credentials and a seeded database. It is:
- **Not** part of the automated test suite (which uses pytest with mocks)
- Designed for **manual verification** before demos or deployments
- A way to validate TokenRouter integration and database queries work correctly
- A reference for how to call the API endpoints

## Prerequisites

Before running the smoke test, ensure:

1. **Server running:** Start the uvicorn development server
   ```bash
   uvicorn app.main:app --reload
   ```

2. **Environment configured:** A valid `.env` file with a real `TOKENROUTER_API_KEY`
   ```
   TOKENROUTER_API_KEY=your_real_api_key_here
   DATABASE_URL=postgresql://user:password@localhost:5432/callhankai
   ```

3. **Database seeded:** The database must be initialized with test data
   ```bash
   psql callhankai -f sql/seed.sql
   ```

4. **Port accessible:** By default, the script targets `http://localhost:8000`. Ensure the server is listening on this address.

## Running the Script

### Local Testing

```bash
bash scripts/test_dispatch.sh
```

### Remote Testing (ngrok)

If testing against a remote deployment via ngrok:

```bash
BASE_URL=https://your-ngrok-url.ngrok-free.app bash scripts/test_dispatch.sh
```

Alternatively, update `.env` with:
```
BASE_URL=https://your-ngrok-url.ngrok-free.app
```

Then run:
```bash
bash scripts/test_dispatch.sh
```

## Expected Output

### POST /dispatch

The first request dispatches a plumbing job in San Francisco. Expected response:

```json
{
  "job_id": "job_12345abc...",
  "service_type": "plumbing",
  "location": "San Francisco, CA",
  "top_candidate": {
    "technician_id": 1,
    "name": "Sarah",
    "rating": 4.9,
    "service_type": "plumbing",
    "phone_number": "+14155551234"
  },
  "briefing": "Customer has a leaking kitchen sink under the cabinet with water on the floor in San Francisco."
}
```

The top-rated plumber in the seeded data is **Sarah** (rating 4.9).

### POST /next-candidate

The second request retrieves the next available candidate for the same job. Expected response:

```json
{
  "job_id": "job_12345abc...",
  "next_candidate": {
    "technician_id": 2,
    "name": "Mike",
    "rating": 4.7,
    "service_type": "plumbing",
    "phone_number": "+14155555678"
  },
  "briefing": "Customer has a leaking kitchen sink under the cabinet with water on the floor in San Francisco.",
  "exhausted": null
}
```

The next candidate is **Mike** (rating 4.7), and `exhausted` is `null` indicating more candidates are available.

## Important: MIKE_REAL_NUMBER Reminder

Before conducting the full demo or production deployment:

1. **Open** `sql/seed.sql`
2. **Find** Mike's technician record (technician_id = 2)
3. **Replace** the placeholder phone number with a **real phone number** of a teammate or test account that can receive calls
4. **Re-seed** the database:
   ```bash
   psql callhankai -f sql/seed.sql
   ```

This ensures the dispatcher can actually call Mike during the demo. Without a real number, the TokenRouter call will fail.

## Script Details

- **Language:** Bash with curl
- **Error Handling:** Uses `set -e` to exit on first error
- **JSON Parsing:** Uses Python's `json.tool` for pretty-printing; extracts job_id with `json` module
- **Parameters:** Reads `BASE_URL` environment variable (defaults to `http://localhost:8000`)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `curl: (7) Failed to connect` | Server not running. Start with `uvicorn app.main:app --reload` |
| `curl: (60) SSL certificate problem` | ngrok issue. Ensure BASE_URL is correct and certificate is valid |
| `json.JSONDecodeError` | Server returned non-JSON. Check server logs for 500 errors |
| `Unauthorized` (401) | Missing or invalid `TOKENROUTER_API_KEY` in `.env` |
| `No technicians found` | Database not seeded. Run `psql callhankai -f sql/seed.sql` |
| `phone_number` is None | Mike's placeholder number not updated. Update `sql/seed.sql` and re-seed |
