from typing import Any

from rest_framework.permissions import IsAuthenticated

from apps.notifications.policies import NotificationPolicy
from apps.notifications.services import NotificationService
from core.pagination import StandardResultsSetPagination
from core.views.base import BaseAPIView


class NotificationAPIView(BaseAPIView[NotificationPolicy, NotificationService]):
    """Signed-in only; the service scopes everything to request.user."""

    permission_classes = [IsAuthenticated]
    policy_class = NotificationPolicy
    service_class = NotificationService

    def page_of(self, queryset: Any, serializer_class: Any) -> dict[str, Any]:
        """Paginate the QUERYSET first, then serialize only that page."""
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, self.request, view=self)
        results = serializer_class(page, many=True, context={"request": self.request}).data
        return {
            "count": paginator.page.paginator.count,
            "next": paginator.get_next_link(),
            "previous": paginator.get_previous_link(),
            "results": results,
        }
