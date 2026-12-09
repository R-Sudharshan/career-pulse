import re

from backend.matching.skills import mentions

EXPERIENCE_GAP = 3
YEARS = re.compile(
    r"\b(?:requires?|required:|minimum(?: of)?|at least)\s+(\d{1,2})\+? years? (?:of )?experience\b|\b(\d{1,2})\+? years? (?:of )?experience required\b"
)
CERTIFICATIONS = ("CISSP", "PMP", "CPA", "CCNA", "AWS Certified Solutions Architect")


def experience_score(
    text: str, years: int | None
) -> tuple[int | None, int | None, bool]:
    positive = re.sub(r"\b(?:not|never) requir(?:e|es)\b", "", text)
    required = max((int(a or b) for a, b in YEARS.findall(positive)), default=None)
    if required is None or years is None:
        return None, required, False
    gap = required - years
    return (
        (100 if gap <= 0 else round(100 * years / required)),
        required,
        gap >= EXPERIENCE_GAP,
    )


def missing_certifications(text: str, held: list[str]) -> list[str]:
    owned = {name.casefold() for name in held}
    return [
        name
        for name in CERTIFICATIONS
        if name.casefold() not in owned
        and any(
            mentions(text, phrase)
            for phrase in (
                f"{name} required",
                f"{name} certification required",
                f"must hold {name}",
            )
        )
    ]
