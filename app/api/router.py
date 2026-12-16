from fastapi import APIRouter

from .routers import clients, memberships, plans, visits

api_router = APIRouter()
api_router.include_router(plans.router)
api_router.include_router(clients.router)
api_router.include_router(memberships.router)
api_router.include_router(visits.router)
