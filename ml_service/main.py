import os
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException

from .contracts import Input, Result
from .nhamcs import Distribution, SurveyModel, Visit
from .partial import Observation, PartialModel, Ranking
from .runtime import Bundle

app = FastAPI(title="Diagnosify internal research replay")


@lru_cache
def load():
    try:
        return Bundle(Path(os.getenv("MODEL_FILE", "/models/model.npz")))
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "No compatible research model") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"version": load().version}


@app.get("/metadata")
def metadata():
    model = load()
    return {"version": model.version, "scope": model.labels, "features": model.features}


@app.post("/infer")
def predict(data: Input) -> Result:
    return load().predict(data.case)


@app.post("/explain")
def explain(data: Input):
    return load().explain(data.case)


@lru_cache
def partial_model():
    try:
        return PartialModel(
            Path(os.getenv("PARTIAL_MODEL_FILE", "/models/partial.npz"))
        )
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "Partial research bundle unavailable") from exc


@app.post("/partial")
def partial(data: Observation) -> Ranking:
    return partial_model().predict(data)


@lru_cache
def survey_model():
    try:
        return SurveyModel(Path(os.getenv("NHAMCS_MODEL_FILE", "/models/nhamcs.npz")))
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "NHAMCS bundle unavailable") from exc


@app.post("/nhamcs")
def survey(data: Visit) -> Distribution:
    return survey_model().predict(data)
