from fastapi import FastAPI

from app import errors
from app.routers import auth, health, scorecard, teams

app = FastAPI(
    title="Roundtable API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)
errors.install(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(teams.router)
app.include_router(scorecard.router)
