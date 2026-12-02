from collections import Counter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import PainPointDB
from app.schemas.intelligence import ThemeAutocompleteResponse

async def autocomplete_themes(session: AsyncSession, q: str, limit: int) -> ThemeAutocompleteResponse:
    stmt = select(PainPointDB.themes).where(
        PainPointDB.llm_status == "completed"
    )
    
    result = await session.execute(stmt)
    all_themes = []
    for row in result:
        if row[0]:
            all_themes.extend(row[0])
    
    theme_counts = Counter(all_themes)
    
    if q:
        filtered = [(t, c) for t, c in theme_counts.items() if t.lower().startswith(q.lower())]
    else:
        filtered = list(theme_counts.items())
    
    filtered.sort(key=lambda x: x[1], reverse=True)
    themes = [t for t, c in filtered[:limit]]
    
    return ThemeAutocompleteResponse(themes=themes)