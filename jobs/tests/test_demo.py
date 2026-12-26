"""Verify the documented demo cases against their real routes and data."""

from io import BytesIO, StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from openpyxl import load_workbook
from rest_framework.test import APIClient, APITestCase
from simple_history.utils import get_history_manager_for_model

from jobs.models import Application, Vacancy
from jobs.resources import RemoteRecruitingResource, VacancyResource


class DemoTests(APITestCase):
    """Cover the grade-five demo, admin export and staff vacancy form."""

    @classmethod
    @override_settings(DEBUG=True)
    def setUpTestData(cls):
        """Create data matching the README and a staff account for admin checks."""
        call_command("seed_demo", stdout=StringIO())
        cls.admin = get_user_model().objects.create_superuser(username="admin")
        cls.anna = get_user_model().objects.get(username="anna")
        cls.url = reverse("vacancy-list")
        cls.export_url = reverse("admin:jobs_vacancy_export")

    def assert_selection(self, url, params, expected):
        """Check the exact IDs and total independently of display order."""
        response = self.client.get(url, params, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], len(expected))
        self.assertEqual(sorted(row["id"] for row in response.data["results"]), expected)

    def test_five_independent_filters_and_combination(self):
        """Verify individual filters, intersecting filters and empty matches."""
        cases = (
            ({"company": 2}, [5, 6, 7, 8, 9]),
            ({"remote": "true"}, [1, 3, 5, 9, 11]),
            ({"salary_min": 90000}, [1, 2, 3, 5, 7, 8, 9, 10]),
            ({"closed": "false"}, [1, 2, 4, 5, 6, 7, 8, 10, 11]),
            ({"experience_max": 2}, [1, 2, 4, 5, 6, 7, 9, 10, 11]),
            ({"company": 2, "remote": "true"}, [5, 9]),
            ({"salary_min": 999999}, []),
            ({"search": "аналитик"}, [1, 2, 7, 9]),
        )
        for params, expected in cases:
            with self.subTest(params=params):
                self.assert_selection(self.url, params, expected)

    def test_remote_and_grade_five_collection_routes(self):
        """Verify the public action, path argument and explicit query parameter."""
        remote = reverse("vacancy-remote")
        self.assert_selection(remote, {}, [1, 5, 11])
        company = reverse("vacancy-by-company", kwargs={"company_id": 2})
        self.assert_selection(company, {}, [5, 6, 7, 8, 9])
        ceiling = reverse("vacancy-salary-ceiling")
        self.assert_selection(ceiling, {"salary_max": 90000}, [4, 6, 11])
        for params in ({}, {"salary_max": -1}, {"salary_max": "текст"}):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(ceiling, params).status_code, 400)
        unknown = reverse("vacancy-by-company", kwargs={"company_id": 999})
        self.assertEqual(self.client.get(unknown, HTTP_ACCEPT="application/json").status_code, 404)

    def test_experience_validation_and_staff_permissions(self):
        """A staff POST accepts zero and rejects a negative experience requirement."""
        payload = {"title": "Инженер", "company": 2, "salary": 90000, "experience_years": 0}
        self.client.force_login(self.anna)
        self.assertEqual(self.client.post(self.url, payload, format="json").status_code, 403)
        self.client.force_login(self.admin)
        created = self.client.post(self.url, payload, format="json")
        self.assertEqual(created.status_code, 201)
        bad = self.client.post(self.url, {**payload, "experience_years": -1}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("experience_years", bad.data)
        self.assertEqual(Vacancy.objects.count(), 12)
        self.assertEqual(Vacancy.objects.get(pk=created.data["id"]).experience_years, 0)

    def test_logged_in_post_requires_csrf_token(self):
        """Session authentication rejects a POST with missing CSRF credentials."""
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.anna)
        response = client.post(reverse("application-list"), {"vacancy": 1}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertIn("CSRF", str(response.data["detail"]))
        self.assertEqual(Application.objects.count(), 2)

    def test_compound_orm_queries(self):
        """Check both documented Q selections."""
        output = StringIO()
        call_command("show_queries", 1, stdout=output)
        self.assertEqual(output.getvalue().splitlines(), ["Q1: 1, 2", "Q2: 2, 4"])

    def test_admin_search_and_history(self):
        """The admin displays search results, sections and two salary versions."""
        self.client.force_login(self.admin)
        listed = self.client.get(reverse("admin:jobs_vacancy_changelist"), {"q": "аналитик"})
        self.assertEqual(listed.context["cl"].result_count, 4)
        company_form = self.client.get(reverse("admin:jobs_company_change", args=[2]))
        self.assertEqual(company_form.context["inline_admin_formsets"][0].formset.initial_form_count(), 5)
        vacancy_form = self.client.get(reverse("admin:jobs_vacancy_change", args=[7]))
        self.assertContains(vacancy_form, "Условия работы")
        history = self.client.get(reverse("admin:jobs_vacancy_history", args=[7]))
        self.assertEqual(history.status_code, 200)
        history_manager = get_history_manager_for_model(Vacancy)
        salaries = list(history_manager.filter(id=7).values_list("salary", flat=True))
        self.assertEqual(salaries, [105000, 95000])

    def export_rows(self, index, resource, filters=""):
        """Submit the actual admin export form and open its XLSX response."""
        payload = {
            f"{resource.__name__.lower()}_{field}": "on" for field in resource().get_export_order()
        }
        response = self.client.post(self.export_url + filters, {"format": 0, "resource": index, **payload})
        self.assertEqual(response.status_code, 200)
        self.assertIn("xlsx", response.headers["Content-Disposition"])
        workbook = load_workbook(BytesIO(response.content), read_only=True)
        try:
            return list(workbook.active.values)
        finally:
            workbook.close()

    def test_admin_exports_current_catalog_selection_and_empty_headers(self):
        """The catalog workbook respects filters and keeps headers for an empty selection."""
        self.client.force_login(self.admin)
        header = ("ID", "Компания", "Должность", "Зарплата, ₽", "Статус")
        rows = self.export_rows(0, VacancyResource, "?company__id__exact=2")
        self.assertEqual(rows[0], header)
        self.assertEqual(sorted(row[0] for row in rows[1:]), [5, 6, 7, 8, 9])
        self.assertIn((7, "Вектор", "Аналитик", 105000, "Открыта"), rows)
        self.assertIn((9, "Вектор", "Системный аналитик", 125000, "Закрыта"), rows)
        self.assertEqual(self.export_rows(0, VacancyResource, "?q=несуществующая"), [header])

    def test_admin_exports_open_remote_vacancies(self):
        """The recruiter workbook adds experience and excludes office and closed roles."""
        self.client.force_login(self.admin)
        rows = self.export_rows(1, RemoteRecruitingResource)
        self.assertEqual(rows[0][-2:], ("Опыт, лет", "Формат работы"))
        self.assertEqual(sorted(row[0] for row in rows[1:]), [1, 5, 11])
        self.assertIn((5, "Вектор", "Backend-разработчик", 160000, "Открыта", 2, "Удалённо"), rows)
