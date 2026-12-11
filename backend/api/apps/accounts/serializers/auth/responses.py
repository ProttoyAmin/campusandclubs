"""Shapes of the `data` the auth endpoints answer with (besides AuthState).
Output only: they document the API and become the generated client types."""
from rest_framework import serializers

from ..user.profile import UserMinimalSerializer


class CodeResentSerializer(serializers.Serializer):
    code_expires_in = serializers.IntegerField(help_text="Seconds the new code stays valid.")
    resends_left = serializers.IntegerField()


class LoginCodeSentSerializer(serializers.Serializer):
    pending_stage = serializers.CharField()
    code_expires_in = serializers.IntegerField()
    max_attempts = serializers.IntegerField()
    resends_left = serializers.IntegerField()


class PasswordResetSentSerializer(serializers.Serializer):
    code_expires_in = serializers.IntegerField()
    max_attempts = serializers.IntegerField()


class ResetCodeConfirmedSerializer(serializers.Serializer):
    code_confirmed = serializers.BooleanField()


class EmailVerifiedSerializer(serializers.Serializer):
    authenticated = serializers.BooleanField()
    user = UserMinimalSerializer(allow_null=True)


class PendingProviderSignupSerializer(serializers.Serializer):
    provider = serializers.CharField()
    email = serializers.EmailField(allow_null=True)


class ProviderSignupSerializer(serializers.Serializer):
    """Finishing a Google sign-up that still needs a username (or email)."""
    username = serializers.CharField(max_length=150, required=False)
    email = serializers.EmailField(required=False)


# ---- accounts/config/ -----------------------------------------------------

class AccountConfigSerializer(serializers.Serializer):
    login_methods = serializers.ListField(child=serializers.CharField())
    is_open_for_signup = serializers.BooleanField()
    email_verification_by_code_enabled = serializers.BooleanField()
    login_by_code_enabled = serializers.BooleanField()
    password_reset_by_code_enabled = serializers.BooleanField()


class ProviderConfigSerializer(serializers.Serializer):
    id = serializers.CharField(help_text='e.g. "google"')
    name = serializers.CharField()
    flows = serializers.ListField(child=serializers.CharField())
    client_id = serializers.CharField(required=False)


class SocialAccountConfigSerializer(serializers.Serializer):
    providers = ProviderConfigSerializer(many=True)


class MFAConfigSerializer(serializers.Serializer):
    supported_types = serializers.ListField(child=serializers.CharField())


class AuthConfigSerializer(serializers.Serializer):
    account = AccountConfigSerializer()
    socialaccount = SocialAccountConfigSerializer()
    mfa = MFAConfigSerializer()
