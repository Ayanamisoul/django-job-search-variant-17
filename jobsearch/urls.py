"""Root routes for the catalog, session login and administration."""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from jobs import pages
from jobs.views import ApplicationViewSet, VacancyViewSet

router = DefaultRouter()
router.register("vacancies", VacancyViewSet, basename="vacancy")
router.register("applications", ApplicationViewSet, basename="application")

urlpatterns = [
    path("", pages.CatalogView.as_view(), name="catalog-home"),
    path("vacancies/<int:pk>/", pages.vacancy_details, name="catalog-vacancy"),
    path("applications/", pages.my_applications, name="catalog-applications"),
    path("applications/<int:pk>/withdraw/", pages.withdraw_application, name="catalog-withdraw"),
    path("login/", auth_views.LoginView.as_view(
        template_name="jobs/login.html", next_page="catalog-home",
    ), name="catalog-login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="catalog-home"), name="catalog-logout"),
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api-auth/", include("rest_framework.urls")),
]
