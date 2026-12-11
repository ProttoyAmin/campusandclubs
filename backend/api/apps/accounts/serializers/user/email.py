"""Email address input and output for accounts/me/emails/."""
from allauth.account.models import EmailAddress
from rest_framework import serializers


class UserEmailSerializer(serializers.ModelSerializer):
    """A flat, frontend-friendly representation of an allauth EmailAddress."""

    class Meta:
        model = EmailAddress
        fields = ['id', 'email', 'primary', 'verified']


class EmailSerializerInput(serializers.Serializer):
    email = serializers.EmailField()


class EmailCodeConfirmSerializer(serializers.Serializer):
    """The code emailed to an address added in account settings."""
    code = serializers.CharField(max_length=16, trim_whitespace=True)


ConfirmCodeSerializer = EmailCodeConfirmSerializer  # older name


class EmailCodeSentSerializer(serializers.Serializer):
    verification_sent = serializers.BooleanField()
    code_expires_in = serializers.IntegerField()


class EmailConfirmedSerializer(serializers.Serializer):
    emails = UserEmailSerializer(many=True)
