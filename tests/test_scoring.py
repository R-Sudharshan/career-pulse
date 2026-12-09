import pytest
from pydantic import ValidationError

from backend.matching.profile import CareerProfile
from backend.matching.salary import PayRange, disclosed_annual_range
from backend.matching.score import score


def test_text_pay_requires_one_unambiguous_range():
    assert (
        disclosed_annual_range("Base salary: USD 90,000–110,000 per year").low == 90000
    )
    assert disclosed_annual_range("Base salary: $90,000–110,000 per year") is None


def test_aliases_boundaries_and_weights():
    profile = CareerProfile(
        roles=["Engineer"],
        skills=[{"name": "K8s", "must_have": True}, {"name": "Java"}],
        weights={"skills": 75, "role": 25},
    )
    result = score(
        profile,
        "Engineer",
        "",
        "Use &lt;b&gt;Kubernetes&lt;/b&gt; and JavaScript",
        None,
    )
    assert result.explanation.matched_skills == ["K8s"]
    assert result.explanation.missing_skills == ["Java"]
    assert result.total == 75
    assert result.salary_state == "unavailable" and result.dimensions["salary"] is None


@pytest.mark.parametrize(
    "low,high,state,currency,period,expected,excluded",
    [
        (0, 99, "employer_disclosed", "USD", "yearly", 0, True),
        (90, 100, "employer_disclosed", "USD", "yearly", 50, False),
        (0, 99, "estimated", "USD", "yearly", 0, False),
        (0, 99, "employer_disclosed", "EUR", "yearly", None, False),
        (0, 99, "employer_disclosed", "USD", "hourly", None, False),
    ],
)
def test_salary_only_compares_supported_evidence(
    low, high, state, currency, period, expected, excluded
):
    pay = PayRange(low=low, high=high, state=state, currency=currency, period=period)
    result = score(CareerProfile(salary_min=100), "Analyst", "", "", pay)
    assert result.dimensions["salary"] == expected
    assert result.total == expected and result.disqualified == excluded
    assert result.salary_state == state


def test_hard_constraints_can_be_disabled():
    profile = CareerProfile(locations=["Boston"], years=2)
    text = "CISSP required. Minimum 5 years of experience. PMP preferred."
    result = score(profile, "Auditor", "Dallas", text, None)
    assert result.disqualified and len(result.explanation.exclusions) == 3
    assert result.explanation.missing_certifications == ["CISSP"]
    profile.constraints.location = profile.constraints.certification = (
        profile.constraints.experience
    ) = False
    assert not score(profile, "Auditor", "Dallas", text, None).disqualified
    assert not score(
        CareerProfile(years=2),
        "Auditor",
        "",
        "Does not require 10 years of experience",
        None,
    ).disqualified


def test_unknown_and_invalid_preferences():
    assert score(CareerProfile(), "Developer", "Remote", "", None).total is None
    with pytest.raises(ValidationError):
        CareerProfile(salary_min=100, salary_preferred=90)
    with pytest.raises(ValidationError):
        CareerProfile(
            weights=dict.fromkeys(
                ["skills", "role", "location", "salary", "experience"], 0
            )
        )
