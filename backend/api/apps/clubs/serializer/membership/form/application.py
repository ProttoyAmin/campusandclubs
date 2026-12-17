from typing import Any


from django.urls import reverse
from rest_framework import serializers
from rest_framework.request import Request
from apps.clubs.models import MembershipApplication
from apps.clubs.models.club.club import Club
from apps.accounts.serializers.user.profile import UserMinimalSerializer


class AnswerPayloadSerializer(serializers.Serializer):
    """{ question_id, answer }"""

    question_id = serializers.IntegerField()
    answer = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, default=""
    )

class MembershipApplicationCreateSerializer(serializers.ModelSerializer):
    """Inbound serializer for POST /clubs/<id>/applications/.

    Accepts either a freeform ``message`` (when the club has no form) or
    an ``answers`` list keyed by question_id (when the club does).
    """

    message = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=1000
    )
    answers = AnswerPayloadSerializer(many=True, required=False, default=list)
    class Meta:
        model = MembershipApplication
        fields = ["message", "answers"]

class _AnswerOutSerializer(serializers.Serializer):
    question_id = serializers.IntegerField(source="question.id")
    question = serializers.CharField(source="question.question")
    type = serializers.CharField(source="question.type")
    options = serializers.ListField(source="question.options")
    answer = serializers.CharField()

class MembershipBulkApproveSerializer(serializers.Serializer):
    application_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True)


class ApplicationReviewSerializer(serializers.Serializer):
    """POST applications/review/: one action on many applications.

    unit_ids is optional and only used by "approve": the approved members are
    placed in those units."""
    action = serializers.ChoiceField(choices=["approve", "interview", "reject"])
    application_ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=False, max_length=500)
    unit_ids = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)


class ApplicationApproveSerializer(serializers.Serializer):
    """POST applications/<id>/approve/: optional units to place the new member in."""
    unit_ids = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)


class FormSubmissionOutSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    form_id = serializers.IntegerField(source="form.id")
    submitted_at = serializers.DateTimeField()
    answers = _AnswerOutSerializer(many=True)