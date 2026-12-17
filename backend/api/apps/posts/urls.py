from django.urls import path

from apps.posts.view.feed import FeedView, TrendingView
from apps.posts.view.posts import PostDetailView, PostListCreateView
from apps.posts.view.thread import (
    PostAnalyticsView,
    PostCommentsView,
    PostLikesView,
    PostLikersPageView,
    PostRepostersPageView,
    PostLikeView,
    PostQuoteView,
    PostQuotesView,
    PostRepliesView,
    PostRepostView,
    PostShareView,
)

app_name = 'posts'

urlpatterns = [
    path('', PostListCreateView.as_view(), name='list_posts'),
    path('feed/', FeedView.as_view(), name='feed'),
    path('trending/', TrendingView.as_view(), name='trending_posts'),
    # GET = the post as a thread (ancestors, post, replies)
    path('<uuid:post_id>/', PostDetailView.as_view(), name='post_detail'),

    # Threads
    path('<uuid:post_id>/replies/', PostRepliesView.as_view(), name='post_replies'),
    path('<uuid:post_id>/quote/', PostQuoteView.as_view(), name='post_quote'),
    path('<uuid:post_id>/quotes/', PostQuotesView.as_view(), name='post_quotes'),
    path('<uuid:post_id>/repost/', PostRepostView.as_view(), name='post_repost'),
    path('<uuid:post_id>/share/', PostShareView.as_view(), name='post_share'),
    path('<uuid:post_id>/analytics/', PostAnalyticsView.as_view(), name='post_analytics'),

    # Likes
    path('<uuid:post_id>/like/', PostLikeView.as_view(), name='toggle_post_like'),
    path('<uuid:post_id>/likes/', PostLikesView.as_view(), name='post_likes'),
    path('<uuid:post_id>/activity/likes/', PostLikersPageView.as_view(), name='post_activity_likes'),
    path('<uuid:post_id>/activity/reposts/', PostRepostersPageView.as_view(), name='post_activity_reposts'),

    # Old comments endpoint, answered from reply posts.
    path('<uuid:post_id>/comments/', PostCommentsView.as_view(), name='post_comments'),
]
