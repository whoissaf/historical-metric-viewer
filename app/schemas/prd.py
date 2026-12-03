"""Pydantic schemas for PRD Generator (Ticket 08)."""
from pydantic import BaseModel, Field
from typing import List, Optional


class PRDGenerateRequest(BaseModel):
    """Request body for POST /api/v1/prd/generate."""
    theme: str = Field(..., description="Theme to generate PRD for")
    segments: List[str] = Field(..., description="Segment filter (e.g., ['bottom', 'middle'])")
    time_window_days: int = Field(90, ge=1, description="Time window in days")
    include_competitors: bool = Field(True, description="Extract competitor mentions via NER")
    format: str = Field("markdown", description="Output format (currently only markdown)")


class FeatureRequirement(BaseModel):
    """Single feature requirement in PRD."""
    id: str = Field(..., pattern=r"^FR-\d{3}$", description="Feature ID (FR-001 format)")
    title: str = Field(..., min_length=1, description="Feature title")
    description: str = Field(..., min_length=1, description="Feature description")
    priority: str = Field(..., pattern=r"^P[0-2]$", description="Priority (P0, P1, P2)")
    user_story: str = Field(..., min_length=1, description="User story (As a X, I want Y, so that Z)")
    acceptance_criteria: List[str] = Field(
        ..., min_length=2, description="Acceptance criteria (minimum 2)"
    )


class UserPersona(BaseModel):
    """User persona in PRD."""
    name: str = Field(..., min_length=1)
    segment: str = Field(..., min_length=1)
    pain_points: List[str] = Field(..., min_length=1)
    goals: List[str] = Field(..., min_length=1)


class SuccessMetric(BaseModel):
    """Success metric in PRD."""
    metric: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    rationale: str = Field(..., min_length=1)


class RiskMitigation(BaseModel):
    """Risk and mitigation in PRD."""
    risk: str = Field(..., min_length=1)
    likelihood: str = Field(..., min_length=1)
    impact: str = Field(..., min_length=1)
    mitigation: str = Field(..., min_length=1)


class PRDResponse(BaseModel):
    """Response schema for POST /api/v1/prd/generate."""
    title: str = Field(..., min_length=1, description="PRD title")
    executive_summary: str = Field(..., min_length=1, description="Executive summary")
    problem_statement: str = Field(..., min_length=1, description="Problem statement")
    user_personas: List[UserPersona] = Field(..., min_length=1, description="User personas")
    feature_requirements: List[FeatureRequirement] = Field(
        ..., min_length=3, description="Feature requirements (minimum 3)"
    )
    success_metrics: List[SuccessMetric] = Field(..., min_length=1, description="Success metrics")
    risks_and_mitigations: List[RiskMitigation] = Field(..., min_length=1, description="Risks and mitigations")
    appendix: str = Field(..., min_length=1, description="Raw data summary")


class PRDGenerationError(Exception):
    """Raised when PRD generation fails (LLM error, parsing error, etc.)."""
    pass
