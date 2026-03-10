"""
/api/v1/manual/jd  — Manual test: call JD module with job_details, inspect the summary.
"""

import httpx
from fastapi import APIRouter, HTTPException, status

from schemas import ManualJDRequest, ManualJDResponse
from upstream_client import upstream_client

router = APIRouter()


@router.post(
    "/manual/jd",
    response_model=ManualJDResponse,
    summary="[Manual Test] Summarise a JD via job_details",
    description=(
        "Calls the JD Summarisation module directly with a job_details object "
        "and returns the structured summary. Use this to inspect what the JD "
        "module produces before running a full evaluation."
    ),
)
async def manual_jd_test(body: ManualJDRequest):

    try:
        summary = await upstream_client.fetch_jd_summary(body.job_details)
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"JD Summarisation module error ({e.response.status_code}): {e.response.text}"
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not reach JD Summarisation module: {e}"
        )

    return ManualJDResponse(
        job_title=summary.get("job_title"),
        required_skills=summary.get("required_skills", []),
        preferred_skills=summary.get("preferred_skills", []),
        raw_summary=summary,
    )