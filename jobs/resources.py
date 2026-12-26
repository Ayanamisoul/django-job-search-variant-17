"""Data layout for spreadsheets downloaded by catalog staff."""

from import_export import fields, resources
from import_export.formats.base_formats import XLSX

from .models import Vacancy


class VacancyXLSX(XLSX):
    """Keep text starting with an equals sign from becoming an Excel formula."""

    def export_data(self, dataset, **kwargs):
        """Pass the escape option to the XLSX writer."""
        return super().export_data(dataset, escape=True, **kwargs)


class VacancyResource(resources.ModelResource):
    """Export the current catalog selection with Russian headers."""

    id = fields.Field(attribute="id", column_name="ID")
    company = fields.Field(column_name="Компания")
    title = fields.Field(attribute="title", column_name="Должность")
    salary = fields.Field(attribute="salary", column_name="Зарплата, ₽")
    status = fields.Field(column_name="Статус")

    class Meta:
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
