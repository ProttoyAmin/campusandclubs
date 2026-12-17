"""Sharing a post: into chats (as a post card message) or by copying its link."""
from __future__ import annotations

from typing import Any, Iterable

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.posts.models import Post, PostKind, PostShare, ShareChannel
from apps.posts.services import counters
from apps.posts.services.post_service import PostService

#: Most chats one share can go to.
MAX_CHATS = 20


class ShareService(PostService):

    def share(self, post: Post, *, channel: str, chat_ids: Iterable[Any] = (), message: str = "") -> list[Any]:
        """Record the share; for chats, send one message per chat. Returns the
        messages sent (empty for link/external)."""
        user = self.require_actor()
        target = post.repost_of if post.kind == PostKind.REPOST and post.repost_of_id else post
        self.authorize(self.policy_for(target).can_share())

        if channel != ShareChannel.CHAT:
            with transaction.atomic():
                PostShare.objects.create(post=target, user=user, channel=channel)
                counters.bump(target.pk, "share_count")
            return []

        chat_ids = list(dict.fromkeys(chat_ids))
        if not chat_ids:
            raise ValidationError({"chat_ids": "Pick at least one chat."})
        if len(chat_ids) > MAX_CHATS:
            raise ValidationError({"chat_ids": f"Share to at most {MAX_CHATS} chats at once."})

        from apps.realtime.dtos import MessageSendDTO
        from apps.realtime.services.message_service import MessageService

        messages = MessageService(actor=user)
        sent = []
        for chat_id in chat_ids:  # each send checks the sender may post in that chat
            sent.append(messages.send_message(chat_id, MessageSendDTO(content=message or "", shared_post=target.pk)))
        with transaction.atomic():
            PostShare.objects.bulk_create(
                [PostShare(post=target, user=user, channel=ShareChannel.CHAT, chat_id=m.chat_id) for m in sent])
            counters.bump(target.pk, "share_count", len(sent))
        return sent
