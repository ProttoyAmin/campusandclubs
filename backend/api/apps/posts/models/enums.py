from django.db import models


class PostKind(models.TextChoices):
    """What a Post row is. Every kind is a full post (see docs in models/post.py)."""
    POST = "post", "Post"
    REPLY = "reply", "Reply"
    QUOTE = "quote", "Quote"
    REPOST = "repost", "Repost"


class ReplyPolicy(models.TextChoices):
    """Who may reply to a post."""
    EVERYONE = "everyone", "Everyone"
    FOLLOWING = "following", "People the author follows"
    MENTIONED = "mentioned", "Only people mentioned"
    MEMBERS = "members", "Club members"


class ShareChannel(models.TextChoices):
    CHAT = "chat", "Sent in a chat"
    LINK = "link", "Link copied"
    EXTERNAL = "external", "Shared outside the app"


class ViewSource(models.TextChoices):
    """Where a post was on screen when it was viewed."""
    FEED = "feed", "Feed"
    PROFILE = "profile", "Profile"
    CLUB = "club", "Club"
    THREAD = "thread", "Thread"
    SEARCH = "search", "Search"
    CHAT = "chat", "Chat"
    LINK = "link", "Shared link"
    OTHER = "other", "Other"
