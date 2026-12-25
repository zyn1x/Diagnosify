"""Project confirmed positive observations onto the partial model contract."""

import os

import httpx
from pydantic import ValidationError

from ml_service.nhamcs import (
    HISTORY,
    LABELS,
    SCHEMA,
    SYMPTOMS,
    VITALS,
    Distribution,
    Visit,
)
from ml_service.partial import Observation, Ranking

from .models import Profile
from .records import SafetyPolicy
from .vocabulary import ALERT, CATALOGUE, CHEST


def screen_direct(obj):
    positive = []
    symptoms = 0
    uncertain = False
    for item in obj.findings.all():
        code = item.symptom_id
        if item.state != "present":
            if code in ALERT and item.state == "unknown":
                uncertain = True
            continue
        if code in ALERT or (
            code in {"E_55", "E_57"} and CHEST.intersection(item.values)
        ):
            return "emergency", []
        feature = CATALOGUE.get(code)
        if feature:
            symptoms += feature["category"] == "symptom"
            positive.append((feature["feature"], item.values))
    if not SafetyPolicy.objects.filter(version="medline-v1", enabled=True).exists():
        return "safety_unavailable", []
    profile = Profile.objects.filter(owner=obj.owner).first()
    if not profile or profile.age is None:
        return "profile_required", []
    if profile.age < 18:
        return "unsupported", []
    if uncertain or not symptoms:
        return "insufficient_information", []
    tokens = []
    for key, values in positive:
        tokens.extend([key + "_@_" + v for v in values] if values else [key])
    return "questionnaire" if len(positive) < 3 else "eligible", tokens


def compare_survey(obj, age: int) -> dict:
    confirmed = {f.symptom_id for f in obj.findings.all() if f.state == "present"}
    try:
        data = Visit(
            schema_id=SCHEMA,
            age=age,
            symptoms=sorted(confirmed.intersection(SYMPTOMS)),
            history=sorted(confirmed.intersection(HISTORY)),
            vitals={v.kind: v.normalized for v in obj.vitals.all() if v.kind in VITALS},
        )
    except ValidationError:
        return {"status": "unsupported"}
    try:
        response = httpx.post(
            os.getenv("ML_URL", "http://127.0.0.1:8001") + "/nhamcs",
            json=data.model_dump(),
            timeout=5,
            trust_env=False,
        )
        response.raise_for_status()
        dist = Distribution.model_validate_json(response.content)
    except (httpx.HTTPError, ValueError):
        return {"status": "unavailable"}
    return {
        "status": "available",
        "version": dist.version,
        "schema_id": dist.schema_id,
        "vitals": list(data.vitals),
        "symptoms": data.symptoms,
        "history": data.history,
        "groups": [
            {"name": LABELS[k], "score": v}
            for k, v in sorted(dist.scores.items(), key=lambda pair: -pair[1])
        ],
    }


def estimate(obj, *, compare: bool = False):
    obj.safety_version = "direct-v1"
    obj.status, tokens = screen_direct(obj)
    if obj.status == "eligible":
        profile = Profile.objects.get(owner=obj.owner)
        try:
            data = Observation(
                schema_id="partial-v1", age=profile.age, sex=profile.sex, tokens=tokens
            )
            response = httpx.post(
                os.getenv("ML_URL", "http://127.0.0.1:8001") + "/partial",
                json=data.model_dump(),
                timeout=5,
                trust_env=False,
            )
            response.raise_for_status()
            result = Ranking.model_validate_json(response.content)
            from .education import TOPICS

            if result.candidates and {c.condition for c in result.candidates} != set(
                TOPICS
            ):
                raise ValueError("Unsupported label set")
            obj.status = result.status
            obj.research = {**result.model_dump(), "feature_count": len(tokens)}
        except (httpx.HTTPError, ValidationError, ValueError):
            obj.status = "model_unavailable"
        if compare:
            obj.research["nhamcs"] = compare_survey(obj, profile.age)
    obj.save()
