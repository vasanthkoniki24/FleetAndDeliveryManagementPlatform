import uuid
from datetime import datetime, timezone
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery, DeliveryStatus
from app.models.driver import Driver, DriverAvailabilityStatus
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.route_assignment import RouteAssignment
from app.schemas.delivery import DeliveryCreate, DeliveryUpdate, DeliveryAssign
from app.utils.pagination import PageParams
from app.utils.filters import DeliveryFilterParams
from app.core.exceptions import NotFoundException, ConflictException, BadRequestException


VALID_TRANSITIONS = {
    DeliveryStatus.pending: {DeliveryStatus.assigned, DeliveryStatus.cancelled},
    DeliveryStatus.assigned: {DeliveryStatus.picked_up, DeliveryStatus.cancelled},
    DeliveryStatus.picked_up: {DeliveryStatus.in_transit, DeliveryStatus.cancelled},
    DeliveryStatus.in_transit: {DeliveryStatus.delivered, DeliveryStatus.cancelled},
    DeliveryStatus.delivered: set(),
    DeliveryStatus.cancelled: set(),
}

STATUS_TIMESTAMP_FIELD = {
    DeliveryStatus.pending: "pending_at",
    DeliveryStatus.assigned: "assigned_at",
    DeliveryStatus.picked_up: "picked_up_at",
    DeliveryStatus.in_transit: "in_transit_at",
    DeliveryStatus.delivered: "delivered_at",
    DeliveryStatus.cancelled: "cancelled_at",
}


def _generate_order_number() -> str:
    return f"ORD-{uuid.uuid4().hex[:10].upper()}"


class DeliveryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_delivery(self, data: DeliveryCreate, created_by: uuid.UUID) -> Delivery:
        delivery = Delivery(
            order_number=_generate_order_number(),
            created_by=created_by,
            delivery_status=DeliveryStatus.pending,
            pending_at=datetime.now(timezone.utc),
            **data.model_dump(),
        )
        self.db.add(delivery)
        try:
            await self.db.commit()
            await self.db.refresh(delivery)
        except Exception as e:
            await self.db.rollback()
            raise BadRequestException(f"Failed to create delivery: {str(e)}")
        return delivery

    async def get_delivery(self, delivery_id: uuid.UUID) -> Delivery:
        result = await self.db.execute(select(Delivery).where(Delivery.id == delivery_id))
        delivery = result.scalar_one_or_none()
        if not delivery:
            raise NotFoundException("Delivery not found")
        return delivery

    async def list_deliveries(self, params: PageParams, filters: DeliveryFilterParams):
        query = select(Delivery)
        count_query = select(func.count()).select_from(Delivery)

        conditions = []
        if filters.status:
            conditions.append(Delivery.delivery_status == filters.status)
        if filters.priority:
            conditions.append(Delivery.delivery_priority == filters.priority)
        if filters.date_from:
            conditions.append(Delivery.created_at >= filters.date_from)
        if filters.date_to:
            conditions.append(Delivery.created_at <= filters.date_to)
        if filters.search:
            like = f"%{filters.search}%"
            conditions.append(
                or_(Delivery.order_number.ilike(like), Delivery.customer_name.ilike(like))
            )

        if conditions:
            query = query.where(*conditions)
            count_query = count_query.where(*conditions)

        total = (await self.db.execute(count_query)).scalar_one()
        query = query.order_by(Delivery.created_at.desc()).offset(params.offset).limit(params.limit)
        items = (await self.db.execute(query)).scalars().all()
        return items, total

    async def update_delivery(self, delivery_id: uuid.UUID, data: DeliveryUpdate) -> Delivery:
        delivery = await self.get_delivery(delivery_id)
        if delivery.delivery_status in (DeliveryStatus.delivered, DeliveryStatus.cancelled):
            raise ConflictException("Cannot update a delivery that is already delivered or cancelled")

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(delivery, field, value)

        try:
            await self.db.commit()
            await self.db.refresh(delivery)
        except Exception as e:
            await self.db.rollback()
            raise BadRequestException(f"Failed to update delivery: {str(e)}")
        return delivery

    async def cancel_delivery(self, delivery_id: uuid.UUID) -> Delivery:
        return await self.update_status(delivery_id, DeliveryStatus.cancelled)

    async def assign_delivery(
        self, delivery_id: uuid.UUID, data: DeliveryAssign, assigned_by: uuid.UUID
    ) -> RouteAssignment:
        delivery = await self.get_delivery(delivery_id)

        if delivery.delivery_status != DeliveryStatus.pending:
            raise ConflictException("Only pending deliveries can be assigned")

        driver = (
            await self.db.execute(select(Driver).where(Driver.id == data.driver_id))
        ).scalar_one_or_none()
        if not driver:
            raise NotFoundException("Driver not found")
        if driver.availability_status != DriverAvailabilityStatus.available:
            raise ConflictException("Driver is not available")

        vehicle = (
            await self.db.execute(select(Vehicle).where(Vehicle.id == data.vehicle_id))
        ).scalar_one_or_none()
        if not vehicle:
            raise NotFoundException("Vehicle not found")
        if vehicle.status != VehicleStatus.available:
            raise ConflictException("Vehicle is not available")
        if vehicle.capacity < delivery.package_weight:
            raise BadRequestException("Vehicle capacity is insufficient for this package")

        existing = (
            await self.db.execute(
                select(RouteAssignment).where(RouteAssignment.delivery_id == delivery_id)
            )
        ).scalar_one_or_none()
        if existing:
            raise ConflictException("Delivery already has a route assignment")

        assignment = RouteAssignment(
            delivery_id=delivery_id,
            driver_id=data.driver_id,
            vehicle_id=data.vehicle_id,
            assigned_by=assigned_by,
        )
        driver.availability_status = DriverAvailabilityStatus.on_delivery
        vehicle.status = VehicleStatus.in_use
        delivery.delivery_status = DeliveryStatus.assigned
        delivery.assigned_at = datetime.now(timezone.utc)

        self.db.add(assignment)
        try:
            await self.db.commit()
            await self.db.refresh(assignment)
        except Exception as e:
            await self.db.rollback()
            raise BadRequestException(f"Failed to assign delivery: {str(e)}")
        return assignment

    async def reassign_delivery(
        self, delivery_id: uuid.UUID, data: DeliveryAssign, assigned_by: uuid.UUID
    ) -> RouteAssignment:
        delivery = await self.get_delivery(delivery_id)
        if delivery.delivery_status not in (DeliveryStatus.assigned, DeliveryStatus.picked_up):
            raise ConflictException("Delivery cannot be reassigned in its current status")

        existing = (
            await self.db.execute(
                select(RouteAssignment).where(RouteAssignment.delivery_id == delivery_id)
            )
        ).scalar_one_or_none()
        if not existing:
            raise NotFoundException("No existing route assignment to reassign")

        # free up old driver/vehicle
        old_driver = (
            await self.db.execute(select(Driver).where(Driver.id == existing.driver_id))
        ).scalar_one_or_none()
        old_vehicle = (
            await self.db.execute(select(Vehicle).where(Vehicle.id == existing.vehicle_id))
        ).scalar_one_or_none()
        if old_driver:
            old_driver.availability_status = DriverAvailabilityStatus.available
        if old_vehicle:
            old_vehicle.status = VehicleStatus.available

        new_driver = (
            await self.db.execute(select(Driver).where(Driver.id == data.driver_id))
        ).scalar_one_or_none()
        if not new_driver or new_driver.availability_status != DriverAvailabilityStatus.available:
            raise ConflictException("New driver is not available")

        new_vehicle = (
            await self.db.execute(select(Vehicle).where(Vehicle.id == data.vehicle_id))
        ).scalar_one_or_none()
        if not new_vehicle or new_vehicle.status != VehicleStatus.available:
            raise ConflictException("New vehicle is not available")

        existing.driver_id = data.driver_id
        existing.vehicle_id = data.vehicle_id
        existing.assigned_by = assigned_by
        new_driver.availability_status = DriverAvailabilityStatus.on_delivery
        new_vehicle.status = VehicleStatus.in_use

        try:
            await self.db.commit()
            await self.db.refresh(existing)
        except Exception as e:
            await self.db.rollback()
            raise BadRequestException(f"Failed to reassign delivery: {str(e)}")
        return existing

    async def update_status(self, delivery_id: uuid.UUID, new_status: DeliveryStatus) -> Delivery:
        delivery = await self.get_delivery(delivery_id)
        current_status = delivery.delivery_status

        allowed = VALID_TRANSITIONS.get(current_status, set())
        if new_status not in allowed:
            raise ConflictException(
                f"Invalid status transition from '{current_status.value}' to '{new_status.value}'"
            )

        delivery.delivery_status = new_status
        setattr(delivery, STATUS_TIMESTAMP_FIELD[new_status], datetime.now(timezone.utc))

        # free up driver/vehicle on terminal states
        if new_status in (DeliveryStatus.delivered, DeliveryStatus.cancelled):
            assignment = (
                await self.db.execute(
                    select(RouteAssignment).where(RouteAssignment.delivery_id == delivery_id)
                )
            ).scalar_one_or_none()
            if assignment:
                driver = (
                    await self.db.execute(select(Driver).where(Driver.id == assignment.driver_id))
                ).scalar_one_or_none()
                vehicle = (
                    await self.db.execute(select(Vehicle).where(Vehicle.id == assignment.vehicle_id))
                ).scalar_one_or_none()
                if driver:
                    driver.availability_status = DriverAvailabilityStatus.available
                if vehicle:
                    vehicle.status = VehicleStatus.available

        try:
            await self.db.commit()
            await self.db.refresh(delivery)
        except Exception as e:
            await self.db.rollback()
            raise BadRequestException(f"Failed to update delivery status: {str(e)}")
        return delivery
