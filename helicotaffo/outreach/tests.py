import tempfile
from pathlib import Path
from unittest.mock import patch

import pymupdf
from django.core import mail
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

    def create_company(self) -> Company:
        return Company.objects.create(
            number="0207.725.401",
            name="ACME",
            city="Namur",
            classification="MAIN",
            size=3,
            job="Developer",
            email="jobs@acme.test",
        )

    def test_apply_sends_once_to_the_developer_in_test_mode(self) -> None:
        self.create_company()

        first = self.client.post("/api/companies/0207.725.401/apply/")
        second = self.client.post("/api/companies/0207.725.401/apply/")

        self.assertEqual((first.status_code, second.status_code), (201, 409))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["dev@example.com"])
        self.assertEqual(mail.outbox[0].subject, "Candidature spontanée – developer")
        self.assertEqual(mail.outbox[0].body, "Hello Jane Doe, Developer")
        self.assertEqual(len(mail.outbox[0].attachments), 2)
        self.assertEqual(len(first.data["attachments"]), 2)
        self.assertEqual(self.client.get("/api/companies/?applied=false").data["count"], 0)

    @patch("django.core.mail.EmailMessage.send", side_effect=OSError("smtp down"))
    def test_failed_delivery_records_nothing(self, send: object) -> None:
        company = self.create_company()

        with patch("outreach.services.applications.build_attachments", return_value=[]):
            with self.assertRaises(OSError):
                self.client.post(f"/api/companies/{company.number}/apply/")

        self.assertFalse(Application.objects.exists())

    def test_custom_resume_is_validated_and_rendered(self) -> None:
        default = self.client.post("/api/resumes/")
        invalid = self.client.post("/api/resumes/custom/", {"about": "x"}, format="json")

        self.assertTrue(default.content.startswith(b"%PDF"))
        self.assertEqual(invalid.status_code, 400)

    def test_external_sending_is_recorded_once(self) -> None:
        self.create_company()
        url = "/api/companies/0207.725.401"
        sent = {"title": "Title", "body": "Body"}

        recipient = self.client.get(f"{url}/recipient/")
        certificate = self.client.get(f"{url}/certificate/")
        first = self.client.post(f"{url}/record/", sent)
        second = self.client.post(f"{url}/record/", sent)

        self.assertEqual(recipient.data, {"recipient": "dev@example.com"})
        self.assertIn("attestation.pdf", certificate["Content-Disposition"])
        self.assertEqual((first.status_code, second.status_code), (201, 409))
        self.assertEqual(Application.objects.get().recipient, "dev@example.com")
        self.assertEqual(len(mail.outbox), 0)

    def test_tailored_resume_only_reorders_skills(self) -> None:
        resume = self.client.get("/api/resumes/").data
        changes = {"job": "Tester", "about": "Hello", "qualities": "", "skills": resume["skills"]}

        tailored = self.client.post("/api/resumes/tailored/", changes, format="json")
        invented = self.client.post("/api/resumes/tailored/", {**changes, "skills": ["Cobol"]}, format="json")

        self.assertTrue(tailored.content.startswith(b"%PDF"))
        self.assertEqual(invented.status_code, 400)
