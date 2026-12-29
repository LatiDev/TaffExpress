from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import SimpleRouter

from outreach import views

router = SimpleRouter()
router.register("companies", views.CompanyViewSet)
router.register("applications", views.ApplicationViewSet)

urlpatterns = [
    path("health/", views.health),
    path("api/token/", obtain_auth_token),
    path("api/resumes/", views.create_default_resume),
    path("api/resumes/custom/", views.create_custom_resume),
    path("api/", include(router.urls)),
]
