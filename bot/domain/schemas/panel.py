"""اسکیماهای پاسخ‌های پنل 3x-ui."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class InboundInfo(BaseModel):
    """نمای کوتاه یک inbound در لیست."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    id: int
    remark: str = ""
    protocol: str
    port: int
    enable: bool = True
    total: int = 0
    expiry_time: int = Field(0, alias="expiryTime")
    up: int = 0
    down: int = 0
    tag: str = ""


class InboundDetail(InboundInfo):
    """نمای کامل یک inbound همراه کلاینت‌ها و تنظیمات."""

    settings: str = ""
    stream_settings: str = Field("", alias="streamSettings")
    sniffing: str = ""
    client_stats: list[dict[str, Any]] = Field(default_factory=list, alias="clientStats")


class ServerStats(BaseModel):
    """آمار منبع سرور پنل."""

    model_config = ConfigDict(extra="allow")

    cpu: float = 0.0
    mem_current: int = 0
    mem_total: int = 0
    uptime: int = 0
    xray_version: str = ""
