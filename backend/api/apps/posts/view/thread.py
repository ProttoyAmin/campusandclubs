"""Threads: read a conversation, list and write replies, quote, repost, like, share."""
from __future__ import annotations

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.posts import schema as S
from apps.posts.serializer import (
    PostSerializer,
    QuoteCreateSerializer,
    ReplyCreateSerializer,
    ShareCreateSerializer,
    ThreadReplySerializer,
)
from apps.posts.services import PostService
from apps.posts.services.analytics_service import PostAnalyticsService
from apps.posts.services.like_service import LikeService
from apps.posts.services.share_service import ShareService
from apps.posts.services.thread_service import ThreadService
from apps.posts.throttles import PostActionThrottle, PostToggleThrottle, PostWriteThrottle
from core.pagination import StandardResultsSetPagination
from core.policies.public_access import PublicReadOnly
from core.response import ok

from ._base import page_of

PAGE = [OpenApiParameter("page", int), OpenApiParameter("page_size", int)]


def _card(service: PostService, post_id, request) -> dict:
    return PostSerializer(service.repository.get_card(post_id), context={"request": request}).data


def thread_payload(request: Request, post_id) -> dict:
    """The thread view of a post: ancestors, the post, and a page of direct
    replies (each with its first two replies inline). Served by GET /posts/<id>/."""
    thread = ThreadService.from_request(request).thread(post_id, request)
    ctx = {"request": request, "_children": {n.post.pk: n.children for n in thread.replies}}
    from apps.posts.serializer.post_serializers import prime
    prime(ctx, thread.ancestors + [thread.post] + [n.post for n in thread.replies]
          + [c for n in thread.replies for c in n.children])
    paginator = thread.page
    return {
        "ancestors": PostSerializer(thread.ancestors, many=True, context=ctx).data,
        "post": PostSerializer(thread.post, context=ctx).data,
        "replies": {
            "count": paginator.page.paginator.count if paginator else len(thread.replies),
            "next": paginator.get_next_link() if paginator else None,
            "previous": paginator.get_previous_link() if paginator else None,
            "results": ThreadReplySerializer([n.post for n in thread.replies], many=True, context=ctx).data,
        },
    }


class PostRepliesView(APIView):
    """GET: direct replies, oldest first. POST: reply (text and/or media)."""
    permission_classes = [PublicReadOnly]
    throttle_classes = [PostWriteThrottle]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(operation_id="posts_replies_list", parameters=PAGE, responses=S.PostPageResponse)
    def get(self, request: Request, post_id):
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        qs = service.repository.cards(service.repository.direct_replies(post))
        return ok(page_of(self, qs, PostSerializer))

    @extend_schema(operation_id="posts_replies_create", request=ReplyCreateSerializer,
                   responses={201: S.PostItemResponse})
    def post(self, request: Request, post_id):
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        params = ReplyCreateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        reply = service.reply(post, **params.validated_data)
        return ok(_card(service, reply.pk, request), "Reply posted.", status.HTTP_201_CREATED)


class PostQuotesView(APIView):
    """GET: quotes of this post (personal ones; club quotes stay in clubs)."""
    permission_classes = [PublicReadOnly]

    @extend_schema(operation_id="posts_quotes_list", parameters=PAGE, responses=S.PostPageResponse)
    def get(self, request: Request, post_id):
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        qs = service.repository.cards(service.list_posts().filter(quote_of=post, club__isnull=True))
        return ok(page_of(self, qs, PostSerializer))


