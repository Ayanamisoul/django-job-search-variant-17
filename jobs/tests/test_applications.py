"""Exercise the applications API using the DRF test client."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework.test import APITestCase

from jobs.models import Application, Company, Vacancy


class ApplicationTests(APITestCase):
    """Verify ownership and the unique vacancy and applicant pair."""

    @classmethod
    def setUpTestData(cls):
        """Create two applicants and two identically titled vacancies."""
        cls.anna = get_user_model().objects.create_user(username="anna")
        cls.boris = get_user_model().objects.create_user(username="boris")
        company = Company.objects.create(name="Север")
        other_company = Company.objects.create(name="Вектор")
        cls.first = Vacancy.objects.create(title="Аналитик", company=company, salary=100000)
        cls.second = Vacancy.objects.create(title="Аналитик", company=other_company, salary=120000)
        cls.url = reverse("application-list")

    def submit(self, vacancy, text="Готов обсудить проект", **extra):
        """Send an application to the collection endpoint."""
        return self.client.post(
            self.url, {"vacancy": vacancy.pk, "cover_letter": text, **extra}, format="json",
        )

    def test_create_uses_session_owner(self):
        """A valid POST saves the authenticated user as owner."""
        self.client.force_login(self.anna)
        response = self.submit(self.first, owner=self.boris.pk)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Application.objects.count(), 1)
        self.assertEqual(Application.objects.get().owner, self.anna)

    def test_duplicate_preserves_applications_for_two_vacancies(self):
        """Two distinct vacancy IDs pass and a repeated ID fails."""
        self.client.force_login(self.anna)
        self.assertEqual(self.submit(self.first).status_code, 201)
        self.assertEqual(self.submit(self.second).status_code, 201)
        response = self.submit(self.first, "Попытка повторного отклика")
        self.assertEqual(response.status_code, 400)
        self.assertIn("vacancy", response.data)
        self.assertEqual(Application.objects.count(), 2)
        self.assertEqual(Application.objects.get(vacancy=self.first).cover_letter, "Готов обсудить проект")
        listed = self.client.get(self.url)
        self.assertSetEqual({item["vacancy"] for item in listed.data}, {self.first.pk, self.second.pk})

    def test_guest_cannot_access_applications(self):
        """A guest receives 403 and cannot modify the database."""
        self.assertEqual(self.submit(self.first).status_code, 403)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(Application.objects.count(), 0)

    def test_list_only_own_applications(self):
        """The same vacancy accepts applications from different users."""
        self.client.force_login(self.boris)
        self.assertEqual(self.submit(self.first).status_code, 201)
        self.client.force_login(self.anna)
        own = self.submit(self.first)
        self.assertEqual(own.status_code, 201)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data], [own.data["id"]])
        self.assertEqual(Application.objects.count(), 2)

    def test_delete_uses_id_of_owned_application(self):
        """A foreign ID yields 404 and the owner can delete and reapply."""
        foreign = Application.objects.create(owner=self.boris, vacancy=self.first, cover_letter="Текст")
        self.client.force_login(self.anna)
        own = self.submit(self.first)
        foreign_url = reverse("application-detail", args=[foreign.pk])
        own_url = reverse("application-detail", args=[own.data["id"]])
        self.assertEqual(self.client.delete(foreign_url).status_code, 404)
        self.assertEqual(self.client.delete(own_url).status_code, 204)
        self.assertEqual(list(Application.objects.all()), [foreign])
        self.assertEqual(self.submit(self.first).status_code, 201)

    def test_database_rejects_duplicate_pair(self):
        """The constraint also works for writes outside the API."""
        Application.objects.create(vacancy=self.first, owner=self.anna, cover_letter="Первый")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Application.objects.create(vacancy=self.first, owner=self.anna, cover_letter="Второй")
        self.assertEqual(Application.objects.get().cover_letter, "Первый")

    def test_action_and_collection_share_permissions_and_validation(self):
        """Both endpoints reject guests, duplicates and closed vacancies."""
        action_url = reverse("vacancy-create-applications", args=[self.first.pk])
        payload = {"cover_letter": "Готов обсудить проект", "vacancy": self.second.pk}
        self.assertEqual(self.submit(self.first).status_code, 403)
        self.assertEqual(self.client.post(action_url, payload, format="json").status_code, 403)
        self.client.force_login(self.anna)
        created = self.client.post(action_url, payload, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(Application.objects.get().vacancy, self.first)
        self.assertEqual(Application.objects.get().owner, self.anna)
        duplicate = self.client.post(action_url, payload, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(duplicate.data, self.submit(self.first).data)
        self.second.closed = True
        self.second.save(update_fields=["closed"])
        closed_url = reverse("vacancy-create-applications", args=[self.second.pk])
        closed = self.client.post(closed_url, payload, format="json")
        self.assertEqual(closed.status_code, 400)
        self.assertEqual(closed.data, self.submit(self.second).data)
        self.assertEqual(Application.objects.count(), 1)
