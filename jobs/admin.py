"""Staff interface for managing the vacancy catalog."""

from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Vacancy


@admin.register(Vacancy)
class VacancyAdmin(SimpleHistoryAdmin):
    """Make changes to vacancies traceable from the change form."""

    history_list_display = ("salary", "closed", "experience_years")
