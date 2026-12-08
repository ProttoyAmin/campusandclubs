"""Leave requests (clubs with preferences.leave_application=True). Leaving itself is DELETE <pk>/leave/ in application_urls."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs.viewss.membership import (
    LeaveApplicationApproveAPIView,
    LeaveApplicationDetailAPIView,
    LeaveApplicationListCreateAPIView,
    LeaveApplicationRejectAPIView,
    LeaveApplicationWithdrawAPIView,
    MyLeaveApplicationsAPIView,
)

urlpatterns: list[URLPattern | URLResolver] = [
    # ==================== LEAVE REQUESTS ====================
    path('<uuid:pk>/leave-applications/', LeaveApplicationListCreateAPIView.as_view(),
         name='leave_applications'),
    path('<uuid:pk>/leave-applications/me/', MyLeaveApplicationsAPIView.as_view(),
         name='my_leave_applications'),
    path('<uuid:pk>/leave-applications/<uuid:leave_pk>/', LeaveApplicationDetailAPIView.as_view(),
         name='leave_application_detail'),
    path('<uuid:pk>/leave-applications/<uuid:leave_pk>/approve/', LeaveApplicationApproveAPIView.as_view(),
         name='leave_application_approve'),
    path('<uuid:pk>/leave-applications/<uuid:leave_pk>/reject/', LeaveApplicationRejectAPIView.as_view(),
         name='leave_application_reject'),
    path('<uuid:pk>/leave-applications/<uuid:leave_pk>/withdraw/', LeaveApplicationWithdrawAPIView.as_view(),
         name='leave_application_withdraw'),
]
