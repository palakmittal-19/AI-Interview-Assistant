"""
Evaluation Layer — own internal database.
Stores parsed resume results and evaluation outputs, keyed by candidate_id.

This is completely separate from the Resume Parsing module's storage.
The Resume Parsing module is a black box — we call it, receive JSON, store it HERE.

Storage backends:
  - DEV  : Python dict (in-memory, resets on restart)
  - PROD : Replace _store with Redis or PostgreSQL (only this file changes)
"""

from __future__ import annotations
import uuid
import json
from datetime import datetime
from typing import Optional


# ── In-memory store (swap this out for Redis/PostgreSQL in prod) ─────────────
_resume_store: dict[str, dict] = {}
_evaluation_store: dict[str, dict] = {}


# ── Candidate ID generation ───────────────────────────────────────────────────

def generate_candidate_id() -> str:
    """Generates a unique candidate ID. e.g. cand_a1b2c3d4"""
    return f"cand_{uuid.uuid4().hex[:8]}"


# ── Resume storage ────────────────────────────────────────────────────────────

async def save_parsed_resume(candidate_id: str, parsed_data: dict, file_name: str) -> None:
    """
    Saves the parsed resume result from the Resume Parsing module
    against a candidate_id that WE generated.
    The Resume Parsing module knows nothing about this ID.
    """
    _resume_store[candidate_id] = {
        "candidate_id": candidate_id,
        "file_name": file_name,                          # original file name for reference
        "parsed_data": parsed_data,
        "uploaded_at": datetime.utcnow().isoformat(),
    }


async def get_parsed_resume(candidate_id: str) -> Optional[dict]:
    """Returns the parsed resume data for a given candidate_id, or None if not found."""
    record = _resume_store.get(candidate_id)
    return record["parsed_data"] if record else None


async def get_candidate_record(candidate_id: str) -> Optional[dict]:
    """Returns the full candidate record (includes file_name, upload time, etc.)"""
    return _resume_store.get(candidate_id)


async def list_all_candidates() -> list[dict]:
    """Returns a summary list of all uploaded candidates."""
    return [
        {
            "candidate_id": v["candidate_id"],
            "candidate_name": v["parsed_data"].get("candidate_name", "Unknown"),
            "file_name": v["file_name"],
            "uploaded_at": v["uploaded_at"],
        }
        for v in _resume_store.values()
    ]


# ── Evaluation result storage ─────────────────────────────────────────────────

async def save_evaluation_result(candidate_id: str, job_title: str, result: dict) -> str:
    """Saves a completed evaluation result. Returns the evaluation_id."""
    eval_id = f"eval_{uuid.uuid4().hex[:8]}"
    _evaluation_store[eval_id] = {
        "eval_id": eval_id,
        "candidate_id": candidate_id,
        "job_title": job_title,
        "result": result,
        "evaluated_at": datetime.utcnow().isoformat(),
    }
    return eval_id


async def get_evaluation_result(eval_id: str) -> Optional[dict]:
    """Returns a stored evaluation result by eval_id."""
    return _evaluation_store.get(eval_id)


async def list_evaluations_for_candidate(candidate_id: str) -> list[dict]:
    """Returns all evaluation results for a specific candidate."""
    return [
        {
            "eval_id": v["eval_id"],
            "job_title": v["job_title"],
            "evaluated_at": v["evaluated_at"],
            "overall_score": v["result"].get("summary", {}).get("overall_match_score"),
            "recommendation": v["result"].get("summary", {}).get("hire_recommendation"),
        }
        for v in _evaluation_store.values()
        if v["candidate_id"] == candidate_id
    ]


# ─────────────────────────────────────────────────────────────────────────────
# PRODUCTION SWAP GUIDE
# ─────────────────────────────────────────────────────────────────────────────
# To switch to Redis, replace the four async functions above with:
#
#   import redis.asyncio as redis
#   r = redis.from_url("redis://localhost:6379")
#
#   async def save_parsed_resume(candidate_id, parsed_data, file_name):
#       payload = {"parsed_data": parsed_data, "file_name": file_name, ...}
#       await r.set(f"resume:{candidate_id}", json.dumps(payload), ex=604800)  # 7 days
#
#   async def get_parsed_resume(candidate_id):
#       data = await r.get(f"resume:{candidate_id}")
#       return json.loads(data)["parsed_data"] if data else None
#
# Everything else in the codebase stays identical.
# ─────────────────────────────────────────────────────────────────────────────