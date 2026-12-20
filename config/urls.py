"""Every address in the app is listed here."""

from django.contrib.auth import views as auth_views
from django.urls import path

from cases import views as case_views

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", case_views.case_list, name="case_list"),
]
