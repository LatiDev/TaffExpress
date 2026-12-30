from django.urls import include, path
from rest_framework.routers import SimpleRouter

from outreach import views

router = SimpleRouter()
router.register("companies", views.CompanyViewSet)
router.register("applications", views.ApplicationViewSet)

urlpatterns = [
    path("health/", views.health),
    path("api/resumes/", views.default_resume),
    path("api/resumes/tailored/", views.create_tailored_resume),
    path("api/resumes/custom/", views.create_custom_resume),
    path("api/", include(router.urls)),
]
