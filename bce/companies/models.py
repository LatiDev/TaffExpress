from django.db import models


class Company(models.Model):
    class Classification(models.TextChoices):
        MAIN = "MAIN", "Main"
        SECONDARY = "SECO", "Secondary"

    number = models.CharField(max_length=12, primary_key=True)
    name = models.CharField(max_length=255)
    city = models.CharField(max_length=255)
    classification = models.CharField(max_length=4, choices=Classification)
    size = models.PositiveSmallIntegerField("size category")
    activity = models.CharField(max_length=255)

    class Meta:
        ordering = ["name", "number"]
        verbose_name_plural = "companies"

    def __str__(self) -> str:
        return f"{self.name} ({self.number})"


class Email(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="emails")
    address = models.EmailField()

    class Meta:
        ordering = ["address"]
        constraints = [models.UniqueConstraint(fields=["company", "address"], name="unique_company_email")]

    def __str__(self) -> str:
        return self.address
