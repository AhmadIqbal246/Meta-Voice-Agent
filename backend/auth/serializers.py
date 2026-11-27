from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework import serializers

from social.models import FacebookAccount


class SignupSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=1)

    def validate_email(self, value):
        email = value.strip().lower()
        try:
            validate_email(email)
        except ValidationError as exc:
            raise serializers.ValidationError("Enter a valid email address.") from exc
        if User.objects.filter(username__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Name is required.")
        return name

    def validate(self, attrs):
        email = attrs["email"]
        candidate = User(username=email, email=email, first_name=attrs["name"])
        try:
            validate_password(attrs["password"], user=candidate)
        except ValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()


def user_payload(user):
    return {
        "id": user.id,
        "name": user.first_name,
        "email": user.email,
        "facebook_connected": FacebookAccount.objects.filter(user=user).exists(),
    }
