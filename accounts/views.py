"""Views of the user subsystem (PR14)."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    PasswordChangeDoneView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from registry import services

from .forms import (
    LoginForm,
    ProfileForm,
    RegisterForm,
    StyledPasswordChangeForm,
    StyledPasswordResetForm,
    StyledSetPasswordForm,
)
from .models import User


class RegisterView(CreateView):
    """Self-registration with UserCreationForm and an owner profile."""

    model = User
    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:register_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        services.get_or_create_owner(self.object)
        messages.success(
            self.request,
            "Регистрация завершена. Войдите в систему под своим логином.",
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Регистрация"
        context["page_intro"] = "Создайте учётную запись, чтобы оформлять аренду участков."
        context["submit_label"] = "Зарегистрироваться"
        return context


class RegisterDoneView(TemplateView):
    """Page shown after successful registration."""

    template_name = "accounts/register_done.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Регистрация завершена"
        context["page_intro"] = "Учётная запись создана и готова к работе."
        return context


class ProfileView(LoginRequiredMixin, UpdateView):
    """Edit the profile of the current user; the login is read only."""

    model = User
    form_class = ProfileForm
    template_name = "accounts/profile_form.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        services.sync_owner_profile(self.object)
        messages.success(self.request, "Профиль обновлён.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Профиль"
        context["page_intro"] = "Логин изменить нельзя, остальные данные доступны для правки."
        context["submit_label"] = "Сохранить профиль"
        context["cancel_url"] = reverse_lazy("home:index")
        return context


class SiteLoginView(LoginView):
    """Login page with the site template."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Вход"
        context["page_intro"] = "Войдите, чтобы управлять арендой участков."
        return context


class SitePasswordChangeView(PasswordChangeView):
    template_name = "accounts/password_change_form.html"
    form_class = StyledPasswordChangeForm
    success_url = reverse_lazy("accounts:password_change_done")


class SitePasswordChangeDoneView(PasswordChangeDoneView):
    template_name = "accounts/password_change_done.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Пароль изменён"
        return context


class SitePasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    form_class = StyledPasswordResetForm
    email_template_name = "accounts/emails/password_reset_email.txt"
    subject_template_name = "accounts/emails/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class SitePasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class SitePasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    form_class = StyledSetPasswordForm
    success_url = reverse_lazy("accounts:password_reset_complete")


class SitePasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"
