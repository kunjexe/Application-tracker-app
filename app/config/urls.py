from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token


def health_check(request):
    """Used by the ALB target group health check."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
    path("api-auth/", include("rest_framework.urls")),
    # Desktop app logs in here: POST {username, password} -> {token}
    path("api-token-auth/", obtain_auth_token, name="api_token_auth"),
    path("", include("integrations.urls")),
    path("healthz/", health_check),
]
