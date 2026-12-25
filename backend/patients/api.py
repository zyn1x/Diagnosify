from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import (
    PasswordResetTokenGenerator,
    default_token_generator,
)
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import exception_handler

from . import models as m


def errors(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {"error": response.data}
    return response


class AuthRate(AnonRateThrottle):
    scope = "account"
    rate = "20/min"


class Credentials(serializers.Serializer):
    email = serializers.EmailField(max_length=150, required=False)
    password = serializers.CharField(
        max_length=256, trim_whitespace=False, required=False
    )
    uid = serializers.IntegerField(min_value=1, required=False)
    token = serializers.CharField(max_length=256, required=False)


def invalid():
    raise serializers.ValidationError({"detail": "Invalid or expired credentials."})


class VerificationToken(PasswordResetTokenGenerator):
    key_salt = "diagnosify.account.verify"


def generator(action):
    return VerificationToken() if action == "verify" else default_token_generator


def notify(user, action):
    token = generator(action).make_token(user)
    send_mail(
        "Diagnosify account",
        f"Open the local app and enter this {action} code: {user.pk}.{token}",
        "local@diagnosify.invalid",
        [user.email],
    )


@extend_schema(
    responses=inline_serializer(
        "SessionInfo",
        fields={
            "csrf": serializers.CharField(),
            "email": serializers.EmailField(allow_null=True),
            "admin": serializers.BooleanField(),
        },
    )
)
@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def session(request):
    user = request.user
    return Response(
        {
            "csrf": get_token(request),
            "email": user.email if user.is_authenticated else None,
            "admin": user.is_staff,
        }
    )


@extend_schema(request=Credentials, responses={200: dict})
@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AuthRate])
@transaction.atomic
def account(request, action):
    SessionAuthentication().enforce_csrf(request)
    form = Credentials(data=request.data)
    form.is_valid(raise_exception=True)
    data = form.validated_data
    email = data.get("email", "").lower()
    password = data.get("password", "")
    if action in ("register", "login", "forgot") and not email:
        invalid()
    if action == "register":
        user = User(username=email, email=email, is_active=False)
        check_password(password, user)
        if not User.objects.filter(username=email).exists():
            user.set_password(password)
            user, created = User.objects.get_or_create(
                username=email,
                defaults={
                    "email": email,
                    "password": user.password,
                    "is_active": False,
                },
            )
            if created:
                notify(user, "verify")
    elif action == "login":
        user = authenticate(request, username=email, password=password)
        if not user:
            invalid()
        login(request, user)
        m.Audit.objects.create(owner=user, action="login")
    elif action == "forgot":
        user = User.objects.filter(username=email).first()
        if user and not user.is_staff:
            notify(user, "reset" if user.is_active else "verify")
    elif action in ("verify", "reset"):
        user = (
            User.objects.select_for_update()
            .filter(pk=data.get("uid"), is_active=action == "reset")
            .first()
        )
        if not user or not generator(action).check_token(user, data.get("token")):
            invalid()
        if action == "verify":
            user.is_active = True
        else:
            check_password(password, user)
            user.set_password(password)
        user.save()
    elif action in ("logout", "delete") and request.user.is_authenticated:
        user = request.user
        if action == "delete":
            if not user.check_password(password):
                invalid()
            user.delete()
        logout(request)
    else:
        invalid()
    return Response({"ok": True})


def check_password(password, user):
    try:
        validate_password(password, user)
    except ValidationError as exc:
        raise serializers.ValidationError({"password": exc.messages}) from exc


def model_schema(model, readonly=()):
    meta = type(
        "Meta", (), {"model": model, "exclude": ["owner"], "read_only_fields": readonly}
    )
    return type(
        model.__name__ + "Serializer", (serializers.ModelSerializer,), {"Meta": meta}
    )


class OwnedView(viewsets.ModelViewSet):
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.serializer_class.Meta.model.objects.none()
        return self.serializer_class.Meta.model.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


router = DefaultRouter()
for route, model in [
    ("history", m.History),
    ("allergies", m.Allergy),
    ("medications", m.Medication),
]:
    router.register(
        route,
        type(
            model.__name__ + "View",
            (OwnedView,),
            {"serializer_class": model_schema(model)},
        ),
        basename=route,
    )

ProfileSchema = model_schema(m.Profile)
ConsentSchema = model_schema(m.Consent)


@extend_schema(request=ProfileSchema, responses=ProfileSchema)
@api_view(["GET", "PATCH"])
def profile(request):
    instance, _ = m.Profile.objects.get_or_create(owner=request.user)
    if request.method == "PATCH":
        form = ProfileSchema(instance, data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        form.save()
    return Response(ProfileSchema(instance).data)


@extend_schema(request=ConsentSchema, responses=ConsentSchema)
@api_view(["GET", "POST"])
def consent(request):
    if request.method == "POST":
        form = ConsentSchema(data=request.data)
        form.is_valid(raise_exception=True)
        form.save(owner=request.user)
        m.Audit.objects.create(owner=request.user, action="consent_updated")
    instance = m.consent(request.user)
    return Response(
        ConsentSchema(instance).data
        if instance
        else {"research": False, "external_ai": False}
    )
