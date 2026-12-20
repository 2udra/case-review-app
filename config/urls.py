"""Every address in the app is listed here."""

from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import views as account_views
from cases import views as case_views

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", account_views.profile, name="profile"),
    path("", case_views.case_list, name="case_list"),
    path("cases/<int:case_id>/", case_views.case_review, name="case_review"),
    path("cases/<int:case_id>/save/", case_views.case_save, name="case_save"),
    path("cases/<int:case_id>/measurements/", case_views.measurement_add, name="measurement_add"),
    path(
        "cases/<int:case_id>/measurements/<int:number>/delete/",
        case_views.measurement_delete,
        name="measurement_delete",
    ),
]
