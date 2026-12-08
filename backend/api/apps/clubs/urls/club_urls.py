"""Club CRUD, settings and stats. `slug_patterns` goes last in __init__ (it matches any single segment)."""
from django.urls import URLPattern, URLResolver, include, path
from rest_framework.routers import DefaultRouter

from apps.clubs import views
from apps.clubs.viewss.club import (
    ClubListCreateView,
    ClubMediaUploadView,
    ClubPostRemoveAPIView,
    ClubRetrieveUpdateDestroyAPIView,
    ClubSettingsViewset,
    DepartmentTemplateListView,
    club_stats,
    list_permissions,
    list_posts,
)

router = DefaultRouter()
router.register(r'', ClubSettingsViewset, basename='club-settings')

urlpatterns: list[URLPattern | URLResolver] = [
    # before the router include so `media/` isn't taken as a router route
    path('<uuid:pk>/settings/media/', ClubMediaUploadView.as_view(), name='club_settings_media'),
    path('<uuid:pk>/settings/', include(router.urls)),
    path('permissions/', list_permissions, name='club_permissions_list'),

    # ==================== CLUB MANAGEMENT ====================
    #     path('', views.list_clubs, name='list_clubs'),    # ---- checked
    path('', ClubListCreateView.as_view(), name='list_clubs'),    # ---- checked
    path('department-templates/', DepartmentTemplateListView.as_view(), name='club_department_templates'),    # ---- checked
    # path('<uuid:pk>/', club_info, name='club_info'),
    path('<uuid:pk>/', ClubRetrieveUpdateDestroyAPIView.as_view(), name='club_info'),

    #     path('create/', views.create_club, name='create_club'),    # ---- checked

    path('test/manager/', views.SuperuserOnlyStrictTestView.as_view(), name='manager_only_test'),

    #     path('<uuid:pk>/stats/', views.club_stats, name='club_stats'),  # NEW

    #     path('<uuid:pk>/upload-media/', views.ClubMediaUploadView.as_view(), name='ClubMediaUploadView'),  # NEW

    path('<uuid:pk>/posts/', list_posts, name='list_posts'),
    path('<uuid:pk>/posts/<uuid:post_id>/', ClubPostRemoveAPIView.as_view(), name='club_post_remove'),

    #     # ==================== CLUB SETTINGS ====================
    # #     path('<int:pk>/settings/', views.club_settings, name='club_settings'),  # NEW
    # #     path('<int:pk>/settings/privacy/', views.update_club_privacy,
    # #          name='update_club_privacy'),  # NEW
    # #     path('<int:pk>/settings/transfer-ownership/', views.transfer_ownership,
    # #          name='transfer_ownership'),  # NEW
    # #     path('<int:pk>/settings/delete/', views.delete_club,
    # #          name='delete_club'),  # NEW (soft delete)

    # #     # ==================== ANALYTICS & INSIGHTS ====================
    path('<uuid:pk>/stats/', club_stats, name='club_stats'),  # NEW
    # #     path('<int:pk>/analytics/', views.club_analytics, name='club_analytics'),  # NEW
    # #     path('<int:pk>/analytics/engagement/', views.engagement_analytics,
    # #          name='engagement_analytics'),  # NEW
    # #     path('<int:pk>/analytics/members/', views.member_analytics,
    # #          name='member_analytics'),  # NEW
]

# Matches any single path segment, so it must come after every other
# one-segment route (recommended/, search/, trending/, permissions/ ...).
slug_patterns: list[URLPattern | URLResolver] = [
    path('<str:slug>/', ClubRetrieveUpdateDestroyAPIView.as_view(lookup_field='slug'), name='club_info_slug'),
]
