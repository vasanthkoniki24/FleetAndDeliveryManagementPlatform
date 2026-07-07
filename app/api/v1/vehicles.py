import uuid
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_role, CommonQueryParams
from app.schemas.vehicle import VehicleCreate, VehicleUpdate, VehicleOut
from app.services.vehicle_service import VehicleService
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


def _get_vehicle_service(db: AsyncSession = Depends(get_db)) -> VehicleService:
    return VehicleService(session=db)


@router.post(
    "/",
    response_model=VehicleOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new vehicle (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def add_vehicle(
    data: VehicleCreate,
    service: VehicleService = Depends(_get_vehicle_service),
) -> VehicleOut:
    vehicle = await service.create(data)
    return VehicleOut.model_validate(vehicle)


@router.get(
    "/",
    response_model=PaginatedResponse[VehicleOut],
    status_code=status.HTTP_200_OK,
    summary="List all vehicles (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def list_vehicles(
    params: CommonQueryParams = Depends(),
    vehicle_type: str | None = Query(default=None, description="Filter by vehicle type"),
    service: VehicleService = Depends(_get_vehicle_service),
) -> PaginatedResponse[VehicleOut]:
    vehicles, total = await service.get_all(
        skip=params.skip,
        limit=params.limit,
        status=params.status,
        vehicle_type=vehicle_type,
    )
    items = [VehicleOut.model_validate(v) for v in vehicles]
    return PaginatedResponse[VehicleOut](
        items=items,
        total=total,
        skip=params.skip,
        limit=params.limit,
    )


@router.get(
    "/{vehicle_id}",
    response_model=VehicleOut,
    status_code=status.HTTP_200_OK,
    summary="Get vehicle by ID (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def get_vehicle(
    vehicle_id: uuid.UUID,
    service: VehicleService = Depends(_get_vehicle_service),
) -> VehicleOut:
    vehicle = await service.get_by_id(vehicle_id)
    return VehicleOut.model_validate(vehicle)


@router.put(
    "/{vehicle_id}",
    response_model=VehicleOut,
    status_code=status.HTTP_200_OK,
    summary="Update vehicle (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def update_vehicle(
    vehicle_id: uuid.UUID,
    data: VehicleUpdate,
    service: VehicleService = Depends(_get_vehicle_service),
) -> VehicleOut:
    vehicle = await service.update(vehicle_id, data)
    return VehicleOut.model_validate(vehicle)


@router.delete(
    "/{vehicle_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove vehicle (Admin only)",
    dependencies=[Depends(require_role("admin"))],
)
async def delete_vehicle(
    vehicle_id: uuid.UUID,
    service: VehicleService = Depends(_get_vehicle_service),
) -> None:
    await service.delete(vehicle_id)
