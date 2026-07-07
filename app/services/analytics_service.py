from datetime import datetime, timedelta, timezone
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.models.delivery import Delivery, DeliveryStatus
from app.models.driver import Driver, DriverAvailabilityStatus
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.route_assignment import RouteAssignment
from app.services.cache_service import CacheService
from app.schemas.analytics import DashboardKPIs, DriverPerformance, DeliveryTrendReport, DeliveryTrendPoint


class AnalyticsService:
    def __init__(self, db: AsyncSession, redis: Redis):
        self.db = db
        self.cache = CacheService(redis)

    async def get_dashboard(self) -> DashboardKPIs:
        cached = await self.cache.get_json("analytics:dashboard")
        if cached:
            return DashboardKPIs(**cached)

        total = (await self.db.execute(select(func.count()).select_from(Delivery))).scalar_one()

        async def count_status(status: DeliveryStatus) -> int:
            q = select(func.count()).select_from(Delivery).where(Delivery.delivery_status == status)
            return (await self.db.execute(q)).scalar_one()

        pending = await count_status(DeliveryStatus.pending)
        in_transit = await count_status(DeliveryStatus.in_transit)
        delivered = await count_status(DeliveryStatus.delivered)
        cancelled = await count_status(DeliveryStatus.cancelled)

        active_drivers = (
            await self.db.execute(
                select(func.count()).select_from(Driver).where(
                    Driver.availability_status != DriverAvailabilityStatus.suspended
                )
            )
        ).scalar_one()

        available_vehicles = (
            await self.db.execute(
                select(func.count()).select_from(Vehicle).where(Vehicle.status == VehicleStatus.available)
            )
        ).scalar_one()

        avg_seconds = (
            await self.db.execute(
                select(
                    func.avg(
                        func.extract("epoch", Delivery.delivered_at - Delivery.assigned_at)
                    )
                ).where(Delivery.delivery_status == DeliveryStatus.delivered)
            )
        ).scalar_one()
        avg_minutes = round(avg_seconds / 60, 2) if avg_seconds else None

        kpis = DashboardKPIs(
            total_deliveries=total,
            pending=pending,
            in_transit=in_transit,
            delivered=delivered,
            cancelled=cancelled,
            active_drivers=active_drivers,
            available_vehicles=available_vehicles,
            avg_delivery_time_minutes=avg_minutes,
        )
        await self.cache.set_json("analytics:dashboard", kpis.model_dump(), ttl=300)
        return kpis

    async def get_driver_performance(self) -> list[DriverPerformance]:
        cached = await self.cache.get_json("analytics:drivers")
        if cached:
            return [DriverPerformance(**d) for d in cached]

        query = (
            select(
                Driver.id,
                Driver.driver_name,
                func.count(RouteAssignment.id).label("total"),
            )
            .join(RouteAssignment, RouteAssignment.driver_id == Driver.id, isouter=True)
            .group_by(Driver.id, Driver.driver_name)
        )
        rows = (await self.db.execute(query)).all()

        results = []
        for driver_id, driver_name, total in rows:
            completed = (
                await self.db.execute(
                    select(func.count())
                    .select_from(RouteAssignment)
                    .join(Delivery, Delivery.id == RouteAssignment.delivery_id)
                    .where(
                        RouteAssignment.driver_id == driver_id,
                        Delivery.delivery_status == DeliveryStatus.delivered,
                    )
                )
            ).scalar_one()
            cancelled = (
                await self.db.execute(
                    select(func.count())
                    .select_from(RouteAssignment)
                    .join(Delivery, Delivery.id == RouteAssignment.delivery_id)
                    .where(
                        RouteAssignment.driver_id == driver_id,
                        Delivery.delivery_status == DeliveryStatus.cancelled,
                    )
                )
            ).scalar_one()
            avg_seconds = (
                await self.db.execute(
                    select(func.avg(func.extract("epoch", Delivery.delivered_at - Delivery.assigned_at)))
                    .select_from(RouteAssignment)
                    .join(Delivery, Delivery.id == RouteAssignment.delivery_id)
                    .where(
                        RouteAssignment.driver_id == driver_id,
                        Delivery.delivery_status == DeliveryStatus.delivered,
                    )
                )
            ).scalar_one()
            avg_minutes = round(avg_seconds / 60, 2) if avg_seconds else None

            results.append(
                DriverPerformance(
                    driver_id=str(driver_id),
                    driver_name=driver_name,
                    total_deliveries=total or 0,
                    completed_deliveries=completed or 0,
                    cancelled_deliveries=cancelled or 0,
                    avg_delivery_time_minutes=avg_minutes,
                )
            )

        await self.cache.set_json("analytics:drivers", [r.model_dump() for r in results], ttl=300)
        return results

    async def get_delivery_trends(self, days: int = 14) -> DeliveryTrendReport:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            select(
                func.date(Delivery.created_at).label("day"),
                func.count().label("total"),
                func.sum(
                    func.cast(Delivery.delivery_status == DeliveryStatus.delivered, type_=func.integer())
                ).label("delivered"),
                func.sum(
                    func.cast(Delivery.delivery_status == DeliveryStatus.cancelled, type_=func.integer())
                ).label("cancelled"),
            )
            .where(Delivery.created_at >= since)
            .group_by(func.date(Delivery.created_at))
            .order_by(func.date(Delivery.created_at))
        )
        rows = (await self.db.execute(query)).all()
        points = [
            DeliveryTrendPoint(
                date=str(day), total=total, delivered=delivered or 0, cancelled=cancelled or 0
            )
            for day, total, delivered, cancelled in rows
        ]
        return DeliveryTrendReport(points=points)
