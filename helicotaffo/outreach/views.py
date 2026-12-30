from typing import Any

from django.conf import settings
from django.db.models import QuerySet
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.request import Request
from rest_framework.response import Response

from outreach.models import Application, Company
from outreach.serializers import (
    ApplicationSerializer,
    CompanySerializer,
    ResumeSerializer,
    SentApplicationSerializer,
    TailoredResumeSerializer,
)
from outreach.services.applications import (
    CERTIFICATE_FILENAME,
    RESUME_FILENAME,
    apply_to_company,
    build_certificate,
    pending_companies,
    recipient_for,
    record_sent_application,
)
from outreach.services.resume import load_default_resume, render_resume, tailor_resume


def pdf_response(content: bytes, filename: str) -> HttpResponse:
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}

    return HttpResponse(content, content_type="application/pdf", headers=headers)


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

    @action(detail=True)
    def recipient(self, request: Request, pk: str) -> Response:
        return Response({"recipient": recipient_for(self.get_object())})

    @action(detail=True)
    def certificate(self, request: Request, pk: str) -> HttpResponse:
        return pdf_response(build_certificate(self.get_object()), CERTIFICATE_FILENAME)

    @action(detail=True, methods=["post"])
    def record(self, request: Request, pk: str) -> Response:
        serializer = SentApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = record_sent_application(self.get_object(), **serializer.validated_data)

        return Response(ApplicationSerializer(application).data, status=status.HTTP_201_CREATED)


class ApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Application.objects.prefetch_related("attachments")
    serializer_class = ApplicationSerializer

    def get_queryset(self) -> QuerySet[Application]:
        company = self.request.query_params.get("company")
        applications = super().get_queryset()

        return applications.filter(company_id=company) if company else applications


def resume_response(resume: dict[str, Any]) -> HttpResponse:
    return pdf_response(render_resume(resume), RESUME_FILENAME)


@api_view(["GET", "POST"])
def default_resume(request: Request) -> HttpResponse:
    resume = load_default_resume()

    return Response(resume) if request.method == "GET" else resume_response(resume)


@api_view(["POST"])
def create_custom_resume(request: Request) -> HttpResponse:
    serializer = ResumeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    return resume_response(serializer.validated_data)


@api_view(["POST"])
def create_tailored_resume(request: Request) -> HttpResponse:
    serializer = TailoredResumeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    return resume_response(tailor_resume(serializer.validated_data))


@api_view(["GET"])
def health(request: Request) -> Response:
    return Response({"status": "ok"})
