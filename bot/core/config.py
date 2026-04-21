"""پیکربندی مرکزی پروژه بر پایه Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """تمام متغیرهای محیطی در اینجا تعریف می‌شوند."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ───── Bot ─────
    bot_token: SecretStr
    bot_username: str = "arminvpn_bot"
    bot_language: Literal["fa", "en"] = "fa"
    superadmin_ids: list[int] = Field(default_factory=list)
    support_username: str = "@support"

    # ───── MySQL ─────
    mysql_host: str = "mysql"
    mysql_port: int = 3306
    mysql_db: str = "arminbot"
    mysql_user: str = "armin"
    mysql_password: SecretStr
    db_pool_min: int = 5
    db_pool_max: int = 20

    # ───── Redis ─────
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: SecretStr | None = None

    # ───── Security ─────
    fernet_key: SecretStr
    hmac_secret: SecretStr

    # ───── Payments ─────
    card_number: str = ""
    card_holder: str = ""
    crypto_provider: Literal["oxapay", "nowpayments", "cryptomus", "none"] = "none"
    crypto_api_key: SecretStr | None = None

    # ───── Referral ─────
    referral_commission_pct: int = 10

    # ───── Rate limiting ─────
    rate_limit_per_minute: int = 30

    # ───── Observability ─────
    log_level: str = "INFO"
    sentry_dsn: str | None = None
    healthcheck_port: int = 8080

    # ───── Derived ─────
    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.mysql_user}:"
            f"{self.mysql_password.get_secret_value()}@"
            f"{self.mysql_host}:{self.mysql_port}/{self.mysql_db}"
            f"?charset=utf8mb4"
        )

    @property
    def sync_database_url(self) -> str:
        """برای Alembic استفاده می‌شود."""
        return (
            f"mysql+pymysql://{self.mysql_user}:"
            f"{self.mysql_password.get_secret_value()}@"
            f"{self.mysql_host}:{self.mysql_port}/{self.mysql_db}"
            f"?charset=utf8mb4"
        )

    @property
    def redis_url(self) -> str:
        pwd = (
            f":{self.redis_password.get_secret_value()}@"
            if self.redis_password and self.redis_password.get_secret_value()
            else ""
        )
        return f"redis://{pwd}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @field_validator("superadmin_ids", mode="before")
    @classmethod
    def _split_admin_ids(cls, v: object) -> list[int]:
        if v is None or v == "":
            return []
        if isinstance(v, str):
            # حذف کامنت inline بعد از # (مثلا: "111,222  # my ids")
            clean = v.split("#", 1)[0].strip()
            ids: list[int] = []
            for x in clean.split(","):
                x = x.strip()
                if not x:
                    continue
                try:
                    ids.append(int(x))
                except ValueError:
                    continue
            return ids
        if isinstance(v, list):
            out: list[int] = []
            for x in v:
                try:
                    out.append(int(x))
                except (ValueError, TypeError):
                    continue
            return out
        return []


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """نمونهٔ Singleton تنظیمات را برمی‌گرداند."""
    return Settings()  # type: ignore[call-arg]
