import logging
from app.tasks.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def send_email_notification(self, to_email: str, subject: str, body: str):
    try:
        import smtplib
        from email.mime.text import MIMEText

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = settings.MAIL_FROM
        msg["To"] = to_email

        with smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT) as server:
            server.starttls()
            server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent to {to_email}")
        return {"status": "sent", "to": to_email}
    except Exception as exc:
        logger.error(f"Email send failed for {to_email}: {exc}")
        raise self.retry(exc=exc)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def send_push_notification(self, user_id: str, title: str, body: str):
    try:
        # Placeholder for FCM/APNs integration
        logger.info(f"Push notification to {user_id}: {title} - {body}")
        return {"status": "sent", "user_id": user_id}
    except Exception as exc:
        logger.error(f"Push notification failed for {user_id}: {exc}")
        raise self.retry(exc=exc)