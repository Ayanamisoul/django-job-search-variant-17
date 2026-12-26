"""Public vacancy representation and application input validation."""

from rest_framework import serializers

from .models import Application, Vacancy


class VacancySerializer(serializers.ModelSerializer):
    """Describe a vacancy with the publisher's name."""

    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        """Select the public vacancy fields."""

        model = Vacancy
        fields = (
            "id", "title", "company", "company_name", "remote", "salary", "closed", "experience_years",
        )


class ApplicationSerializer(serializers.ModelSerializer):
    """Take ownership from the authenticated session."""

    class Meta:
        """The client may only choose a vacancy and write a letter."""

        model = Application
        fields = ("id", "vacancy", "owner", "cover_letter")
        read_only_fields = ("owner",)
