from django.urls import include, path
from rest_framework.routers import SimpleRouter

from companies import views

router = SimpleRouter()
router.register("companies", views.CompanyViewSet)

urlpatterns = [
    path("health/", views.health),
    path("api/", include(router.urls)),
]
