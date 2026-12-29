from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from companies.models import Company
from companies.serializers import CompanySerializer


class CompanyViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Company.objects.prefetch_related("emails")
    serializer_class = CompanySerializer
    lookup_value_regex = "[^/]+"
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = {
        "classification": ["exact"],
        "size": ["exact", "gte", "lte"],
        "city": ["iexact"],
        "activity": ["icontains"],
    }
    search_fields = ["number", "name", "city", "activity", "emails__address"]
    ordering_fields = ["number", "name", "city", "size"]


@api_view(["GET"])
def health(request: Request) -> Response:
    return Response({"status": "ok"})
