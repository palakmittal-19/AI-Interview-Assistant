"""
Calls Resume Parser and JD modules.

Resume: POST http://192.250.100.10:8012/api/v1/resume/parse
        multipart file upload → response nested under "data"

JD:     POST http://192.250.100.10:8015/api/v1/job-summary/generate
        body: { "job_details": "AI/ML Engineer with 3 years experience..." }
        Plain text string describing the job.
"""

from __future__ import annotations
import httpx
import json
from fastapi import UploadFile

from config import settings


class UpstreamClient:

    def __init__(self):
        self._timeout = settings.HTTP_TIMEOUT

    # ── Resume Parsing Module ─────────────────────────────────────────────────

    async def parse_resume_file(self, file: UploadFile) -> dict:
        """
        Sends uploaded PDF to Resume Parser.
        POST http://192.250.100.10:8012/api/v1/resume/parse
        """
        url = f"{settings.RESUME_API_BASE_URL}/api/v1/resume/parse"
        file_content = await file.read()

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(
                url,
                files={"file": (file.filename, file_content, file.content_type)}
            )
            resp.raise_for_status()
            raw = resp.json()
            print(f"\n[Resume Parser Raw Response]\n{json.dumps(raw, indent=2)}\n")
            return _extract_resume_data(raw)

    async def parse_resume_by_filename(self, file_name: str) -> dict:
        """
        Calls Resume Parser with a file_name string.
        POST http://192.250.100.10:8012/api/v1/resume/parse
        body: { "file_name": "rahul_sharma_cv.pdf" }
        """
        url = f"{settings.RESUME_API_BASE_URL}/api/v1/resume/parse"

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(url, json={"file_name": file_name})
            resp.raise_for_status()
            raw = resp.json()
            print(f"\n[Resume Parser Raw Response]\n{json.dumps(raw, indent=2)}\n")
            return _extract_resume_data(raw)

    # ── JD Summarisation Module ───────────────────────────────────────────────

    async def fetch_jd_summary(self, job_details: str) -> dict:
        """
        Calls JD module with a plain text string.
        POST http://192.250.100.10:8015/api/v1/job-summary/generate
        body: { "job_details": "AI/ML Engineer with 3 years of experience..." }
        """
        url = f"{settings.JD_API_BASE_URL}/api/v1/job-summary/generate"

        payload = {
            "job_details": job_details
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            raw = resp.json()
            print(f"\n[JD Module Raw Response]\n{json.dumps(raw, indent=2)}\n")
            return _extract_jd_data(raw)


# ── Resume response extractor ─────────────────────────────────────────────────

def _extract_resume_data(raw: dict) -> dict:
    """
    Extracts resume data from Resume Parser response.
    Confirmed shape: { "message": "...", "data": { ... } }
    """
    if "data" in raw and isinstance(raw["data"], dict):
        print("[Resume] Extracted from 'data' key")
        return raw["data"]

    for key in ["result", "resume", "parsed_data", "output"]:
        if key in raw and isinstance(raw[key], dict):
            print(f"[Resume] Extracted from '{key}' key")
            return raw[key]

    print("[Resume] No nesting found — using full raw response")
    return raw


# ── JD response extractor ─────────────────────────────────────────────────────

def _extract_jd_data(raw: dict) -> dict:
    """
    Extracts JD data from JD module response.
    Handles: { "job_description": { ... } } or { "job_description": "..." }
    """
    if "job_description" in raw:
        jd = raw["job_description"]
        print("[JD] Extracted from 'job_description' key")
        if isinstance(jd, str):
            return {"job_description": jd}
        if isinstance(jd, dict):
            return jd

    for key in ["data", "result", "output", "jd"]:
        if key in raw and isinstance(raw[key], (dict, str)):
            print(f"[JD] Extracted from '{key}' key")
            val = raw[key]
            return {"job_description": val} if isinstance(val, str) else val

    print("[JD] No nesting found — using full raw response")
    return raw


upstream_client = UpstreamClient()
