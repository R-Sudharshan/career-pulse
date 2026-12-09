import re

from backend.matching.skills import mentions, plain


def location_score(
    locations: list[str], relocation: bool, posting: str
) -> tuple[int | None, str, bool]:
    place = plain(posting)
    if not locations or place in {
        "",
        "unspecified",
        "various",
        "multiple locations",
        "tbd",
    }:
        return None, "Location unknown or no preference", False
    if any(mentions(place, city) for city in locations):
        return 100, "Preferred location", False
    if place in {"remote", "worldwide remote", "remote worldwide"}:
        return 100, "Remote", False
    if "remote" in place or not re.fullmatch(r"[\w .'-]+(?:, [\w .'-]+)*", place):
        return None, "Check location eligibility", False
    if relocation:
        return 50, "Relocation needed", False
    return 0, "Outside preferred locations; relocation declined", True
