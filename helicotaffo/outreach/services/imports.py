import csv
from collections.abc import Iterable
from datetime import UTC

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from outreach.models import Application, Company
from outreach.serializers import CompanySerializer

COMPANY_COLUMNS = {
    "number": "EntityNumber",
    "name": "Denomination",
    "city": "MunicipalityFR",
    "classification": "Classification",
    "size": "SizeCategory",
    "job": "Description",
    "email": "Value",
}


@transaction.atomic
def import_companies(lines: Iterable[str]) -> dict[str, int]:
    report = {"created": 0, "updated": 0, "duplicates": 0, "invalid": 0}
    seen: set[str] = set()

    for row in csv.DictReader(lines):
        data = {field: row.get(column) for field, column in COMPANY_COLUMNS.items()}
        if data["number"] in seen:
            report["duplicates"] += 1
            continue

        company = Company.objects.filter(number=data["number"]).first()
        serializer = CompanySerializer(company, data=data)
        if not serializer.is_valid():
            report["invalid"] += 1
            continue

        serializer.save()
        seen.add(data["number"])
        report["updated" if company else "created"] += 1

    return report


@transaction.atomic
def import_applications(lines: Iterable[str]) -> dict[str, int]:
    report = {"created": 0, "existing": 0, "unknown_company": 0}

    for row in csv.DictReader(lines):
        company = Company.objects.filter(number=row["company_id"]).first()
        if not company:
            report["unknown_company"] += 1
            continue

        _, created = Application.objects.get_or_create(
            company=company,
            is_test=False,
            defaults={
                "title": row["title"],
                "body": row["mail"],
                "recipient": company.email,
                "sent_at": timezone.make_aware(parse_datetime(row["sent_at"]), UTC),
            },
        )
        report["created" if created else "existing"] += 1

    return report
