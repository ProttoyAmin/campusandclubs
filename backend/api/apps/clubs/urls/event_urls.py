"""Club events (still served by the legacy views_event_views module)."""
from django.urls import URLPattern, URLResolver, path

from apps.clubs import views_event_views

urlpatterns: list[URLPattern | URLResolver] = [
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
]
