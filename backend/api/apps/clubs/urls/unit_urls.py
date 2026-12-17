"""Units (departments, teams...) and their members and leads."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.unit import (
    UnitDetailAPIView,
    UnitLeadAPIView,
    UnitListCreateAPIView,
    UnitMemberRemoveAPIView,
    UnitMembersAPIView,
)

urlpatterns: list[URLPattern | URLResolver] = [
    path('<int:pk>/units/', UnitListCreateAPIView.as_view(), name='units'),
    path('<int:pk>/units/<int:unit_id>/', UnitDetailAPIView.as_view(), name='unit_detail'),
    path('<int:pk>/units/<int:unit_id>/members/', UnitMembersAPIView.as_view(), name='unit_members'),
    path('<int:pk>/units/<int:unit_id>/members/<uuid:user_id>/', UnitMemberRemoveAPIView.as_view(),
         name='unit_member_remove'),
    path('<int:pk>/units/<int:unit_id>/lead/', UnitLeadAPIView.as_view(), name='unit_lead'),
]
