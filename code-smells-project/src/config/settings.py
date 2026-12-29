"""Configuração da aplicação.

Único lugar que lê variáveis de ambiente. Os defaults são apenas para
desenvolvimento local; em produção, injete valores reais pelo ambiente
(ver `.env.example`).
"""

import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    secret_key: str = os.environ.get("SECRET_KEY", "dev-only-change-me")
    debug: bool = _env_bool("DEBUG", False)
    host: str = os.environ.get("HOST", "0.0.0.0")
    port: int = int(os.environ.get("PORT", "5000"))
    database_path: str = os.environ.get("DATABASE_PATH", "loja.db")
    cors_origins: str = os.environ.get("CORS_ORIGINS", "*")
    # Endpoints administrativos (reset/query) ficam desligados por padrão.
    enable_admin_endpoints: bool = _env_bool("ENABLE_ADMIN_ENDPOINTS", False)
    admin_token: str = os.environ.get("ADMIN_TOKEN", "")


settings = Settings()
