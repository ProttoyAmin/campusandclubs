from typing import Any

from core.pagination import StandardResultsSetPagination


def page_of(view: Any, queryset: Any, serializer_class: Any, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Paginate the queryset first, then serialize only that page."""
    request = view.request
    paginator = StandardResultsSetPagination()
    page = paginator.paginate_queryset(queryset, request, view=view)
    results = serializer_class(page, many=True, context=context or {"request": request}).data
    return {
        "count": paginator.page.paginator.count,
        "next": paginator.get_next_link(),
        "previous": paginator.get_previous_link(),
        "results": results,
    }
