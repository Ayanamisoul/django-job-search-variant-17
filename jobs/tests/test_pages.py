"""Verify the HTML catalog and application workflow."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from jobs.models import Application


class CatalogPageTests(TestCase):
    """Exercise the browser-facing pages with the demonstration catalog."""

    @classmethod
    @override_settings(DEBUG=True)
    def setUpTestData(cls):
        """Create the catalog and its two applicant accounts."""
        call_command("seed_demo", stdout=StringIO())
        cls.anna = get_user_model().objects.get(username="anna")
        cls.boris = get_user_model().objects.get(username="boris")

    def test_guest_catalog_renders_cards_search_and_pagination(self):
        """The root serves HTML and searches Cyrillic in the same way as the API."""
        home = reverse("catalog-home")
        response = self.client.get(home)
        self.assertContains(response, "Каталог вакансий")
        self.assertContains(response, 'href="/vacancies/5/"')
        self.assertEqual(len(response.context["vacancies"]), 6)
        second = self.client.get(home, {"page": 2})
        self.assertEqual(len(second.context["vacancies"]), 5)
        found = self.client.get(home, {"search": "анали", "closed": "false", "sort": "salary"})
        self.assertEqual([vacancy.pk for vacancy in found.context["vacancies"]], [1, 2, 7])
        empty = self.client.get(home, {"salary_min": 999999})
        self.assertContains(empty, "Вакансий не найдено")

    def test_application_from_vacancy_page_validates_letter_and_duplicates(self):
        """Guests are redirected to login and duplicate or closed applications are rejected."""
        vacancy = reverse("catalog-vacancy", args=[1])
        letter = {"cover_letter": "Готов обсудить проект."}
        login = reverse("catalog-login")
        self.assertRedirects(self.client.post(vacancy, letter), f"{login}?next={vacancy}")
        self.client.force_login(self.anna)
        self.assertContains(self.client.post(vacancy, {}), 'id="application-errors"', status_code=400)
        self.assertRedirects(self.client.post(vacancy, letter), vacancy)
        self.assertContains(self.client.post(vacancy, letter), "уже откликнулись", status_code=400)
        closed = reverse("catalog-vacancy", args=[3])
        self.assertContains(self.client.post(closed, letter), "На закрытую вакансию", status_code=400)
        self.assertEqual(Application.objects.filter(owner=self.anna, vacancy_id=1).count(), 1)

    def test_applications_are_scoped_to_the_signed_in_user(self):
        """A user can withdraw their own submission through POST only."""
        own = Application.objects.get(owner=self.anna)
        other = Application.objects.get(owner=self.boris)
        page = reverse("catalog-applications")
        self.client.force_login(self.anna)
        self.assertEqual(list(self.client.get(page).context["applications"]), [own])
        self.assertEqual(self.client.post(reverse("catalog-withdraw", args=[other.pk])).status_code, 404)
        own_url = reverse("catalog-withdraw", args=[own.pk])
        self.assertEqual(self.client.get(own_url).status_code, 405)
        self.assertRedirects(self.client.post(own_url), page)
        self.assertEqual(list(Application.objects.all()), [other])
