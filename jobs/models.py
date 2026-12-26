"""Companies, advertised positions and applicants' submissions."""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class Company(models.Model):
    """Organization that publishes vacancies."""

    name = models.CharField("название", max_length=150)

    class Meta:
        """Display companies by name with a stable tie breaker."""

        ordering = ("name", "id")
        verbose_name = "компания"
        verbose_name_plural = "компании"

    def __str__(self):
        return str(self.name)


class Vacancy(models.Model):
    """Position published by one company."""

    title = models.CharField("должность", max_length=150)
    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="vacancies", verbose_name="компания",
    )
    remote = models.BooleanField("удалённая работа", default=False)
    salary = models.PositiveIntegerField("зарплата, ₽")
    closed = models.BooleanField("закрыта", default=False)
    experience_years = models.PositiveSmallIntegerField("опыт, лет", default=0)
    history = HistoricalRecords()

    class Meta:
        """Order identically titled vacancies by their primary keys."""

        ordering = ("title", "id")
        verbose_name = "вакансия"
        verbose_name_plural = "вакансии"

    def __str__(self):
        return f"{self.title} · {self.company}"


class Application(models.Model):
    """Cover letter submitted by a user to a specific vacancy."""

    vacancy = models.ForeignKey(
        Vacancy, on_delete=models.CASCADE, related_name="applications", verbose_name="вакансия",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_applications",
        verbose_name="соискатель",
    )
    cover_letter = models.TextField("сопроводительное письмо", max_length=4000)

    class Meta:
        """Show the newest applications first."""

        ordering = ("-id",)
        constraints = [
            models.UniqueConstraint(fields=("vacancy", "owner"), name="unique_vacancy_owner"),
        ]
        verbose_name = "отклик"
        verbose_name_plural = "отклики"

    def __str__(self):
        return f"Отклик №{self.pk} на вакансию №{self.vacancy_id}"
