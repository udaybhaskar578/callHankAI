import os
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from typing import Optional


@contextmanager
def get_conn():
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_candidates(trade: str, city: str) -> list[dict]:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, name, phone FROM handymen "
                "WHERE trade=%s AND city=%s AND is_available=true "
                "ORDER BY rating DESC",
                (trade, city),
            )
            return [dict(r) for r in cur.fetchall()]


def create_job(
    customer_phone: str,
    customer_call_id: str,
    raw_transcript: str,
    trade: str,
    city: str,
    description: str,
    briefing: str,
    candidate_ids: list[int],
) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO jobs "
                "(customer_phone, customer_call_id, raw_transcript, trade, city, "
                " description, briefing, candidate_ids, current_index, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 0, 'searching') RETURNING id",
                (customer_phone, customer_call_id, raw_transcript,
                 trade, city, description, briefing, candidate_ids),
            )
            return cur.fetchone()[0]


def advance_candidate(job_id: int) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "UPDATE jobs SET current_index = current_index + 1 "
                "WHERE id=%s RETURNING current_index, candidate_ids",
                (job_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            idx = row["current_index"]
            candidate_ids = row["candidate_ids"]
            if idx >= len(candidate_ids):
                return None
            cur.execute(
                "SELECT id, name, phone FROM handymen WHERE id=%s",
                (candidate_ids[idx],),
            )
            h = cur.fetchone()
            return dict(h) if h else None


def get_job_briefing(job_id: int) -> str:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT briefing FROM jobs WHERE id=%s", (job_id,))
            row = cur.fetchone()
            return row["briefing"] if row else ""
