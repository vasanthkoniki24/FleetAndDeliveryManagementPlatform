import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload

from app.core.exceptions import NotFoundException, ConflictException, ValidationException
from app.models.driver import Driver
from app.schemas.driver import DriverCreate, DriverUpdate


class DriverService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, data: DriverCreate) -> Driver:
        existing = await self._session.execute(
            select(Driver).where(Driver.license_number == data.license_number)
        )
        if existing.scalar_one_or_none():
            raise ConflictException(
                f"A driver with license number '{data.license_number}' already exists"
            )

        user_check = await self._session.execute(
            select(Driver).where(Driver.user_id == data.user_id)
        )
        if user_check.scalar_one_or_none():
            raise ConflictException("This user is already registered as a driver")

        driver = Driver(
            user_id=data.user_id,
            driver_name=data.driver_name,
            license_number=data.license_number,
            phone_number=data.phone_number,
            vehicle_id=data.vehicle_id,
        )
        self._session.add(driver)
        await self._session.flush()
        await self._session.refresh(driver)
        return driver

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        search: str | None = None,
        status: str | None = None,
    ) -> tuple[list[Driver], int]:
        query = select(Driver).options(
            joinedload(Driver.user),
            joinedload(Driver.vehicle),
        )

        if search:
            query = query.where(
                Driver.driver_name.ilike(f"%{search}%")
                | Driver.license_number.ilike(f"%{search}%")
                | Driver.phone_number.ilike(f"%{search}%")
            )

        if status:
            query = query.where(Driver.availability_status == status)

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        query = query.offset(skip).limit(limit)
        result = await self._session.execute(query)
        drivers = list(result.scalars().unique().all())

        return drivers, total

    async def get_by_id(self, driver_id: uuid.UUID) -> Driver:
        result = await self._session.execute(
            select(Driver)
            .options(joinedload(Driver.user), joinedload(Driver.vehicle))
            .where(Driver.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        if not driver:
            raise NotFoundException(f"Driver with ID '{driver_id}' not found")
        return driver

    async def update(self, driver_id: uuid.UUID, data: DriverUpdate) -> Driver:
        driver = await self.get_by_id(driver_id)

        if data.license_number and data.license_number != driver.license_number:
            existing = await self._session.execute(
                select(Driver).where(Driver.license_number == data.license_number)
            )
            if existing.scalar_one_or_none():
                raise ConflictException(
                    f"License number '{data.license_number}' is already in use"
                )

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(driver, field, value)

        await self._session.flush()
        await self._session.refresh(driver)
        return driver

    async def delete(self, driver_id: uuid.UUID) -> None:
        driver = await self.get_by_id(driver_id)
        await self._session.delete(driver)
        await self._session.flush()

    async def suspend(self, driver_id: uuid.UUID) -> Driver:
        driver = await self.get_by_id(driver_id)
        if driver.availability_status == "suspended":
            raise ValidationException("Driver is already suspended")
        driver.availability_status = "suspended"
        await self._session.flush()
        await self._session.refresh(driver)
        return driver

    async def update_availability(
        self, driver_id: uuid.UUID, status: str
    ) -> Driver:
        driver = await self.get_by_id(driver_id)
        allowed = {"available", "on_delivery", "suspended"}
        if status not in allowed:
            raise ValidationException(f"Status must be one of: {', '.join(allowed)}")
        driver.availability_status = status
        await self._session.flush()
        await self._session.refresh(driver)
        return driver
