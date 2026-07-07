import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.models.tracking import TrackingLocation
from app.models.delivery import Delivery
from app.models.driver import Driver
from app.models.route_assignment import RouteAssignment
from app.schemas.tracking import LocationPush
from app.services.cache_service import CacheService
from app.core.exceptions import NotFoundException, ForbiddenException
from app.tasks.geo_tasks import check_geo_fence


class TrackingService:
    def __init__(self, db: AsyncSession, redis: Redis):
        self.db = db
        self.cache = CacheService(redis)

    async def _resolve_driver_id(self, user_id: uuid.UUID) -> uuid.UUID:
        """Maps the logged-in User.id to their Driver.id via Driver.user_id."""
        driver = (
            await self.db.execute(select(Driver).where(Driver.user_id == user_id))
        ).scalar_one_or_none()
        if not driver:
            raise NotFoundException("No driver profile linked to this account")
        return driver.id

    async def push_location(self, user_id: uuid.UUID, data: LocationPush) -> TrackingLocation:
        driver_id = await self._resolve_driver_id(user_id)

        delivery = (
            await self.db.execute(select(Delivery).where(Delivery.id == data.delivery_id))
        ).scalar_one_or_none()
        if not delivery:
            raise NotFoundException("Delivery not found")

        assignment = (
            await self.db.execute(
                select(RouteAssignment).where(RouteAssignment.delivery_id == data.delivery_id)
            )
        ).scalar_one_or_none()
        if not assignment or assignment.driver_id != driver_id:
            raise ForbiddenException("You are not assigned to this delivery")

        point = TrackingLocation(
            delivery_id=data.delivery_id,
            driver_id=driver_id,
            latitude=data.latitude,
            longitude=data.longitude,
            speed=data.speed,
            delivery_status=delivery.delivery_status.value,
        )
        self.db.add(point)
        await self.db.commit()
        await self.db.refresh(point)

        await self.cache.set_json(
            f"driver:location:{driver_id}",
            {
                "delivery_id": str(data.delivery_id),
                "lat": data.latitude,
                "lng": data.longitude,
                "speed": data.speed,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            },
            ttl=60,
        )

        check_geo_fence.delay(str(data.delivery_id), data.latitude, data.longitude)

        return point

    async def get_location_history(self, delivery_id: uuid.UUID) -> list[TrackingLocation]:
        result = await self.db.execute(
            select(TrackingLocation)
            .where(TrackingLocation.delivery_id == delivery_id)
            .order_by(TrackingLocation.recorded_at.asc())
        )
        return result.scalars().all()

    async def get_latest_location(self, delivery_id: uuid.UUID) -> TrackingLocation:
        result = await self.db.execute(
            select(TrackingLocation)
            .where(TrackingLocation.delivery_id == delivery_id)
            .order_by(TrackingLocation.recorded_at.desc())
            .limit(1)
        )
        latest = result.scalar_one_or_none()
        if not latest:
            raise NotFoundException("No tracking data found for this delivery")
        return latest
