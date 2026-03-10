"""
/api/v1/upload-resume   — Upload a resume file → parse → store → return candidate_id
/api/v1/manual/resume   — Manual test: call Resume module by file_name directly
/api/v1/candidates      — List all stored candidates
/api/v1/candidates/{id} — Get a specific candidate's stored record
"""

import httpx
from fastapi import APIRouter, HTTPException, UploadFile, File, status
from datetime import datetime

from schemas import (
    UploadResumeResponse,
    ManualResumeRequest,
    ManualResumeResponse,
)
from upstream_client import upstream_client
from database import (
    generate_candidate_id,
    save_parsed_resume,
    get_candidate_record,
    list_all_candidates,
)

router = APIRouter()


# ── Upload flow ───────────────────────────────────────────────────────────────

@router.post(
    "/upload-resume",
    response_model=UploadResumeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a resume file",
    description=(
        "Sends the file to the Resume Parsing module, receives structured data, "
        "generates a candidate_id, stores the result in THIS module's database. "
        "Returns candidate_id — use this in /evaluate."
    ),
)
async def upload_resume(file: UploadFile = File(...)):

    # Validate file type
    allowed_types = {"application/pdf", "application/msword",
                     "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type: {file.content_type}. Allowed: PDF, DOC, DOCX."
        )

    # Call Resume Parsing module (black box)
    try:
        parsed = await upstream_client.parse_resume_file(file)
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Resume Parsing module error ({e.response.status_code}): {e.response.text}"
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not reach Resume Parsing module: {e}"
        )

    # Generate candidate_id and store in OUR database
    candidate_id = generate_candidate_id()
    await save_parsed_resume(
        candidate_id=candidate_id,
        parsed_data=parsed,
        file_name=file.filename,
    )

    return UploadResumeResponse(
        candidate_id=candidate_id,
        candidate_name=parsed.get("candidate_name"),
        file_name=file.filename,
        skills_found=len(parsed.get("skills", [])),
        uploaded_at=datetime.utcnow().isoformat(),
    )


# ── Manual test — resume by file_name ────────────────────────────────────────

@router.post(
    "/manual/resume",
    response_model=ManualResumeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[Manual Test] Fetch resume by file_name",
    description=(
        "Calls the Resume Parsing module directly using a known file_name. "
        "No file upload needed — use when the file already exists in the "
        "Resume module's storage. Stores result and returns a candidate_id "
        "just like a normal upload. Use this candidate_id in /evaluate."
    ),
)
async def manual_resume_by_filename(body: ManualResumeRequest):

    # Call Resume Parsing module with just the file_name
    try:
        parsed = await upstream_client.parse_resume_by_filename(body.file_name)
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Resume Parsing module error ({e.response.status_code}): {e.response.text}"
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not reach Resume Parsing module: {e}"
        )

    # Store in OUR database with a fresh candidate_id
    candidate_id = generate_candidate_id()
    await save_parsed_resume(
        candidate_id=candidate_id,
        parsed_data=parsed,
        file_name=body.file_name,
    )

    return ManualResumeResponse(
        candidate_id=candidate_id,
        candidate_name=parsed.get("candidate_name"),
        file_name=body.file_name,
        skills_found=len(parsed.get("skills", [])),
        uploaded_at=datetime.utcnow().isoformat(),
    )


# ── Candidate lookup ──────────────────────────────────────────────────────────

@router.get(
    "/candidates",
    summary="List all stored candidates",
    description="Returns a summary list of all candidates whose resumes have been stored."
)
async def list_candidates():
    candidates = await list_all_candidates()
    return {"total": len(candidates), "candidates": candidates}


@router.get(
    "/candidates/{candidate_id}",
    summary="Get a candidate's stored record",
    description="Returns the full stored record for a candidate including parsed resume data."
)
async def get_candidate(candidate_id: str):
    record = await get_candidate_record(candidate_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No record found for candidate_id: {candidate_id}. "
                   f"Upload a resume first via POST /upload-resume or POST /manual/resume."
        )
    return record