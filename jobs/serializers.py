"""Public vacancy representation and application input validation."""

from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import Application, Vacancy


class SalaryCeilingSerializer(serializers.Serializer):
    """Validate a salary cap taken directly from query parameters."""

    salary_max = serializers.IntegerField(min_value=0, max_value=2147483647)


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

    duplicate_message = "Вы уже откликнулись на эту вакансию."

    class Meta:
        """The client may only choose a vacancy and write a letter."""

        model = Application
        fields = ("id", "vacancy", "owner", "cover_letter")
        read_only_fields = ("owner",)
        validators = []

    def validate_vacancy(self, vacancy):
        """Check the vacancy by primary key for the current applicant."""
        if vacancy.closed:
            raise serializers.ValidationError("На закрытую вакансию откликнуться нельзя.")
        owner = self.context["request"].user
        if Application.objects.filter(vacancy=vacancy, owner=owner).exists():
            raise serializers.ValidationError(self.duplicate_message)
        return vacancy

    def create(self, validated_data):
        """Translate a concurrent duplicate rejected by the database into HTTP 400."""
        validated_data["owner"] = self.context["request"].user
        try:
            with transaction.atomic():
                return super().create(validated_data)
        except IntegrityError as error:
            pair = {field: validated_data[field] for field in ("vacancy", "owner")}
            if Application.objects.filter(**pair).exists():
                raise serializers.ValidationError({"vacancy": self.duplicate_message}) from error
            raise
