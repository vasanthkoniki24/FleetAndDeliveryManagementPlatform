from fastapi import APIRouter

from app.api.v1 import auth, drivers, vehicles, deliveries, tracking, analytics, websockets

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(drivers.router)
api_router.include_router(vehicles.router)
api_router.include_router(deliveries.router)
api_router.include_router(tracking.router)
api_router.include_router(analytics.router)
api_router.include_router(websockets.router) 
 # no /api/v1 prefix conflict â€” path already has /ws/tracking
