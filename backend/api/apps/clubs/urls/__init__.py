"""
apps.clubs URLs, one module per area. `include('apps.clubs.urls')` loads
this package, which joins them:

    club_urls        club CRUD, settings, posts, stats
    discovery_urls   recommended / search / trending / origin
    membership_urls  members, search, member details
    application_urls join, leave, application forms, applications
    role_urls        roles, role assignment, the permission catalogue
    unit_urls        units (departments, teams), their members and leads
    invite_urls      invites
    leave_urls       leave requests
    moderation_urls  kick, ban, timeout, moderation log
    event_urls       events

Order matters only for `club_urls.slug_patterns` (`<str:slug>/`), which
matches any single segment and therefore goes last.
"""
from django.urls import URLPattern, URLResolver

from . import (
    application_urls,
    club_urls,
    discovery_urls,
    event_urls,
    invite_urls,
    leave_urls,
    membership_urls,
    moderation_urls,
    role_urls,
    unit_urls,
)

app_name = 'clubs'

urlpatterns: list[URLPattern | URLResolver] = [
    *club_urls.urlpatterns,
    *discovery_urls.urlpatterns,
    *application_urls.urlpatterns,
    *membership_urls.urlpatterns,
    *role_urls.urlpatterns,
    *unit_urls.urlpatterns,
    *event_urls.urlpatterns,
    *invite_urls.urlpatterns,
    *leave_urls.urlpatterns,
    *moderation_urls.urlpatterns,
    *club_urls.slug_patterns,
]
