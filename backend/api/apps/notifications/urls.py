from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.NotificationListView.as_view(), name="list"),
    path("follow-requests/", views.FollowRequestNotificationListView.as_view(), name="follow_requests"),
    path("counts/", views.NotificationCountsView.as_view(), name="counts"),
    path("read/", views.NotificationBulkReadView.as_view(), name="read_many"),
    path("read-all/", views.NotificationReadAllView.as_view(), name="read_all"),
    path("seen-all/", views.NotificationSeenAllView.as_view(), name="seen_all"),
    path("<uuid:notification_id>/", views.NotificationDetailView.as_view(), name="detail"),
    path("<uuid:notification_id>/read/", views.NotificationReadView.as_view(), name="read"),
    path("<uuid:notification_id>/unread/", views.NotificationUnreadView.as_view(), name="unread"),
]
