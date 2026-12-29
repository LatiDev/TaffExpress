import io
from typing import Any

from django.conf import settings
from django.db.models import QuerySet
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from outreach.models import Application, Company
from outreach.serializers import (
    ApplicationSerializer,
    CompanyImportSerializer,
    CompanySerializer,
    ResumeSerializer,
)
from outreach.services.applications import apply_to_company, pending_companies
from outreach.services.imports import import_companies
from outreach.services.resume import load_default_resume, render_resume


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    lookup_value_regex = "[^/]+"

    def get_queryset(self) -> QuerySet[Company]:
        applied = self.request.query_params.get("applied")
        if applied == "false":
            return pending_companies()
        if applied == "true":
            return Company.objects.filter(applications__is_test=settings.IS_TEST_MODE)

        return super().get_queryset()

    @action(detail=True, methods=["post"])
    def apply(self, request: Request, pk: str) -> Response:
        application = apply_to_company(self.get_object())

        return Response(ApplicationSerializer(application).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="import", serializer_class=CompanyImportSerializer)
    def import_csv(self, request: Request) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lines = io.TextIOWrapper(serializer.validated_data["file"], encoding="utf-8-sig", newline="")

        return Response(import_companies(lines))


class ApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Application.objects.prefetch_related("attachments")
    serializer_class = ApplicationSerializer

    def get_queryset(self) -> QuerySet[Application]:
        company = self.request.query_params.get("company")
        applications = super().get_queryset()

        return applications.filter(company_id=company) if company else applications


def pdf_response(resume: dict[str, Any]) -> HttpResponse:
    return HttpResponse(render_resume(resume), content_type="application/pdf")


@api_view(["POST"])
def create_default_resume(request: Request) -> HttpResponse:
    return pdf_response(load_default_resume())


@api_view(["POST"])
def create_custom_resume(request: Request) -> HttpResponse:
    serializer = ResumeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    return pdf_response(serializer.validated_data)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request: Request) -> Response:
    return Response({"status": "ok"})
