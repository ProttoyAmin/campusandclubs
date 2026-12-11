"""Moderation: kick, ban, timeout and the club's moderation log."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.membership import (
    BanMemberAPIView,
    KickMemberAPIView,
    MySanctionStatusAPIView,
    SanctionListAPIView,
    TimeoutMemberAPIView,
)

urlpatterns: list[URLPattern | URLResolver] = [
    path('<int:pk>/members/<str:username>/kick/', KickMemberAPIView.as_view(), name='member_kick'),
    path('<int:pk>/members/<str:username>/ban/', BanMemberAPIView.as_view(), name='member_ban'),
    path('<int:pk>/members/<str:username>/timeout/', TimeoutMemberAPIView.as_view(), name='member_timeout'),
    path('<int:pk>/sanctions/', SanctionListAPIView.as_view(), name='club_sanctions'),
    path('<int:pk>/sanctions/me/', MySanctionStatusAPIView.as_view(), name='my_club_sanctions'),
]
