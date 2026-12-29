from django.db import models
from django.utils import timezone


class Company(models.Model):
    class Classification(models.TextChoices):
        MAIN = "MAIN", "Main"
        SECONDARY = "SECO", "Secondary"

    number = models.CharField(max_length=32, primary_key=True)
    name = models.CharField(max_length=255)
    city = models.CharField(max_length=255)
    classification = models.CharField(max_length=4, choices=Classification)
    size = models.PositiveIntegerField()
    job = models.CharField(max_length=500)
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "number"]
        verbose_name_plural = "companies"

    def __str__(self) -> str:
        return f"{self.name} ({self.number})"


class Application(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="applications")
    title = models.CharField(max_length=500)
    body = models.TextField()
    recipient = models.EmailField()
    is_test = models.BooleanField()
    sent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-sent_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["company", "is_test"], name="one_application_per_company")
        ]

    def __str__(self) -> str:
        return f"{self.title} to {self.recipient}"


class Attachment(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="attachments")
    filename = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
    file = models.FileField(upload_to="applications/%Y/%m")

    def __str__(self) -> str:
        return self.filename
