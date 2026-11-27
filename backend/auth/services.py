from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token

from auth.serializers import user_payload


def create_user(name, email, password):
    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=name,
    )
    token = Token.objects.create(user=user)
    return token.key, user_payload(user)


def authenticate_user(email, password):
    user = User.objects.filter(email__iexact=email).first()
    if user is None or not user.check_password(password):
        return None
    token, _created = Token.objects.get_or_create(user=user)
    return token.key, user_payload(user)
