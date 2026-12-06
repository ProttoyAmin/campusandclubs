# apps/clubs/urls.py
from apps.clubs.viewss.membership.generics.application import ApplyForMembershipAPIView
from apps.clubs.viewss.role_views import ListCreateRoleAPIView, RetreiveRoleAPIView, RoleMembersAPIView
from apps.clubs.viewss.invite.invite_views import RemoveInviteAPIView
from apps.clubs.viewss.invite.invite_views import RetreiveInviteByCodeAPIView
from apps.clubs.viewss.invite.invite_views import UpdateInviteStatusAPIView
from apps.clubs.viewss.invite.invite_views import AcceptInviteAPIView
from django.urls import include
from apps.clubs.viewss.club.generics.generic_views import ClubSettingsViewset
from django.urls import path

from . import views, views_clubs_post_views, views_members_views, views_event_views
from apps.clubs.viewss.club.generics import (
    ClubListCreateView,
    ClubRetrieveUpdateDestroyAPIView,
    DepartmentTemplateListView
)

from apps.clubs.viewss.club.common import (
    recommended_clubs,
    ClubJoinView,
    LeaveClubView,
    AF_ListCreateAPIView,
    trending_clubs,
    search_clubs,
    list_posts,
    list_permissions,
    clubs_by_origin,
    club_stats,
    ClubMediaUploadView,
    AF_RetrieveAPIView,
)

from apps.clubs.viewss.membership.common import (
    list_members, 
    member_detail, 
    search_members,
    get_club_permissions,
    MemberDetailAPIView,
)
from apps.clubs.viewss.role_views import (
    AssignRoleAPIView
)

from apps.clubs.viewss.membership.generics import (
    MA_ApproveAPIView,
    MA_RejectAPIView,
    MA_WithdrawAPIView,
    MA_ListCreateAPIView,
    MA_RetreiveAPIView,
    MA_BulkApproveAPIView,
    MA_BulkRejectAPIView,
    MA_ApplicationResponses
)
from apps.clubs.viewss.invite.invite_views import ListInvitesAPIView

from rest_framework.routers import DefaultRouter
from django.urls import URLResolver
from django.urls import URLPattern


app_name = 'clubs'


router = DefaultRouter()
router.register(r'', ClubSettingsViewset, basename='club-settings')

