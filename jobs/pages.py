"""Server-rendered job catalog and applicant pages."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.functional import cached_property
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django.views.generic import ListView
from rest_framework.filters import SearchFilter
from rest_framework.request import Request

from .filters import VACANCY_SEARCH_FIELDS, VacancyFilter
from .models import Application, Vacancy
from .serializers import ApplicationSerializer


class CatalogView(ListView):
    """Render the public catalog with the same search and filters as the API."""

    template_name = "jobs/catalog.html"
    context_object_name = "vacancies"
    paginate_by = 6
    queryset = Vacancy.objects.select_related("company")
    search_fields = VACANCY_SEARCH_FIELDS

    @cached_property
    def filters(self):
        """Bind the existing vacancy filter set to the current query string."""
        return VacancyFilter(self.request.GET, queryset=super().get_queryset())

    def get_queryset(self):
        """Apply filters and text search, then order the results for display."""
        queryset = SearchFilter().filter_queryset(Request(self.request), self.filters.qs, self)
        if self.request.GET.get("sort") == "salary":
            return queryset.order_by("-salary", "title", "id")
        return queryset

    def get_context_data(self, **kwargs):
        """Provide filter values and preserve them when changing pages."""
        context = super().get_context_data(**kwargs)
        selection = self.request.GET.copy()
        selection.pop("page", None)
        context.update(filters=self.filters, selection=selection)
        return context


@require_http_methods(["GET", "POST"])
def vacancy_details(request, pk):
    """Show one vacancy and validate applications through the API serializer."""
    vacancy = get_object_or_404(Vacancy.objects.select_related("company"), pk=pk)
    context = {"vacancy": vacancy}
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect_to_login(request.path, login_url=reverse("catalog-login"))
        letter = request.POST.get("cover_letter", "")
        serializer = ApplicationSerializer(
            data={"vacancy": vacancy.pk, "cover_letter": letter},
            context={"request": request},
        )
        if serializer.is_valid():
            serializer.save()
            messages.success(request, "Отклик отправлен.")
            return redirect("catalog-vacancy", pk=vacancy.pk)
        context.update(errors=serializer.errors, cover_letter=letter)
        return render(request, "jobs/vacancy.html", context, status=400)
    if request.user.is_authenticated:
        context["has_applied"] = Application.objects.filter(vacancy=vacancy, owner=request.user).exists()
    return render(request, "jobs/vacancy.html", context)


@login_required(login_url="catalog-login")
@require_GET
def my_applications(request):
    """List only the signed-in applicant's submissions."""
    applications = Application.objects.filter(owner=request.user).select_related("vacancy__company")
    return render(request, "jobs/applications.html", {"applications": applications})


@login_required(login_url="catalog-login")
@require_POST
def withdraw_application(request, pk):
    """Remove an application by its ID after checking ownership."""
    application = get_object_or_404(Application, pk=pk, owner=request.user)
    application.delete()
    messages.success(request, "Отклик отозван.")
    return redirect("catalog-applications")
