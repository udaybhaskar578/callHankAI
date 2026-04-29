# Module 2: Database Schema and Seed Data

## Overview

The callHankAI system uses PostgreSQL with two core tables:
- **handymen**: Service providers (plumbers, electricians, etc.)
- **jobs**: Dispatch requests with fallback candidate chains

## Tables

### handymen

Stores available service providers and their details.

| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | Unique identifier |
| `name` | TEXT NOT NULL | Service provider name |
| `phone` | TEXT NOT NULL | Phone number (can be demo placeholder) |
| `trade` | TEXT NOT NULL | Service category (e.g., "plumber", "electrician") |
| `city` | TEXT NOT NULL | Service area city |
| `is_available` | BOOLEAN DEFAULT true | Availability status |
| `rating` | NUMERIC(2,1) | Star rating (e.g., 4.9) |
| `review_count` | INT | Number of reviews |

### jobs

Tracks dispatch requests with a ranked fallback chain. The `candidate_ids` array holds handyman IDs in preference order, and `current_index` tracks which candidate is currently being contacted.

| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | Unique job identifier |
| `customer_phone` | TEXT | Caller's phone number |
| `customer_call_id` | TEXT | Call tracking ID |
| `raw_transcript` | TEXT | Full call transcript |
| `trade` | TEXT | Required service category |
| `city` | TEXT | Service location city |
| `description` | TEXT | User's job description |
| `briefing` | TEXT | AI-generated briefing for handyman |
| `candidate_ids` | INT[] | Ranked array of handyman IDs to try |
| `current_index` | INT DEFAULT 0 | Current position in fallback chain |
| `status` | TEXT DEFAULT 'searching' | Job status (searching, assigned, completed, etc.) |
| `created_at` | TIMESTAMP DEFAULT now() | Job creation timestamp |

## Seed Data

Four demo handymen are seeded into the database:

| Name | Phone | Trade | City | Available | Rating | Reviews | Notes |
|------|-------|-------|------|-----------|--------|---------|-------|
| Sarah | +15555550100 | plumber | SF | Yes | 4.9 | 89 | Highest rated; unroutable demo number demonstrates fallback chain |
| Mike | MIKE_REAL_NUMBER | plumber | SF | Yes | 4.8 | 127 | Placeholder—replace with actual teammate phone before testing |
| Tom | +15555550102 | plumber | SF | No | 4.7 | 200 | Unavailable (is_available = false) |
| Raj | +15555550103 | electrician | SF | Yes | 4.7 | 95 | Available electrician for variety |

### Demo Scenario

When a dispatch request is made, the system:
1. Extracts trade and city from the call transcript
2. Queries handymen matching that trade/city, ranked by rating
3. Populates `candidate_ids` with the ranked list (e.g., [1, 2, 4] for plumbers)
4. Starts with `current_index = 0` (Sarah)
5. Sarah's call fails (unroutable number), triggers fallback
6. `current_index` increments to 1 → Mike is called next (use his real number)
7. Process continues until a handyman accepts or candidates are exhausted

## Setup

### Create Database & Schema

```bash
createdb callhankai
psql callhankai -f sql/schema.sql
psql callhankai -f sql/seed.sql
```

If `createdb callhankai` fails because the database already exists, just run the `psql` commands.

### Re-seed Demo Data

To reset handymen to the demo state (useful during development/testing):

```bash
psql callhankai -f sql/seed.sql
```

This truncates the handymen table and re-inserts the four demo profiles.

### Verify Data

```bash
psql callhankai -c "SELECT name, trade, is_available, rating FROM handymen ORDER BY rating DESC;"
```

Expected output (4 rows):
```
 name  |    trade    | is_available | rating 
-------+-------------+--------------+--------
 Sarah | plumber     | t            |    4.9
 Mike  | plumber     | t            |    4.8
 Tom   | plumber     | f            |    4.7
 Raj   | electrician | t            |    4.7
(4 rows)
```

## Notes

- **MIKE_REAL_NUMBER** is kept as a literal placeholder in seed.sql. The developer must replace it with the actual phone number of the handyman contact before running calls.
- Demo phone numbers (+15555550100, +15555550102, +15555550103) are intentionally non-routable to test error handling.
- The jobs table is intentionally empty after seeding—it populates at runtime as calls come in.
