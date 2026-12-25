from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .assessment import require_consent
from .records import Answer, Assessment, Question
from .safety import screen
from .vocabulary import CATALOGUE

BUDGET = 4


def rank(assessment):
    answers = list(assessment.answers.values_list("question_id", flat=True))
    if len(answers) >= BUDGET:
        return None
    findings = list(
        assessment.findings.filter(state="present")
        .exclude(
            symptom_id__in=[
                k for k, v in CATALOGUE.items() if v["category"] == "history"
            ]
        )
        .select_related("symptom")
    )
    chronic = assessment.owner.history_set.filter(category="chronic").exists()
    options = []
    for q in Question.objects.exclude(pk__in=answers):
        if q.field == "history":
            if chronic:
                options.append((5, q.pk, q.prompt))
            continue
        missing = [f for f in findings if not getattr(f, q.field, "")]
        if missing:
            options.append(
                (
                    q.priority + len(missing),
                    q.pk,
                    q.prompt + " (" + ", ".join(f.symptom.name for f in missing) + ")",
                )
            )
    return max(options, default=None)


@extend_schema(
    request=inline_serializer(
        "AnswerInput",
        fields={"id": serializers.IntegerField(), "answer": serializers.CharField()},
    ),
    responses=dict,
)
@api_view(["GET", "POST"])
@transaction.atomic
def followup(request, pk):
    obj = get_object_or_404(
        Assessment.objects.select_for_update(), owner=request.user, pk=pk
    )
    if request.method == "POST" and obj.status == "questionnaire":
        require_consent(request.user)
        if obj.safety_version == "direct-v1":
            from .estimates import estimate

            estimate(obj)
        else:
            screen(obj)
    if obj.status != "questionnaire":
        return Response({"status": obj.status})
    question = rank(obj)
    if request.method == "POST":
        answer = request.data.get("answer")
        if (
            not question
            or request.data.get("id") != question[1]
            or not isinstance(answer, str)
            or not 0 < len(answer.strip()) <= 250
        ):
            return Response({"error": "Stale question or invalid answer."}, status=409)
        Answer.objects.create(
            assessment=obj, question_id=question[1], text=answer.strip()
        )
        question = rank(obj)
        if not question:
            obj.status = "insufficient_information"
            obj.save()
    return Response(
        {
            "status": obj.status,
            "question": {"id": question[1], "prompt": question[2]}
            if question
            else None,
            "remaining": BUDGET - obj.answers.count(),
        }
    )
