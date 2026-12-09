import re
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from backend.matching.profile import Amount, CareerProfile


class PayRange(BaseModel):
    low: Amount
    high: Amount
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    period: str
    state: Literal["employer_disclosed", "estimated"] = "employer_disclosed"

    @model_validator(mode="after")
    def ordered(self):
        if self.high < self.low:
            raise ValueError("Inverted pay range")
        return self


# Require an explicit currency, range and annual period; a bare '$' is ambiguous.
ANNUAL_RANGE = re.compile(
    r"\b(?:base )?salary(?: range)?\s*:\s*([a-z]{3})\s+([\d,]+)\s*[-–]\s*([\d,]+)\s*(?:per year|annually|/year)\b",
    re.IGNORECASE,
)


def disclosed_annual_range(text: str) -> PayRange | None:
    ranges = ANNUAL_RANGE.findall(text)
    if len(ranges) != 1:
        return None
    currency, low, high = ranges[0]
    return PayRange(
        currency=currency.upper(),
        low=low.replace(",", ""),
        high=high.replace(",", ""),
        period="yearly",
    )


def salary_score(
    profile: CareerProfile, pay: PayRange | None
) -> tuple[int | None, str, bool]:
    if not pay:
        return None, "No salary disclosed", False
    if pay.currency != profile.currency or pay.period != "yearly":
        return None, "Currency or pay period is not comparable", False
    minimum, preferred = profile.salary_min, profile.salary_preferred
    if minimum is None and preferred is None:
        return None, "No salary preference", False
    if minimum is not None and pay.high < minimum:
        return 0, "Range below minimum", pay.state == "employer_disclosed"
    if minimum is not None and pay.low < minimum:
        return 50, "Range overlaps minimum", False
    if preferred is not None and pay.low < preferred:
        return (
            75 if pay.high >= preferred else 50,
            "Preferred pay not guaranteed",
            False,
        )
    return 100, "Meets salary preference", False
