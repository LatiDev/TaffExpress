import tempfile
from pathlib import Path
from unittest.mock import patch

import pymupdf
from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from outreach.models import Application, Company

RESUME = """{
    "sidebar_bg_color": "1F497D", "title_block_color": "1F497D", "content_block_color": "1F497D",
    "qualities": "Curious", "contacts": {"email": "a_b@example.com"}, "skills": ["C# & 100%"],
    "about": "About", "fullname": "Jane Doe", "job": "Developer",
    "experiences": [{"title": "Dev", "company": "Acme", "date": "2025", "learnings": ["Python"]}],
    "trainings": [{"title": "School", "company": "Uni", "date": "2024", "learnings": ["Maths"]}],
    "hobbies": [{"title": "Tool", "description": "Desc", "link": "https://example.com", "technologies": ["Go"]}]
}"""

CSV = (
    "EntityNumber,Denomination,MunicipalityFR,Classification,SizeCategory,Description,Value\n"
    "0207.725.401,ACME,Namur,MAIN,3,Developer,jobs@acme.test\n"
    "0207.725.401,ACME,Namur,MAIN,3,Developer,other@acme.test\n"
    "0300.000.000,Broken,Namur,MAIN,3,Developer,not-an-email\n"
)


class ApiTests(APITestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        assets = Path(folder.name)
        (assets / "resume.json").write_text(RESUME, encoding="utf-8")
        (assets / "mail-main.txt").write_text("Hello {fullname}, {job}", encoding="utf-8")
        pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100), False).save(assets / "photo-resume.jpg")
        with pymupdf.open() as document:
            document.new_page()
            document.save(assets / "attachment.pdf")

        overrides = override_settings(
            ASSETS_DIR=assets,
            MEDIA_ROOT=assets / "media",
            IS_TEST_MODE=True,
            FULLNAME="Jane Doe",
            JOB="developer",
            PRO_EMAIL="jane@example.com",
            DEV_EMAIL="dev@example.com",
        )
        overrides.enable()
        self.addCleanup(overrides.disable)
        self.client.force_authenticate(User.objects.create_user("jane"))

    def import_companies(self) -> dict[str, int]:
        upload = SimpleUploadedFile("data.csv", CSV.encode())

        return self.client.post("/api/companies/import/", {"file": upload}).data

    def test_health_is_public_and_api_is_not(self) -> None:
        self.client.force_authenticate(None)

        self.assertEqual(self.client.get("/health/").status_code, 200)
        self.assertEqual(self.client.get("/api/companies/").status_code, 401)

    def test_import_keeps_the_first_row_and_rejects_invalid_ones(self) -> None:
        self.assertEqual(self.import_companies(), {"created": 1, "updated": 0, "duplicates": 1, "invalid": 1})
        self.assertEqual(self.client.get("/api/companies/0207.725.401/").data["email"], "jobs@acme.test")

    @patch("outreach.services.resume.rephrase", lambda instruction, text: text)
    @patch("outreach.services.applications.rephrase", lambda instruction, text: text)
    def test_apply_sends_once_to_the_developer_in_test_mode(self) -> None:
        self.import_companies()

        first = self.client.post("/api/companies/0207.725.401/apply/")
        second = self.client.post("/api/companies/0207.725.401/apply/")

        self.assertEqual((first.status_code, second.status_code), (201, 409))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["dev@example.com"])
        self.assertEqual(len(mail.outbox[0].attachments), 2)
        self.assertEqual(len(first.data["attachments"]), 2)
        self.assertEqual(self.client.get("/api/companies/?applied=false").data["count"], 0)

    @patch("outreach.services.applications.rephrase", lambda instruction, text: text)
    @patch("django.core.mail.EmailMessage.send", side_effect=OSError("smtp down"))
    def test_failed_delivery_records_nothing(self, send: object) -> None:
        company = Company.objects.create(
            number="1", name="Acme", city="Namur", classification="MAIN", size=1, job="Dev", email="a@acme.test"
        )

        with patch("outreach.services.applications.build_attachments", return_value=[]):
            with self.assertRaises(OSError):
                self.client.post(f"/api/companies/{company.number}/apply/")

        self.assertFalse(Application.objects.exists())

    def test_custom_resume_is_validated_and_rendered(self) -> None:
        default = self.client.post("/api/resumes/")
        invalid = self.client.post("/api/resumes/custom/", {"about": "x"}, format="json")

        self.assertTrue(default.content.startswith(b"%PDF"))
        self.assertEqual(invalid.status_code, 400)
