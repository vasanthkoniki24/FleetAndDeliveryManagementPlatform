import uuid
from fastapi import APIRouter, Depends, status

from app.core.dependencies import get_db, get_current_user, require_role, CommonQueryParams
from app.core.exceptions import ForbiddenException
from app.models.user import User
from app.schemas.driver import DriverCreate, DriverUpdate, DriverOut, DriverAvailabilityUpdate
from app.services.driver_service import DriverService
from app.utils.pagination import PaginatedResponse
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/drivers", tags=["Drivers"])


def _get_driver_service(db: AsyncSession = Depends(get_db)) -> DriverService:
    return DriverService(session=db)


@router.post(
    "/",
    response_model=DriverOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new driver (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def create_driver(
    data: DriverCreate,
    service: DriverService = Depends(_get_driver_service),
) -> DriverOut:
    driver = await service.create(data)
    return DriverOut.model_validate(driver)


@router.get(
    "/",
    response_model=PaginatedResponse[DriverOut],
    status_code=status.HTTP_200_OK,
    summary="List all drivers (Admin, Dispatcher)",
    dependencies=[Depends(require_role("admin", "dispatcher"))],
)
async def list_drivers(
    params: CommonQueryParams = Depends(),
    service: DriverService = Depends(_get_driver_service),
) -> PaginatedResponse[DriverOut]:
    drivers, total = await service.get_all(
        skip=params.skip,
        limit=params.limit,
        search=params.search,
        status=params.status,
    )
    items = [DriverOut.model_validate(d) for d in drivers]
    return PaginatedResponse[DriverOut](
        items=items,
        total=total,
        skip=params.skip,
        limit=params.limit,
    )


@router.get(
    "/{driver_id}",
    response_model=DriverOut,
    status_code=status.HTTP_200_OK,
    summary="Get driver by ID",
)
async def get_driver(
    driver_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: DriverService = Depends(_get_driver_service),
) -> DriverOut:
    driver = await service.get_by_id(driver_id)
    if current_user.role == "driver" and driver.user_id != current_user.id:
        raise ForbiddenException("You can only view your own driver profile")
    return DriverOut.model_validate(driver)


@router.put(
    "/{driver_id}",
    response_model=DriverOut,
    status_code=status.HTTP_200_OK,
    summary="Update driver (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def update_driver(
    driver_id: uuid.UUID,
    data: DriverUpdate,
    service: DriverService = Depends(_get_driver_service),
) -> DriverOut:
    driver = await service.update(driver_id, data)
    return DriverOut.model_validate(driver)


@router.delete(
    "/{driver_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete driver (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def delete_driver(
    driver_id: uuid.UUID,
    service: DriverService = Depends(_get_driver_service),
) -> None:
    await service.delete(driver_id)


@router.patch(
    "/{driver_id}/suspend",
    response_model=DriverOut,
    status_code=status.HTTP_200_OK,
    summary="Suspend a driver (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def suspend_driver(
    driver_id: uuid.UUID,
    service: DriverService = Depends(_get_driver_service),
) -> DriverOut:
    driver = await service.suspend(driver_id)
    return DriverOut.model_validate(driver)


@router.patch(
    "/{driver_id}/availability",
    response_model=DriverOut,
    status_code=status.HTTP_200_OK,
    summary="Update driver availability (Admin or Driver)",
)
async def update_availability(
    driver_id: uuid.UUID,
    data: DriverAvailabilityUpdate,
    current_user: User = Depends(get_current_user),
    service: DriverService = Depends(_get_driver_service),
) -> DriverOut:
    if current_user.role not in ("admin", "driver"):
        raise ForbiddenException("Only admins and drivers can update availability")
    if current_user.role == "driver":
        driver = await service.get_by_id(driver_id)
        if driver.user_id != current_user.id:
            raise ForbiddenException("Drivers can only update their own availability")
    driver = await service.update_availability(driver_id, data.availability_status)
    return DriverOut.model_validate(driver)
