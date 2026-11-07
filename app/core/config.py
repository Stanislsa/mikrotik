"""Central configuration with validated and masked secrets."""
import secrets
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Controle Acces Universite"
    app_env: Literal["development", "test", "production"] = "development"
    app_timezone: str = "Africa/Abidjan"

    # Development gets an ephemeral key; production requires an explicit durable key.
    secret_key: SecretStr | None = Field(default=None, repr=False)
    database_url: str = Field(default="sqlite:///./access_control.db", repr=False)

    bootstrap_admin_matricule: str = "admin"
    bootstrap_admin_password: SecretStr | None = Field(default=None, repr=False)

    router_mode: Literal["dry_run", "mock", "real"] = "dry_run"
    mock_router_scenario: str = "success"
    access_event_retention_days: int = Field(default=0, ge=0)

    router_protocol: Literal["api_ssl", "rest_https"] = "api_ssl"
    router_host: str = ""
    router_port: int = Field(default=8729, gt=0, le=65535)
    router_username: str = ""
    router_password: SecretStr | None = Field(default=None, repr=False)
    router_verify_tls: bool = True

    freeradius_api_token: SecretStr | None = Field(default=None, repr=False)
    freeradius_host: str = ""
    freeradius_port: int = Field(default=2083, gt=0, le=65535)

    @model_validator(mode="after")
    def validate_security_configuration(self):
        secret = self.secret_key.get_secret_value().strip() if self.secret_key else ""
        password = self.bootstrap_admin_password.get_secret_value().strip() if self.bootstrap_admin_password else ""

        if not secret:
            if self.app_env == "production":
                raise ValueError("SECRET_KEY must be configured in production")
            self.secret_key = SecretStr(secrets.token_urlsafe(48))

        if not password:
            self.bootstrap_admin_password = None

        if self.app_env == "production":
            secret = self.secret_key.get_secret_value()
            password = self.bootstrap_admin_password.get_secret_value() if self.bootstrap_admin_password else ""
            placeholders = {
                "change-me-before-use",
                "changeme",
                "replace_locally",
                "password",
                "example",
            }
            secret_lower = secret.lower()
            password_lower = password.lower()
            if len(secret) < 32 or secret_lower in placeholders or secret_lower.startswith(("change-me-", "replace-with-")):
                raise ValueError("SECRET_KEY must be unique and at least 32 characters")
            if len(password) < 16 or password_lower in placeholders or password_lower.startswith(("change-me-", "replace-with-")):
                raise ValueError("BOOTSTRAP_ADMIN_PASSWORD must be unique and at least 16 characters")
            if not self.database_url.startswith(("postgresql://", "postgresql+psycopg://")):
                raise ValueError("PostgreSQL is required in production")
        return self


settings = Settings()
