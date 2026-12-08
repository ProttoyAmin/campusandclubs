"""Members of a club."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.membership import MemberDetailAPIView, list_members, member_detail, search_members

urlpatterns: list[URLPattern | URLResolver] = [
    #     # ==================== MEMBER MANAGEMENT ====================
    path('<uuid:pk>/members/', list_members,
         name='list_members'),    # ---- checked
    path('<uuid:pk>/members/search/', search_members,
         name='search_members'),  # NEW
    path('<uuid:pk>/members/<uuid:user_id>/', member_detail,
         name='member_detail'),  # NEW
    # after search/ and <uuid:user_id>/ so those win; any other segment is a username
    path('<uuid:pk>/members/<str:username>/', MemberDetailAPIView.as_view(),
         name='membership_detail'),
    # path('<int:pk>/members/<int:user_id>/role/',
    #      views_members_views.update_member_role, name='update_member_role'),
    # path('<int:pk>/members/<int:user_id>/remove/',
    #      views_members_views.remove_member, name='remove_member'),
    # path('<int:pk>/members/invite/', views_members_views.invite_member,
    #      name='invite_member'),  # NEW
    # path('<int:pk>/invites/', views_members_views.list_club_invites,
    #      name='club_invites'),  # NEW
    # path('invites/me/', views_members_views.my_club_invites,
    #      name='club_invites'),  # NEW
    # path('invites/accept/<int:invite_id>', views_members_views.accept_club_invite,
    #      name='accept_club_invite'),  # NEW
    #     path('<int:pk>/members/pending/', views_members_views.pending_members,
    #          name='pending_members'),  # NEW
    #     path('<int:pk>/members/requests/', views_members_views.membership_requests,
    #          name='membership_requests'),  # NEW
]
