"""Typed query parameters for filtering vacancy lists."""

from django_filters import rest_framework as filters

from .models import Vacancy


class VacancyFilter(filters.FilterSet):
    """Support exact flags and inclusive numerical limits."""

    salary_min = filters.NumberFilter(field_name="salary", lookup_expr="gte")
    experience_max = filters.NumberFilter(field_name="experience_years", lookup_expr="lte")

    class Meta:
        """Generate company and Boolean filters from the model."""

        model = Vacancy
        fields = ("company", "remote", "closed")
