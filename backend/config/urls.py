from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from patients import api, routes
from patients.assessment import measurements
from patients.providers import extract
from patients.questions import followup
from patients.replay import replay
from patients.retrieval import assistant


def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]

urlpatterns += [
    path("api/v1/session/", api.session),
    path("api/v1/auth/<str:action>/", api.account),
    path("api/v1/profile/", api.profile),
    path("api/v1/consent/", api.consent),
    path("api/v1/", include(routes.router.urls)),
]

urlpatterns.append(path("api/v1/replay/", replay))

urlpatterns.append(path("api/v1/extract/", extract))

urlpatterns.append(path("api/v1/assessments/<int:pk>/followup/", followup))

urlpatterns.append(path("api/v1/assistant/", assistant))

urlpatterns.append(path("api/v1/measurements/", measurements))
