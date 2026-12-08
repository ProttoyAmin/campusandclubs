"""Club invites."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.membership import (
    AcceptInviteAPIView,
    ListInvitesAPIView,
    RemoveInviteAPIView,
    RetreiveInviteByCodeAPIView,
    UpdateInviteStatusAPIView,
)

urlpatterns: list[URLPattern | URLResolver] = [
    # ==================== CLUB INVITES ====================
    path('<uuid:pk>/invites/', ListInvitesAPIView.as_view(), name='club_invites'),  # NEW
    path('invites/<str:invite_code>/', RetreiveInviteByCodeAPIView.as_view(), name='club_invites'),  # NEW
    path('<uuid:pk>/invites/<str:invite_code>/accept/', AcceptInviteAPIView.as_view(), name='invite_accept'),  # NEW
    path('<uuid:pk>/invites/<str:invite_code>/pause/', UpdateInviteStatusAPIView.as_view(), name='pause_invite'),  # NEW
    path('<uuid:pk>/invites/<str:invite_code>/remove/', RemoveInviteAPIView.as_view(), name='remove_invite'),  # NEW
    #     path('<int:pk>/invites/create/', views.create_invite,
    #          name='create_invite'),  # NEW
    #     path('invites/<str:invite_code>/', views.use_invite,
    #          name='use_invite'),  # NEW
    #     path('invites/<str:invite_code>/status/', views.invite_status,
    #          name='invite_status'),  # NEW
]
