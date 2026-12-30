from rest_framework import serializers

from outreach.models import Application, Attachment, Company


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["number", "name", "city", "classification", "size", "job", "email"]


class AttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attachment
        fields = ["id", "filename", "sha256"]


class ApplicationSerializer(serializers.ModelSerializer):
    attachments = AttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = ["id", "company", "title", "body", "recipient", "is_test", "sent_at", "attachments"]


class SentApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ["title", "body"]


class ExperienceSerializer(serializers.Serializer):
    title = serializers.CharField()
    company = serializers.CharField()
    date = serializers.CharField()
    learnings = serializers.ListField(child=serializers.CharField())


class HobbySerializer(serializers.Serializer):
    title = serializers.CharField()
    description = serializers.CharField()
    link = serializers.RegexField(r"^[^\\{}^]*$")
    technologies = serializers.ListField(child=serializers.CharField())


class ResumeSerializer(serializers.Serializer):
    sidebar_bg_color = serializers.RegexField(r"^[0-9A-Fa-f]{6}$")
    title_block_color = serializers.RegexField(r"^[0-9A-Fa-f]{6}$")
    content_block_color = serializers.RegexField(r"^[0-9A-Fa-f]{6}$")
    contacts = serializers.DictField(child=serializers.CharField())
    qualities = serializers.CharField(allow_blank=True)
    skills = serializers.ListField(child=serializers.CharField())
    about = serializers.CharField()
    fullname = serializers.CharField()
    job = serializers.CharField()
    experiences = ExperienceSerializer(many=True)
    trainings = ExperienceSerializer(many=True)
    hobbies = HobbySerializer(many=True)


class TailoredResumeSerializer(serializers.Serializer):
    job = serializers.CharField()
    about = serializers.CharField()
    qualities = serializers.CharField(allow_blank=True)
    skills = serializers.ListField(child=serializers.CharField())
