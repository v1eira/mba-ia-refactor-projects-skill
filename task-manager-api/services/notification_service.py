"""Serviço de notificações por e-mail.

Credenciais SMTP vêm da configuração/ambiente — nunca hardcoded. Sem
`SMTP_USER`/`SMTP_PASSWORD` configurados, o envio é apenas registrado em
log (ambiente de desenvolvimento), sem tentar conectar.
"""

import logging
import smtplib

from config.settings import settings
from utils.helpers import utcnow

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, cfg=settings):
        self.notifications = []
        self.email_host = cfg.smtp_host
        self.email_port = cfg.smtp_port
        self.email_user = cfg.smtp_user
        self.email_password = cfg.smtp_password

    @property
    def _configured(self) -> bool:
        return bool(self.email_user and self.email_password)

    def send_email(self, to, subject, body):
        if not self._configured:
            logger.info("SMTP não configurado; e-mail para %s apenas registrado: %s", to, subject)
            return False
        try:
            with smtplib.SMTP(self.email_host, self.email_port) as server:
                server.starttls()
                server.login(self.email_user, self.email_password)
                message = f"Subject: {subject}\n\n{body}"
                server.sendmail(self.email_user, to, message)
            logger.info("Email enviado para %s", to)
            return True
        except Exception:
            logger.exception("Erro ao enviar email para %s", to)
            return False

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        self.send_email(user.email, subject, body)
        self.notifications.append(
            {
                "type": "task_assigned",
                "user_id": user.id,
                "task_id": task.id,
                "timestamp": utcnow(),
            }
        )

    def notify_task_overdue(self, user, task):
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id):
        return [n for n in self.notifications if n["user_id"] == user_id]
