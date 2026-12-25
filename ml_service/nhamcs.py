"""Shared, ordered NHAMCS ED contract. No survey records needed for serving."""

from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

# RFV broad codes. Values are positive reports, never negative observations.
SYMPTOMS = {
    "chills": (1005,),
    "fever": (1010,),
    "fatigue": (1015,),
    "headache": (1210,),
    "dizziness": (1225,),
    "E_155": (1260,),
    "E_181": (1400,),
    "E_214": (1425,),
    "cough": (1440,),
    "sore-throat": (1455,),
    "E_65": (1520,),
    "nausea": (1525,),
    "vomiting": (1530,),
    "abdominal-pain": (1545,),
    "E_51": (1595,),
    "rash": (1860,),
    "back-pain": (1905, 1910),
}
HISTORY = {
    "E_2": ("EDHIV",),
    "E_69": ("DIABTYP0", "DIABTYP1", "DIABTYP2"),
    "E_71": ("HYPLIPID",),
    "E_80": ("DEPRN",),
    "E_104": ("HTN",),
    "E_106": ("CHF",),
    "E_123": ("COPD",),
}
# Unit-specific encoding bounds, not clinical thresholds.
VITALS = {
    "temperature": ("TEMPF", 30, 44),
    "heart_rate": ("PULSE", 1, 300),
    "respiratory_rate": ("RESPR", 1, 150),
    "systolic": ("BPSYS", 1, 300),
    "diastolic": ("BPDIAS", 1, 200),
    "oxygen": ("POPCT", 1, 100),
}
LABELS = {
    "ABU07": "Infectious and parasitic diseases including U07",
    "I": "Circulatory system",
    "J": "Respiratory system",
    "K": "Digestive system",
    "M": "Musculoskeletal and connective tissue",
    "N": "Genitourinary system",
    "R": "Symptoms, signs or abnormal findings",
    "ST": "Injury, poisoning and related consequences",
    "other": "Other primary codes",
}
FEATURES = ["age", *SYMPTOMS, *HISTORY, *VITALS]
SCHEMA = "nhamcs-ed-v1"


class Visit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    schema_id: Literal["nhamcs-ed-v1"]
    age: int = Field(ge=18, le=94)
    symptoms: list[str] = Field(min_length=1, max_length=len(SYMPTOMS))
    history: list[str] = Field(max_length=len(HISTORY))
    vitals: dict[str, float] = Field(min_length=2, max_length=len(VITALS))

    @model_validator(mode="after")
    def supported(self):
        for keys, allowed in ((self.symptoms, SYMPTOMS), (self.history, HISTORY)):
            if len(set(keys)) != len(keys) or not set(keys) <= allowed.keys():
                raise ValueError("Unsupported or repeated code")
        for key, x in self.vitals.items():
            if key not in VITALS or not VITALS[key][1] <= x <= VITALS[key][2]:
                raise ValueError("Unsupported measurement")
        if self.vitals.get("diastolic", 0) >= self.vitals.get("systolic", 301):
            raise ValueError("Inconsistent pressure pair")
        return self

    def vector(self):
        return [
            self.age,
            *[int(k in self.symptoms) for k in SYMPTOMS],
            *[int(k in self.history) for k in HISTORY],
            *[self.vitals.get(k, np.nan) for k in VITALS],
        ]


class Distribution(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    schema_id: Literal["nhamcs-ed-v1"]
    version: str = Field(pattern=r"^[a-f0-9]{16}$")
    scores: dict[str, float]

    @model_validator(mode="after")
    def valid(self):
        if (
            self.scores.keys() != LABELS.keys()
            or not all(0 <= x <= 1 for x in self.scores.values())
            or abs(sum(self.scores.values()) - 1) > 1e-6
        ):
            raise ValueError("Invalid code distribution")
        return self


def design(x, median, spread):
    missing = np.isnan(x)
    z = np.clip((np.where(missing, median, x) - median) / spread, -5, 5)
    v = z[:, -len(VITALS) :]
    return np.column_stack([z, abs(v), missing[:, -len(VITALS) :]])


class SurveyModel:
    def __init__(self, path: Path):
        with np.load(path, allow_pickle=False) as data:
            if (
                str(data["schema"]) != SCHEMA
                or data["labels"].tolist() != list(LABELS)
                or data["features"].tolist() != FEATURES
            ):
                raise ValueError("Schema mismatch")
            self.version = str(data["version"])
            self.median, self.spread, self.weights, self.bias = [
                data[k] for k in ("median", "spread", "weights", "bias")
            ]
        for a, shape in [
            (self.median, (len(FEATURES),)),
            (self.spread, (len(FEATURES),)),
            (self.weights, (len(LABELS), len(FEATURES) + 2 * len(VITALS))),
            (self.bias, (len(LABELS),)),
        ]:
            if a.shape != shape or not np.isfinite(a).all():
                raise ValueError("Malformed bundle")
        if min(self.spread) <= 0:
            raise ValueError("Invalid scale")

    def probabilities(self, x):
        logits = design(x, self.median, self.spread) @ self.weights.T + self.bias
        values = np.exp(logits - logits.max(axis=1, keepdims=True))
        return values / values.sum(axis=1, keepdims=True)

    def predict(self, visit: Visit) -> Distribution:
        p = self.probabilities(np.array([visit.vector()]))[0]
        return Distribution(
            schema_id=SCHEMA,
            version=self.version,
            scores=dict(zip(LABELS, p.tolist(), strict=True)),
        )
