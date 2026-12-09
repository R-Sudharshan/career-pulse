from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Names = Annotated[list[Name], Field(max_length=100)]
Weight = Annotated[int, Field(ge=0, le=100)]
Amount = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class Skill(BaseModel):
    name: Name
    proficiency: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    must_have: bool = False


class Weights(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skills: Weight = 30
    role: Weight = 25
    location: Weight = 20
    salary: Weight = 15
    experience: Weight = 10


class Constraints(BaseModel):
    location: bool = True
    salary: bool = True
    certification: bool = True
    experience: bool = True


class CareerProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    roles: Names = []
    skills: list[Skill] = Field(default_factory=list, max_length=100)
    locations: Names = []
    relocation: bool = False
    certifications: Names = []
    years: int | None = Field(None, ge=0, le=100)
    salary_min: Amount | None = None
    salary_preferred: Amount | None = None
    currency: str = Field("USD", pattern=r"^[A-Z]{3}$")
    weights: Weights = Field(default_factory=Weights)
    constraints: Constraints = Field(default_factory=Constraints)

    @model_validator(mode="after")
    def check_preferences(self):
        if not any(self.weights.model_dump().values()):
            raise ValueError("At least one weight must be positive")
        if (
            self.salary_min is not None
            and self.salary_preferred is not None
            and self.salary_preferred < self.salary_min
        ):
            raise ValueError("Preferred salary must be at least the minimum")
        return self
