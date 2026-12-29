from rest_framework.test import APITestCase

from companies.models import Company
from companies.services import import_companies

CSV = [
    "EntityNumber,Denomination,MunicipalityFR,Classification,SizeCategory,Description,Value",
    "0207.725.401,ACME,Namur,MAIN,3,Software,jobs@acme.test",
    "0207.725.401,ACME,Namur,MAIN,3,Software,\t info@acme.test ",
    "0300.000.000,Broken,Liège,MAIN,3,Software,not-an-email",
    "0400.000.000,Globex,Liège,SECO,10,Hosting,info@globex.test",
]


class CompanyApiTests(APITestCase):
    def setUp(self) -> None:
        self.report = import_companies(CSV)

    def find(self, parameters: dict[str, str]) -> list[str]:
        response = self.client.get("/api/companies/", parameters)

        return [company["number"] for company in response.data["results"]]

    def test_import_groups_emails_and_replaces_previous_data(self) -> None:
        self.assertEqual(self.report, {"companies": 2, "emails": 3, "invalid": 1})
        self.assertEqual(import_companies(CSV), self.report)
        self.assertEqual(Company.objects.count(), 2)

    def test_get_one_company(self) -> None:
        response = self.client.get("/api/companies/0207.725.401/")

        self.assertEqual(response.json()["emails"], ["info@acme.test", "jobs@acme.test"])
        self.assertEqual(self.client.get("/api/companies/0999.999.999/").status_code, 404)

    def test_search_and_filter(self) -> None:
        self.assertEqual(self.find({"search": "acme.test"}), ["0207.725.401"])
        self.assertEqual(self.find({"city__iexact": "liège"}), ["0400.000.000"])
        self.assertEqual(self.find({"size__gte": "5"}), ["0400.000.000"])
        self.assertEqual(self.find({"ordering": "-name"}), ["0400.000.000", "0207.725.401"])
        self.assertEqual(self.client.get("/api/companies/?classification=NONE").status_code, 400)

    def test_api_is_read_only(self) -> None:
        self.assertEqual(self.client.post("/api/companies/", {}).status_code, 405)
        self.assertEqual(self.client.delete("/api/companies/0207.725.401/").status_code, 405)
