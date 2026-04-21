"""اسکیماهای مربوط به client/account در پنل."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ClientConfig(BaseModel):
    """اسکیمای client در 3x-ui (مطابق فیلدهای panel)."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="UUID کلاینت")
    email: str
    flow: str = ""
    limit_ip: int = Field(0, alias="limitIp")
    total_gb: int = Field(0, alias="totalGB")  # بر حسب بایت، طبق API 3x-ui
    expiry_time: int = Field(0, alias="expiryTime")  # میلی‌ثانیه epoch
    enable: bool = True
    tg_id: str = Field("", alias="tgId")
    sub_id: str = Field("", alias="subId")
    reset: int = 0

    def to_panel_dict(self) -> dict[str, object]:
        return self.model_dump(by_alias=True)


class TrafficInfo(BaseModel):
    """اطلاعات مصرف ترافیک یک کلاینت."""

    email: str
    up: int = 0
    down: int = 0
    total: int = 0  # مجموع سقف مجاز (bytes)
    expiry_time: int = Field(0, alias="expiryTime")
    enable: bool = True

    model_config = ConfigDict(populate_by_name=True)

    @property
    def used_bytes(self) -> int:
        return self.up + self.down

    @property
    def used_gb(self) -> float:
        return round(self.used_bytes / (1024**3), 2)
