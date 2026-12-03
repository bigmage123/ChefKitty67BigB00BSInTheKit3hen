from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


BACKEND_DIR = Path(__file__).resolve().parents[2]


class RunConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False


class DatabaseConfig(BaseModel):
    url: str
    echo: bool = True
    future: bool = True


class AccessTokenConfig(BaseModel):
    lifetime_seconds: int = 3600
    reset_password_token_secret: str = "RESET_PASSWORD_SECRET"
    verification_token_secret: str = "VERIFICATION_SECRET"


class AuthConfig(BaseModel):
    cookie_max_age: int = 3600
    cookie_secure: bool = False
    cookie_samesite: str = "lax"


class EmailConfig(BaseModel):
    enabled: bool = False
    host: str = ""
    port: int = 587
    username: str = ""
    password: str = ""
    use_tls: bool = True
    use_ssl: bool = False
    from_email: str = ""
    from_name: str = "ChefKitty"
    verification_url: str = "http://localhost:5173/verify-email"
    reset_password_url: str = "http://localhost:5173/reset-password"


class OpenRouterConfig(BaseModel):
    api_key: str = ""
    model: str = "openrouter/free"
    base_url: str = "https://openrouter.ai/api/v1"
    timeout_seconds: float = Field(60, gt=0)


class UrlPrefix(BaseModel):
    prefix: str = "/api"
    auth: str = "/auth"
    users: str = "/users"
    bearer_token_url: str = "/api/auth/login"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_DIR / ".env.template"), str(BACKEND_DIR / ".env")),
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
    )
    run: RunConfig = RunConfig()
    url: UrlPrefix = UrlPrefix()
    db: DatabaseConfig
    access_token: AccessTokenConfig = AccessTokenConfig()
    auth: AuthConfig = AuthConfig()
    email: EmailConfig = EmailConfig()
    openrouter: OpenRouterConfig = OpenRouterConfig()


settings = Settings()
