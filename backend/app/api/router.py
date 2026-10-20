from fastapi import APIRouter

from app.api.routes import applications, cabinet, forecast, recommendations

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(cabinet.router, tags=["cabinet"])
api_router.include_router(forecast.router, tags=["forecast"])
api_router.include_router(recommendations.router, tags=["recommendations"])
api_router.include_router(applications.router, tags=["applications"])
