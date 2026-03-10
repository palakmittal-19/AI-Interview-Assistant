"""
Gemini 2.0 Flash integration.
Builds prompt, calls API, parses response safely.
"""

from __future__ import annotations
import json
import re
import httpx
from typing import List

from config import settings
from schemas import QAPair, EvaluationResult


SYSTEM_INSTRUCTION = """
You are an expert technical hiring evaluator with deep engineering knowledge.
You perform a rigorous three-way semantic cross-check between:
  1. Job Description (JD) requirements
  2. Candidate resume / parsed profile
  3. Live interview transcript (Q&A pairs)

Your analysis must:
- Evaluate DEPTH of understanding, not keyword presence.
- Identify hallucinations: resume claims the candidate failed to substantiate in the interview.
- Identify gaps: JD-required skills never meaningfully addressed in the interview.
- Detect red flags: vague answers, buzzword overuse, contradictions.
- Score objectively based on demonstrated depth not claimed experience.

Return ONLY a valid JSON object — no markdown fences, no prose outside JSON.
""".strip()


def _build_prompt(jd: dict, resume: dict, transcript: List[QAPair]) -> str:
    qa_text = "\n".join(
        f"Q{i+1}: {pair.question}\nA{i+1}: {pair.answer}"
        for i, pair in enumerate(transcript)
    )

    return f"""
## JOB DESCRIPTION
{json.dumps(jd, indent=2)}

## CANDIDATE RESUME
{json.dumps(resume, indent=2)}

## INTERVIEW TRANSCRIPT
{qa_text}

---
Return a JSON object with EXACTLY these fields — all fields are required:

{{
  "candidate_name": "<string>",
  "job_title": "<string>",
  "summary": {{
    "overall_match_score": <integer 0-100>,
    "hire_recommendation": "<strong_hire|hire|borderline|no_hire>",
    "confidence_level": "<high|medium|low>",
    "executive_summary": "<2-3 sentence verdict>"
  }},
  "competency_scores": [
    {{
      "skill": "<skill name>",
      "score": <integer 0-100>,
      "evidence": "<quote or paraphrase from transcript>",
      "verdict": "<strong|adequate|weak|absent>"
    }}
  ],
  "strengths": ["<strength 1>", "<strength 2>"],
  "weaknesses": ["<weakness 1>", "<weakness 2>"],
  "hiring_risk": {{
    "hallucinations": ["<resume claim not substantiated>"],
    "gaps": ["<JD skill not addressed in interview>"],
    "red_flags": ["<specific concern>"]
  }},
  "jd_requirements": ["<skill or requirement from JD>"],
  "resume_skills_claimed": ["<skill listed on resume>"]
}}

IMPORTANT:
- strengths and weaknesses must each have at least one item
- hiring_risk must have all three keys: hallucinations, gaps, red_flags
- competency_scores must have at least one entry
- All lists can be empty arrays [] if nothing applies but the keys must exist
""".strip()


def _extract_json(raw: str) -> dict:
    """Strip markdown fences and parse JSON safely."""
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.MULTILINE)
    cleaned = re.sub(r"```\s*$", "", cleaned.strip(), flags=re.MULTILINE)
    cleaned = cleaned.strip()
    return json.loads(cleaned)


def _normalize_result(data: dict) -> dict:
    """
    Ensures all required keys exist in Gemini response.
    Handles cases where Gemini uses different key names or omits fields.
    """
    # Ensure top level keys exist
    data.setdefault("candidate_name", None)
    data.setdefault("job_title", None)
    data.setdefault("strengths", [])
    data.setdefault("weaknesses", [])
    data.setdefault("competency_scores", [])
    data.setdefault("jd_requirements", [])
    data.setdefault("resume_skills_claimed", [])

    # Ensure summary exists and has all keys
    summary = data.setdefault("summary", {})
    summary.setdefault("overall_match_score", 0)
    summary.setdefault("hire_recommendation", "borderline")
    summary.setdefault("confidence_level", "low")
    summary.setdefault("executive_summary", "")

    # Ensure hiring_risk exists and has all keys
    risk = data.setdefault("hiring_risk", {})
    risk.setdefault("hallucinations", [])
    risk.setdefault("gaps", [])
    risk.setdefault("red_flags", [])

    # Handle alternate field names Gemini sometimes uses
    if "weakness" in data and not data["weaknesses"]:
        data["weaknesses"] = data.pop("weakness") if isinstance(data["weakness"], list) else [data.pop("weakness")]

    if "strength" in data and not data["strengths"]:
        data["strengths"] = data.pop("strength") if isinstance(data["strength"], list) else [data.pop("strength")]

    # Deduplicate all list fields
    for field in ["strengths", "weaknesses", "jd_requirements", "resume_skills_claimed"]:
        if isinstance(data.get(field), list):
            seen = []
            for item in data[field]:
                if item not in seen:
                    seen.append(item)
            data[field] = seen

    # Deduplicate hiring_risk lists
    risk = data.get("hiring_risk", {})
    for key in ["hallucinations", "gaps", "red_flags"]:
        if isinstance(risk.get(key), list):
            seen = []
            for item in risk[key]:
                if item not in seen:
                    seen.append(item)
            risk[key] = seen

    return data


async def evaluate_candidate(
    jd: dict,
    resume: dict,
    transcript: List[QAPair],
) -> EvaluationResult:
    """
    Sends consolidated context to Gemini 2.0 Flash.
    Returns a validated EvaluationResult.
    """
    prompt = _build_prompt(jd, resume, transcript)

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
        },
    }

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )

    async with httpx.AsyncClient(timeout=settings.GEMINI_TIMEOUT) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()

    data = resp.json()

    try:
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as exc:
        raise ValueError(f"Unexpected Gemini response structure: {data}") from exc

    print(f"\n[Gemini Raw Response]\n{raw_text}\n")

    parsed = _extract_json(raw_text)
    normalized = _normalize_result(parsed)

    return EvaluationResult(**normalized)