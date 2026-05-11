from pydantic_settings import BaseSettings

MIN_JWT_SECRET_LENGTH = 32
KNOWN_WEAK_JWT_SECRETS = frozenset(
    {
        "dev-secret-change-in-production",
        "dev-secret",
        "change-me-to-a-strong-secret",
        "change-me-to-a-random-32-plus-character-secret",
    }
)


def validate_jwt_secret_key(secret: str) -> str:
    normalized = secret.strip()
    if not normalized:
        raise RuntimeError("JWT_SECRET_KEY must be set")
    if normalized != secret:
        raise RuntimeError("JWT_SECRET_KEY must not have leading or trailing whitespace")
    if normalized.casefold() in KNOWN_WEAK_JWT_SECRETS:
        raise RuntimeError("JWT_SECRET_KEY must be changed from the default value")
    if len(normalized) < MIN_JWT_SECRET_LENGTH:
        raise RuntimeError(f"JWT_SECRET_KEY must be at least {MIN_JWT_SECRET_LENGTH} characters")
    return normalized


class Settings(BaseSettings):
    app_name: str = "annotation-workbench"
    env: str = "development"
    database_url: str = "sqlite:///./data/app.db"
    jwt_secret_key: str = ""
    jwt_issuer: str = "annolite"
    jwt_audience: str = "annolite-api"
    jwt_expire_minutes: int = 120
    auth_max_failed_attempts: int = 5
    auth_lockout_minutes: int = 15
    cors_origins: list[str] = ["http://localhost:5173"]
    max_upload_size_mb: int = 10

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
settings.jwt_secret_key = validate_jwt_secret_key(settings.jwt_secret_key)
