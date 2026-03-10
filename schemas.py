"""
Schemas for Evaluation Layer.
All response fields are Optional with defaults to handle
variations in Gemini output structure.
"""

from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel, Field


# ─── Q&A pair ────────────────────────────────────────────────────────────────

class QAPair(BaseModel):
    question: str = Field(..., example="Explain how Python GIL works.")
    answer:   str = Field(..., example="The GIL is a mutex that allows only one thread to run at a time.")


# ─── Evaluation Response ──────────────────────────────────────────────────────

class CompetencyScore(BaseModel):
    skill:    str = ""
    score:    int = Field(0, ge=0, le=100)
    evidence: str = ""
    verdict:  str = ""


class HiringRisk(BaseModel):
    hallucinations: List[str] = Field(default_factory=list)
    gaps:           List[str] = Field(default_factory=list)
    red_flags:      List[str] = Field(default_factory=list)


class EvaluationSummary(BaseModel):
    overall_match_score: int = Field(0, ge=0, le=100)
    hire_recommendation: str = ""
    confidence_level:    str = ""
    executive_summary:   str = ""


class EvaluationResult(BaseModel):
    eval_id:        Optional[str] = None
    candidate_name: Optional[str] = None
    job_title:      Optional[str] = None
    #parsed_resume:  Optional[dict] = None

    summary:           EvaluationSummary = Field(default_factory=EvaluationSummary)
    competency_scores: List[CompetencyScore] = Field(default_factory=list)
    strengths:         List[str] = Field(default_factory=list)
    weaknesses:        List[str] = Field(default_factory=list)
    hiring_risk:       HiringRisk = Field(default_factory=HiringRisk)

    jd_requirements:       List[str] = Field(default_factory=list)
    resume_skills_claimed: List[str] = Field(default_factory=list)
