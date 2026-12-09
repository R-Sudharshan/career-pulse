from pydantic import BaseModel, Field


class SourceInput(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class BoardView(BaseModel):
    id: int
    url: str
    identifier: str
    ats: str


class JobView(BaseModel):
    id: int
    title: str
    location: str
    apply_url: str
    company: str
