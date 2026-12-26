"""Staff interface for managing the vacancy catalog."""

from django.contrib import admin
from django.db.models import Count
from import_export.admin import ExportMixin
from simple_history.admin import SimpleHistoryAdmin

from .models import Application, Company, Vacancy
from .resources import RemoteRecruitingResource, VacancyResource, VacancyXLSX


admin.site.site_header = "Сервис поиска работы"
admin.site.site_title = "Управление вакансиями"


class VacancyInline(admin.TabularInline):
    """Review and edit positions from the publisher's company form."""

    model = Vacancy
    fields = ("title", "salary", "remote", "closed", "experience_years")
    extra = 0
    show_change_link = True


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    """Find publishers and edit their vacancies inline."""

    search_fields = ("name",)
    inlines = (VacancyInline,)


@admin.register(Vacancy)
class VacancyAdmin(ExportMixin, SimpleHistoryAdmin):
    """Make changes to vacancies traceable from the change form."""

    history_list_display = ("salary", "closed", "experience_years")
    resource_classes = (VacancyResource, RemoteRecruitingResource)
    formats = (VacancyXLSX,)
    list_display = (
        "title", "company", "salary", "remote", "closed", "experience_years", "application_count",
    )
    list_select_related = ("company",)
    search_fields = ("title", "company__name")
    list_filter = ("closed", "remote", "company")
    autocomplete_fields = ("company",)
    fieldsets = (
        ("Публикация", {"fields": ("title", "company", "closed")}),
        ("Условия работы", {"fields": ("salary", "experience_years", "remote")}),
    )

    def get_queryset(self, request):
        """Calculate the application count in the same query as the list."""
        return super().get_queryset(request).annotate(total_applications=Count("applications"))

    @admin.display(description="Отклики", ordering="total_applications")
    def application_count(self, vacancy):
        """Show the number of submitted applications."""
        return vacancy.total_applications

    def get_export_queryset(self, request):
        """Preserve the changelist filters and fetch company names with a join."""
        return super().get_export_queryset(request).select_related("company")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    """Allow authorized staff to inspect existing applications."""

    list_display = ("id", "vacancy", "owner")
    list_select_related = ("vacancy__company", "owner")
    search_fields = ("vacancy__title", "owner__username")

    def has_add_permission(self, request):
        """Use the applicants' API to submit a new application."""
        return False

    def has_change_permission(self, request, obj=None):
        """Keep application submissions read-only in the admin."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Let owners withdraw their own applications through the API."""
        return False
