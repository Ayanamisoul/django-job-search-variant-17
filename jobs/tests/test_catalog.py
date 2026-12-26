"""Check public vacancy requests."""

from django.urls import reverse
from rest_framework.test import APITestCase

from jobs.models import Company, Vacancy


class CatalogTests(APITestCase):
    """Exercise pagination and public access with the live URL router."""

    @classmethod
    def setUpTestData(cls):
        """Create eleven vacancies including an identically titled pair."""
        company = Company.objects.create(name="Вектор")
        cls.vacancies = [
            Vacancy.objects.create(title=f"Вакансия {index // 2:02}", company=company, salary=90000)
            for index in range(11)
        ]
        cls.url = reverse("vacancy-list")

    def test_guest_can_read_but_cannot_write(self):
        """Public reads work and an unknown detail is a 404."""
        self.assertEqual(self.client.get(self.url).status_code, 200)
        detail = reverse("vacancy-detail", args=[self.vacancies[0].pk])
        self.assertEqual(self.client.get(detail).status_code, 200)
        unknown = reverse("vacancy-detail", args=[100000])
        self.assertEqual(self.client.get(unknown).status_code, 404)
        self.assertIn(self.client.post(self.url, {}, format="json").status_code, (403, 405))
        self.assertEqual(Vacancy.objects.count(), 11)

    def test_order_and_page_size_with_equal_titles(self):
        """The two pages contain each primary key once in stable order."""
        first = self.client.get(self.url).data
        second = self.client.get(self.url, {"page": 2}).data
        self.assertEqual(first["count"], 11)
        self.assertEqual(len(first["results"]), 10)
        self.assertEqual(len(second["results"]), 1)
        keys = [item["id"] for item in first["results"] + second["results"]]
        self.assertEqual(keys, [vacancy.pk for vacancy in self.vacancies])

    def test_case_insensitive_cyrillic_search(self):
        """A partial lowercase search finds a capitalized Cyrillic title."""
        vacancy = self.vacancies[0]
        vacancy.title = "Аналитик данных"
        vacancy.save(update_fields=["title"])
        response = self.client.get(self.url, {"search": "аналит"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data["results"]], [vacancy.pk])
        literal = self.client.get(self.url, {"search": "%"})
        self.assertEqual(literal.data["results"], [])
