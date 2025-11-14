from fastapi import APIRouter

from app.api.routes import generate

api_router = APIRouter()

api_router.include_router(generate.router, tags=["timetable"])
