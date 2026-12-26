"""DRF endpoints for vacancies and personal applications."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter

from .filters import VacancyFilter
from .models import Application, Vacancy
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
    search_fields = ("title",)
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

    def get_queryset(self):
        """Narrow the remote collection before applying user-supplied filters."""
        queryset = super().get_queryset()
        if self.action == "remote":
            return queryset.filter(remote=True, closed=False)
        return queryset


class ApplicationViewSet(
    mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet,
):
    """Restrict the application list and deletion to the account owner."""

    serializer_class = ApplicationSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_value_regex = r"[0-9]+"

    def get_queryset(self):
        """Use the authenticated user's reverse relationship."""
        return Application.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        """Use the current session to set the owner."""
        serializer.save(owner=self.request.user)
