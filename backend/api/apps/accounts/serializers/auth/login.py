"""Input for the sign-in endpoints. Validation of the credentials themselves
happens in allauth (AuthService)."""
from rest_framework import serializers


class LoginInputSerializer(serializers.Serializer):
    login = serializers.CharField(max_length=254, trim_whitespace=True)   # username or email
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    remember = serializers.BooleanField(default=True)


class RequestLoginCodeSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ReauthenticateSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
