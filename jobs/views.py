"""DRF endpoints for vacancies and personal applications."""

from collections.abc import Mapping

from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response

from .filters import VACANCY_SEARCH_FIELDS, SalaryCeilingForm, VacancyFilter
from .models import Application, Company, Vacancy
from .pagination import VacancyPagination
from .serializers import ApplicationSerializer, VacancySerializer


class VacancyViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """Allow everyone to browse and authorized staff to publish vacancy cards."""

    queryset = Vacancy.objects.select_related("company")
    serializer_class = VacancySerializer
    permission_classes = (permissions.AllowAny,)
    pagination_class = VacancyPagination
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_class = VacancyFilter
    search_fields = VACANCY_SEARCH_FIELDS
    lookup_value_regex = r"[0-9]+"

    def get_permissions(self):
        """Require staff status and the add_vacancy permission for publication."""
        if self.action == "create":
            return [permissions.IsAdminUser(), permissions.DjangoModelPermissions()]
        return super().get_permissions()

    @action(detail=False)
    def remote(self, request, *args, **kwargs):
        """List open remote vacancies with the catalog's filters and pagination."""
        return self.list(request, *args, **kwargs)

    @action(detail=False, url_path=r"company/(?P<company_id>[0-9]+)")
    def by_company(self, request, *args, **kwargs):
        """List vacancies belonging to the company identified in the URL."""
        return self.list(request, *args, **kwargs)

    @action(detail=False, url_path="salary-ceiling")
    def salary_ceiling(self, request, *args, **kwargs):
        """Read and validate the salary_max query parameter explicitly."""
        limits = SalaryCeilingForm(request.query_params)
        if not limits.is_valid():
            raise ValidationError(limits.errors)
        queryset = self.get_queryset().filter(salary__lte=limits.cleaned_data["salary_max"])
        page = self.paginate_queryset(self.filter_queryset(queryset))
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(
        methods=["post"],
        detail=True,
        url_path="create-applications",
        permission_classes=(permissions.IsAuthenticated,),
        serializer_class=ApplicationSerializer,
    )
    def create_applications(self, request, **kwargs):
        """Create an application for the vacancy in the URL."""
        vacancy = self.get_object()
        data = request.data
        if isinstance(data, Mapping):
            data = {**data, "vacancy": vacancy.pk}
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def get_queryset(self):
        """Apply each collection's base scope before user-supplied filters."""
        queryset = super().get_queryset()
        if self.action == "remote":
            return queryset.filter(remote=True, closed=False)
        if self.action == "by_company":
            company = get_object_or_404(Company, pk=self.kwargs["company_id"])
            return queryset.filter(company=company)
        return queryset


class ApplicationViewSet(
    mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet,
):
    """Restrict the application list and deletion to the account owner."""

    serializer_class = ApplicationSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_value_regex = r"[0-9]+"

    def get_queryset(self):
        """Select only records belonging to the authenticated user."""
        return Application.objects.filter(owner=self.request.user)
