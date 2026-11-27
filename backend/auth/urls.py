from django.urls import path

from auth.views import LoginView, MeView, SignupView

urlpatterns = [
    path("auth/signup", SignupView.as_view()),
    path("auth/login", LoginView.as_view()),
    path("auth/me", MeView.as_view()),
]
