from fastapi import FastAPI

from app.routers import health, teams

app = FastAPI(
    title="Roundtable API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

app.include_router(health.router)
app.include_router(teams.router)
