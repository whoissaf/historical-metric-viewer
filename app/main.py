from fastapi import FastAPI
from app.api.v1.health import router as health_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.admin.llm import router as admin_llm_router
from app.api.v1.prd import router as prd_router
from app.db.models import Base
from app.db.session import engine
from app.core.config import settings

app = FastAPI(title="GCIS API", version="0.1.0")
app.include_router(health_router, prefix="/api/v1")
app.include_router(intelligence_router)
app.include_router(admin_llm_router)
app.include_router(prd_router)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    await engine.dispose()