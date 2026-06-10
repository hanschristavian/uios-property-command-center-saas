from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "UIOS Property Command Center SaaS")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    app_env: str = os.getenv("APP_ENV", "local")
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://uios:uios_dev_password@localhost:5432/uios_property")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    dev_auth_enabled: bool = os.getenv("DEV_AUTH_ENABLED", "true").lower() == "true"
    default_dev_org_id: str = os.getenv("DEFAULT_DEV_ORG_ID", "00000000-0000-0000-0000-000000000001")
    default_dev_actor_id: str = os.getenv("DEFAULT_DEV_ACTOR_ID", "00000000-0000-0000-0000-000000000101")
    waba_inbound_enabled: bool = os.getenv("WABA_INBOUND_ENABLED", "false").lower() == "true"
    waba_outbound_enabled: bool = os.getenv("WABA_OUTBOUND_ENABLED", "false").lower() == "true"
    auth_email_delivery_mode: str = os.getenv("AUTH_EMAIL_DELIVERY_MODE", "manual").lower()
    auth_email_from: str = os.getenv("AUTH_EMAIL_FROM", "no-reply@example.test")
    auth_email_base_url: str = os.getenv("AUTH_EMAIL_BASE_URL", "http://localhost:3000")


settings = Settings()
