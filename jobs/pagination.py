"""Pagination policy for the public catalog."""

from rest_framework.pagination import PageNumberPagination


class VacancyPagination(PageNumberPagination):
    """Return at most ten vacancies per page."""

    page_size = 10
