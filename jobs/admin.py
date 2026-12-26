"""Staff interface for managing the vacancy catalog."""

from django.contrib import admin
from import_export.admin import ExportMixin
from simple_history.admin import SimpleHistoryAdmin

from .models import Vacancy
from .resources import VacancyResource, VacancyXLSX


@admin.register(Vacancy)
class VacancyAdmin(ExportMixin, SimpleHistoryAdmin):
    """Make changes to vacancies traceable from the change form."""

    history_list_display = ("salary", "closed", "experience_years")
    resource_classes = (VacancyResource,)
    formats = (VacancyXLSX,)

    def get_export_queryset(self, request):
        """Preserve the changelist filters and fetch company names with a join."""
        return super().get_export_queryset(request).select_related("company")
