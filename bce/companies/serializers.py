from rest_framework import serializers

from companies.models import Company


class CompanySerializer(serializers.ModelSerializer):
    emails = serializers.SlugRelatedField(many=True, read_only=True, slug_field="address")

    class Meta:
        model = Company
        fields = ["number", "name", "city", "classification", "size", "activity", "emails"]
