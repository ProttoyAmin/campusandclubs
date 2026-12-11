"""Looking up other users: profiles, lists, search and their posts."""
from django.urls import URLPattern, URLResolver, path

from apps.accounts.views.discovery import (
    UserClubsView,
    UserDetailView,
    UserListView,
    UserPostsView,
    UserSearchView,
)

urlpatterns: list[URLPattern | URLResolver] = [
    path("users/user/<str:username>/", UserDetailView.as_view(), name="user_details_by_username"),
    path("users/user/<str:username>/clubs/", UserClubsView.as_view(), name="user_clubs"),
    path("users/<uuid:user_id>/posts/", UserPostsView.as_view(), name="user_posts"),
    path("all/", UserListView.as_view(), name="all_users"),
    path("search/", UserSearchView.as_view(), name="search_users"),
]