urlpatterns: list[URLPattern | URLResolver]  = [

    path(
    '<uuid:pk>/settings/',
    include(router.urls),
    ),
    path(
    'permissions/',
    list_permissions,
    name='club_permissions_list'
    ),
    # ==================== CLUB MANAGEMENT ====================
    #     path('', views.list_clubs, name='list_clubs'),    # ---- checked
    path('', ClubListCreateView.as_view(), name='list_clubs'),    # ---- checked
    path('department-templates/', DepartmentTemplateListView.as_view(), name='club_department_templates'),    # ---- checked
    # path('<uuid:pk>/', club_info, name='club_info'),
    path('<uuid:pk>/', ClubRetrieveUpdateDestroyAPIView.as_view(),
         name='club_info'),
    path('<str:slug>/', ClubRetrieveUpdateDestroyAPIView.as_view(lookup_field='slug'),
         name='club_info_slug'),

    #     path('create/', views.create_club, name='create_club'),    # ---- checked

    path('<uuid:pk>/join/', ClubJoinView.as_view(),
         name='join_club'),    # ---- checked

    path('<uuid:pk>/leave/', LeaveClubView.as_view(),
         name='leave_club'),    # ---- checked


    path('test/manager/', views.SuperuserOnlyStrictTestView.as_view(),
         name='manager_only_test'),

    #     path('<uuid:pk>/stats/', views.club_stats, name='club_stats'),  # NEW

    #     path('<uuid:pk>/upload-media/', views.ClubMediaUploadView.as_view(), name='ClubMediaUploadView'),  # NEW


    #     # ==================== CLUB APPLICATIONS ====================
    path('<uuid:pk>/application-forms/', AF_ListCreateAPIView.as_view(),
         name='application_forms'),      # ---- checked
    path('<uuid:pk>/application-forms/<int:form_pk>/', AF_RetrieveAPIView.as_view(),
         name='application_forms_detail'),      # ---- checked
         
    path('<uuid:pk>/applications/', MA_ListCreateAPIView.as_view(),
         name='applications'),      # ---- checked

    path('<uuid:pk>/apply/', ApplyForMembershipAPIView.as_view(),
         name='apply_for_club'),      # ---- checked

    path('<uuid:pk>/applications/bulk-approve/', MA_BulkApproveAPIView.as_view(),
         name='application_bulk_approve'),      # ---- checked

    path('<uuid:pk>/applications/bulk-reject/', MA_BulkRejectAPIView.as_view(),
         name='application_bulk_reject'),      # ---- checked

    path('<uuid:pk>/applications/<uuid:application_pk>/', MA_RetreiveAPIView.as_view(),
         name='application_detail'),      # ---- checked
     
    path('<uuid:pk>/applications/<uuid:application_pk>/responses/', MA_ApplicationResponses.as_view(),
         name='application_form_detail'),      # ---- checked

    path('<uuid:pk>/applications/<uuid:application_pk>/approve/',
         MA_ApproveAPIView.as_view(), name='application_approve'),

    path('<uuid:pk>/applications/<uuid:application_pk>/reject/',
         MA_RejectAPIView.as_view(), name='application_reject'),

    path('<uuid:pk>/applications/<uuid:application_pk>/withdraw/',
         MA_WithdrawAPIView.as_view(), name='application_withdraw'),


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

    #     # ==================== ROLE MANAGEMENT ====================
        path('<uuid:pk>/roles/', ListCreateRoleAPIView.as_view(), name='list_roles'),
    #     path('<int:pk>/roles/<int:user_id>/permissions/', views_members_views.get_user_permissions, name='get_user_permissions'),
    #     path('<int:pk>/roles/<int:user_id>/permissions/', views_members_views.get_user_club_permissions, name='get_user_club_permissions'),
        path('<uuid:pk>/permissions/', get_club_permissions, name='club_permissions'),
     #    path('<uuid:pk>/roles/<uuid:role_id>/assign/', views.add_role_to_member, name='add_role_to_member'),
        path('<uuid:pk>/roles/<uuid:role_id>/assign/', AssignRoleAPIView.as_view(), name='add_role_to_member'),
    #     path('<int:pk>/roles/set_primary_role/<int:user_id>/', views.set_primary_role, name='set_primary_role'),
    #     path('<int:pk>/roles/user/<int:user_id>/',
    #          views_members_views.get_user_roles, name='get_user_roles'),  # UPDATED
     #    path('<uuid:pk>/roles/create/',
     #         create_role, name='create_role'),
     #    path('<uuid:pk>/roles/<uuid:role_id>/',
     #         views_members_views.manage_role, name='manage_role'),
        path('<uuid:pk>/roles/<uuid:role_id>/',
             RetreiveRoleAPIView.as_view(), name='role_detail'),
     #    path('<uuid:pk>/roles/<uuid:role_id>/members/',
     #         views_members_views.role_users, name='role_members'),  # NEW
        path('<uuid:pk>/roles/<uuid:role_id>/members/',
             RoleMembersAPIView.as_view(), name='role_members'),  # NEW
    #     path('<int:pk>/roles/<str:role_name>/users/',
    #          views_members_views.role_users_by_name, name='role_users_by_name'),  # NEW


    #     # ==================== EVENT MANAGEMENT ====================
    path('<uuid:pk>/events/', views_event_views.list_events, name='list_events'),
    #     path('<int:pk>/events/public/', views_event_views.public_club_events,
    #          name='public_club_events'),  # NEW
    #     path('<int:pk>/events/my/', views_event_views.user_events,
    #          name='user_events'),  # NEW
        path('<uuid:pk>/events/create/',
             views_event_views.create_event, name='create_event'),
    #     path('<int:pk>/events/<int:event_id>/',
    #          views_event_views.event_detail, name='event_detail'),
    #     path('<int:pk>/events/<int:event_id>/join/',
    #          views_event_views.join_event, name='join_event'),
    #     path('<int:pk>/events/<int:event_id>/leave/',
    #          views_event_views.leave_event, name='leave_event'),
    #     path('<int:pk>/events/<int:event_id>/participants/',
    #          views_event_views.event_participants, name='event_participants'),
    #     path('<int:pk>/events/<int:event_id>/status/',
    #          views_event_views.update_event_status, name='update_event_status'),  # NEW
    # #     path('<int:pk>/events/upcoming/', views_event_views.upcoming_events,
    # #          name='upcoming_events'),  # NEW
    # #     path('<int:pk>/events/past/', views_event_views.past_events,
    # #          name='past_events'),  # NEW
    path('<uuid:pk>/posts/', list_posts, name='list_posts'),

    #     # ==================== CLUB SETTINGS ====================
    # #     path('<int:pk>/settings/', views.club_settings, name='club_settings'),  # NEW
    # #     path('<int:pk>/settings/privacy/', views.update_club_privacy,
    # #          name='update_club_privacy'),  # NEW
    # #     path('<int:pk>/settings/transfer-ownership/', views.transfer_ownership,
    # #          name='transfer_ownership'),  # NEW
    # #     path('<int:pk>/settings/delete/', views.delete_club,
    # #          name='delete_club'),  # NEW (soft delete)

    # #     # ==================== ANALYTICS & INSIGHTS ====================
    path('<int:pk>/stats/', club_stats, name='club_stats'),  # NEW
    # #     path('<int:pk>/analytics/', views.club_analytics, name='club_analytics'),  # NEW
    # #     path('<int:pk>/analytics/engagement/', views.engagement_analytics,
    # #          name='engagement_analytics'),  # NEW
    # #     path('<int:pk>/analytics/members/', views.member_analytics,
    # #          name='member_analytics'),  # NEW

    #     # ==================== SEARCH & DISCOVERY ====================
    path('recommended/', recommended_clubs, name='recommended_clubs'),
    path('search/', search_clubs, name='search_clubs'),  # NEW
    path('trending/', trending_clubs, name='trending_clubs'),  # NEW
    #     path('categories/', views.club_categories, name='club_categories'),  # NEW
    path('origin/<str:origin>/', clubs_by_origin,
         name='clubs_by_origin'),  # NEW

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