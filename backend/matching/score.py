from pydantic import BaseModel

from backend.matching.explain import recommend
from backend.matching.location import location_score
from backend.matching.profile import CareerProfile
from backend.matching.requirements import experience_score, missing_certifications
from backend.matching.salary import PayRange, salary_score
from backend.matching.skills import mentions, plain, skill_score


class Explanation(BaseModel):
    matched_skills: list[str]
    missing_skills: list[str]
    matched_roles: list[str]
    location: str
    salary: str
    pay: PayRange | None
    required_years: int | None
    missing_certifications: list[str]
    exclusions: list[str]
    recommendation: str


class Result(BaseModel):
    dimensions: dict[str, float | None]
    total: float | None
    salary_state: str
    disqualified: bool
    explanation: Explanation


def average(scores: dict, weights: dict) -> float | None:
    known = {
        key: value
        for key, value in scores.items()
        if value is not None and weights[key]
    }
    if not known:
        return None
    return round(
        sum(value * weights[key] for key, value in known.items())
        / sum(weights[key] for key in known),
        1,
    )


def score(
    profile: CareerProfile,
    title: str,
    location: str,
    description: str,
    pay: PayRange | None,
) -> Result:
    title, text = plain(title), plain(description)
    skills, matched, missing = skill_score(profile.skills, f"{title} {text}")
    roles = [role for role in profile.roles if mentions(title, role)]
    place, verdict, outside = location_score(
        profile.locations, profile.relocation, location
    )
    salary, salary_note, below = salary_score(profile, pay)
    years, required, gap = experience_score(text, profile.years)
    certs = missing_certifications(text, profile.certifications)
    failed = {
        "location": verdict if outside else "",
        "salary": salary_note if below else "",
        "experience": f"Requires {required} years" if gap else "",
        "certification": ", ".join(certs),
    }
    reasons = [
        reason
        for key, reason in failed.items()
        if reason and getattr(profile.constraints, key)
    ]
    dims = {
        "skills": skills,
        "role": (100 if roles else 0) if profile.roles else None,
        "location": place,
        "salary": salary,
        "experience": years,
    }
    total = 0 if reasons else average(dims, profile.weights.model_dump())
    explanation = Explanation(
        matched_skills=matched,
        missing_skills=missing,
        matched_roles=roles,
        location=verdict,
        salary=salary_note,
        pay=pay,
        required_years=required,
        missing_certifications=certs,
        exclusions=reasons,
        recommendation=recommend(total, reasons),
    )
    return Result(
        dimensions=dims,
        total=total,
        salary_state=pay.state if pay else "unavailable",
        disqualified=bool(reasons),
        explanation=explanation,
    )
