import httpx
from typing import Optional
from app.core.config import settings
from app.utils.geo import haversine_distance_km


class RouteService:
    """Handles route optimization via OSRM, with a safe fallback to haversine."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.OSRM_BASE_URL

    async def get_optimized_route(
        self, pickup_lat: float, pickup_lng: float, delivery_lat: float, delivery_lng: float
    ) -> dict:
        url = (
            f"{self.base_url}/route/v1/driving/"
            f"{pickup_lng},{pickup_lat};{delivery_lng},{delivery_lat}"
            f"?overview=full&geometries=geojson"
        )
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

            if data.get("code") != "Ok" or not data.get("routes"):
                raise ValueError("No route returned by OSRM")

            route = data["routes"][0]
            return {
                "distance_km": round(route["distance"] / 1000, 2),
                "duration_minutes": round(route["duration"] / 60, 2),
                "waypoints": route["geometry"]["coordinates"],
                "source": "osrm",
            }
        except Exception:
            # Fallback: straight-line haversine estimate, assume avg 35 km/h city speed
            distance_km = haversine_distance_km(pickup_lat, pickup_lng, delivery_lat, delivery_lng)
            duration_minutes = round((distance_km / 35) * 60, 2)
            return {
                "distance_km": round(distance_km, 2),
                "duration_minutes": duration_minutes,
                "waypoints": [[pickup_lng, pickup_lat], [delivery_lng, delivery_lat]],
                "source": "haversine_fallback",
            }
