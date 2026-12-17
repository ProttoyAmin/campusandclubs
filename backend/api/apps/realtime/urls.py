# apps/realtime/urls.py
from django.urls import path

from .views.chat.chat_views import (
    ChatAcceptView,
    ChatArchiveView,
    ChatBlockView,
    ChatClearView,
    ChatDeclineView,
    ChatDetailView,
    ChatLeaveView,
    ChatListView,
    ChatMuteView,
    ChatPendingView,
    ChatPinView,
    ChatStartView,
    ChatUnreadMarkView,
    ChatUnreadView,
    GroupChatCreateView,
)
from .views.chat.message_views import (
    MessageDetailView,
    MessageListView,
    MessagePinView,
    MessageReactionView,
    MessageSeenByView,
    MessageSeenView,
    MessageSendView,
    PinnedMessagesView,
)

app_name = 'realtime'

urlpatterns = [
    # ---- chats -----------------------------------------------------------
    path("chats/", ChatListView.as_view(), name="chat_list"),               # ?folder=inbox|requests|archived
    path("chats/requests/", ChatPendingView.as_view(), name="chat_requests"),
    path("chats/unread/", ChatUnreadView.as_view(), name="chat_unread"),
    path("chats/start/", ChatStartView.as_view(), name="chat_start"),
    path("chats/group/", GroupChatCreateView.as_view(), name="group_chat_create"),

    path("chats/<uuid:chat_id>/", ChatDetailView.as_view(), name="chat_detail"),  # GET, PATCH {name}, DELETE (?everyone=true)
    path("chats/<uuid:chat_id>/clear/", ChatClearView.as_view(), name="chat_clear"),
    path("chats/<uuid:chat_id>/accept/", ChatAcceptView.as_view(), name="chat_accept"),
    path("chats/<uuid:chat_id>/decline/", ChatDeclineView.as_view(), name="chat_decline"),
    path("chats/<uuid:chat_id>/leave/", ChatLeaveView.as_view(), name="chat_leave"),
    path("chats/<uuid:chat_id>/block/", ChatBlockView.as_view(), name="chat_block"),
    path("chats/<uuid:chat_id>/pin/", ChatPinView.as_view(), name="chat_pin"),
    path("chats/<uuid:chat_id>/archive/", ChatArchiveView.as_view(), name="chat_archive"),
    path("chats/<uuid:chat_id>/unread/", ChatUnreadMarkView.as_view(), name="chat_mark_unread"),
    path("chats/<uuid:chat_id>/mute/", ChatMuteView.as_view(), name="chat_mute"),

    # ---- messages in a chat ------------------------------------------------
    path("chats/<uuid:chat_id>/messages/", MessageListView.as_view(), name="message_list"),
    path("chats/<uuid:chat_id>/messages/pinned/", PinnedMessagesView.as_view(), name="message_pinned"),
    path("chats/<uuid:chat_id>/messages/send/", MessageSendView.as_view(), name="message_send"),
    path("chats/<uuid:chat_id>/messages/seen/", MessageSeenView.as_view(), name="message_seen"),

    # ---- one message ---------------------------------------------------------
    path("messages/<uuid:message_id>/", MessageDetailView.as_view(), name="message_detail"),  # PATCH, DELETE
    path("messages/<uuid:message_id>/pin/", MessagePinView.as_view(), name="message_pin"),
    path("messages/<uuid:message_id>/reactions/", MessageReactionView.as_view(), name="message_reactions"),
    path("messages/<uuid:message_id>/seen-by/", MessageSeenByView.as_view(), name="message_seen_by"),
]
