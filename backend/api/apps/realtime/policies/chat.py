"""Chat policies: who can see, write to and act on a chat or a message.

Policies only answer questions; services call ``self.authorize(policy.can_x())``.
Views never call policies directly.

The chat-participant row is the single source of truth for membership state:
    ACCEPTED -> chat appears in the main inbox; messages flow normally.
    PENDING  -> chat appears in the recipient's "message requests" inbox;
                the sender still sees their messages, but the recipient
                has not accepted yet.
    DECLINED / LEFT / REMOVED / BLOCKED -> hidden; can't send.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Optional

from django.utils import timezone

from apps.accounts.models import User, UserPreference
from apps.accounts.models.enums import MessageRequestChoice
from apps.connections.models import Block, Follow
from core.policies.base import Policy
from core.policies.decision import Decision

from ..models.chat.chat import Chat
from ..models.chat.enums import ChatType
from ..models.chat.message import Message
from ..models.chat.participants import ChatParticipant

EDIT_WINDOW = timedelta(minutes=15)
DELETE_FOR_EVERYONE_WINDOW = timedelta(hours=24)


def _authenticated(user: Optional[User]) -> bool:
    return user is not None and getattr(user, "is_authenticated", False)


def read_receipts_enabled(user: Optional[User]) -> bool:
    """Read receipts are on unless the user turned them off."""
    if user is None:
        return True
    try:
        return bool(user.preferences.read_receipts)
    except (UserPreference.DoesNotExist, AttributeError):
        return True


class ChatPolicy(Policy[User, Optional[Chat]]):
    """Access checks against an existing (or potential) ``Chat``."""

    def __init__(self, actor: Optional[User], record: Optional[Chat] = None) -> None:
        super().__init__(actor, record)  # type: ignore[arg-type]
        self.user = self.actor
        self.chat = self.record

    @property
    def me(self) -> Optional[ChatParticipant]:
        if self.chat is None or not _authenticated(self.actor):
            return None
        cached = getattr(self, "_me_cache", False)
        if cached is not False:
            return cached
        prefetched = getattr(self.chat, "_prefetched_objects_cache", {})
        if "participants" in prefetched:
            me = next((p for p in self.chat.participants.all() if p.user_id == self.actor.id), None)
        else:
            me = self.chat.participants.filter(user_id=self.actor.id).first()
        self._me_cache = me
        return me

    # ---- visibility / membership -------------------------------------
    def can_view(self) -> Decision:
        """Visible in the inbox or in message requests."""
        if not _authenticated(self.actor) or self.chat is None or self.me is None:
            return Decision.deny("You are not a member of this chat.")
        if self.me.status in (ChatParticipant.Status.ACCEPTED, ChatParticipant.Status.PENDING):
            return Decision.allow()
        return Decision.deny("You are not a member of this chat.")

    def can_send_message(self) -> Decision:
        """Only ACCEPTED members can send. PENDING recipients must accept first."""
        view = self.can_view()
        if not view.allowed:
            return view
        if self.me.status == ChatParticipant.Status.PENDING:  # type: ignore[union-attr]
            return Decision.deny("Accept this message request before replying.")
        if self.chat.type == ChatType.DIRECT and self._other_blocked():
            return Decision.deny("You can't message this person.")
        return Decision.allow()

    def can_respond_to_request(self) -> Decision:
        if self.me is None or self.me.status != ChatParticipant.Status.PENDING:
            return Decision.deny("There is no pending request for this chat.")
        return Decision.allow()

    def can_leave(self) -> Decision:
        if self.me is not None and self.me.status == ChatParticipant.Status.ACCEPTED:
            return Decision.allow()
        return Decision.deny("You cannot leave this chat.")

    def can_block(self) -> Decision:
        """Only on DMs, and only while you are still in the conversation."""
        if self.chat is None or self.chat.type != ChatType.DIRECT:
            return Decision.deny("Only direct chats can be blocked.")
        if self.me is None or self.me.status == ChatParticipant.Status.BLOCKED:
            return Decision.deny("You cannot block this chat.")
        return Decision.allow()

    def can_rename(self) -> Decision:
        """Any accepted member of a direct or group chat (a club chat is named
        after its club)."""
        if self.chat is None or self.chat.type == ChatType.CLUB:
            return Decision.deny("This chat can't be renamed.")
        if self.me is None or self.me.status != ChatParticipant.Status.ACCEPTED:
            return Decision.deny("You are not a member of this chat.")
        return Decision.allow()

    def can_delete_for_everyone(self) -> Decision:
        """Group chats only, by an admin or the owner."""
        if self.chat is None or self.chat.type != ChatType.GROUP:
            return Decision.deny("Only group chats can be deleted for everyone.")
        me = self.me
        if me is None or me.status != ChatParticipant.Status.ACCEPTED or not (me.is_admin or me.is_owner):
            return Decision.deny("Only a group admin can delete this chat.")
        return Decision.allow()

    def can_manage_own_state(self) -> Decision:
        """Pin / mute / archive / mark read-unread / delete-for-me: any member
        that can see the chat."""
        return self.can_view()

    # ---- starting DMs ------------------------------------------------
    def can_start_dm(self, target: Optional[User] = None) -> bool:
        """True if a DM to ``target`` is accepted immediately; False if it
        should land in their message requests. (Routing, not authorization.)"""
        if not _authenticated(self.actor):
            return False
        target = target or self._other_user()
        if target is None or self.actor.id == target.id:
            return False
        if Block.has_blocked_each_other(self.actor, target):
            return False

        try:
            preference = target.preferences
        except (UserPreference.DoesNotExist, AttributeError):
            preference = None
        choice = preference.message_request_choice if preference else MessageRequestChoice.EVERYONE

        if choice == MessageRequestChoice.EVERYONE:
            return True
        if choice == MessageRequestChoice.FOLLOWERS:
            return Follow.is_following(follower=self.actor, following=target)
        if choice == MessageRequestChoice.MUTUAL:
            return Follow.are_mutual_followers(self.actor, target)
        return False

    def can_start_chat_with(self, target: User) -> Decision:
        if not _authenticated(self.actor):
            return Decision.deny("Authentication required.")
        if self.actor.id == target.id:
            return Decision.deny("Cannot start a chat with yourself.")
        if Block.has_blocked_each_other(self.actor, target):
            return Decision.deny("You can't message this person.")
        return Decision.allow()

    # ---- helpers -----------------------------------------------------
    def _other_user(self) -> Optional[User]:
        if isinstance(self.record, User):
            return self.record
        if self.chat is not None:
            other = next((p for p in self.chat.participants.all() if p.user_id != self.actor.id), None)
            return other.user if other else None
        return None

    def _other_blocked(self) -> bool:
        other = self._other_user()
        return other is not None and Block.has_blocked_each_other(self.actor, other)


class MessagePolicy(Policy[User, Message]):
    """Checks on a single message. Membership is delegated to ChatPolicy."""

    def __init__(self, actor: Optional[User], record: Message) -> None:
        super().__init__(actor, record)  # type: ignore[arg-type]
        self.message = record
        self.chat_policy = ChatPolicy(actor, record.chat)

    @property
    def is_sender(self) -> bool:
        return _authenticated(self.actor) and self.message.sender_id == self.actor.id

    def can_view(self) -> Decision:
        return self.chat_policy.can_view()

    def can_interact(self) -> Decision:
        """React / pin / reply: you must be able to write in the chat."""
        if self.message.is_deleted_for_everyone:
            return Decision.deny("This message was deleted.")
        return self.chat_policy.can_send_message()

    def can_edit(self) -> Decision:
        if not self.is_sender:
            return Decision.deny("You can only edit your own messages.")
        if self.message.is_deleted_for_everyone:
            return Decision.deny("This message was deleted.")
        if self.message.kind == "system":
            return Decision.deny("System messages can't be edited.")
        if timezone.now() - self.message.created_at > EDIT_WINDOW:
            return Decision.deny("Edit window has expired.")
        return self.chat_policy.can_send_message()

    def can_delete_for_everyone(self) -> Decision:
        if not self.is_sender:
            return Decision.deny("You can only unsend your own messages.")
        if self.message.is_deleted_for_everyone:
            return Decision.deny("This message was already deleted.")
        if timezone.now() - self.message.created_at > DELETE_FOR_EVERYONE_WINDOW:
            return Decision.deny("This message is too old to delete for everyone.")
        return Decision.allow()

    def can_delete_for_me(self) -> Decision:
        return self.can_view()
