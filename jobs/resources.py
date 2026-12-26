"""Data layout for spreadsheets downloaded by catalog staff."""

from import_export import fields, resources, widgets
from import_export.formats.base_formats import XLSX

from .models import Vacancy


class VacancyXLSX(XLSX):
    """Keep text starting with an equals sign from becoming an Excel formula."""

    def export_data(self, dataset, **kwargs):
        """Pass the escape option to the XLSX writer."""
        return super().export_data(dataset, escape=True, **kwargs)


class VacancyResource(resources.ModelResource):
    """Export the current catalog selection with Russian headers."""

    id = fields.Field(attribute="id", column_name="ID", widget=widgets.IntegerWidget(coerce_to_string=False))
    company = fields.Field(column_name="Компания")
    title = fields.Field(attribute="title", column_name="Должность")
    salary = fields.Field(
        attribute="salary", column_name="Зарплата, ₽", widget=widgets.IntegerWidget(coerce_to_string=False),
    )
    status = fields.Field(column_name="Статус")

    class Meta:  # pylint: disable=too-few-public-methods
        """Set the column order and the name displayed on the export form."""

        model = Vacancy
        fields = ("id", "company", "title", "salary", "status")
        export_order = fields
        name = "Каталог по текущему отбору"

    def dehydrate_company(self, vacancy):
        """Show the publisher's name in place of its foreign key."""
        return vacancy.company.name

    def dehydrate_status(self, vacancy):
        """Use a readable Russian vacancy status."""
        return "Закрыта" if vacancy.closed else "Открыта"


class RemoteRecruitingResource(VacancyResource):
    """Provide an outreach list of current remote vacancies."""

    experience = fields.Field(
        attribute="experience_years",
        column_name="Опыт, лет",
        widget=widgets.IntegerWidget(coerce_to_string=False),
    )
    work_format = fields.Field(column_name="Формат работы")

    class Meta(VacancyResource.Meta):  # pylint: disable=too-few-public-methods
        """Add the columns recruiters need for outreach."""

        fields = (*VacancyResource.Meta.fields, "experience", "work_format")
        export_order = fields
        name = "Открытые удалённые вакансии"

    def filter_export(self, queryset, **kwargs):
        """Keep only remote vacancies currently accepting applications."""
        return queryset.filter(remote=True, closed=False)

    def dehydrate_work_format(self, vacancy):
        """Describe the work format for a spreadsheet shared with recruiters."""
        return "Удалённо" if vacancy.remote else "В офисе"
