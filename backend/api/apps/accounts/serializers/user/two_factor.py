from rest_framework import serializers


class TwoFactorStatusSerializer(serializers.Serializer):
    enabled = serializers.BooleanField(help_text="An authenticator app is set up.")
    authenticator_added_at = serializers.DateTimeField(allow_null=True)
    authenticator_last_used_at = serializers.DateTimeField(allow_null=True)
    recovery_codes_left = serializers.IntegerField()
    recovery_codes_total = serializers.IntegerField()


class AuthenticatorSetupSerializer(serializers.Serializer):
    secret = serializers.CharField(help_text="For typing into the app by hand.")
    otpauth_url = serializers.CharField(help_text="otpauth:// link (what the QR code holds).")
    qr_svg = serializers.CharField(allow_null=True, help_text="SVG of the QR code; null if unavailable.")


class RecoveryCodesSerializer(serializers.Serializer):
    codes = serializers.ListField(child=serializers.CharField(), help_text="Unused backup codes.")
    unused_count = serializers.IntegerField()
    total_count = serializers.IntegerField()


class TwoFactorCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=32, trim_whitespace=True)
