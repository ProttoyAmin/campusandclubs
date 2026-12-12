from rest_framework import serializers

from .list import NotificationSerializer


class NotificationPageSerializer(serializers.Serializer):
    """One page of notifications (inside the response envelope)."""

    count = serializers.IntegerField()
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = NotificationSerializer(many=True)


class NotificationReadResultSerializer(serializers.Serializer):
    """What read-all / seen-all / bulk read return."""

    updated = serializers.IntegerField()
    counts = serializers.DictField(child=serializers.IntegerField())


class NotificationBulkReadSerializer(serializers.Serializer):
    """Body of POST read/ (several at once)."""

    ids = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=200)