class PostQuoteView(APIView):
    """POST: quote the post (personal, or into a club you can post in)."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [PostWriteThrottle]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(operation_id="posts_quote_create", request=QuoteCreateSerializer,
                   responses={201: S.PostItemResponse})
    def post(self, request: Request, post_id):
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        params = QuoteCreateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        quote = service.quote(post, **params.validated_data)
        return ok(_card(service, quote.pk, request), "Quoted.", status.HTTP_201_CREATED)


class PostRepostView(APIView):
    """POST: repost. DELETE: undo your repost."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [PostToggleThrottle, PostActionThrottle]

    def _state(self, service: PostService, post, reposted: bool):
        stats = service.repository.get_card(post.pk)
        return {"is_reposted": reposted, "repost_count": PostSerializer._stat(stats, "repost_count")}

    @extend_schema(operation_id="posts_repost", request=None, responses=S.PostRepostStateResponse)
    def post(self, request: Request, post_id):
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        _, created = service.repost(post)
        return ok(self._state(service, post, True), "Reposted." if created else "Already reposted.",
                  status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @extend_schema(operation_id="posts_unrepost", request=None, responses=S.PostRepostStateResponse)
    def delete(self, request: Request, post_id):
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        service.unrepost(post)
        return ok(self._state(service, post, False), "Repost removed.")


class PostLikeView(APIView):
    """POST: toggle like (old behaviour, old body). DELETE: unlike.
    Flipping one post on and off is capped (PostToggleThrottle)."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [PostToggleThrottle, PostActionThrottle]

    def _count(self, service, post) -> int:
        return PostSerializer._stat(service.repository.get_card(post.pk), "like_count")

    @extend_schema(operation_id="posts_like_toggle", request=None, responses=S.PostLikeStateResponse)
    def post(self, request: Request, post_id):
        service = LikeService.from_request(request)
        post = service.get_visible(post_id)
        liked = service.toggle(post)
        count = self._count(service, post)
        # Old fields (detail, is_liked, like_count) at the top level, as before.
        from rest_framework.response import Response
        return Response({"detail": "Post liked." if liked else "Post unliked.",
                         "is_liked": liked, "like_count": count,
                         "success": True, "message": "", "data": {"is_liked": liked, "like_count": count}},
                        status=status.HTTP_201_CREATED if liked else status.HTTP_200_OK)

    @extend_schema(operation_id="posts_unlike", request=None, responses=S.PostLikeStateResponse)
    def delete(self, request: Request, post_id):
        service = LikeService.from_request(request)
        post = service.get_visible(post_id)
        service.unlike(post)
        return ok({"is_liked": False, "like_count": self._count(service, post)}, "Post unliked.")


class PostLikesView(APIView):
    """GET: who liked the post (old shape: {post_id, like_count, likes})."""
    permission_classes = [PublicReadOnly]

    @extend_schema(operation_id="posts_likers", responses=S.PostLikersSerializer)
    def get(self, request: Request, post_id):
        from rest_framework.response import Response
        service = LikeService.from_request(request)
        post = service.get_visible(post_id)
        users = service.likers(post)[:200]
        likes = [{"id": u.id, "username": u.username, "avatar": u.avatar} for u in users]
        return Response({"post_id": post.id, "like_count": PostSerializer._stat(post, "like_count"), "likes": likes})


class PostPeopleView(APIView):
    """GET /posts/<id>/activity/likes/ or .../activity/reposts/: who liked or
    reposted the post, newest first, as a page of UserMinimal (with the
    viewer's follow state). Quotes are posts: see GET /posts/<id>/quotes/."""
    permission_classes = [PublicReadOnly]
    kind = "likes"

    @extend_schema(parameters=PAGE, responses=S.PostPeoplePageResponse)
    def get(self, request: Request, post_id):
        from apps.accounts.models import User
        from apps.accounts.serializers.user.profile import UserMinimalSerializer, prime_users
        from apps.posts.models import Post, PostKind
        service = LikeService.from_request(request)
        post = service.get_visible(post_id)
        if self.kind == "likes":
            qs = service.likers(post)
        else:
            qs = User.objects.filter(
                pk__in=Post.objects.filter(
                    repost_of=post, kind=PostKind.REPOST, is_deleted=False).values("author_id"),
                deactivated_at__isnull=True,
            ).order_by("username")
        context = {"request": request}
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        prime_users(context, page)
        return ok({
            "count": paginator.page.paginator.count,
            "next": paginator.get_next_link(),
            "previous": paginator.get_previous_link(),
            "results": UserMinimalSerializer(page, many=True, context=context).data,
        })


class PostLikersPageView(PostPeopleView):
    kind = "likes"

    @extend_schema(operation_id="posts_activity_likes", parameters=PAGE, responses=S.PostPeoplePageResponse)
    def get(self, request: Request, post_id):
        return super().get(request, post_id)


class PostRepostersPageView(PostPeopleView):
    kind = "reposts"

    @extend_schema(operation_id="posts_activity_reposts", parameters=PAGE, responses=S.PostPeoplePageResponse)
    def get(self, request: Request, post_id):
        return super().get(request, post_id)


class PostShareView(APIView):
    """POST {channel: "chat", chat_ids, message} sends the post into chats;
    {channel: "link"} records a copied link."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [PostActionThrottle]

    @extend_schema(operation_id="posts_share", request=ShareCreateSerializer, responses=S.PostShareResultResponse)
    def post(self, request: Request, post_id):
        service = ShareService.from_request(request)
        post = service.get_visible(post_id)
        params = ShareCreateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        sent = service.share(post, **params.validated_data)
        target = post.repost_of_id or post.pk
        count = PostSerializer._stat(service.repository.get_card(target), "share_count")
        return ok({"share_count": count, "message_ids": [str(m.pk) for m in sent]}, "Shared.")


class PostAnalyticsView(APIView):
    """GET: views, unique viewers, followers vs others, sources, last 30 days."""
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="posts_analytics", parameters=[OpenApiParameter("days", int)],
                   responses=S.PostAnalyticsResponse)
    def get(self, request: Request, post_id):
        service = PostAnalyticsService.from_request(request)
        post = service.get_visible(post_id)
        try:
            days = max(1, min(int(request.query_params.get("days", 30)), 90))
        except ValueError:
            days = 30
        return ok(service.for_post(post, days=days))


class PostCommentsView(APIView):
    """Old comments endpoint, now answered from reply posts.
    GET: direct replies (paginated, unwrapped). POST {content}: reply."""
    permission_classes = [PublicReadOnly]
    throttle_classes = [PostWriteThrottle]

    @extend_schema(operation_id="posts_comments_list", parameters=PAGE, responses=S.PostPageSerializer)
    def get(self, request: Request, post_id):
        from rest_framework.response import Response
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        return Response(page_of(self, service.repository.cards(service.repository.direct_replies(post)),
                                PostSerializer))

    @extend_schema(operation_id="posts_comments_create", request=ReplyCreateSerializer,
                   responses={201: PostSerializer})
    def post(self, request: Request, post_id):
        from rest_framework.response import Response
        service = PostService.from_request(request)
        post = service.get_visible(post_id)
        params = ReplyCreateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        reply = service.reply(post, **params.validated_data)
        return Response(_card(service, reply.pk, request), status=status.HTTP_201_CREATED)
