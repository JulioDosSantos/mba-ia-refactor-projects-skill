"""Email notification service.

Note: this service is not currently wired to any controller. It exists
as scaffolding for future task-assignment and overdue notifications.
Configuration is now injected (no hardcoded SMTP credentials).
"""
import logging
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, host: str, port: int, user: str, password: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.notifications: list[dict] = []

    def send_email(self, to: str, subject: str, body: str) -> bool:
        if not self.user or not self.password:
            logger.warning("SMTP credentials not configured; skipping email to %s", to)
            return False
        message = EmailMessage()
        message["From"] = self.user
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        try:
            with smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                server.login(self.user, self.password)
                server.send_message(message)
            logger.info("Email sent to %s", to)
            return True
        except smtplib.SMTPException as exc:
            logger.error("Failed to send email to %s: %s", to, exc)
            return False

    def notify_task_assigned(self, user, task) -> None:
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        self.send_email(user.email, subject, body)
        self.notifications.append(
            {
                "type": "task_assigned",
                "user_id": user.id,
                "task_id": task.id,
                "timestamp": datetime.now(timezone.utc),
            }
        )

    def notify_task_overdue(self, user, task) -> None:
        subject = f"Task atrasada: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' está atrasada!\n\n"
            f"Data limite: {task.due_date}"
        )
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id: int) -> list[dict]:
        return [n for n in self.notifications if n["user_id"] == user_id]
