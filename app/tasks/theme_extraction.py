from dataclasses import dataclass
from typing import List

@dataclass
class ThemeResult:
    themes: List[str]
    primary_theme: str

async def extract_themes(pain_point) -> ThemeResult:
    from app.llm import LLMWrapper
    wrapper = LLMWrapper()
    
    prompt = f"""Extract themes from this pain point:
Title: {pain_point.title}
Body: {pain_point.body}

Return JSON with:
- themes: array of strings (max 5)
- primary_theme: string (the most important theme)"""
    
    response = await wrapper.acompletion([
        {"role": "system", "content": "You are a theme extractor. Return only valid JSON."},
        {"role": "user", "content": prompt}
    ])
    
    import json
    data = json.loads(response.text)
    
    return ThemeResult(
        themes=data.get("themes", []),
        primary_theme=data.get("primary_theme", data.get("themes", ["general"])[0])
    )