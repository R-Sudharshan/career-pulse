import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

EMAIL = re.compile(r"[A-Za-z0-9_+.%'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
CHAT_ID = re.compile(r"-?[1-9][0-9]{0,18}")


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: Literal["email", "telegram"] = "email"
    destination: str = Field("", max_length=254)
    alerts: bool = False
    digest: bool = False
    alert_threshold: int = Field(85, ge=0, le=100)
    digest_threshold: int = Field(70, ge=0, le=100)

    @model_validator(mode="after")
    def validate_destination(self):
        if self.destination or self.alerts or self.digest:
            pattern = EMAIL if self.channel == "email" else CHAT_ID
            if not pattern.fullmatch(self.destination):
                raise ValueError(
                    "Enter a single email address or numeric Telegram chat ID"
                )
        return self
