from django.contrib import admin
from ..models import Chat, Message, ChatParticipant, MessageReaction, MessageStatus, UserMessageHidden


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("sender", "kind", "content", "deleted_mode", "created_at")
    readonly_fields = ("created_at",)


@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ("id", "type", "name", "club", "last_message_at", "created_at")
    list_filter = ("type", "created_at")
    search_fields = ("participants__user__email", "club__name", "name")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "chat", "sender", "kind", "deleted_mode", "is_pinned", "created_at")
    list_filter = ("kind", "deleted_mode", "is_pinned")
    search_fields = ("content", "sender__email")


@admin.register(MessageReaction)
class MessageReactionAdmin(admin.ModelAdmin):
    list_display = ("id", "message", "user", "emoji")
    search_fields = ("message__content", "user__email")


@admin.register(ChatParticipant)
class ChatParticipantAdmin(admin.ModelAdmin):
    list_display = ("id", "chat", "user", "status", "is_admin", "is_pinned", "is_muted", "is_archived")
    list_filter = ("status", "is_admin", "is_pinned", "is_muted", "is_archived")
    search_fields = ("user__email",)


@admin.register(MessageStatus)
class MessageStatusAdmin(admin.ModelAdmin):
    list_display = ("id", "message", "user", "status", "seen_at")
    list_filter = ("status",)
    search_fields = ("message__content", "user__email")


@admin.register(UserMessageHidden)
class UserMessageHiddenAdmin(admin.ModelAdmin):
    list_display = ("id", "message", "user", "created_at")
