"""Roles and the club's permission catalogue."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.club import (
    AssignRoleAPIView,
    ListCreateRoleAPIView,
    RetreiveRoleAPIView,
    RoleMembersAPIView,
    get_club_permissions,
)
from apps.clubs.views_members_views import manage_role

urlpatterns: list[URLPattern | URLResolver] = [
    #     # ==================== ROLE MANAGEMENT ====================
    path('<uuid:pk>/roles/', ListCreateRoleAPIView.as_view(), name='list_roles'),
    #     path('<int:pk>/roles/<int:user_id>/permissions/', views_members_views.get_user_permissions, name='get_user_permissions'),
    #     path('<int:pk>/roles/<int:user_id>/permissions/', views_members_views.get_user_club_permissions, name='get_user_club_permissions'),
    # governance members only (roles.assign, roles.manage, club.settings, club.admin)
    path('<uuid:pk>/permissions/', get_club_permissions, name='club_permissions'),
    #    path('<uuid:pk>/roles/<uuid:role_id>/assign/', views.add_role_to_member, name='add_role_to_member'),
    path('<uuid:pk>/roles/<uuid:role_id>/assign/',
         AssignRoleAPIView.as_view(), name='add_role_to_member'),
    #     path('<int:pk>/roles/set_primary_role/<int:user_id>/', views.set_primary_role, name='set_primary_role'),
    #     path('<int:pk>/roles/user/<int:user_id>/',
    #          views_members_views.get_user_roles, name='get_user_roles'),  # UPDATED
    #    path('<uuid:pk>/roles/create/',
    #         create_role, name='create_role'),
    # path('<uuid:pk>/roles/<uuid:role_id>/',
    #      manage_role, name='manage_role'),
    path('<uuid:pk>/roles/<uuid:role_id>/',
         RetreiveRoleAPIView.as_view(), name='role_detail'),
    #    path('<uuid:pk>/roles/<uuid:role_id>/members/',
    #         views_members_views.role_users, name='role_members'),  # NEW
    path('<uuid:pk>/roles/<uuid:role_id>/members/',
         RoleMembersAPIView.as_view(), name='role_members'),  # NEW
    #     path('<int:pk>/roles/<str:role_name>/users/',
    #          views_members_views.role_users_by_name, name='role_users_by_name'),  # NEW
]
