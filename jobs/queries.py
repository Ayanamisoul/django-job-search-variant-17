"""Compound vacancy selections used in the ORM demonstration."""

from django.db.models import Q

from .models import Vacancy


def open_remote_or_high_salary(company_id, salary_min):
    """Find open vacancies that are remote or meet the salary threshold."""
    return Vacancy.objects.filter(
        Q(company_id=company_id) & (Q(remote=True) | Q(salary__gte=salary_min)) & ~Q(closed=True),
    )


def office_entry_level_or_high_salary(company_id, salary_min):
    """Find office vacancies with no experience requirement or high salaries."""
    return Vacancy.objects.filter(
        Q(company_id=company_id)
        & (Q(experience_years=0) | Q(salary__gte=salary_min))
        & ~Q(remote=True),
    )
