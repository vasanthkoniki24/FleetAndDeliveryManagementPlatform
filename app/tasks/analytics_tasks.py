import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task
def recompute_analytics_cache():
    try:
        import asyncio
        from redis.asyncio import Redis
        from app.core.database import AsyncSessionLocal
        from app.core.config import settings
        from app.services.analytics_service import AnalyticsService

        async def _run():
            redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
            async with AsyncSessionLocal() as db:
                service = AnalyticsService(db, redis)
                await service.cache.delete("analytics:dashboard")
                await service.cache.delete("analytics:drivers")
                await service.get_dashboard()
                await service.get_driver_performance()
            await redis.close()

        asyncio.run(_run())
        logger.info("Analytics cache recomputed")
        return {"status": "ok"}
    except Exception as exc:
        logger.error(f"Analytics recompute failed: {exc}")
        return {"status": "failed", "error": str(exc)}


@celery_app.task
def detect_delayed_deliveries():
    try:
        import asyncio
        from datetime import datetime, timezone, timedelta
        from sqlalchemy import select
        from app.core.database import AsyncSessionLocal
        from app.models.delivery import Delivery, DeliveryStatus
        from app.models.notification import NotificationType
        from app.services.notification_service import NotificationService
        from app.tasks.notification_tasks import send_push_notification

        async def _run():
            async with AsyncSessionLocal() as db:
                threshold = datetime.now(timezone.utc) - timedelta(hours=2)
                result = await db.execute(
                    select(Delivery).where(
                        Delivery.delivery_status.in_(
                            [DeliveryStatus.assigned, DeliveryStatus.picked_up, DeliveryStatus.in_transit]
                        ),
                        Delivery.scheduled_time.isnot(None),
                        Delivery.scheduled_time < threshold,
                    )
                )
                delayed = result.scalars().all()

                notif_service = NotificationService(db)
                for delivery in delayed:
                    await notif_service.create_notification(
                        user_id=delivery.created_by,
                        message=f"Delivery {delivery.order_number} is delayed.",
                        notif_type=NotificationType.delayed,
                        delivery_id=delivery.id,
                    )
                    send_push_notification.delay(
                        str(delivery.created_by),
                        "Delivery Delayed",
                        f"Order {delivery.order_number} is running late.",
                    )
                return len(delayed)

        count = asyncio.run(_run())
        logger.info(f"Delayed delivery check complete: {count} flagged")
        return {"status": "ok", "delayed_count": count}
    except Exception as exc:
        logger.error(f"Delayed delivery detection failed: {exc}")
        return {"status": "failed", "error": str(exc)}