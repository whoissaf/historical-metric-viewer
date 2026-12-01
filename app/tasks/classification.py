from dataclasses import dataclass
from typing import Optional

@dataclass
class ClassificationResult:
    sentiment_score: float  # -1.0 to 1.0
    category: str
    urgency: str
    confidence: float

async def classify_pain_point(pain_point) -> ClassificationResult:
    from app.llm import LLMWrapper
    wrapper = LLMWrapper()
    
    prompt = f"""Classify this pain point:
Title: {pain_point.title}
Body: {pain_point.body}

Return JSON with:
- sentiment_score: float between -1.0 and 1.0
- category: string
- urgency: "low", "medium", or "high"
- confidence: float between 0.0 and 1.0"""
    
    response = await wrapper.acompletion([
        {"role": "system", "content": "You are a classifier. Return only valid JSON."},
        {"role": "user", "content": prompt}
    ])
    
    import json
    data = json.loads(response.text)
    
    # Validate sentiment_score range
    sentiment = data.get("sentiment_score", 0)
    if not -1.0 <= sentiment <= 1.0:
        raise ValueError("out_of_range_sentiment")
    
    return ClassificationResult(
        sentiment_score=sentiment,
        category=data.get("category", "general"),
        urgency=data.get("urgency", "medium"),
        confidence=data.get("confidence", 0.5)
    )