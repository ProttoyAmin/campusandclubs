from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.clubs.models import LeaveApplication, MembershipPeriod


class MembershipPeriodSerializer(serializers.ModelSerializer):
    """One stint in a club, with the roles and departments held when it ended."""

    class Meta:
        model = MembershipPeriod
        fields = [
            "id", "joined_at", "joined_method", "left_at", "left_reason",
            "roles_snapshot", "departments_snapshot", "leave_application",
        ]
        read_only_fields = fields


class LeaveApplicationSerializer(serializers.ModelSerializer):
    applicant = UserMinimalSerializer(read_only=True)
    reviewed_by = UserMinimalSerializer(read_only=True)
    # The roles the member holds now: approving the request removes these.
    current_roles = serializers.SerializerMethodField()

    class Meta:
        model = LeaveApplication
        fields = [
            "id", "club", "applicant", "reason", "status", "current_roles",
            "reviewed_by", "reviewed_at", "withdrawn_at", "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_current_roles(self, obj: LeaveApplication) -> list[dict]:
        if obj.membership.left_at is not None:
            return []
        return [
            {"id": str(r.id), "name": r.name, "color": r.color}
            for r in obj.membership.roles.all() if not r.is_everyone
        ]


class LeaveRequestSerializer(serializers.Serializer):
    """Body for asking to leave (optional reason)."""
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)
