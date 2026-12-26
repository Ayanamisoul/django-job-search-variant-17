"""Populate the local demonstration catalog and applicant accounts."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from jobs.models import Application, Company, Vacancy

DEMO_PASSWORD = "JobSearchDemo17!"
COMPANIES = ("Север", "Вектор", "Горизонт")
VACANCIES = (
    ("Аналитик", "Север", 120000, True, False, 1),
    ("Бизнес-аналитик", "Север", 115000, False, False, 0),
    ("Инженер данных", "Север", 145000, True, True, 3),
    ("Тестировщик", "Север", 80000, False, False, 0),
    ("Backend-разработчик", "Вектор", 160000, True, False, 2),
    ("Дизайнер", "Вектор", 85000, False, False, 1),
    ("Аналитик", "Вектор", 95000, False, False, 1),
    ("Python-разработчик", "Вектор", 135000, False, False, 3),
    ("Системный аналитик", "Вектор", 125000, True, True, 2),
    ("Менеджер проектов", "Горизонт", 100000, False, False, 2),
    ("Стажёр", "Горизонт", 60000, True, False, 0),
)


class Command(BaseCommand):
    """Create reproducible demonstration data without resetting existing passwords."""

    help = "Загрузить 3 компании, 11 вакансий и 2 учебные учётные записи."

    @transaction.atomic
    def handle(self, *args, **options):
        """Preserve existing catalogue values and print the IDs for checks."""
        if not settings.DEBUG:
            raise CommandError("Демонстрационные учётные записи доступны только при DJANGO_DEBUG=1.")
        users = {}
        for username, first_name in (("anna", "Анна"), ("boris", "Борис")):
            user, created = get_user_model().objects.get_or_create(
                username=username, defaults={"first_name": first_name},
            )
            if not created and (user.is_staff or user.is_superuser):
                raise CommandError(f"Имя {username} занято учётной записью сотрудника.")
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            users[username] = user

        companies = {name: Company.objects.get_or_create(name=name)[0] for name in COMPANIES}
        vacancies = [self.load_vacancy(companies, entry) for entry in VACANCIES]
        for username, index in (("anna", 3), ("boris", 6)):
            Application.objects.get_or_create(
                vacancy=vacancies[index],
                owner=users[username],
                defaults={"cover_letter": "Готов обсудить условия работы."},
            )
        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы."))
        for vacancy in vacancies:
            self.stdout.write(f"{vacancy.pk:>3}  {vacancy}")

    @staticmethod
    def load_vacancy(companies, entry):
        """Insert a demo position and demonstrate salary history on creation."""
        title, company, salary, remote, closed, experience = entry
        vacancy, created = Vacancy.objects.get_or_create(
            title=title,
            company=companies[company],
            defaults={
                "salary": salary, "remote": remote, "closed": closed, "experience_years": experience,
            },
        )
        if created and company == "Вектор" and title == "Аналитик":
            vacancy.salary = 105000
            vacancy.save(update_fields=["salary"])
        return vacancy
