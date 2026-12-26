"""Print the two compound ORM selections with their vacancy IDs."""

from django.core.management.base import BaseCommand, CommandError

from jobs.models import Company
from jobs.queries import office_entry_level_or_high_salary, open_remote_or_high_salary


class Command(BaseCommand):
    """Show the results for one company and one salary threshold."""

    help = "Выполнить два запроса с Q-объектами для выбранной компании."

    def add_arguments(self, parser):
        """Accept a company ID and the minimum high salary."""
        parser.add_argument("company_id", type=int)
        parser.add_argument("--salary-min", type=int, default=110000)

    def handle(self, *args, **options):
        """Print deterministic identifiers for both ORM selections."""
        company_id = options["company_id"]
        if not Company.objects.filter(pk=company_id).exists():
            raise CommandError("Компания с таким ID не найдена.")
        for number, query in enumerate(
            (open_remote_or_high_salary, office_entry_level_or_high_salary), start=1,
        ):
            selection = query(company_id, options["salary_min"])
            ids = ", ".join(str(key) for key in selection.order_by("pk").values_list("pk", flat=True))
            self.stdout.write(f"Q{number}: {ids or 'пусто'}")
