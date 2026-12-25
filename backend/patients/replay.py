import os

import httpx
from drf_spectacular.utils import extend_schema
from pydantic import ValidationError
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ml_service.contracts import Input, Result

from .api import OwnedView, model_schema
from .records import ModelVersion, Prediction


@extend_schema(request=Input, responses=Result)
@api_view(["POST"])
def replay(request):
    try:
        payload = Input.model_validate(request.data)
    except ValidationError:
        return Response({"error": "Choose a synthetic case from 0 to 9."}, status=400)
    try:
        response = httpx.post(
            os.getenv("ML_URL", "http://127.0.0.1:8001") + "/infer",
            json=payload.model_dump(),
            timeout=4,
            trust_env=False,
        )
        response.raise_for_status()
        result = Result.model_validate_json(response.content)
        model, _ = ModelVersion.objects.get_or_create(
            version=result.version, defaults={"scope": result.scope}
        )
        Prediction.objects.create(
            owner=request.user,
            case=payload.case,
            model=model,
            result=result.model_dump(exclude={"missing", "scope"}),
        )
        return Response(result.model_dump())
    except (httpx.HTTPError, ValidationError):
        return Response(
            {"error": "Synthetic replay unavailable. Check the research bundle."},
            status=503,
        )


class PredictionView(OwnedView):
    serializer_class = model_schema(Prediction)
    http_method_names = ("get", "head", "options")
