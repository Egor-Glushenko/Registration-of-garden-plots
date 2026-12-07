"""URL routes of the user subsystem (PR14)."""
from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("register/done/", views.RegisterDoneView.as_view(), name="register_done"),
    path("login/", views.SiteLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(next_page="home:index"), name="logout"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("password/change/", views.SitePasswordChangeView.as_view(), name="password_change"),
    path("password/change/done/", views.SitePasswordChangeDoneView.as_view(),
         name="password_change_done"),
    path("password/reset/", views.SitePasswordResetView.as_view(), name="password_reset"),
    path("password/reset/done/", views.SitePasswordResetDoneView.as_view(),
         name="password_reset_done"),
    path("password/reset/<uidb64>/<token>/", views.SitePasswordResetConfirmView.as_view(),
         name="password_reset_confirm"),
    path("password/reset/complete/", views.SitePasswordResetCompleteView.as_view(),
         name="password_reset_complete"),
]
