"""
Two endpoints only:

POST /api/v1/parse-resume          → upload PDF → preview parsed resume JSON
POST /api/v1/evaluate-with-upload  → upload PDF + job_details + transcript → full evaluation
"""

import httpx
import json
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, status
from typing import List

from schemas import QAPair, EvaluationResult
from upstream_client import upstream_client
from gemini_service import evaluate_candidate
from database import save_evaluation_result

router = APIRouter()


# ── Step 1 (optional): Preview resume parsing ─────────────────────────────────

@router.post(
    "/parse-resume",
    summary="Step 1 (Optional) — Upload PDF and preview parsed resume",
    description="Upload a resume PDF and see exactly what the Resume module extracts. Use this to verify the parsing before running a full evaluation.",
)
async def parse_resume(
    resume_file: UploadFile = File(..., description="Resume PDF file."),
):
    try:
        parsed = await upstream_client.parse_resume_file(resume_file)
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Resume Parser error ({e.response.status_code}): {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(503, f"Could not reach Resume Parser: {e}")

    return {
        "message": "Resume parsed successfully.",
        "parsed_resume": parsed
    }


# ── Step 2: Full evaluation ───────────────────────────────────────────────────

@router.post(
    "/evaluate",
    response_model=EvaluationResult,
    summary="Step 2 — Upload PDF + job details + Q&As → full evaluation",
    description="""
Runs the complete three-way evaluation: **Resume × JD × Transcript → Gemini 2.0 Flash**

**resume_file** — upload the candidate's PDF

**job_details** — plain text describing the role, for example:
```
AI/ML Engineer with 3 years of experience.
Required skills: Python, Machine Learning, NLP, Deep Learning, AWS, LangChain.
Responsibilities: Build ML pipelines, deploy models to production, work with large datasets.
```

**transcript** — paste as a JSON array:
```json
[
  {"question": "Tell me about your ML experience.", "answer": "I have worked on..."},
  {"question": "Explain how you would deploy a model.", "answer": "I would use Docker..."},
  {"question": "What is RAG?", "answer": "RAG stands for Retrieval Augmented Generation..."}
]
```
    """,
)
async def evaluate(
    resume_file:  UploadFile = File(...,  description="Resume PDF file."),
    job_details:  str        = Form(...,  description="Plain text job description — role, skills, experience required, responsibilities."),
    transcript:   str        = Form(...,  description='JSON array of Q&A pairs: [{"question":"...","answer":"..."}]'),
) -> EvaluationResult:

    # Parse transcript JSON string
    try:
        qa_pairs = [QAPair(**item) for item in json.loads(transcript)]
    except Exception as e:
        raise HTTPException(422, f"Invalid transcript JSON. Make sure it is a valid JSON array. Error: {e}")

    if not qa_pairs:
        raise HTTPException(422, "Transcript must have at least one Q&A pair.")

    # Step 1 — Parse resume
    try:
        resume_data = await upstream_client.parse_resume_file(resume_file)
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Resume Parser error ({e.response.status_code}): {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(503, f"Could not reach Resume Parser: {e}")

    # Step 2 — Generate JD summary
    try:
        jd_data = await upstream_client.fetch_jd_summary(job_details)
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"JD Module error ({e.response.status_code}): {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(503, f"Could not reach JD Module: {e}")

    # Step 3 — Gemini evaluation
    try:
        result = await evaluate_candidate(
            jd=jd_data,
            resume=resume_data,
            transcript=qa_pairs,
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Gemini error ({e.response.status_code}): {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(503, f"Could not reach Gemini: {e}")
    except (ValueError, KeyError) as e:
        raise HTTPException(500, f"Failed to parse Gemini response: {e}")

    # Attach parsed resume + store result
    #result.parsed_resume = resume_data
    eval_id = await save_evaluation_result(
        candidate_id=result.candidate_name or "unknown",
        job_title=result.job_title or "unknown",
        result=result.model_dump(),
    )
    result.eval_id = eval_id

    return result
