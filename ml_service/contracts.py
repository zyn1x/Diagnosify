from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    case: int = Field(ge=0, lt=10)


class Candidate(BaseModel):
    condition: str = Field(min_length=1)
    score: float = Field(ge=0, le=1)


class Result(BaseModel):
    version: str = Field(min_length=1)
    status: Literal["synthetic_replay", "abstained"]
    safety: Literal["research_only"]
    scope: list[str]
    candidates: list[Candidate]
    uncertainty: float = Field(ge=0, le=1)
    available: list[str]
    missing: list[str]

    @model_validator(mode="after")
    def check(self):
        scores = [c.score for c in self.candidates]
        ids = [c.condition for c in self.candidates]
        if (
            not self.scope
            or len(set(self.scope)) != len(self.scope)
            or not set(ids) <= set(self.scope)
            or len(ids) != len(set(ids))
            or sorted(scores, reverse=True) != scores
            or sum(scores) > 1.00001
        ):
            raise ValueError("Invalid ranking")
        if self.status == "synthetic_replay" and (
            not scores
            or abs(1 - scores[0] - self.uncertainty) > 1e-5
            or self.uncertainty > 0.5
        ):
            raise ValueError("Invalid confidence")
        if self.status == "abstained" and scores:
            raise ValueError("Abstention must omit candidates")
        return self
