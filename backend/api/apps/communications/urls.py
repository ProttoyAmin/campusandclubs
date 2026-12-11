from django.urls import include, path

from .views.generics.generic_views import (
    ClubEmailDetailView,
    ClubEmailListCreateView,
    ClubEmailPreviewView,
    ClubEmailStatsView,
    SendEmailAPIView,
)

urlpatterns = [
    path("emails/", SendEmailAPIView.as_view(), name="send_email"),
    path("clubs/<slug:slug>/emails/", ClubEmailListCreateView.as_view(), name="club_emails"),
    path("clubs/<slug:slug>/emails/preview/", ClubEmailPreviewView.as_view(), name="club_email_preview"),
    path("clubs/<slug:slug>/emails/stats/", ClubEmailStatsView.as_view(), name="club_email_stats"),
    path("clubs/<slug:slug>/emails/<uuid:email_id>/", ClubEmailDetailView.as_view(), name="club_email_detail"),
    # Anymail webhooks (signals.py handles them):
    #   anymail/resend/tracking/   delivery, open, click, bounce... events
    #   anymail/resend/inbound/    emails sent to our addresses
    path("anymail/", include("anymail.urls")),
]
