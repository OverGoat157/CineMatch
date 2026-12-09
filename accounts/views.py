from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from cinematch.mixins import DataMixin
from .forms import ProfileForm, SignupForm
from .services import ensure_viewer


class SignupView(DataMixin, CreateView):
    form_class = SignupForm
    template_name = "accounts/form.html"
    title = "Регистрация"
    success_url = reverse_lazy("accounts:signup_done")


class SignupDoneView(DataMixin, TemplateView):
    template_name = "accounts/signup_done.html"
    title = "Регистрация завершена"


class ProfileView(LoginRequiredMixin, DataMixin, TemplateView):
    template_name = "accounts/profile.html"
    title = "Мой профиль"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs, viewer=ensure_viewer(self.request.user)
        )


class ProfileUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    form_class = ProfileForm
    template_name = "accounts/form.html"
    title = "Изменить профиль"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        # В URL и POST нет возможности выбрать редактируемого пользователя.
        return self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Профиль обновлён.")
        return response


class LoginView(DataMixin, auth_views.LoginView):
    template_name = "accounts/login.html"
    title = "Вход"


class PasswordChangeView(DataMixin, auth_views.PasswordChangeView):
    template_name = "accounts/form.html"
    title = "Сменить пароль"
    success_url = reverse_lazy("accounts:password_change_done")


class PasswordResetView(DataMixin, auth_views.PasswordResetView):
    template_name = "accounts/form.html"
    title = "Восстановить пароль"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class PasswordResetConfirmView(DataMixin, auth_views.PasswordResetConfirmView):
    template_name = "accounts/reset_confirm.html"
    title = "Новый пароль"
    success_url = reverse_lazy("accounts:password_reset_complete")
