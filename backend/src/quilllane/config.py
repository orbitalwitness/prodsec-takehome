from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://quilllane:quilllane@db:5432/quilllane"
    upload_dir: str = "uploads"
    max_upload_size: int = 25 * 1024 * 1024
    session_hours: int = 12
    mail_webhook_secret: str = "local-mail-webhook-secret"
    mail_domain: str = "mail.quilllane.example"
    sandbox_url: str = "http://sandbox:8100"
    # Hosts the web tool may reach even though they resolve to a private address.
    web_fetch_allow_hosts: str = "canary"


settings = Settings()
