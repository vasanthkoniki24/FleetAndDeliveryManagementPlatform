import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.exceptions import NotFoundException, ConflictException, ValidationException
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate, VehicleUpdate


class VehicleService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, data: VehicleCreate) -> Vehicle:
        existing = await self._session.execute(
            select(Vehicle).where(Vehicle.vehicle_number == data.vehicle_number)
        )
        if existing.scalar_one_or_none():
            raise ConflictException(
                f"Vehicle with number '{data.vehicle_number}' already exists"
            )

        vehicle = Vehicle(
            vehicle_number=data.vehicle_number,
            vehicle_type=data.vehicle_type,
            capacity=data.capacity,
            fuel_type=data.fuel_type,
        )
        self._session.add(vehicle)
        await self._session.flush()
        await self._session.refresh(vehicle)
        return vehicle

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        status: str | None = None,
        vehicle_type: str | None = None,
    ) -> tuple[list[Vehicle], int]:
        query = select(Vehicle)

        if status:
            query = query.where(Vehicle.status == status)

        if vehicle_type:
            query = query.where(Vehicle.vehicle_type == vehicle_type)

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        query = query.offset(skip).limit(limit)
        result = await self._session.execute(query)
        return list(result.scalars().all()), total

    async def get_by_id(self, vehicle_id: uuid.UUID) -> Vehicle:
        result = await self._session.execute(
            select(Vehicle).where(Vehicle.id == vehicle_id)
        )
        vehicle = result.scalar_one_or_none()
        if not vehicle:
            raise NotFoundException(f"Vehicle with ID '{vehicle_id}' not found")
        return vehicle

    async def update(self, vehicle_id: uuid.UUID, data: VehicleUpdate) -> Vehicle:
        vehicle = await self.get_by_id(vehicle_id)

        if data.vehicle_number and data.vehicle_number != vehicle.vehicle_number:
            existing = await self._session.execute(
                select(Vehicle).where(Vehicle.vehicle_number == data.vehicle_number)
            )
            if existing.scalar_one_or_none():
                raise ConflictException(
                    f"Vehicle number '{data.vehicle_number}' is already in use"
                )

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(vehicle, field, value)

        await self._session.flush()
        await self._session.refresh(vehicle)
        return vehicle

    async def delete(self, vehicle_id: uuid.UUID) -> None:
        vehicle = await self.get_by_id(vehicle_id)
        if vehicle.status == "in_use":
            raise ValidationException(
                "Cannot delete a vehicle that is currently in use"
            )
        await self._session.delete(vehicle)
        await self._session.flush()
