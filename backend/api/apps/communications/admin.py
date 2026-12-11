from django.contrib import admin

from apps.communications.models import Email, EmailEvent, EmailRecipient, InboundEmail


class EmailRecipientInline(admin.TabularInline):
    model = EmailRecipient
    extra = 0
    fields = ("address", "user", "status", "attempts", "provider_message_id", "last_error", "sent_at",
              "delivered_at", "opened_at")
    readonly_fields = fields
    show_change_link = True


@admin.register(Email)
class EmailAdmin(admin.ModelAdmin):
    list_display = ('subject', 'type', 'club', 'sender', 'status', 'provider', 'created_at', 'sent_at')
    list_filter = ('status', 'type', 'provider', 'created_at', 'sent_at')
    search_fields = ('subject', 'body')
    inlines = [EmailRecipientInline]


@admin.register(EmailRecipient)
class EmailRecipientAdmin(admin.ModelAdmin):
    list_display = ('address', 'email', 'user', 'recipient_type', 'status', 'attempts', 'sent_at')
    list_filter = ('status', 'recipient_type', 'sent_at')
    search_fields = ('address', 'provider_message_id')


@admin.register(EmailEvent)
class EmailEventAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'esp_event_type', 'address', 'provider_message_id', 'occurred_at', 'recipient')
    list_filter = ('event_type', 'provider', 'occurred_at')
    search_fields = ('address', 'provider_message_id', 'event_id')
    readonly_fields = [f.name for f in EmailEvent._meta.fields]


@admin.register(InboundEmail)
class InboundEmailAdmin(admin.ModelAdmin):
    list_display = ('from_address', 'subject', 'received_at', 'provider')
    list_filter = ('provider', 'received_at')
    search_fields = ('from_address', 'subject', 'text')
    readonly_fields = [f.name for f in InboundEmail._meta.fields]
