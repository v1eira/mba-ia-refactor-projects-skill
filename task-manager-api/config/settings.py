"""Configuração da aplicação: único lugar que lê variáveis de ambiente.

Defaults apenas de desenvolvimento; segredos reais vêm do ambiente
(ver `.env.example`).
"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    secret_key: str = os.environ.get("SECRET_KEY", "dev-only-change-me")
    database_uri: str = os.environ.get("DATABASE_URL", "sqlite:///tasks.db")
    debug: bool = _env_bool("DEBUG", False)
    host: str = os.environ.get("HOST", "0.0.0.0")
    port: int = int(os.environ.get("PORT", "5000"))
    cors_origins: str = os.environ.get("CORS_ORIGINS", "*")
    smtp_host: str = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port: int = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user: str = os.environ.get("SMTP_USER", "")
    smtp_password: str = os.environ.get("SMTP_PASSWORD", "")


settings = Settings()
