from fastapi import APIRouter

from app.api import clinical_ai, evolution, foundation, frontier, platform_ops, precision


api_router = APIRouter(prefix="/api/v1")
api_router.include_router(foundation.router)
api_router.include_router(clinical_ai.router)
api_router.include_router(precision.router)
api_router.include_router(evolution.router)
api_router.include_router(frontier.router)
api_router.include_router(platform_ops.router)
