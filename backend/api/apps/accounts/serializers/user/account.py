from rest_framework import serializers


class DeactivateAccountSerializer(serializers.Serializer):
    password = serializers.CharField(
        required=False, allow_blank=True, write_only=True, trim_whitespace=False,
        help_text="Required when the account has a password. Google-only "
                  "accounts confirm with a recent sign-in instead.",
    )


class DeleteAccountSerializer(DeactivateAccountSerializer):
    confirm = serializers.CharField(help_text="The username, typed to confirm.")
