"""api/v1/connections/

    users/<id>/relationship/   GET
    users/<id>/follow/         POST follow (or request) · DELETE unfollow (or cancel)
    users/<id>/follower/       DELETE remove them from your followers
    users/<id>/followers/      GET    users/<id>/following/   GET
    users/<id>/mutual/         GET
    users/<id>/block/          POST block · DELETE unblock
    suggestions/               GET
    requests/                  GET received · requests/sent/ GET
    requests/accept-all/       POST
    requests/<id>/accept/      POST · requests/<id>/reject/ POST
"""
from django.urls import path

from .views import BlockViewSet, FollowRequestViewSet, FollowViewSet

app_name = "connections"

U = "users/<uuid:user_id>/"

urlpatterns = [
    path(f"{U}relationship/", FollowViewSet.as_view({"get": "relationship_detail"}), name="relationship"),
    path(f"{U}follow/", FollowViewSet.as_view({"post": "follow", "delete": "unfollow"}), name="follow"),
    path(f"{U}follower/", FollowViewSet.as_view({"delete": "remove_follower"}), name="remove_follower"),
    path(f"{U}followers/", FollowViewSet.as_view({"get": "followers"}), name="followers"),
    path(f"{U}following/", FollowViewSet.as_view({"get": "following"}), name="following"),
    path(f"{U}mutual/", FollowViewSet.as_view({"get": "mutual"}), name="mutual"),
    path(f"{U}block/", BlockViewSet.as_view({"post": "block", "delete": "unblock"}), name="block"),
    path("suggestions/", FollowViewSet.as_view({"get": "suggestions"}), name="suggestions"),
    path("requests/", FollowRequestViewSet.as_view({"get": "received"}), name="requests"),
    path("requests/sent/", FollowRequestViewSet.as_view({"get": "sent"}), name="sent_requests"),
    path("requests/accept-all/", FollowRequestViewSet.as_view({"post": "accept_all"}), name="accept_all"),
    path("requests/<uuid:user_id>/accept/", FollowRequestViewSet.as_view({"post": "accept"}), name="accept"),
    path("requests/<uuid:user_id>/reject/", FollowRequestViewSet.as_view({"post": "reject"}), name="reject"),
]
