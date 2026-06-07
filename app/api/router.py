from fastapi import APIRouter

from app.api.routes import cities, health, simulation, users

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(cities.router, prefix="/cities", tags=["cities"])
api_router.include_router(simulation.router, tags=["simulation"])
api_router.include_router(users.router, tags=["users"])
