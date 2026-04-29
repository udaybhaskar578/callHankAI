CREATE TABLE IF NOT EXISTS handymen (
  id           SERIAL PRIMARY KEY,
  name         TEXT NOT NULL,
  phone        TEXT NOT NULL,
  trade        TEXT NOT NULL,
  city         TEXT NOT NULL,
  is_available BOOLEAN DEFAULT true,
  rating       NUMERIC(2,1),
  review_count INT
);

CREATE TABLE IF NOT EXISTS jobs (
  id               SERIAL PRIMARY KEY,
  customer_phone   TEXT,
  customer_call_id TEXT,
  raw_transcript   TEXT,
  trade            TEXT,
  city             TEXT,
  description      TEXT,
  briefing         TEXT,
  candidate_ids    INT[],
  current_index    INT DEFAULT 0,
  status           TEXT DEFAULT 'searching',
  created_at       TIMESTAMP DEFAULT now()
);
