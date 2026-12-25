"""Non-executable partial-report model and strict internal wire contract."""

import re
from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .features import scale


class Observation(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    schema_id: Literal["partial-v1"]
    age: int = Field(ge=18, le=130)
    sex: Literal["F", "M", "U"]
    tokens: list[str] = Field(min_length=1, max_length=972)

    @model_validator(mode="after")
    def distinct(self):
        if len(set(self.tokens)) != len(self.tokens) or any(
            not re.fullmatch(r"E_\d+(?:_@_(?:V_)?\d+)?", t) for t in self.tokens
        ):
            raise ValueError("Malformed or duplicate token")
        return self


class Estimate(BaseModel):
    condition: str = Field(min_length=1)
    score: float = Field(ge=0, le=1)


class Ranking(BaseModel):
    schema_id: Literal["partial-v1"] = "partial-v1"
    version: str = Field(min_length=1, max_length=128)
    status: Literal[
        "research_estimates",
        "low_confidence",
        "insufficient_information",
        "unsupported",
    ]
    candidates: list[Estimate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_ranking(self):
        if self.status != "research_estimates":
            if self.candidates:
                raise ValueError("Abstention contains scores")
            return self
        scores = [c.score for c in self.candidates]
        if (
            len({c.condition for c in self.candidates}) != 47
            or len(scores) != 47
            or scores != sorted(scores, reverse=True)
            or not np.isclose(sum(scores), 1)
            or scores[0] < 0.5
        ):
            raise ValueError("Invalid ranking")
        return self


class PartialModel:
    def __init__(self, path: Path):
        with np.load(path, allow_pickle=False) as data:
            if str(data["schema"]) != "partial-v1":
                raise ValueError("Incorrect schema")
            self.version = str(data["version"])
            self.labels = data["labels"].tolist()
            self.index = {t: i + 3 for i, t in enumerate(data["tokens"].tolist())}
            self.history = set(data["history"].tolist())
            self.weights = data["weights"]
            self.bias = data["bias"]
            self.temp = float(data["temperature"])
            self.age_max = int(data["age_max"])
        if (
            len(set(self.labels)) != 47
            or len(self.history) != 113
            or len(self.index) != 972
            or self.weights.shape != (47, 975)
            or self.bias.shape != (47,)
            or not 0 < self.temp <= 4
            or not np.isfinite(self.weights).all()
            or not np.isfinite(self.bias).all()
        ):
            raise ValueError("Incompatible partial bundle")

    def predict(self, data: Observation) -> Ranking:
        codes = {t.split("_@_")[0] for t in data.tokens}
        if data.age > self.age_max or not set(data.tokens) <= self.index.keys():
            return Ranking(version=self.version, status="unsupported")
        if len(codes) < 3 or not codes - self.history:
            return Ranking(version=self.version, status="insufficient_information")
        x = np.zeros(len(self.index) + 3)
        x[:3] = [data.age / 100, data.sex == "F", data.sex == "M"]
        x[[self.index[t] for t in data.tokens]] = 1
        logits = self.weights @ x + self.bias
        raw = np.exp(logits - logits.max())
        p = scale([raw / raw.sum()], self.temp)[0]
        if p.max() < 0.5:
            return Ranking(version=self.version, status="low_confidence")
        return Ranking(
            version=self.version,
            status="research_estimates",
            candidates=[
                Estimate(condition=self.labels[i], score=float(p[i]))
                for i in np.argsort(-p)
            ],
        )
