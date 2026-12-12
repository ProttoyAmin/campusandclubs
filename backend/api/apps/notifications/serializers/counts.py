from rest_framework import serializers


class NotificationCountsSerializer(serializers.Serializer):
    """Badge numbers. Sent by GET counts/ and inside every socket event."""

    total = serializers.IntegerField()
    unread = serializers.IntegerField()
    unseen = serializers.IntegerField()
    follow_requests = serializers.IntegerField()
