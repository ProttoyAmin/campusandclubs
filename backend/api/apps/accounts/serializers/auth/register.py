"""Sign-up input and the auth-state output every auth endpoint returns."""
from rest_framework import serializers

from ..user.profile import UserSessionSerializer


class SignupSerializer(serializers.Serializer):
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150)
    password1 = serializers.CharField(write_only=True, trim_whitespace=False)
    password2 = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["password1"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        return attrs


class SignupResponseSerializer(serializers.Serializer):
    email = serializers.EmailField()
    verification_required = serializers.BooleanField()
    code_expires_in = serializers.IntegerField(allow_null=True)
    max_attempts = serializers.IntegerField(allow_null=True)


class ConfirmCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=16, trim_whitespace=True)


class AuthStateSerializer(serializers.Serializer):
    authenticated = serializers.BooleanField()
    pending_stage = serializers.CharField(allow_null=True)
    pending_signup = serializers.BooleanField()
    user = UserSessionSerializer(allow_null=True)
    methods = serializers.ListField(child=serializers.DictField(),
                                    help_text="How this session signed in (allauth records).")
    flows = serializers.ListField(child=serializers.DictField())
