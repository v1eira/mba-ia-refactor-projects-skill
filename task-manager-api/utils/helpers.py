"""Constantes e helpers compartilhados (validação, datas, formatação).

As constantes abaixo são a fonte única das regras antes duplicadas nas
rotas; controllers e models devem importá-las daqui.
"""

import logging
import re
import uuid
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

VALID_STATUSES = ["pending", "in_progress", "done", "cancelled"]
VALID_ROLES = ["user", "admin", "manager"]
MAX_TITLE_LENGTH = 200
MIN_TITLE_LENGTH = 3
MIN_PASSWORD_LENGTH = 4
DEFAULT_PRIORITY = 3
MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_COLOR = "#000000"

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")


def utcnow() -> datetime:
    """Agora em UTC (naive, compatível com as colunas DateTime do SQLite).

    Substitui `datetime.utcnow()`, deprecated desde o Python 3.12.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_date(date_obj):
    return str(date_obj) if date_obj else None


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email) -> bool:
    return bool(email) and EMAIL_REGEX.match(email) is not None


def sanitize_string(s):
    return s.strip() if s else s


def generate_id() -> str:
    return str(uuid.uuid4())


def log_action(action, details=None):
    logger.info("ACTION: %s%s", action, f" | DETAILS: {details}" if details else "")


def parse_date(date_string):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_string, fmt)
        except (ValueError, TypeError):
            continue
    return None


def is_valid_color(color) -> bool:
    return bool(color) and len(color) == 7 and color[0] == "#"


def process_task_data(data, existing_task=None):
    """Valida/normaliza payload de task. Retorna (dados, erro)."""
    result = {}

    if "title" in data:
        title = data["title"].strip() if data["title"] else ""
        if not title:
            return None, "Título não pode ser vazio"
        if not MIN_TITLE_LENGTH <= len(title) <= MAX_TITLE_LENGTH:
            return None, f"Título deve ter entre {MIN_TITLE_LENGTH} e {MAX_TITLE_LENGTH} caracteres"
        result["title"] = title

    if "description" in data:
        result["description"] = data["description"]

    if "status" in data:
        if data["status"] not in VALID_STATUSES:
            return None, "Status inválido"
        result["status"] = data["status"]

    if "priority" in data:
        try:
            priority = int(data["priority"])
        except (ValueError, TypeError):
            return None, "Prioridade inválida"
        if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
            return None, f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}"
        result["priority"] = priority

    if "due_date" in data:
        if data["due_date"]:
            parsed = parse_date(data["due_date"])
            if parsed is None:
                return None, "Data inválida"
            result["due_date"] = parsed
        else:
            result["due_date"] = None

    if "tags" in data:
        tags = data["tags"]
        result["tags"] = ",".join(tags) if isinstance(tags, list) else tags

    return result, None
