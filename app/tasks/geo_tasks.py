import logging
from app.tasks.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2, default_retry_delay=10)
def check_geo_fence(self, delivery_id: str, current_lat: float, current_lng: float):
    """
    Runs on every location push. Checks proximity to pickup/delivery coordinates
    and auto-triggers PICKED_UP / DELIVERED status if within the configured radius.
    """
    try:
        import asyncio
        from sqlalchemy import select
        from app.core.database import AsyncSessionLocal
        from app.models.delivery import Delivery, DeliveryStatus
        from app.utils.geo import is_within_geo_fence

        async def _run():
            async with AsyncSessionLocal() as db:
                result = await db.execute(select(Delivery).where(Delivery.id == delivery_id))
                delivery = result.scalar_one_or_none()
                if not delivery:
                    logger.warning(f"Geo-fence check: delivery {delivery_id} not found")
                    return

                radius = settings.GEO_FENCE_RADIUS_METERS

                if delivery.delivery_status == DeliveryStatus.assigned and is_within_geo_fence(
                    current_lat, current_lng, delivery.pickup_lat, delivery.pickup_lng, radius
                ):
                    from datetime import datetime, timezone
                    delivery.delivery_status = DeliveryStatus.picked_up
                    delivery.picked_up_at = datetime.now(timezone.utc)
                    await db.commit()
                    logger.info(f"Delivery {delivery_id} auto-marked PICKED_UP")

                elif delivery.delivery_status == DeliveryStatus.in_transit and is_within_geo_fence(
                    current_lat, current_lng, delivery.delivery_lat, delivery.delivery_lng, radius
                ):
                    from datetime import datetime, timezone
                    delivery.delivery_status = DeliveryStatus.delivered
                    delivery.delivered_at = datetime.now(timezone.utc)
                    await db.commit()
                    logger.info(f"Delivery {delivery_id} auto-marked DELIVERED")

        asyncio.run(_run())
    except Exception as exc:
        logger.error(f"Geo-fence check failed for {delivery_id}: {exc}")
        raise self.retry(exc=exc)