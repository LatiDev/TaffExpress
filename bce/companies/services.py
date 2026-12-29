import csv
from collections.abc import Iterable

from django.core.exceptions import ValidationError
from django.db import transaction

from companies.models import Company, Email

COMPANY_COLUMNS = {
    "number": "EntityNumber",
    "name": "Denomination",
    "city": "MunicipalityFR",
    "classification": "Classification",
    "size": "SizeCategory",
    "activity": "Description",
}
EMAIL_COLUMN = "Value"


@transaction.atomic
def import_companies(lines: Iterable[str]) -> dict[str, int]:
    companies: dict[str, Company] = {}
    emails: dict[tuple[str, str], Email] = {}
    invalid = 0

    for row in csv.DictReader(lines):
        company = Company(**{field: row[column].strip() for field, column in COMPANY_COLUMNS.items()})
        email = Email(company_id=company.number, address=row[EMAIL_COLUMN].strip())
        try:
            company.full_clean(validate_unique=False, validate_constraints=False)
            email.full_clean(exclude=["company"], validate_unique=False, validate_constraints=False)
        except ValidationError:
            invalid += 1
            continue

        companies.setdefault(company.number, company)
        emails.setdefault((company.number, email.address), email)

    Company.objects.all().delete()
    Company.objects.bulk_create(companies.values())
    Email.objects.bulk_create(emails.values())

    return {"companies": len(companies), "emails": len(emails), "invalid": invalid}
