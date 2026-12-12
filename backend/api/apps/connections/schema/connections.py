"""OpenAPI docs for connections/ (follows, requests, blocks).

Actions answer the {success, message, data} envelope with the fresh
Relationship; lists are plain DRF pages.
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers

from apps.accounts.schema.discovery import PAGE, PAGE_SIZE, PaginatedUsers, _paginated
from core.schema.api_response import api_response

from ..serializers import FollowRequestSerializer, RelationshipSerializer, SentFollowRequestSerializer

FOLLOWS = "Connections · Follows"
REQUESTS = "Connections · Requests"
BLOCKS = "Connections · Blocks"

SEARCH = OpenApiParameter("search", OpenApiTypes.STR, OpenApiParameter.QUERY, required=False,
                          description="Filter by username or name.")
RelationshipResponse = api_response(RelationshipSerializer(), name="RelationshipResponse")
NOT_FOUND = OpenApiResponse(description="No such user, or nothing to undo.")
FORBIDDEN = OpenApiResponse(description="Not allowed (blocked, private, yourself...).")


def _action(op: str, summary: str, tag: str, description: str = "", *, forbidden: bool = False):
    responses = {200: RelationshipResponse, 404: NOT_FOUND}
    if forbidden:
        responses[403] = FORBIDDEN
    return extend_schema(operation_id=op, summary=summary, description=description, tags=[tag],
                         request=None, responses=responses)


def _people(op: str, summary: str, description: str = "", *, search: bool = True):
    return extend_schema(operation_id=op, summary=summary, description=description, tags=[FOLLOWS],
                         parameters=[*([SEARCH] if search else []), PAGE, PAGE_SIZE],
                         responses={200: PaginatedUsers, 403: FORBIDDEN, 404: NOT_FOUND})


relationship_schema = extend_schema(
    operation_id="get_relationship", summary="Your relationship with someone", tags=[FOLLOWS],
    responses={200: RelationshipResponse, 404: NOT_FOUND},
)
follow_schema = _action(
    "follow_user", "Follow someone", FOLLOWS,
    "Public account: you follow them now. Private account: sends a request "
    "(`following` becomes \"requested\"). Doing it again changes nothing.", forbidden=True)
unfollow_schema = _action("unfollow_user", "Unfollow, or cancel your request", FOLLOWS)
remove_follower_schema = _action("remove_follower", "Remove someone from your followers", FOLLOWS,
                                 "Also drops their pending request.")
followers_schema = _people("list_followers", "Someone's followers", "Newest first. Same visibility as the profile.")
following_schema = _people("list_following", "Who someone follows", "Newest first. Same visibility as the profile.")
mutual_schema = _people("list_mutual_followers", "Followers of theirs you follow", search=False)
suggestions_schema = extend_schema(
    operation_id="list_follow_suggestions", summary="People you may know", tags=[FOLLOWS],
    description="Followed by people you follow first, then popular accounts.",
    parameters=[PAGE, PAGE_SIZE], responses={200: PaginatedUsers},
)

received_requests_schema = extend_schema(
    operation_id="list_follow_requests", summary="Requests waiting for you", tags=[REQUESTS],
    parameters=[PAGE, PAGE_SIZE],
    responses={200: _paginated(FollowRequestSerializer(many=True), "PaginatedFollowRequestList")},
)
sent_requests_schema = extend_schema(
    operation_id="list_sent_follow_requests", summary="Requests you sent", tags=[REQUESTS],
    parameters=[PAGE, PAGE_SIZE],
    responses={200: _paginated(SentFollowRequestSerializer(many=True), "PaginatedSentFollowRequestList")},
)
accept_request_schema = _action("accept_follow_request", "Accept a request", REQUESTS)
reject_request_schema = _action("reject_follow_request", "Decline a request", REQUESTS)
accept_all_schema = extend_schema(
    operation_id="accept_all_follow_requests", summary="Accept every request", tags=[REQUESTS], request=None,
    responses={200: api_response(inline_serializer("AcceptedCount", {"accepted": serializers.IntegerField()}),
                                 name="AcceptAllFollowRequestsResponse")},
)

block_schema = _action("block_user", "Block someone", BLOCKS,
                       "Removes follows and requests both ways. They can't follow or message you.",
                       forbidden=True)
unblock_schema = _action("unblock_user", "Unblock someone", BLOCKS)

__all__ = [n for n in dir() if n.endswith("_schema")]
