from fastapi import APIRouter

from app.api.routes import (
    analytics,
    applications,
    cash_flow,
    dashboard,
    feed,
    financing,
    forecast,
    loan_applications,
    organization,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(dashboard.router)
api_router.include_router(forecast.router)
api_router.include_router(cash_flow.router)
api_router.include_router(analytics.router)
api_router.include_router(applications.router)
api_router.include_router(feed.router)
api_router.include_router(financing.router)
api_router.include_router(loan_applications.router)
api_router.include_router(organization.router)
