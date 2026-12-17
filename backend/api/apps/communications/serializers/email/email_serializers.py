from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.communications.models import Email, EmailEvent, EmailRecipient, InboundEmail


MAX_COPIES = 20


class ClubEmailPreviewSerializer(serializers.Serializer):
    subject = serializers.CharField(max_length=200, allow_blank=True, required=False, default="")
    #: plain text: escaped and its line breaks kept, never rendered as HTML
    body = serializers.CharField(max_length=20_000, allow_blank=True, required=False, default="")


class ClubEmailSendSerializer(serializers.Serializer):
    """An admin's email to club members. The sender is whoever is signed in.

    To:  `member_ids` (membership ids) for chosen members; leave it out to
         email every active member (optionally only holders of `role_ids`
         and / or members of `unit_ids`). A unit lead must pick their units.
    cc / bcc: extra addresses that get a copy.
    """
    subject = serializers.CharField(max_length=200)
    body = serializers.CharField(max_length=20_000)
    member_ids = serializers.ListField(child=serializers.CharField(max_length=64), required=False, allow_empty=False,
                                       max_length=5_000)
    role_ids = serializers.ListField(child=serializers.IntegerField(), required=False, allow_empty=True)
    #: members of these units and the units under them (Units module on)
    unit_ids = serializers.ListField(child=serializers.IntegerField(), required=False, allow_empty=True)
    cc = serializers.ListField(child=serializers.EmailField(), required=False, default=list,
                               max_length=MAX_COPIES)
    bcc = serializers.ListField(child=serializers.EmailField(), required=False, default=list,
                                max_length=MAX_COPIES)


class RenderedEmailSerializer(serializers.Serializer):
    subject = serializers.CharField()
    html = serializers.CharField()
    text = serializers.CharField()


class EmailRecipientSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailRecipient
        fields = ["id", "user", "address", "recipient_type", "status", "attempts", "last_error",
                  "sent_at", "delivered_at", "opened_at", "clicked_at", "bounced_at", "complained_at",
                  "failed_at"]


class EmailSerializer(serializers.ModelSerializer):
    recipients = serializers.SerializerMethodField()
    recipient_count = serializers.SerializerMethodField()

    class Meta:
        model = Email
        fields = ["id", "club", "sender", "type", "recipients", "recipient_count", "subject", "body",
                  "template", "audience", "attachments", "status", "provider", "created_at", "updated_at",
                  "sent_at", "provider_metadata", "_raw"]

    def get_recipients(self, obj: Email):
        return list(obj.recipients.all().values_list("user", flat=True))

    def get_recipient_count(self, obj: Email) -> int:
        return obj.recipients.count()


class ClubEmailSerializer(serializers.ModelSerializer):
    """A club broadcast as its admins see it: who it went to and how far each
    copy got (from the tracking webhooks)."""
    recipients = EmailRecipientSerializer(many=True, read_only=True)
    stats = serializers.SerializerMethodField()

    class Meta:
        model = Email
        fields = ["id", "sender", "subject", "context", "audience", "status", "provider", "created_at",
                  "sent_at", "stats", "recipients"]

    def get_stats(self, obj: Email) -> dict[str, int]:
        stats: dict[str, int] = {}
        for recipient in obj.recipients.all():
            stats[recipient.status] = stats.get(recipient.status, 0) + 1
        return stats


class EmailPersonSerializer(serializers.Serializer):
    """Just enough of a user to show who sent or got an email."""
    id = serializers.CharField()
    username = serializers.CharField()
    avatar = serializers.SerializerMethodField()

    def get_avatar(self, obj) -> str | None:
        from apps.media.selectors import current_media_url
        return current_media_url(obj, "avatar") or getattr(obj, "avatar", None) or None


class EmailRecipientStatsSerializer(serializers.Serializer):
    """Delivery counts and rates, see services/email/stats.py. Rates are
    0..1, or null while there's nothing to divide by."""
    total = serializers.IntegerField()
    pending = serializers.IntegerField()
    accepted = serializers.IntegerField()
    deferred = serializers.IntegerField()
    delivered = serializers.IntegerField()
    opened = serializers.IntegerField()
    clicked = serializers.IntegerField()
    bounced = serializers.IntegerField()
    complained = serializers.IntegerField()
    failed = serializers.IntegerField()
    success_rate = serializers.FloatField(allow_null=True)
    delivery_rate = serializers.FloatField(allow_null=True)
    open_rate = serializers.FloatField(allow_null=True)
    click_rate = serializers.FloatField(allow_null=True)
    bounce_rate = serializers.FloatField(allow_null=True)


class ClubEmailListSerializer(serializers.ModelSerializer):
    """A row on the club's email list. Needs the queryset from
    EmailService.list_club_emails (the stat_* annotations)."""
    sender = EmailPersonSerializer(read_only=True, allow_null=True)
    title = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()

    class Meta:
        model = Email
        fields = ["id", "subject", "title", "sender", "status", "provider", "created_at", "updated_at",
                  "sent_at", "stats"]

    def get_title(self, obj: Email) -> str:
        """The subject as the sender typed it, without the "[Club]" prefix."""
        return str((obj.context or {}).get("title") or obj.subject)

    @extend_schema_field(EmailRecipientStatsSerializer)
    def get_stats(self, obj: Email) -> dict:
        from apps.communications.services.email.stats import build_stats
        return build_stats(vars(obj), name_prefix="stat_")


class ClubEmailRecipientSerializer(serializers.ModelSerializer):
    """One copy of a club email and how far it got."""
    user = EmailPersonSerializer(read_only=True, allow_null=True)

    class Meta:
        model = EmailRecipient
        fields = ["id", "user", "address", "recipient_type", "status", "attempts", "last_error",
                  "sent_at", "delivered_at", "opened_at", "clicked_at", "bounced_at", "complained_at",
                  "failed_at", "updated_at"]


class ClubEmailDetailSerializer(ClubEmailListSerializer):
    """The detail view: the message as typed, the audience and every copy."""
    message = serializers.SerializerMethodField()
    recipients = ClubEmailRecipientSerializer(many=True, read_only=True)

    class Meta(ClubEmailListSerializer.Meta):
        fields = [*ClubEmailListSerializer.Meta.fields, "message", "audience", "recipients"]

    def get_message(self, obj: Email) -> str:
        return str((obj.context or {}).get("message") or obj.text_body)


class ClubEmailStatsSerializer(serializers.Serializer):
    """Totals over the emails the viewer can see in a club."""
    emails = serializers.IntegerField()
    emails_by_status = serializers.DictField(child=serializers.IntegerField())
    last_sent_at = serializers.DateTimeField(allow_null=True)
    recipients = EmailRecipientStatsSerializer()


class EmailEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailEvent
        fields = "__all__"


class InboundEmailSerializer(serializers.ModelSerializer):
    class Meta:
        model = InboundEmail
        fields = "__all__"
