import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings


def test_development_without_configured_secrets_uses_ephemeral_key():
    first = Settings(_env_file=None)
    second = Settings(_env_file=None)

    assert first.secret_key is not None
    assert len(first.secret_key.get_secret_value()) >= 32
    assert first.secret_key != second.secret_key
    assert first.bootstrap_admin_password is None


def test_production_rejects_missing_secrets():
    with pytest.raises(ValidationError):
        Settings(app_env="production", _env_file=None)


def test_production_accepts_explicit_strong_secrets_and_postgres():
    settings = Settings(
        app_env="production",
        secret_key=SecretStr("a" * 48),
        bootstrap_admin_password=SecretStr("A-Unique-Test-Password-For-Tests-2026"),
        database_url="postgresql+psycopg://test:test@localhost/test",
        _env_file=None,
    )

    assert settings.app_env == "production"


def test_secret_values_are_not_in_settings_repr():
    sentinel = "not-for-log-test-value"
    settings = Settings(secret_key=SecretStr(sentinel), _env_file=None)

    assert sentinel not in repr(settings)
