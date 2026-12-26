"""Application metadata."""

from django.apps import AppConfig
from django.db.backends.signals import connection_created

from .search import UnicodeIContains, register_sqlite_casefold


class JobsConfig(AppConfig):
    """Configure the job catalog application."""

    name = "jobs"
    verbose_name = "Сервис поиска работы"

    def ready(self):
        """Use Unicode-aware matching on the vacancy title field only."""
        vacancy = self.get_model("Vacancy")
        next(field for field in vacancy._meta.fields if field.name == "title").register_lookup(
            UnicodeIContains,
        )
        connection_created.connect(register_sqlite_casefold, dispatch_uid="jobs.sqlite_casefold")
