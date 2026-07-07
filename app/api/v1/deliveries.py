import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User, UserRole
from app.schemas.delivery import (
    DeliveryCreate, DeliveryUpdate, DeliveryOut, DeliveryAssign, DeliveryStatusUpdate,
)
from app.schemas.route_assignment import RouteAssignmentOut
from app.services.delivery_service import DeliveryService
from app.utils.pagination import PageParams, PaginatedResponse, pagination_params
from app.utils.filters import DeliveryFilterParams

router = APIRouter(prefix="/deliveries", tags=["Deliveries"])


@router.post("/", response_model=DeliveryOut, status_code=status.HTTP_201_CREATED)
async def create_delivery(
    payload: DeliveryCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_roles(UserRole.dispatcher)),
):
    service = DeliveryService(db)
    return await service.create_delivery(payload, created_by=current_user.id)


@router.get("/", response_model=PaginatedResponse[DeliveryOut])
async def list_deliveries(
    db: AsyncSession = Depends(get_async_session),
    params: PageParams = Depends(pagination_params),
    filters: DeliveryFilterParams = Depends(),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.dispatcher)),
):
    service = DeliveryService(db)
    items, total = await service.list_deliveries(params, filters)
    return PaginatedResponse.build(items, total, params)


@router.get("/{delivery_id}", response_model=DeliveryOut)
async def get_delivery(
    delivery_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user),
):
    service = DeliveryService(db)
    return await service.get_delivery(delivery_id)


@router.put("/{delivery_id}", response_model=DeliveryOut)
async def update_delivery(
    delivery_id: uuid.UUID,
    payload: DeliveryUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_roles(UserRole.dispatcher)),
):
    service = DeliveryService(db)
    return await service.update_delivery(delivery_id, payload)


@router.delete("/{delivery_id}", response_model=DeliveryOut)
async def cancel_delivery(
    delivery_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_roles(UserRole.dispatcher, UserRole.admin)),
):
    service = DeliveryService(db)
    return await service.cancel_delivery(delivery_id)


@router.post("/{delivery_id}/assign", response_model=RouteAssignmentOut)
async def assign_delivery(
    delivery_id: uuid.UUID,
    payload: DeliveryAssign,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_roles(UserRole.dispatcher)),
):
    service = DeliveryService(db)
    return await service.assign_delivery(delivery_id, payload, assigned_by=current_user.id)


@router.post("/{delivery_id}/reassign", response_model=RouteAssignmentOut)
async def reassign_delivery(
    delivery_id: uuid.UUID,
    payload: DeliveryAssign,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_roles(UserRole.dispatcher)),
):
    service = DeliveryService(db)
    return await service.reassign_delivery(delivery_id, payload, assigned_by=current_user.id)


@router.patch("/{delivery_id}/status", response_model=DeliveryOut)
async def update_delivery_status(
    delivery_id: uuid.UUID,
    payload: DeliveryStatusUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_roles(UserRole.driver, UserRole.dispatcher)),
):
    service = DeliveryService(db)
    return await service.update_status(delivery_id, payload.delivery_status)
