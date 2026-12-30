import hashlib

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.db import IntegrityError, transaction
from django.db.models import QuerySet

from outreach.exceptions import AlreadyApplied, MissingConfiguration
from outreach.models import Application, Company
from outreach.services.assets import asset_path, read_asset
from outreach.services.resume import load_default_resume, render_resume, watermark_pdf

RESUME_FILENAME = "cv.pdf"
CERTIFICATE_FILENAME = "attestation.pdf"
MAIL_TITLE = "Candidature spontanée – {job}"
MAIL_TEMPLATES = {
    Company.Classification.MAIN: "mail-main.txt",
    Company.Classification.SECONDARY: "mail-second.txt",
}


def pending_companies() -> QuerySet[Company]:
    return Company.objects.exclude(applications__is_test=settings.IS_TEST_MODE)


def check_configuration() -> None:
    required = ["FULLNAME", "JOB", "PRO_EMAIL"]
    if settings.IS_TEST_MODE:
        required.append("DEV_EMAIL")

    missing = [name for name in required if not getattr(settings, name)]
    if missing:
        raise MissingConfiguration(f"Missing settings: {', '.join(missing)}")


def compose_body(company: Company) -> str:
    template = read_asset(MAIL_TEMPLATES[company.classification])

    return template.format(fullname=settings.FULLNAME, job=company.job)


def recipient_for(company: Company) -> str:
    check_configuration()

    return settings.DEV_EMAIL if settings.IS_TEST_MODE else company.email


def build_certificate(company: Company) -> bytes:
    check_configuration()

    return watermark_pdf(
        asset_path(settings.CERTIFICATION_FILE),
        f"from {settings.PRO_EMAIL} to {company.email}",
        28,
    )


def new_application(company: Company, title: str, body: str) -> Application:
    if company.applications.filter(is_test=settings.IS_TEST_MODE).exists():
        raise AlreadyApplied()

    return Application(
        company=company,
        title=title,
        body=body,
        recipient=recipient_for(company),
        is_test=settings.IS_TEST_MODE,
    )


def build_attachments(company: Company) -> list[tuple[str, bytes]]:
    if company.classification != Company.Classification.MAIN:
        return []

    resume = render_resume(load_default_resume())

    return [(RESUME_FILENAME, resume), (CERTIFICATE_FILENAME, build_certificate(company))]


def record_application(application: Application, attachments: list[tuple[str, bytes]]) -> None:
    try:
        application.save()
    except IntegrityError as error:
        raise AlreadyApplied() from error

    for filename, content in attachments:
        application.attachments.create(
            filename=filename,
            sha256=hashlib.sha256(content).hexdigest(),
            file=ContentFile(content, name=filename),
        )


def record_sent_application(company: Company, title: str, body: str) -> Application:
    application = new_application(company, title, body)
    with transaction.atomic():
        record_application(application, [])

    return application


def apply_to_company(company: Company) -> Application:
    check_configuration()
    application = new_application(company, MAIL_TITLE.format(job=settings.JOB), compose_body(company))
    attachments = build_attachments(company)

    with transaction.atomic():
        record_application(application, attachments)
        email = EmailMessage(application.title, application.body, to=[application.recipient])
        for filename, content in attachments:
            email.attach(filename, content, "application/pdf")
        email.send()

    return application
