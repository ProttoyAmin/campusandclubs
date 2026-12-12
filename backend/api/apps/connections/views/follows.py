"""connections/users/<id>/...  follow, unfollow, followers, following."""
from rest_framework.request import Request
from rest_framework.response import Response

from apps.accounts.serializers.user.profile import UserMinimalSerializer

from ..schema import (
    follow_schema,
    followers_schema,
    following_schema,
    mutual_schema,
    relationship_schema,
    remove_follower_schema,
    suggestions_schema,
    unfollow_schema,
)
from ..services import FollowService
from .base import ConnectionViewSet


class FollowViewSet(ConnectionViewSet):
    service_class = FollowService

    @relationship_schema
    def relationship_detail(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().relationship(user_id))

    @follow_schema
    def follow(self, request: Request, user_id=None) -> Response:
        rel = self.get_service().follow(user_id)
        return self.relationship(rel, "Request sent." if rel.following == "requested" else "Following.")

    @unfollow_schema
    def unfollow(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().unfollow(user_id), "Unfollowed.")

    @remove_follower_schema
    def remove_follower(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().remove_follower(user_id), "Removed from your followers.")

    @followers_schema
    def followers(self, request: Request, user_id=None) -> Response:
        users = self.get_service().followers(user_id, request.query_params.get("search"))
        return self.page(request, users, UserMinimalSerializer)

    @following_schema
    def following(self, request: Request, user_id=None) -> Response:
        users = self.get_service().following(user_id, request.query_params.get("search"))
        return self.page(request, users, UserMinimalSerializer)

    @mutual_schema
    def mutual(self, request: Request, user_id=None) -> Response:
        return self.page(request, self.get_service().mutual(user_id), UserMinimalSerializer)

    @suggestions_schema
    def suggestions(self, request: Request) -> Response:
        return self.page(request, self.get_service().suggestions(), UserMinimalSerializer)
