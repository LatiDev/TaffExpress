from django.contrib import admin

from outreach.models import Application, Attachment, Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["number", "name", "city", "classification", "email"]
    list_filter = ["classification"]
    search_fields = ["number", "name", "email"]


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0
    fields = ["filename", "sha256"]
    readonly_fields = ["filename", "sha256"]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["company", "recipient", "title", "is_test", "sent_at"]
    list_filter = ["is_test"]
    search_fields = ["company__name", "company__number", "recipient"]
    inlines = [AttachmentInline]
