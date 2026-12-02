from pydantic import BaseModel
from typing import List, Optional


class PainPointSummary(BaseModel):
    id: str
    title: str
    sentiment_score: Optional[float]


class InsightResponse(BaseModel):
    theme: str
    segment_a_count: int
    segment_b_count: int
    overlap_score: float
    top_pain_points_a: List[PainPointSummary]
    top_pain_points_b: List[PainPointSummary]


class InsightsResponse(BaseModel):
    insights: List[InsightResponse]


class PatternDetectionRequest(BaseModel):
    min_support: int = 5
    min_confidence: float = 0.6
    time_window_days: int = 30


class PatternDetectionResponse(BaseModel):
    patterns_found: int
    pattern_ids: List[str]


class ThemeAutocompleteResponse(BaseModel):
    themes: List[str]