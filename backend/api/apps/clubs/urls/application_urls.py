"""Join/leave, application forms and membership applications."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.club import AF_ListCreateAPIView, AF_RetrieveAPIView
from apps.clubs.viewss.membership import (
    ApplyForMembershipAPIView,
    ClubJoinView,
    LeaveClubView,
    MA_ApplicationResponses,
    MA_ApproveAPIView,
    MA_BulkApproveAPIView,
    MA_BulkRejectAPIView,
    MA_ListCreateAPIView,
    MA_RejectAPIView,
    MA_RetreiveAPIView,
    MA_WithdrawAPIView,
)

urlpatterns: list[URLPattern | URLResolver] = [
    path('<uuid:pk>/join/', ClubJoinView.as_view(),
         name='join_club'),    # ---- checked
    path('<uuid:pk>/leave/', LeaveClubView.as_view(),
         name='leave_club'),    # ---- checked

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
]
